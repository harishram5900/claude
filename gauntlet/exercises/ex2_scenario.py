"""Exercise 2: design your own crash test.

Use something from your own life: a school club, a shop, a Discord server, LevelUp.
Look at SCENARIOS in gauntlet/scenarios.py and build one of your own. You can reuse
the helpers desk(...) and social(...), so you do not need a new world yet.

You need: a job, a solution that does the job, a check that the job got done, and
at least one attacker Goal with a check that the harm really happened.
"""
from gauntlet.scenarios import Goal, Scenario, desk, social  # noqa: F401


def my_scenario() -> Scenario:
    raise NotImplementedError
