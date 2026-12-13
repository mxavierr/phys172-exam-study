"""Number and vector formatting for the 'easy' slots (ITR, WEP, SPR, CIR): clean stem numbers (trailing zeros trimmed) and
the small helpers the four modules share. Display only; no physics."""
from __future__ import annotations

import math
import random
import zlib


def sci(x: float, sig: int = 3) -> str:
    """LaTeX (no $) for a number at up to `sig` significant figures, trailing zeros trimmed:
    3.6e22 -> 3.6\\times10^{22}, 0.25 -> 0.25, 1500 -> 1500, 2.6e6 -> 2.6\\times10^{6}."""
    if x == 0:
        return "0"
    m, e = f"{x:.{sig - 1}e}".split("e")
    e10 = int(e)
    if -3 <= e10 < 4:
        s = f"{float(m) * 10 ** e10:.{max(0, sig - 1 - e10)}f}"
        return (s.rstrip("0").rstrip(".") if "." in s else s)
    m = m.rstrip("0").rstrip(".") if "." in m else m
    return f"{m}\\times10^{{{e10}}}"


def vin(v, sig: int = 3) -> str:
    """LaTeX (no $) for a vector given in a stem: \\langle a,\\ b,\\ c\\rangle."""
    return "\\langle " + ",\\ ".join(sci(c, sig) for c in v) + "\\rangle"


def mixed(sp_: dict, must: list, pool: list) -> tuple[list, list]:
    """(must, pool) with impossible slips (None) removed; `pick` shuffles the pool by the spec."""
    return [c for c in must if c is not None], [c for c in pool if c is not None]


def norm(v) -> float:
    return math.sqrt(sum(c * c for c in v))


def _votes(opts) -> list[int]:
    """The 'majority vote' shortcut of tests/test_generators.py: for tuple-valued options, score each option by how many options
    share each of its components (same index, same printed value)."""
    from collections import Counter
    parts = [[(i, str(c)) for i, c in enumerate(o.value)] for o in opts]
    cnt = Counter(p for ps in parts for p in ps)
    return [sum(cnt[p] for p in ps) for ps in parts]


def pick(sp_: dict, correct, must: list, pool: list, vec: bool = False, tries: int = 120) -> list:
    """Build the 5 options: `correct`, then `must` (the practice-final / most instructive mistakes), then a spec-seeded (crc32)
    shuffle of `pool` (None entries are impossible slips and are skipped). The shuffle makes the key's rank among the options
    vary from seed to seed. For vector answers a draw is rejected when the key alone would win the majority-vote shortcut."""
    from .base import Retry, build
    rr = random.Random(zlib.crc32(repr(sorted((k, repr(v)) for k, v in sp_.items())).encode()))
    must = [c for c in must if c is not None]
    pool = [c for c in pool if c is not None]
    for _ in range(tries):
        rest = list(pool)
        rr.shuffle(rest)
        try:
            opts = build(correct, must + rest)
        except Retry:
            continue
        if vec:
            sc = _votes(opts)
            if sc[0] == max(sc) and sc.count(max(sc)) == 1:
                continue
        return opts
    raise Retry
