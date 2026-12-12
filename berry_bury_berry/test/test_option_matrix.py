"""
Generates the world under many option combinations, because players can set any of them in their YAML.
For every generated class, WorldTestBase checks that the seed fills, that every location is reachable with all
items, and that the goal is beatable.

1. Every goal x every hole growth mode x No Walls on/off (42 setups).
2. 40 random setups that roll EVERY option, including the extremes (fixed seed, so failures are reproducible).

If a matrix test fails, its class name says which options broke.
"""

import random

from ..options import BerryBuryBerryOptions, Goal, HoleGrowth
from . import BerryBuryBerryTestBase

GOALS = [name[len("option_"):] for name in vars(Goal) if name.startswith("option_")]
HOLE_MODES = [name[len("option_"):] for name in vars(HoleGrowth) if name.startswith("option_")]


def _make(name: str, options: dict) -> None:
    globals()[name] = type(name, (BerryBuryBerryTestBase,), {"options": options})


# 1. The options that change logic the most, fully crossed.
for goal in GOALS:
    for hole in HOLE_MODES:
        for no_walls in (False, True):
            _make(f"TestMatrix_{goal}_{hole}_{'nowalls' if no_walls else 'walls'}",
                  {"goal": goal, "hole_growth": hole, "no_walls": no_walls})


# 2. Random rolls of every option.
def _roll(rng: random.Random) -> dict:
    options: dict = {}
    for name, option in BerryBuryBerryOptions.type_hints.items():
        if name in ("progression_balancing", "accessibility") or not hasattr(option, "options") and not hasattr(
                option, "range_start"):
            continue
        if hasattr(option, "range_start"):
            # Bias towards the extremes, where things break.
            options[name] = rng.choice([option.range_start, option.range_end,
                                        rng.randint(option.range_start, option.range_end)])
        elif getattr(option, "options", None):
            options[name] = rng.choice(sorted(set(option.options.values())))
    return options


_rng = random.Random(20261129)
for i in range(40):
    _make(f"TestRandomOptions_{i:02}", _roll(_rng))
