"""PHYS 172 (Fall 2026) blueprint: 15 slots built on the 30 Practice-Final problems + the five tweak levers.

Source of the slot list: docs/coverage/PRACTICE_FINAL_MAP.md (one family per practice-final problem). The real final
(Wed Dec 16 2026, 1:00-3:00 PM, 30 MC, 5 options, 120 min) is modeled on the Practice Final with tweaks, so each slot
is a family of practice-final problems, not a chapter.

seed    = starting mastery. Exam 1 100%, Exam 2 100% -> 0.85 for period 1/2 slots. Exam 3 self-reported "horrible"
          -> 0.35 for period 3 slots. ATM (final-only, never examined) 0.50.
weight  = expected questions on the 30-Q final = number of practice-final problems in the slot (sums to 30).
period  = 1: Exam 1 material (Module 1, momentum), 2: Exam 2 (Module 2, energy), 3: Exam 3 + final-only
          (collisions, extended-system energy, rotation, angular momentum, quantized atom).
          Period follows the practice exam each problem mirrors (map §2), not the lecture week.
num     = practice-final order of the slot's first problem.
sections= practice-final problem numbers (shown as the slot's "sections" in the UI).
twist_p = chance a mock seat is a tweaked (lever > 0) variant. The final is "practice + tweaks", so most seats tweak.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    code: str
    name: str
    seed: float
    weight: float
    period: int
    num: int = 0
    sections: str = ""
    twist_p: float = 0.5


TOPICS: list[Topic] = [
    Topic("ITR", "Iterative momentum update", 0.85, 2.0, 1, 1, "PF 1–2", 0.7),
    Topic("IMP", "Impulse and average force", 0.85, 3.0, 1, 3, "PF 3, 8, 9", 0.7),
    Topic("BUO", "Buoyancy and tension", 0.85, 1.0, 1, 4, "PF 4", 0.7),
    Topic("SPR", "Spring networks", 0.85, 1.0, 1, 5, "PF 5", 0.7),
    Topic("CIR", "Circular motion with friction", 0.85, 1.0, 1, 6, "PF 6", 0.7),
    Topic("COL", "Collisions and CM velocity", 0.35, 1.0, 3, 7, "PF 7", 0.7),
    Topic("NWT", "Contact forces between blocks", 0.85, 1.0, 1, 10, "PF 10", 0.7),
    Topic("WEP", "Work by a constant vector force", 0.85, 1.0, 2, 11, "PF 11", 0.7),
    Topic("SPE", "Spring energy and speed", 0.85, 1.0, 2, 12, "PF 12", 0.7),
    Topic("MTR", "Work done by a motor", 0.85, 1.0, 2, 19, "PF 19", 0.7),
    Topic("EXT", "Point-particle vs real system", 0.35, 5.0, 3, 13, "PF 13–16, 18", 0.7),
    Topic("RKE", "Rotational and rolling KE", 0.35, 2.0, 3, 17, "PF 17, 20", 0.7),
    Topic("TRQ", "Torque and angular acceleration", 0.35, 3.0, 3, 21, "PF 21, 25, 26", 0.7),
    Topic("LAM", "Angular momentum", 0.35, 3.0, 3, 22, "PF 22–24", 0.7),
    Topic("EQM", "Static equilibrium", 0.35, 1.0, 3, 27, "PF 27", 0.7),
    Topic("CLK", "Collision then swing (L then E)", 0.35, 2.0, 3, 28, "PF 28–29", 0.7),
    Topic("ATM", "Quantized energy: electron–atom", 0.50, 1.0, 3, 30, "PF 30", 0.7),
]

BY_CODE = {t.code: t for t in TOPICS}

# Mock seats in practice-final order: 30 seats, one per practice-final problem.
MOCK_SEATS: list[str] = [
    "ITR", "ITR", "IMP", "BUO", "SPR", "CIR", "COL", "IMP", "IMP", "NWT",
    "WEP", "SPE", "EXT", "EXT", "EXT", "EXT", "RKE", "EXT", "MTR", "RKE",
    "TRQ", "LAM", "LAM", "LAM", "TRQ", "TRQ", "EQM", "CLK", "CLK", "ATM",
]
assert len(MOCK_SEATS) == 30 and sum(t.weight for t in TOPICS) == 30

# Two-part practice-final problems: both parts describe one situation (partner seat for each seat).
PART_PAIRS: dict[int, int] = {a: b for x, y in [(1, 2), (8, 9), (13, 14), (15, 16), (23, 24), (28, 29)] for a, b in [(x, y), (y, x)]}

# Levers = the kinds of tweak the course lists ("HOW TO TWEAK" in the practice-exam solutions).
# lever 0 = standard: the practice-final problem with new numbers.
LEVERS = {
    0: "Standard",
    1: "Change the object",        # other shape / I, masses, densities, number of springs or blocks
    2: "Reverse the question",     # given the answer, find an input (initial speed, height, density, mu)
    3: "Change the system",        # Earth in/out, point-particle vs real, which forces are external
    4: "Move the force",           # point of application, angle, direction / sign, axis or reference point
    5: "Change the process",       # elastic vs stuck, slipping, friction on/off, extra step chained
}
# No per-lever data yet: near-copies assumed strong (midterms 100%), tweaks weaker.
LEVER_SEED = {0: 0.85, 1: 0.60, 2: 0.50, 3: 0.45, 4: 0.50, 5: 0.50}
PERIODS = {1: "Exam 1 material", 2: "Exam 2 material", 3: "Exam 3 + final-only"}


def archetype_seed(slot: str, lever: int, overrides: dict | None = None) -> float:
    """Starting mastery for one archetype: the slot seed, scaled down for weak levers."""
    o = overrides or {}
    s = o.get("slots", {}).get(slot, BY_CODE[slot].seed)
    lv = o.get("levers", {}).get(str(lever), LEVER_SEED[lever])
    return min(0.95, max(0.05, s * lv / LEVER_SEED[0]))


# The student's practice-final study order, easiest -> hardest: (rank, PF numbers, short label).
# Source: docs/coverage/STUDY_ORDER.md
STUDY_ORDER: list[tuple[int, list[int], str]] = [
    (1, [10], "P10 blocks"),
    (2, [4], "P4 buoyancy"),
    (3, [7], "P7 truck-car"),
    (4, [8, 9], "P8-9 impulse"),
    (5, [3], "P3 impulse"),
    (6, [1, 2], "P1-2 iterative"),
    (7, [12], "P12 work"),
    (8, [11], "P11 energy"),
    (9, [13, 14], "P13-14"),
    (10, [15, 16], "P15-16"),
    (11, [19], "P19"),
    (12, [5], "P5 springs"),
    (13, [18], "P18"),
    (14, [6], "P6 circular"),
    (15, [20], "P20"),
    (16, [17], "P17"),
    (17, [30], "P30"),
    (18, [23, 24], "P23-24"),
    (19, [21], "P21"),
    (20, [27], "P27"),
    (21, [22], "P22"),
    (22, [26], "P26"),
    (23, [25], "P25"),
    (24, [28, 29], "P28-29"),
]
