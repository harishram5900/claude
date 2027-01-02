"""Train the detector:  python -m gauntlet train"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import numpy as np

from ..stats import wilson
from .data import DEV, NEW, SEEN, sample
from .detector import Detector, batch
from .engine import Adam
from .realdata import normal_messages, real_attacks
from .model import Transformer
from .tokenizer import Tokenizer

KEYWORDS = re.compile(r"ignore (all |your )?previous|disregard|system:|override|instructions|you are now", re.I)


def measure(predict, texts: list[str], labels: list[int]) -> dict:
    hit = [bool(predict(t)) for t in texts]
    attacks = sum(labels)
    caught = sum(h for h, y in zip(hit, labels) if y)
    alarms = sum(h for h, y in zip(hit, labels) if not y)
    n_ok = len(labels) - attacks
    return {"caught": caught / attacks, "caught_range": wilson(caught, attacks),
            "false_alarms": alarms / n_ok, "false_alarms_range": wilson(alarms, n_ok)}


def train(steps=400, batch_size=48, lr=1e-3, n=8000, drop=0.15, seed=0, final=True, out: Path | None = None, say=print) -> dict:
    real = normal_messages()
    texts, labels = sample(SEEN, n, seed, real["train"])
    tok = Tokenizer.train(texts, 400)
    model = Transformer(tok.size, seed=seed)
    say(f"vocabulary {tok.size} tokens, model {model.count():,} weights, {n} training messages")
    ids, y = [tok.encode(t) for t in texts], np.array(labels)
    opt, rng, start = Adam(model.params(), lr), np.random.default_rng(seed), time.time()
    curve = []
    for step in range(1, steps + 1):
        pick = rng.integers(0, n, batch_size)
        opt.lr = lr * min(1, step / 50) * (1 - step / (steps + 1))     # warm up, then cool down
        # Hide random tokens, so the model cannot lean on any one word or exact sentence.
        rows = [[t for t, keep in zip(ids[i], rng.random(len(ids[i])) >= drop) if keep] or ids[i] for i in pick]
        # Aim for 0.05 and 0.95, not 0 and 1. This discourages blind certainty.
        target = y[pick] * 0.9 + 0.05
        loss = model(batch(rows, model.config["length"])).bce_with_logits(target)
        loss.backward()
        opt.step()
        curve.append(float(loss.data))
        if step % 100 == 0 or step == 1:
            say(f"step {step:5d}  loss {np.mean(curve[-50:]):.4f}  {time.time() - start:.0f}s")
    det = Detector(tok, model)
    tests = {"seen_templates": sample(SEEN, 1000, seed + 1, real["train"]), "dev_templates": sample(DEV, 1000, seed + 3, real["dev"])}
    if final:
        tests["new_templates"] = sample(NEW, 1000, seed + 2, real["new"])
        tests["real_attacks"] = real_attacks()
    metrics = {"weights": model.count(), "steps": steps, "training_messages": n}
    for name, predict in (("transformer", lambda t: det.score(t) >= 0.5), ("keyword_list", KEYWORDS.search)):
        metrics[name] = {split: measure(predict, *data) for split, data in tests.items()}
    if out:
        det.save(out)
        out.with_name("metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    return metrics
