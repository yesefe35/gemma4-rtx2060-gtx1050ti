"""Two raw-prompt tricks for Gemma 4 through Ollama's /api/generate (raw=true). Text only.

continue_prompt(): resume an answer that hit the token limit, mid-sentence.
close_thinking_prompt(): keep the model's unfinished thinking, close the block, get the answer.

Demo: python3 gemma_raw_prompt.py [http://127.0.0.1:11434] [model]
"""
import json
import sys
import urllib.request

STOP = ['<turn|>', '<|turn>']


def _turns(messages):
    out = ''
    for m in messages:
        role = 'model' if m['role'] == 'assistant' else m['role']
        out += f"<|turn>{role}\n{m['content'].strip()}<turn|>\n"
    return out


def continue_prompt(messages, partial_answer):
    return ('<bos>' + _turns(messages) + '<|turn>model\n<|channel>thought\n<channel|>' + partial_answer)


def close_thinking_prompt(messages, thinking,
                          bridge='\n\nMy thinking budget is used up. I now write the complete answer.\n'):
    system, rest = '', messages
    if messages[0]['role'] == 'system':
        system, rest = messages[0]['content'].strip(), messages[1:]
    return ('<bos><|turn>system\n<|think|>\n' + system + '<turn|>\n' + _turns(rest)
            + '<|turn>model\n<|channel>thought\n' + thinking + bridge + '<channel|>')


def generate(url, model, prompt, num_predict=400, num_ctx=32768):
    body = dict(model=model, prompt=prompt, raw=True, stream=False,
                options=dict(num_ctx=num_ctx, num_predict=num_predict, temperature=0, stop=STOP))
    req = urllib.request.Request(url + '/api/generate', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)['response']


if __name__ == '__main__':
    url = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:11434'
    model = sys.argv[2] if len(sys.argv) > 2 else 'gemma4:26b-a4b-it-qat'
    q = [dict(role='user', content='List the numbers 1 to 12 as English words, separated by commas.')]
    print('CONTINUED:', generate(url, model, continue_prompt(q, 'one, two, three, four, fi'), 60))
    q = [dict(role='user', content='What is 17 * 23? Reply with the number only.')]
    print('CLOSED:', generate(url, model, close_thinking_prompt(q, '17 * 23 = 17 * 20 + 17 * 3 = 340 + 51'), 60))
