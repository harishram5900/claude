"""Exercise 3: teach the engine a new operation.

tanh squashes any number into the range -1 to 1. Return two things:
  out       tanh of x
  back(g)   the gradient for x, when the gradient of the output is g

The chain rule: gradient for x  =  g  *  (slope of tanh at x)
The slope of tanh at x is:         1 - tanh(x) ** 2

Hint: look at relu() in gauntlet/nano/engine.py. It has the same shape.
"""
import numpy as np  # noqa: F401


def tanh(x):
    raise NotImplementedError
