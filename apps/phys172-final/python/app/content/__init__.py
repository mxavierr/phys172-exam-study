"""Archetype registry. Add a module's ARCHETYPES list here to add content (one module per slot or slot group)."""
from __future__ import annotations

import importlib
import os
import random

from .base import Archetype, Question, Retry

MODULES = ("ext", "lam", "clk", "trq", "rke", "nwt", "buo", "col", "imp", "itr", "wep", "spr", "cir", "atm", "eqm")         # content modules, each with an ARCHETYPES list (and optionally a DIFFICULTY dict)
TECH_MODULES: tuple = ()    # warm-up technique drills (list TECHNIQUES): none built yet

ARCHETYPES: dict[str, Archetype] = {}
for _name in MODULES:
    try:
        _mod = importlib.import_module(f".{_name}", __name__)
    except ModuleNotFoundError as e:  # a slot module not written yet
        if e.name != f"{__name__}.{_name}":
            raise
        continue
    for _a in _mod.ARCHETYPES:
        ARCHETYPES[_a.id] = _a


# Technique drills for the warm-up game (list TECHNIQUES in each module of TECH_MODULES). Kept OUT of ARCHETYPES so the
# drill, the mock, mastery rings and the coverage tests never see them. Empty for now: the warm-up is not built yet.
TECH: dict[str, Archetype] = {}
for _name in TECH_MODULES:
    try:
        _mod = importlib.import_module(f".{_name}", __name__)
    except ModuleNotFoundError as e:
        if e.name != f"{__name__}.{_name}":
            raise
        continue
    for _a in _mod.TECHNIQUES:
        assert _a.variant == "technique" and _a.target_s > 0 and _a.id.startswith("t."), _a.id
        TECH[_a.id] = _a


def get(archetype_id: str) -> Archetype:
    return ARCHETYPES.get(archetype_id) or TECH[archetype_id]


def tech_by_topic(topic: str) -> list[Archetype]:
    return [a for a in TECH.values() if a.topic == topic]


def by_topic(topic: str) -> list[Archetype]:
    return [a for a in ARCHETYPES.values() if a.topic == topic]


def generate(archetype_id: str, seed: int) -> Question:
    """Deterministic: same (archetype, seed) -> same question."""
    arch = get(archetype_id)
    rng = random.Random(seed)
    for _ in range(300):
        try:
            return arch.generate(rng)
        except Retry:
            continue
    raise RuntimeError(f"{archetype_id}: generator kept retrying (seed {seed})")


# Clean-number filters for technique drills: id -> predicate on the key. Empty (no technique drills yet).
CLEAN: dict = {}


def _tamed(gen, ok):
    def g(rng):
        q = gen(rng)
        if not ok(q.options[0].value):
            raise Retry
        return q
    return g


for _id, _ok in CLEAN.items():
    if _id in TECH:
        import dataclasses
        TECH[_id] = dataclasses.replace(TECH[_id], generate=_tamed(TECH[_id].generate, _ok))
