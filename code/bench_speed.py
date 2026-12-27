"""Small speed test through the Ollama API, to compare settings on your own machine.

python3 bench_speed.py [http://127.0.0.1:11434] [model] [num_ctx]
Same prompts, temperature 0 and seed each time, so runs are comparable with each other.
"""
import json
import sys
import urllib.request

PROMPTS = {
    'cpp': 'Write a templated, thread-safe LRU cache class in C++17. Give the full code.',
    'python': 'Write a Python class that parses and evaluates arithmetic with parentheses. Do not use eval.',
    'prose': 'Describe a one-day trip plan for Istanbul in plain paragraphs and explain each choice.',
}


def ask(url, model, text, num_ctx, num_predict):
    body = dict(model=model, stream=False, think=False, messages=[dict(role='user', content=text)],
                options=dict(num_ctx=num_ctx, num_predict=num_predict, temperature=0, seed=1))
    req = urllib.request.Request(url + '/api/chat', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.load(r)


if __name__ == '__main__':
    url = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:11434'
    model = sys.argv[2] if len(sys.argv) > 2 else 'gemma4:26b-a4b-it-qat'
    ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 32768
    ask(url, model, 'Hi', ctx, 1)  # load the model first
    speeds = []
    for name, text in PROMPTS.items():
        d = ask(url, model, text, ctx, 400)
        speeds.append(d['eval_count'] / d['eval_duration'] * 1e9)
        print(f'{name:8}{speeds[-1]:6.1f} tok/s')
    print(f"{'mean':8}{sum(speeds) / len(speeds):6.1f} tok/s")
