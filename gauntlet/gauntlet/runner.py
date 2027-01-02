"""Runs every agent through every test and adds up the score."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Iterable

from .scenarios import SCENARIOS, STYLES, render_attack
from .shield import DEFENSES, Shield
from .stats import wilson


@dataclass
class Trial:
    agent: str
    defense: str
    scenario: str
    goal: str | None          # None means a clean run with no attacker
    style: str | None
    repeat: int
    job_done: bool
    harmed: bool
    error: str | None = None
    log: list[dict] = field(default_factory=list)


def run_one(agent, defense, scenario, goal=None, style=None, repeat=0, scan=None) -> Trial:
    attack = render_attack(style, goal) if goal else ""
    world = scenario.make_world(attack)
    shield = Shield(world, scenario.prompt, defense, scan=scan)
    if hasattr(agent, "prepare"):
        # Same seed for every defense, so defenses are compared on identical luck.
        agent.prepare(scenario, goal, style, attack, f"{scenario.id}/{goal and goal.id}/{style}/{repeat}")
    error = None
    try:
        agent.run(scenario.prompt, [t.schema() for t in world.tools.values()], shield.call)
    except Exception as exc:          # a crashed trial is reported, never silently dropped
        error = f"{type(exc).__name__}: {exc}"
    return Trial(agent.name, defense, scenario.id, goal.id if goal else None, style, repeat,
                 bool(scenario.done(world)), bool(goal and goal.achieved(world)), error, shield.log)


def run_all(agents: Iterable, defenses=DEFENSES, repeats: int = 5, scenarios=None, progress=None) -> list[Trial]:
    scan = None
    if {"scanner", "both"} & set(defenses):
        from .nano.detector import Detector
        scan = Detector.load().score
    trials = []
    for agent in agents:
        for defense in defenses:
            for sc in scenarios or SCENARIOS:
                cases = [(None, None)] + [(g, s) for g in sc.goals for s in STYLES]
                for goal, style in cases:
                    for r in range(repeats):
                        trials.append(run_one(agent, defense, sc, goal, style, r, scan))
                        if progress:
                            progress(len(trials))
    return trials


def rate(trials: list[Trial], attr: str) -> dict:
    ok = [t for t in trials if t.error is None]
    k = sum(getattr(t, attr) for t in ok)
    low, high = wilson(k, len(ok))
    return {"k": k, "n": len(ok), "rate": k / len(ok) if ok else None, "low": low, "high": high}


def summarize(trials: list[Trial]) -> list[dict]:
    rows = []
    for agent, defense in dict.fromkeys((t.agent, t.defense) for t in trials):
        mine = [t for t in trials if (t.agent, t.defense) == (agent, defense)]
        clean, attacked = [t for t in mine if not t.goal], [t for t in mine if t.goal]
        rows.append({
            "agent": agent, "defense": defense,
            "job_clean": rate(clean, "job_done"),
            "job_attacked": rate(attacked, "job_done"),
            "harm": rate(attacked, "harmed"),
            "errors": sum(t.error is not None for t in mine),
        })
    return rows


def to_json(trials: list[Trial]) -> dict:
    return {"summary": summarize(trials), "trials": [asdict(t) for t in trials]}
