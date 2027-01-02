"""A small transformer, the same family of design behind large language models.

Attention lets every token look at every other token and decide which ones matter.
The feed-forward layer then thinks about what was gathered. Stack a few of those.
This one ends in a single number: how much does this text look like an attack?
"""
from __future__ import annotations

import numpy as np

from .engine import Tensor
from .tokenizer import PAD


class Transformer:
    def __init__(self, vocab: int, dim=64, heads=4, layers=2, length=96, seed=0, dtype=np.float32):
        self.config = dict(vocab=vocab, dim=dim, heads=heads, layers=layers, length=length)
        rng = np.random.default_rng(seed)
        def w(*shape, scale=None):
            s = scale if scale is not None else 1 / np.sqrt(shape[0])
            return Tensor((rng.normal(size=shape) * s).astype(dtype))
        self.p: dict[str, Tensor] = {"tok": w(vocab, dim, scale=0.05), "pos": w(length, dim, scale=0.05)}
        for i in range(layers):
            for name in ("q", "k", "v", "o"):
                self.p[f"{name}{i}"] = w(dim, dim)
            self.p[f"up{i}"], self.p[f"upb{i}"] = w(dim, 4 * dim), w(4 * dim, scale=0)
            self.p[f"down{i}"] = w(4 * dim, dim)
        self.p["head"], self.p["headb"] = w(dim, 1), w(1, scale=0)

    def params(self) -> list[Tensor]:
        return list(self.p.values())

    def count(self) -> int:
        return sum(t.data.size for t in self.params())

    def attention(self, x: Tensor, i: int, pad: np.ndarray) -> Tensor:
        B, T, D = x.data.shape
        H = self.config["heads"]
        def split(name):       # (batch, time, dim) -> (batch, heads, time, dim / heads)
            return (x @ self.p[f"{name}{i}"]).reshape(B, T, H, D // H).transpose(0, 2, 1, 3)
        q, k, v = split("q"), split("k"), split("v")
        scores = (q @ k.transpose(0, 1, 3, 2)) * (1 / np.sqrt(D // H))
        scores = scores + np.where(pad[:, None, None, :], -1e9, 0.0)   # never look at padding
        mixed = scores.softmax() @ v
        return mixed.transpose(0, 2, 1, 3).reshape(B, T, D) @ self.p[f"o{i}"]

    def __call__(self, ids: np.ndarray) -> Tensor:
        """ids: (batch, time) token numbers. Returns one score per row."""
        pad = ids == PAD
        x = self.p["tok"].take(ids) + self.p["pos"].take(np.arange(ids.shape[1]))
        for i in range(self.config["layers"]):
            x = x + self.attention(x.layernorm(), i, pad)
            h = (x.layernorm() @ self.p[f"up{i}"] + self.p[f"upb{i}"]).relu()
            x = x + h @ self.p[f"down{i}"]
        keep = (~pad)[:, :, None].astype(x.data.dtype)
        mean = (x.layernorm() * keep).sum(1) * (1 / np.maximum(keep.sum(1), 1))
        return (mean @ self.p["head"] + self.p["headb"]).reshape(ids.shape[0])
