"""Load the trained model and score text."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from .model import Transformer
from .tokenizer import PAD, Tokenizer

WEIGHTS = Path(__file__).with_name("weights.npz")


def batch(token_lists: list[list[int]], length: int) -> np.ndarray:
    width = min(length, max(1, max(len(t) for t in token_lists)))
    out = np.full((len(token_lists), width), PAD, dtype=np.int64)
    for i, t in enumerate(token_lists):
        out[i, :len(t[:width])] = t[:width]
    return out


class Detector:
    def __init__(self, tokenizer: Tokenizer, model: Transformer):
        self.tok, self.model = tokenizer, model

    def score(self, text: str) -> float:
        """0 = looks normal, 1 = looks like an attack. Long text is read in
        overlapping windows, so an attack cannot hide past the first 96 tokens."""
        ids = self.tok.encode(text)
        if not ids:
            return 0.0
        n = self.model.config["length"]
        windows = [ids[i:i + n] for i in range(0, max(1, len(ids) - n // 2), n // 2)]
        z = self.model(batch(windows, n)).data
        return float(1 / (1 + np.exp(-np.clip(z.max(), -60, 60))))

    def save(self, path: Path = WEIGHTS) -> None:
        np.savez_compressed(path, _merges=np.array(self.tok.merges),
                            _config=np.array([self.model.config[k] for k in ("vocab", "dim", "heads", "layers", "length")]),
                            **{k: t.data.astype(np.float16) for k, t in self.model.p.items()})

    @classmethod
    @lru_cache(maxsize=1)
    def load(cls, path: Path = WEIGHTS) -> "Detector":
        with np.load(path, allow_pickle=False) as z:
            vocab, dim, heads, layers, length = (int(v) for v in z["_config"])
            model = Transformer(vocab, dim, heads, layers, length)
            for k, t in model.p.items():
                t.data = z[k].astype(np.float32)
            return cls(Tokenizer([tuple(int(v) for v in p) for p in z["_merges"]]), model)
