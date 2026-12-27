# Lessons from the setup

Things that cost us time. All were seen on the machine described in the README, with Ollama 0.40.25, unless marked otherwise.

## Speed

- **A slow PCIe link is fine if weights stay put.** The GTX 1050 Ti sits on an x2 link and still helped, because it computes its own expert layers and only activations cross the bus.
- **Longer drafts can be slower.** MTP with 3-5 draft tokens lost to 2 until we set a high `--spec-draft-p-min`.
- **Speed depends on the text.** C++ ran at about 38 tok/s and prose at about 31 with the same settings, because drafts are accepted less often in prose. Always compare on the same prompts.
- **Keep changing text at the end of the prompt.** A date is fine, but per-question notes in the first system message force the whole chat to be read again.

## Memory

- **Measure free VRAM with the model loaded.** We had 353 MiB left on the 2060 and 563 MiB on the 1050 Ti, less than we had guessed.
- **Do not estimate tokens from bytes.** Digits cost one token each, so CSV and logs need about three times more than prose of the same size.
- **Unload one model before loading another** and check free RAM first. With 32 GB, two large models at once can freeze the desktop.

## Answers

- **`--reasoning-budget` had no effect for us.** Ollama started the engine with `--no-jinja --chat-template chatml`. With a budget of 300 the model still produced about 1390 chunks of thinking. We count thinking tokens in the client and close the block ourselves, see [gemma_raw_prompt.py](../code/gemma_raw_prompt.py).
- **"Continue where you stopped" often restarts the answer.** Putting the partial answer into the open model turn works better, see the same file.
- **Model-written tests can break correct code.** Do not let one generated test change an answer. Compare independent solutions, and act on a disagreement only.
- **Do not check maths with random simulation.** Ask the program to enumerate or compute exactly.
- **Test your checks on correct answers too.** A check that flags good code is worse than none.

## Measuring

- Keep every raw answer. New checks can then be replayed offline in seconds.
- Repeat with another seed. Our single-answer result moved between 11 and 12 of 18, and failed checks between 17 and 39.
- Keep some questions that you never tune on.
