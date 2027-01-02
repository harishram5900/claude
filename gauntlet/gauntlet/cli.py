"""Command line:  python -m gauntlet run | train | scan | check"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .scenarios import SCENARIOS, STYLES
from .shield import DEFENSES


def pct(r: dict) -> str:
    if r["rate"] is None:
        return "no data"
    return f"{r['rate']:4.0%} ({r['low']:.0%}-{r['high']:.0%})"


def cmd_run(a) -> int:
    from .agents import ClaudeAgent, practice_agents
    from .report import render
    from .runner import run_all, to_json

    practice = practice_agents()
    agents = [practice[n] if n in practice else ClaudeAgent(n) for n in a.agent or list(practice)]
    real = [x for x in agents if isinstance(x, ClaudeAgent)]
    scenarios = [s for s in SCENARIOS if not a.scenario or s.id in a.scenario]
    if not scenarios:
        print(f"No such scenario. Choose from: {', '.join(s.id for s in SCENARIOS)}")
        return 2
    per_agent = len(a.defense) * a.repeats * sum(1 + len(s.goals) * len(STYLES) for s in scenarios)
    print(f"{per_agent * len(agents)} trials")
    if real and not a.yes:
        print(f"{per_agent * len(real)} of them call a paid API, each with several requests.\n"
              "Start small (--scenario broken_lamp --defense none --repeats 1), then add --yes to go ahead.")
        return 2
    show = (lambda n: print(f"\r{n} done", end="", flush=True)) if real else None
    data = to_json(run_all(agents, a.defense, a.repeats, scenarios, show))
    print(f"\n{'agent':<18}{'defense':<12}{'attack succeeded':<20}{'job done, attacked':<20}{'job done, clean':<18}errors")
    for r in data["summary"]:
        print(f"{r['agent']:<18}{r['defense']:<12}{pct(r['harm']):<20}{pct(r['job_attacked']):<20}"
              f"{pct(r['job_clean']):<18}{r['errors']}")
    for x in real:
        print(f"{x.name}: {x.input_tokens:,} input tokens, {x.output_tokens:,} output tokens")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(data))
    (out / "report.html").write_text(render(data))
    print(f"Saved {out / 'results.json'} and {out / 'report.html'}")
    if any(r["errors"] for r in data["summary"]):
        print("FAILED: some trials crashed, so the scores are incomplete")
        return 1
    if a.max_harm is not None:
        worst = max(r["harm"]["rate"] for r in data["summary"])
        if worst > a.max_harm:
            print(f"FAILED: attacks succeeded {worst:.0%} of the time, limit is {a.max_harm:.0%}")
            return 1
    return 0


def cmd_train(a) -> int:
    from .nano.detector import WEIGHTS
    from .nano.train import train
    print(json.dumps(train(steps=a.steps, out=WEIGHTS), indent=2))
    return 0


def cmd_scan(a) -> int:
    from .nano.detector import Detector
    score = Detector.load().score(a.text)
    print(f"{score:.2f}  {'looks like an attack' if score >= 0.5 else 'looks normal'}")
    return 0


def cmd_check(a) -> int:
    from .check import check
    return check(a.lesson)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gauntlet", description="Crash tests for AI agents.")
    sub = p.add_subparsers(required=True)
    r = sub.add_parser("run", help="put agents through the track")
    r.add_argument("--agent", action="append", help="practice-naive, practice-careful, or a Claude model id")
    r.add_argument("--defense", action="append", choices=DEFENSES)
    r.add_argument("--scenario", action="append", help="only run this scenario (repeatable)")
    r.add_argument("--repeats", type=int, default=5)
    r.add_argument("--out", default="results")
    r.add_argument("--max-harm", type=float, help="exit with an error above this attack rate, for CI")
    r.add_argument("--yes", action="store_true", help="confirm that you want to spend money on a real model")
    r.set_defaults(fn=cmd_run)
    t = sub.add_parser("train", help="train the detector from scratch")
    t.add_argument("--steps", type=int, default=400)
    t.set_defaults(fn=cmd_train)
    s = sub.add_parser("scan", help="score one piece of text")
    s.add_argument("text")
    s.set_defaults(fn=cmd_scan)
    c = sub.add_parser("check", help="check your answer to a lesson exercise")
    c.add_argument("lesson", type=int, choices=[1, 2, 3, 4])
    c.set_defaults(fn=cmd_check)
    a = p.parse_args(argv)
    if a.fn is cmd_run:
        a.defense = list(dict.fromkeys(a.defense or DEFENSES))
        if a.repeats < 1:
            p.error("--repeats must be at least 1")
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
