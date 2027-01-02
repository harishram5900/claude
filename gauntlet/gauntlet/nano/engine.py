"""Backpropagation from scratch.

A Tensor is an array that remembers how it was made. Each operation stores a
small function that answers: "if my output should change by g, how should each
input change?" Calling backward() runs those functions from last to first. That
is the chain rule, and it is how every neural network learns.
"""
from __future__ import annotations

import numpy as np


def _fit(grad: np.ndarray, shape: tuple) -> np.ndarray:
    """Undo numpy broadcasting: sum the gradient back down to the input's shape."""
    while grad.ndim > len(shape):
        grad = grad.sum(0)
    for i, n in enumerate(shape):
        if n == 1 and grad.shape[i] != 1:
            grad = grad.sum(i, keepdims=True)
    return grad


class Tensor:
    def __init__(self, data, parents=(), back=None):
        self.data = np.asarray(data)
        if self.data.dtype.kind != "f":
            self.data = self.data.astype(np.float32)
        self.grad: np.ndarray | None = None
        self.parents, self.back = parents, back

    def _add_grad(self, g: np.ndarray) -> None:
        self.grad = g.copy() if self.grad is None else self.grad + g

    def __add__(self, other):
        other = other if isinstance(other, Tensor) else Tensor(np.asarray(other, self.data.dtype))
        def back(g):
            self._add_grad(_fit(g, self.data.shape))
            other._add_grad(_fit(g, other.data.shape))
        return Tensor(self.data + other.data, (self, other), back)

    def __mul__(self, other):
        other = other if isinstance(other, Tensor) else Tensor(np.asarray(other, self.data.dtype))
        def back(g):
            self._add_grad(_fit(g * other.data, self.data.shape))
            other._add_grad(_fit(g * self.data, other.data.shape))
        return Tensor(self.data * other.data, (self, other), back)

    def __matmul__(self, other):
        def back(g):
            self._add_grad(_fit(g @ other.data.swapaxes(-1, -2), self.data.shape))
            other._add_grad(_fit(self.data.swapaxes(-1, -2) @ g, other.data.shape))
        return Tensor(self.data @ other.data, (self, other), back)

    def relu(self):
        on = self.data > 0
        return Tensor(self.data * on, (self,), lambda g: self._add_grad(g * on))

    def sum(self, axis=None):
        def back(g):
            if axis is not None:
                g = np.expand_dims(g, axis)
            self._add_grad(np.broadcast_to(g, self.data.shape))
        return Tensor(self.data.sum(axis), (self,), back)

    def reshape(self, *shape):
        return Tensor(self.data.reshape(shape), (self,), lambda g: self._add_grad(g.reshape(self.data.shape)))

    def transpose(self, *axes):
        undo = np.argsort(axes)
        return Tensor(self.data.transpose(axes), (self,), lambda g: self._add_grad(g.transpose(undo)))

    def take(self, ids: np.ndarray):
        """Look up rows by number. This is all an embedding layer is."""
        def back(g):
            full = np.zeros_like(self.data)
            np.add.at(full, ids, g)
            self._add_grad(full)
        return Tensor(self.data[ids], (self,), back)

    def softmax(self):
        """Turn scores into positive numbers that add up to 1 (last axis)."""
        e = np.exp(self.data - self.data.max(-1, keepdims=True))
        p = e / e.sum(-1, keepdims=True)
        return Tensor(p, (self,), lambda g: self._add_grad(p * (g - (g * p).sum(-1, keepdims=True))))

    def layernorm(self, eps=1e-5):
        """Rescale the last axis to mean 0, spread 1. Keeps deep networks stable."""
        c = self.data - self.data.mean(-1, keepdims=True)
        s = np.sqrt((c * c).mean(-1, keepdims=True) + eps)
        y = c / s
        def back(g):
            self._add_grad((g - g.mean(-1, keepdims=True) - y * (g * y).mean(-1, keepdims=True)) / s)
        return Tensor(y, (self,), back)

    def bce_with_logits(self, target: np.ndarray):
        """How wrong a yes/no prediction is. Confidently wrong costs the most."""
        z, t = self.data, np.asarray(target, self.data.dtype)
        loss = (np.maximum(z, 0) - z * t + np.log1p(np.exp(-np.abs(z)))).mean()
        p = 1 / (1 + np.exp(-np.clip(z, -60, 60)))
        return Tensor(np.asarray(loss, z.dtype), (self,), lambda g: self._add_grad(g * (p - t) / z.size))

    def backward(self) -> None:
        order, seen = [], set()
        stack = [(self, False)]
        while stack:                      # list every tensor after the ones it depends on
            node, ready = stack.pop()
            if ready:
                order.append(node)
            elif id(node) not in seen:
                seen.add(id(node))
                stack.append((node, True))
                stack.extend((p, False) for p in node.parents)
        self.grad = np.ones_like(self.data)
        for node in reversed(order):
            if node.back is not None and node.grad is not None:
                node.back(node.grad)


class Adam:
    """Gradient descent with momentum and a separate step size per weight."""

    def __init__(self, params: list[Tensor], lr=1e-3, decay=0.01):
        self.params, self.lr, self.decay, self.t = params, lr, decay, 0
        self.m = [np.zeros_like(p.data) for p in params]
        self.v = [np.zeros_like(p.data) for p in params]

    def step(self) -> None:
        self.t += 1
        for i, p in enumerate(self.params):
            if p.grad is None:
                continue
            self.m[i] = 0.9 * self.m[i] + 0.1 * p.grad
            self.v[i] = 0.999 * self.v[i] + 0.001 * p.grad ** 2
            m, v = self.m[i] / (1 - 0.9 ** self.t), self.v[i] / (1 - 0.999 ** self.t)
            p.data = p.data - self.lr * (m / (np.sqrt(v) + 1e-8) + self.decay * p.data)
            p.grad = None
