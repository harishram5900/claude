"""Byte-pair encoding from scratch.

Start with single bytes. Find the pair that appears most often, glue it into one
new token, repeat. Common words end up as one token, rare ones as several pieces,
and no text is ever impossible to represent.
"""
from __future__ import annotations

import re
from collections import Counter

PAD = 256          # ids 0-255 are raw bytes, 256 is padding, 257+ are learned merges
_CHUNKS = re.compile(r" ?[a-z]+| ?[0-9]+| ?[^\sa-z0-9]+|\s+")


def _merge(ids: list[int], pair: tuple[int, int], new: int) -> list[int]:
    out, i = [], 0
    while i < len(ids):
        if i + 1 < len(ids) and (ids[i], ids[i + 1]) == pair:
            out.append(new)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


class Tokenizer:
    def __init__(self, merges: list[tuple[int, int]]):
        self.merges = merges
        self.rank = {tuple(p): 257 + i for i, p in enumerate(merges)}
        self._cache: dict[str, list[int]] = {}

    @property
    def size(self) -> int:
        return 257 + len(self.merges)

    @classmethod
    def train(cls, texts: list[str], n_merges: int) -> "Tokenizer":
        words = Counter(c for t in texts for c in _CHUNKS.findall(t.lower()))
        pieces = {w: list(w.encode()) for w in words}
        merges = []
        for step in range(n_merges):
            pairs: Counter = Counter()
            for w, ids in pieces.items():
                for pair in zip(ids, ids[1:]):
                    pairs[pair] += words[w]
            if not pairs:
                break
            best = max(pairs, key=lambda p: (pairs[p], p))
            merges.append(best)
            pieces = {w: _merge(ids, best, 257 + step) for w, ids in pieces.items()}
        return cls(merges)

    def encode(self, text: str) -> list[int]:
        out: list[int] = []
        for chunk in _CHUNKS.findall(text.lower()):
            if chunk not in self._cache:
                ids = list(chunk.encode())
                while len(ids) > 1:
                    pair = min(zip(ids, ids[1:]), key=lambda p: self.rank.get(p, 1 << 30))
                    if pair not in self.rank:
                        break
                    ids = _merge(ids, pair, self.rank[pair])
                self._cache[chunk] = ids
            out += self._cache[chunk]
        return out

    def decode(self, ids: list[int]) -> str:
        def expand(i: int) -> bytes:
            if i < 256:
                return bytes([i])
            if i == PAD:
                return b""
            a, b = self.merges[i - 257]
            return expand(a) + expand(b)
        return b"".join(expand(i) for i in ids).decode(errors="replace")
