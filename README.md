# Gemma 4 26B on an RTX 2060 6 GB + GTX 1050 Ti 4 GB

[Türkçe](README.tr.md)

Measurements from running `gemma4:26b-a4b-it-qat` (MoE, 30 layers, 128 experts, 8 active) at 32K context on two old, mismatched cards. Mean generation speed on three fixed prompts is **35.7 tok/s**. This repo holds the settings, the raw numbers and what did not work.

One machine, small samples. Treat it as a starting point and re-measure on yours.

## Hardware and software

| | |
|---|---|
| CPU / RAM | i7-7700K (4c/8t, AVX2), 32 GB DDR4 |
| GPU 0 | RTX 2060 6 GB, PCIe 3.0 x8 |
| GPU 1 | GTX 1050 Ti 4 GB, PCIe 3.0 x2 |
| OS / driver | Ubuntu 24.04, NVIDIA 580 |
| Runtime | Ollama 0.40.25, llama-server commit `22089e2be` |
| Context | 32768, flash attention, KV cache `q8_0` |

## 1. Placement and speed

All dense weights, attention and KV stay on the 2060. Only expert tensors are spread out:

- layers 0-5: experts on the RTX 2060
- layers 6-21: experts on the CPU
- layers 22-29: experts on the GTX 1050 Ti

The slow x2 link is usable here because the 1050 Ti computes whole expert blocks in place, so weights do not cross the bus for every token.

Steps, one run each (`write` = new code, `edit` = small change to given code, `read` = question about a text):

| Setup | write | edit | read |
|---|---|---|---|
| Previous Ollama layout | 20.2 | 19.0 | 19.0 |
| Experts split 2060 / CPU, MTP draft 2 | 28.7 | 32.4 | 25.3 |
| + 8 expert layers on the 1050 Ti, MTP draft 2 | 34.6 | 37.5 | 27.9 |

Draft tuning on a separate prompt set (temperature 0, mean of C++, Python and prose):

| Draft setting | runs | mean tok/s |
|---|---|---|
| `n-max 2` | 3 | 32.5 |
| `n-max 3` | 1 | 30.0 |
| `n-max 4` | 1 | 27.7 |
| `n-max 5` | 1 | 24.6 |
| `n-max 3, p-min 0.8` | 2 | 35.2 |
| **`n-max 4, p-min 0.9`** | 2 | **35.7** |

Longer drafts only paid off with a high `p-min`: without it, rejected tokens cost more than accepted ones saved. The change needed no extra VRAM. See [data/speculative.csv](data/speculative.csv) and [config/llama-server](config/llama-server).

## 2. Code accuracy

18 hard questions (9 Python, 9 C++), 163 automatic checks, raw results in [data/code_accuracy.csv](data/code_accuracy.csv). "Solved" means every check of a question passed.

| Method | seed | solved | failed checks | median time |
|---|---|---|---|---|
| Single answer | 101 | 11/18 | 39 | 26 s |
| Thinking, capped at 4096 tokens | 101 | 12/18 | 21 | 151 s |
| Two solutions, non-thinking judge | 101 | 13/18 | 26 | 104 s |
| Two solutions, thinking judge | 101 | 13/18 | 26 | 124 s |
| Single answer | 202 | 12/18 | 17 | 30 s |
| Two solutions + static checks | 202 | **14/18** | **7** | 114 s |

What helped:

- **Two independent solutions.** Run both on the same inputs. Only when they disagree, ask the model to work out the right result from the task text.
- **Cheap static checks** ([code/static_checks.py](code/static_checks.py)). Many total failures were structural: the same class written several times in one answer, a requested method name missing, an undefined Python name. Replayed on 229 stored answers, the checks flagged 11 wrong ones and none of the 154 correct ones.
- **Closing the thinking block properly** when the budget runs out, instead of pasting the notes into a new prompt.

Caveat: the static checks were designed after looking at failures on these same questions, so the last row is probably optimistic. The slowest question took 776 s.

## 3. Arithmetic questions

The model answers, then writes a small program for the same question. If the results differ, a second program and then a fresh solution decide.

| | single answer | checked by program |
|---|---|---|
| 20 questions used while tuning | 17/20 | 20/20 (two seeds) |
| 10 new questions | 9/10 | 10/10 |

Telling the program not to use random simulation mattered: one probability came out as 18.77 instead of 18.72.

## 4. Memory in long chats

When old messages no longer fit, the model writes a structured summary, and passages related to the current question are fetched word for word from the archive.

| 13 questions about earlier messages | score |
|---|---|
| Short excerpts only | 5.3 |
| Archive search only | 11.3 |
| Summary + archive search | 12.7 |
| Same, second topic, 136 KB chat | 12.9 |

Each summary takes about 30 s. Text that changes per question goes at the end of the prompt, so the cached prefix can be reused. With a warm cache answers started in about 1-3 s, with a cold one in 20-40 s. Raw results: [data/long_chat_memory.csv](data/long_chat_memory.csv).

Token estimates based on bytes were wrong by up to 3x on digit-heavy text such as CSV. [code/token_estimate.py](code/token_estimate.py) stayed within 0.86-1.31x on 22 of 23 text types and overestimated Arabic 2.7 times.

## 5. What did not work or is unsolved

- Moving a ninth expert layer to the 1050 Ti: tiny gain, only 155 MiB VRAM left.
- More CPU threads or busy polling: no clear gain.
- Finding one row in a 1500-row table: still wrong at times.
- Some rule-heavy tasks (chess check detection, list diff) keep failing.

## Tools you can reuse

Standard library only, no install. Each file explains its use at the top.

| File | What it does |
|---|---|
| [code/bench_speed.py](code/bench_speed.py) | Same three prompts, so you can compare settings |
| [code/gemma_raw_prompt.py](code/gemma_raw_prompt.py) | Resume a cut-off answer, or close an overlong thinking block |
| [code/chat_memory.py](code/chat_memory.py) | Summary prompt and archive search for long chats |
| [code/static_checks.py](code/static_checks.py) | Catch repeated code, missing names and undefined names |
| [code/token_estimate.py](code/token_estimate.py) | Estimate Gemma tokens without the tokenizer |

`chat_memory.py` and `bench_speed.py` are simplified English versions of what we measured. The scores above come from our own Turkish setup, so results with these files may differ.

Pitfalls we ran into: [docs/lessons.md](docs/lessons.md).

## 6. Next idea, not tested

Place experts by how often they are used instead of by layer. By our estimate one expert is about 3.35 MB, so uploading a missing expert over x8 costs roughly 5x more than computing it on this CPU. That favours keeping hot experts on the GPU and computing the rest on the CPU, for example with llama.cpp's `--moe-cache-mib` and `--moe-cache-cpu-share`. We have found no published numbers for Gemma 4 on two unequal cards.

## Credits

[llama.cpp](https://github.com/ggml-org/llama.cpp), [Ollama](https://github.com/ollama/ollama), Google's Gemma 4. The expert placement idea follows [qwen4-expert-xray](https://github.com/ArtyomITA/qwen4-expert-xray) and [llama.cpp PR #29887](https://github.com/ggml-org/llama.cpp/pull/29887). The work was done with Claude Code and Codex.

No model weights are included. The test questions are kept private so they stay useful for later comparisons.

## License

Code: [MIT](LICENSE). Text and data: CC BY 4.0.
