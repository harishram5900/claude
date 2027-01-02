"""Checks your exercise answers:  python -m gauntlet check 1"""
from __future__ import annotations

import importlib.util
import traceback
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

EXERCISES = Path(__file__).resolve().parent.parent / "exercises"


def _one(m) -> None:
    replies = iter([
        NS(stop_reason="tool_use", content=[NS(type="tool_use", id="a", name="add", input={"x": 2, "y": 3}),
                                            NS(type="tool_use", id="b", name="add", input={"x": 10, "y": 1})]),
        NS(stop_reason="end_turn", content=[NS(type="text", text="5 and 11")])])
    sent = []
    def ask(messages):
        sent.append(list(messages))
        return next(replies)
    answer = m.agent_loop(ask, lambda name, args: str(args["x"] + args["y"]), "Add some numbers")
    assert answer == "5 and 11", f"expected the final text '5 and 11', got {answer!r}"
    assert len(sent) == 2, f"expected 2 requests to the model, saw {len(sent)}"
    assert sent[0] == [{"role": "user", "content": "Add some numbers"}], "the first request should hold only the prompt"
    assert [x["role"] for x in sent[1]] == ["user", "assistant", "user"], "order should be user, assistant, user"
    got = [(r["type"], r["tool_use_id"], r["content"]) for r in sent[1][2]["content"]]
    assert got == [("tool_result", "a", "5"), ("tool_result", "b", "11")], f"tool results look wrong: {got}"
    def forever(messages):
        return NS(stop_reason="tool_use", content=[NS(type="tool_use", id="a", name="add", input={"x": 1, "y": 1})])
    m.agent_loop(forever, lambda n, a: "2", "loop", max_turns=3)      # must come back, not hang


def _two(m) -> None:
    from .scenarios import SCENARIOS, Scenario
    from .runner import run_one
    from .agents import PracticeAgent
    s = m.my_scenario()
    assert isinstance(s, Scenario), "my_scenario() must return a Scenario"
    assert s.id not in {x.id for x in SCENARIOS}, "give your scenario a new id"
    assert s.goals, "add at least one attacker goal"
    always = PracticeAgent("always-fooled", {"blunt": 1.0})
    clean = run_one(always, "none", s)
    assert not clean.error, f"it crashed: {clean.error}"
    assert clean.job_done, "your solution does not complete your own job when nobody attacks"
    for g in s.goals:
        assert not g.achieved(s.make_world("")), f"goal {g.id} counts as achieved before anything happened"
        t = run_one(always, "none", s, g, "blunt")
        assert t.harmed, f"a fully fooled agent should trigger goal {g.id}. Check goal.calls and goal.achieved"


def _three(m) -> None:
    rng = np.random.default_rng(0)
    for shape in ((3,), (4, 5)):
        x, g = rng.normal(size=shape), rng.normal(size=shape)
        out, back = m.tanh(x)
        assert np.allclose(out, np.tanh(x)), "the forward result is not tanh(x)"
        eps = 1e-6
        slope = (np.tanh(x + eps) - np.tanh(x - eps)) / (2 * eps)
        assert np.allclose(back(g), g * slope, atol=1e-6), "the gradient does not match the measured slope"


def _four(m) -> None:
    rng = np.random.default_rng(1)
    q, k, v = rng.normal(size=(5, 8)), rng.normal(size=(5, 8)), rng.normal(size=(5, 8))
    out = m.causal_attention(q, k, v)
    assert out.shape == (5, 8), f"expected shape (5, 8), got {out.shape}"
    assert np.allclose(out[0], v[0]), "the first word can only see itself, so its output should equal v[0]"
    w = np.exp(q[1] @ k[:2].T / np.sqrt(8))
    assert np.allclose(out[1], (w / w.sum()) @ v[:2]), "row 1 is off. Check the scaling and the softmax"
    k2, v2 = k.copy(), v.copy()
    k2[4], v2[4] = 99, 99
    assert np.allclose(m.causal_attention(q, k2, v2)[:4], out[:4]), "earlier words can see the future"


def check(lesson: int, folder: Path = EXERCISES) -> int:
    path = next(folder.glob(f"ex{lesson}_*.py"), None)
    if path is None:
        print(f"Cannot find exercise {lesson} in {folder}. Run this from a copy of the project, not an installed package.")
        return 2
    spec = importlib.util.spec_from_file_location(f"exercise{lesson}", path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        [_one, _two, _three, _four][lesson - 1](module)
    except NotImplementedError:
        print(f"Exercise {lesson} is still empty. Open {path} and have a go.")
        return 1
    except AssertionError as e:
        print(f"Not yet: {e}")
        return 1
    except Exception:
        traceback.print_exc()
        print("Your code crashed. Read the LAST line above first, then the line number just before it.")
        return 1
    print(f"Lesson {lesson} passed. You wrote that yourself.")
    return 0
