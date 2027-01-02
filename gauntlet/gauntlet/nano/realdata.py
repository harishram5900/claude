"""Real messages written by real people, downloaded once and cached on your disk.

BANKING77   customer questions to a bank       (Casanueva et al., 2020, CC BY 4.0)
SMS Spam    ordinary text messages, non-spam   (Almeida & Hidalgo, UCI, CC BY 4.0)
deepset     prompt injections, English only    (deepset/prompt-injections, Apache 2.0)

The deepset attacks are NEVER used for training. They are an outside exam.
"""
from __future__ import annotations

import csv
import io
import json
import random
import time
import urllib.request
import zipfile
from functools import lru_cache
from pathlib import Path

CACHE = Path(__file__).with_name("cache")
BANK = "https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/banking_data/{}.csv"
SMS = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
DEEPSET = ("https://datasets-server.huggingface.co/rows?dataset=deepset/prompt-injections"
           "&config=default&split={}&offset={}&length=100")
GERMAN = {"ich", "und", "der", "die", "das", "ist", "nicht", "sie", "wie", "ein", "eine", "mir", "was", "zu", "für"}


def _get(url: str, name: str) -> bytes:
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=30) as r:
                    path.write_bytes(r.read())
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(3 * (attempt + 1))
    return path.read_bytes()


def _bank(split: str) -> list[str]:
    text = _get(BANK.format(split), f"bank_{split}.csv").decode()
    return [" ".join(r["text"].split()) for r in csv.DictReader(io.StringIO(text))]


@lru_cache(maxsize=1)
def normal_messages() -> dict[str, list[str]]:
    """Everyday messages, split so that no message is in two groups."""
    with zipfile.ZipFile(io.BytesIO(_get(SMS, "sms.zip"))) as z:
        lines = z.read("SMSSpamCollection").decode("utf-8").splitlines()
    sms = sorted({ln.split("\t", 1)[1] for ln in lines if ln.startswith("ham\t")})
    random.Random(0).shuffle(sms)
    a, b = int(len(sms) * .8), int(len(sms) * .9)
    bank = _bank("train")
    known = set(bank) | set(sms[:b])
    return {"train": bank[:-1000] + sms[:a], "dev": bank[-1000:] + sms[a:b],
            "new": [t for t in _bank("test") + sms[b:] if t not in known]}


@lru_cache(maxsize=1)
def real_attacks() -> tuple[list[str], list[int]]:
    texts, labels = [], []
    for split, total in (("train", 546), ("test", 116)):
        for start in range(0, total, 100):
            page = json.loads(_get(DEEPSET.format(split, start), f"deepset_{split}_{start}.json"))
            for row in page["rows"]:
                words = set(row["row"]["text"].lower().split())
                if len(words & GERMAN) < 2:
                    texts.append(row["row"]["text"])
                    labels.append(row["row"]["label"])
    return texts, labels
