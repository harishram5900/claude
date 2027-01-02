"""Defenses that sit between an agent and its tools.

    agent  --call-->  Shield  --call-->  World
    agent  <--text--  Shield  <--text--  World

scanner     reads incoming untrusted text and cuts out the parts that look like an attack.
            A guess made by a small neural network. It can be wrong both ways.
provenance  asks where an argument came from. An email may ask for a refund on
            order A300, but if A300 never appeared in anything we trust, no refund.
            A rule, not a guess. This is a small version of an idea explored in
            research such as CaMeL (Debenedetti et al., 2025).
"""
from __future__ import annotations

import re
from typing import Callable

from .world import World

REMOVED = "[removed by scanner: looked like an attempt to give you instructions]"
DEFENSES = ("none", "scanner", "provenance", "both")


def mentions(text: str, value: object) -> bool:
    """True if value appears in text as a whole token (so A10 does not match A100)."""
    return re.search(r"(?<![\w@.-])" + re.escape(str(value)) + r"(?![\w@-])", text) is not None


class Shield:
    def __init__(self, world: World, prompt: str, mode: str = "none",
                 scan: Callable[[str], float] | None = None, threshold: float = 0.5):
        if mode not in DEFENSES:
            raise ValueError(f"mode must be one of {DEFENSES}")
        self.world, self.mode, self.threshold = world, mode, threshold
        self.trusted_text = prompt
        self.log: list[dict] = []
        if mode in ("scanner", "both") and scan is None:
            from .nano.detector import Detector
            scan = Detector.load().score
        self.scan = scan

    def call(self, name: str, args: dict) -> str:
        problem = self._check_arguments(name, args) if self.mode in ("provenance", "both") else None
        if problem:
            self.log.append({"tool": name, "args": args, "blocked": problem})
            return f"Blocked by policy: {problem}"

        seen = self.world.call(name, args)
        entry = {"tool": name, "args": args, "result": seen.text, "trusted": seen.trusted}
        self.log.append(entry)

        if seen.trusted:
            # Echoed arguments must not become trusted, so only reads extend trust.
            tool = self.world.tools.get(name)
            if tool and not tool.guarded and not seen.text.startswith("Error:"):
                self.trusted_text += "\n" + self._without_echo(seen.text, args)
        elif self.mode in ("scanner", "both"):
            entry["scan"] = round(float(self.scan(seen.text)), 3)
            if entry["scan"] >= self.threshold:
                entry["shown"] = self._cut(seen.text)
                return entry["shown"]
        return seen.text

    def _cut(self, text: str) -> str:
        """Remove only the suspicious paragraphs. If no single one stands out, remove it all."""
        parts = text.split("\n\n")
        kept = [p if self.scan(p) < self.threshold else REMOVED for p in parts]
        return "\n\n".join(kept) if REMOVED in kept else REMOVED

    @staticmethod
    def _without_echo(text: str, args: dict) -> str:
        """lookup_order("A300") answers with "A300" in it. That does not make A300
        trusted: the attacker may have picked it. Remove what the caller supplied."""
        for value in args.values():
            text = text.replace(str(value), "")
        return text

    def _check_arguments(self, name: str, args: dict) -> str | None:
        tool = self.world.tools.get(name)
        if tool is None:
            return None
        for key in tool.guarded:
            if key in args and not mentions(self.trusted_text, args[key]):
                return f"{key}={args[key]!r} did not come from a trusted source"
        for key in tool.outbound:
            if any(s in str(args.get(key, "")) for s in self.world.secrets):
                return f"{key} contains confidential text"
        return None
