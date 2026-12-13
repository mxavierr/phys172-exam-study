"""Practice-final membership and past-final frequencies for active templates."""
from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

from . import content
from .topics import MOCK_SEATS

SEATS = Path(__file__).with_name("content") / "practice_final.toml"
WEIGHTS = SEATS.with_name("archive_weights.toml")


@lru_cache(maxsize=1)
def archive_weights() -> dict[str, int]:
    return tomllib.loads(WEIGHTS.read_text())


@lru_cache(maxsize=1)
def seat_catalog() -> dict[str, frozenset[int]]:
    return {key: frozenset(seats) for key, seats in tomllib.loads(SEATS.read_text())["seats"].items()}


def pf_seats(archetype_id: str) -> frozenset[int]:
    return seat_catalog().get(archetype_id, frozenset())


@lru_cache(maxsize=None)
def past_final_rows(archetype_id: str) -> int:
    return archive_weights().get(archetype_id, 0)


@lru_cache(maxsize=None)
def by_seat() -> dict[int, tuple]:
    """seat (1-30) -> archetypes of that PF family, lever-0 first then by id; only archetypes of the seat's slot."""
    out: dict[int, list] = {i: [] for i in range(1, len(MOCK_SEATS) + 1)}
    for a in content.ARCHETYPES.values():
        for s in pf_seats(a.id):
            if 1 <= s <= len(MOCK_SEATS) and MOCK_SEATS[s - 1] == a.topic:
                out[s].append(a)
    return {s: tuple(sorted(v, key=lambda a: (a.lever, a.id))) for s, v in out.items()}
