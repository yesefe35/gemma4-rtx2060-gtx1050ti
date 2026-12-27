"""Estimate Gemma 4 token counts without the tokenizer. Leans high on purpose."""
import re


def estimate(text):
    n = len(re.findall(r'\d', text))              # one token per digit
    n += len(re.findall(r'[^\w\s]', text))        # punctuation
    n += len(re.findall(r'\n\s*|_| {2,}', text))
    for word in re.findall(r'[^\W\d_]+', text):
        n += 1 + (len(word.encode()) - 1) // (5 if word.isascii() else 3)
    return n + n // 20
