"""Exercise 4: write the attention step used in models like GPT and Claude.

q, k, v all have shape (words, size).
  1. scores = q times k-transposed, divided by sqrt(size)
  2. Hide the future: word i may only look at words 0..i. Set the other scores to -inf
     (np.triu(..., k=1) finds the positions above the diagonal)
  3. Softmax each row, so the weights are positive and add up to 1
  4. Return weights times v
"""
import numpy as np  # noqa: F401


def causal_attention(q, k, v):
    raise NotImplementedError
