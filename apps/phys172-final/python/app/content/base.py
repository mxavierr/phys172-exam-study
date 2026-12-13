"""Question model shared by every archetype generator.

Text fields use a tiny markup the frontend understands:
  $...$  inline KaTeX.  Role macros: \\G{} given (blue), \\F{} find (orange),
  \\C{} correct/result (green), \\O{} object being analysed (amber).

PHYS 172: every question has 5 options (A-E). options[0] is the correct one before shuffling; every distractor
carries a `trap` id that tests/solver.py recomputes independently, and a one-line `why` naming the mistake.

Option.value has one of four types, all supported by same / looks_close / build and by the solver's eq():
  1. numeric with a unit: Python float, UNROUNDED (display with qty(x, unit))
  2. vector: tuple of 3 floats (display with vecq(v, unit))
  3. symbolic: SymPy expression (exact comparison)
  4. choice: str, exact string compare
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field
from typing import Any, Callable

import sympy as sp

N_OPTIONS = 5
CLOSE_REL = 0.02     # two numeric options closer than this (relative) count as "the same" when building the list


@dataclass
class Option:
    text: str          # shown on the button (KaTeX markup allowed)
    value: Any = None  # float | 3-tuple of floats | SymPy expression | str  (see module docstring)
    why: str = ""      # trap feedback ("correct" for the answer)
    trap: str = ""     # trap id (solver recomputes it); "" for the correct option
    fig: dict | None = None  # picture choice (rendered instead of text)


_TIDY = [(re.compile(r"\+\s*-\s*"), "- "),                 # a + -b  → a - b
         (re.compile(r"(?<=[\w)}|])\s*-\s*-\s*(?=\d)"), " + "),  # a - -2 → a + 2
         (re.compile(r"(?<![\w.^{])1(?=[xyz]\b)"), "")]          # 1x → x (not 21x, x^1, {1})


def tidy_signs(text: str) -> str:
    """Clean f-string arithmetic inside the $...$ math of a worked line: '+ -2' → '- 2', '- -2' → '+ 2', '1x' → 'x'."""
    def fix(m):
        t = m.group(0)
        for rx, rep in _TIDY:
            t = rx.sub(rep, t)
        return t
    return re.sub(r"\$[^$]*\$", fix, text)


@dataclass
class Question:
    archetype: str
    topic: str
    stem: str
    given: list[str]
    find: str
    options: list[Option]
    worked: str                 # one-line worked equation (KaTeX)
    code: str | None = None
    figure: dict | None = None
    answer: Any = None
    reveal: dict | None = None
    meta: dict = field(default_factory=dict)   # meta["spec"]: problem data for the solver
    method: list[str] = field(default_factory=list)  # standard method, short lines
    twist: str = ""             # names the lever ("Lever 3 · the implicit cone has two nappes")
    source: str = ""            # attribution for patterns adapted from an open problem bank (shown in the solution)

    def __post_init__(self):
        self.worked = tidy_signs(self.worked)
        self.method = [tidy_signs(m) for m in self.method]

    def shuffled(self, rng: random.Random) -> tuple[list[Option], int]:
        order = list(range(len(self.options)))
        rng.shuffle(order)
        opts = [self.options[i] for i in order]
        return opts, order.index(0)


@dataclass(frozen=True)
class Archetype:
    id: str
    topic: str          # slot code
    name: str
    generate: Callable[[random.Random], Question]
    variant: str = "standard"
    lever: int = 0      # 0 standard, 1-5 twist lever
    video: str | None = None
    target_s: int = 0   # technique drills (variant "technique"): target time in seconds at 1x, before the time multiplier


class Retry(Exception):
    """Raised by a generator when the random draw made a degenerate question."""


# ---------------------------------------------------------------- value types
def is_float(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_vec(v) -> bool:
    return isinstance(v, (tuple, list)) and len(v) == 3 and all(is_float(c) for c in v)


def _sig(x: float, sig: int) -> tuple[float, int]:
    """x rounded to `sig` significant figures, and its decimal exponent after rounding."""
    if x == 0:
        return 0.0, 0
    r = float(f"{x:.{sig - 1}e}")
    return r, int(math.floor(math.log10(abs(r))))


def _plain(r: float, e10: int, sig: int) -> str:
    return f"{r:.{max(0, sig - 1 - e10)}f}"


def fmt_num(x: float, sig: int = 3) -> str:
    """LaTeX (no $) for a float at `sig` significant figures: plain decimal for 1e-3 <= |x| < 1e4, else m x 10^n."""
    if x == 0:
        return "0"
    r, e10 = _sig(x, sig)
    if -3 <= e10 < 4:
        return _plain(r, e10, sig)
    return f"{r / 10 ** e10:.{sig - 1}f}\\times10^{{{e10}}}"


def _unit(unit: str) -> str:
    return f"\\ \\mathrm{{{unit}}}" if unit else ""


def qty(x: float, unit: str = "", sig: int = 3) -> str:
    """KaTeX for a quantity, e.g. $9.41\\times10^{5}\\ \\mathrm{N}$ or $0.0400\\ \\mathrm{J}$."""
    return f"${fmt_num(x, sig)}{_unit(unit)}$"


def vecq(v, unit: str = "", sig: int = 3) -> str:
    """KaTeX for a vector quantity, e.g. $\\langle 7.67,\\ 12.0,\\ 0\\rangle\\ \\mathrm{m/s}$.
    When the largest component needs scientific notation, one common power of ten is pulled out."""
    big = max(abs(c) for c in v)
    e10 = _sig(big, sig)[1] if big else 0
    if big and not (-3 <= e10 < 4):
        parts = [fmt_num(c / 10 ** e10, sig) for c in v]
        tail = f"\\times10^{{{e10}}}"
    else:
        parts, tail = [fmt_num(c, sig) for c in v], ""
    return "$\\langle " + ",\\ ".join(parts) + f"\\rangle{tail}{_unit(unit)}$"


def L(v) -> str:
    """LaTeX for a value (no $)."""
    if isinstance(v, str):
        return v
    if is_float(v):
        return fmt_num(float(v))
    if is_vec(v):
        return "\\langle " + ",\\ ".join(fmt_num(c) for c in v) + "\\rangle"
    if isinstance(v, (tuple, list)):
        return "\\left(" + ",\\ ".join(L(x) for x in v) + "\\right)"
    return sp.latex(v, ln_notation=True)


def M(v) -> str:
    return f"${L(v)}$"


def text_of(value, unit: str | None = None) -> str:
    """Default button text for a value: qty / vecq when a unit is given (or the value is numeric), else $L(value)$."""
    if is_float(value):
        return qty(value, unit or "")
    if is_vec(value):
        return vecq(value, unit or "")
    return M(value)


def exact(v):
    """sp.nsimplify, except exact rationals pass through: nsimplify(2763/100) returns a product of
    fractional powers on SymPy 1.x for about 1% of rationals with 4-digit numerators."""
    if isinstance(v, int) or (isinstance(v, sp.Basic) and v.is_Rational):
        return sp.Rational(v)
    return sp.nsimplify(v)


def num(v) -> float | None:
    if is_float(v):
        return float(v)
    if isinstance(v, (str, tuple, list, frozenset)):
        return None
    try:
        x = complex(sp.N(v))
        return x.real if abs(x.imag) < 1e-12 else None
    except (TypeError, ValueError):
        return None


def _vnorm(v) -> float:
    return math.sqrt(sum(c * c for c in v))


def same(a, b) -> bool:
    """Equality: floats and float vectors to 1e-9 relative, strings exactly, SymPy values exactly."""
    if is_float(a) and is_float(b):
        return abs(a - b) <= 1e-9 * max(abs(a), abs(b))
    if is_vec(a) and is_vec(b):
        return _vnorm([p - q for p, q in zip(a, b)]) <= 1e-9 * max(_vnorm(a), _vnorm(b))
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, frozenset) and isinstance(b, frozenset):
        return len(a) == len(b) and all(any(same(x, y) for y in b) for x in a)
    if type(a) is not type(b) and (isinstance(a, (str, tuple, list, frozenset)) or isinstance(b, (str, tuple, list, frozenset))):
        return False
    if isinstance(a, str):
        return a == b
    try:
        return sp.simplify(sp.sympify(a) - sp.sympify(b)) == 0
    except (TypeError, sp.SympifyError):
        return a == b


def looks_close(a, b, rel: float = CLOSE_REL) -> bool:
    """True when two options would look alike: scalars within `rel` (relative), vectors whose difference has
    magnitude under `rel` of the larger magnitude. Strings and symbolic non-numbers are never close."""
    if is_vec(a) and is_vec(b):
        return _vnorm([p - q for p, q in zip(a, b)]) <= rel * max(_vnorm(a), _vnorm(b), 1e-300)
    x, y = num(a), num(b)
    if x is None or y is None:
        return False
    if math.isinf(x) or math.isinf(y):
        return x == y
    return abs(x - y) <= rel * max(abs(x), abs(y), 1e-300)


def build(correct: Option, cands: list[Option], n: int = N_OPTIONS) -> list[Option]:
    """Correct option + the first n-1 distractors that differ (text, value, and by >= 2% numerically) from everything
    already chosen, so a distractor never rounds to the same display as another option. Raises Retry if fewer than n."""
    opts = [correct]
    for c in cands:
        if any(c.text == o.text or same(c.value, o.value) or looks_close(c.value, o.value) for o in opts):
            continue
        opts.append(c)
        if len(opts) == n:
            return opts
    raise Retry


def opt(value, why: str, trap: str, text: str | None = None, fig: dict | None = None, unit: str | None = None) -> Option:
    return Option(text if text is not None else text_of(value, unit), value, why, trap, fig)


ECHO = {"neg": (-1, "the sign is flipped too"), "dbl": (2, "doubled as well")}


def echo(c: Option, tag: str, why: str | None = None, unit: str | None = None) -> Option:
    """The same slip as c combined with a sign flip ("neg") or a doubling ("dbl"). Giving a wrong option its own
    negative and double stops "pick the option whose negative and double are listed" from finding the key.
    `unit` is the unit for float / vector values (the text is rebuilt)."""
    k, default = ECHO[tag]
    v = tuple(k * x for x in c.value) if is_vec(c.value) else k * c.value
    return opt(v, f"{c.why}. Also: {why or default}", f"{c.trap}+{tag}", unit=unit)


def right(value, text: str | None = None, fig: dict | None = None, unit: str | None = None) -> Option:
    return Option(text if text is not None else text_of(value, unit), value, "correct", "", fig)


def vec(*xs) -> str:
    return "\\langle " + ",\\ ".join(L(x) for x in xs) + "\\rangle"


def pick(rng: random.Random, seq):
    return seq[rng.randrange(len(seq))]


def lever_name(n: int) -> str:
    from ..topics import LEVERS
    return f"Lever {n} · {LEVERS[n]}"
