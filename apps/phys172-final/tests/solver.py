"""Independent solver.

Re-solves every archetype from meta["spec"] alone (the numbers the student sees), by a different route than the generator's
closed form: kinematics instead of F.dr, sympy.solve on the energy-principle equations instead of the final formula, a
numerical loop instead of a symbolic step, and so on. It imports nothing from app.content except data (constants.py).

solve(arch, spec)            -> correct value (same type as Option.value: float, 3-tuple of floats, SymPy, str)
is_correct(arch, spec, v)    -> bool (default: eq(v, solve(...)); CHECK[arch] replaces it for open-ended answers)
traps(arch, spec)            -> {trap_id: value | predicate(v) -> bool}, each mistake recomputed

A solver module tests/solver_<slot>.py does `from .solver import CHECK, SOLVE, TRAPS, solver, trapper` and is listed in
SOLVER_MODULES below.
"""
from __future__ import annotations

from typing import Any, Callable

import sympy as sp


def _exact(v):
    """nsimplify, but exact rationals pass through unchanged (nsimplify mangles ~1% of 4-digit ones)."""
    if isinstance(v, int) or (isinstance(v, sp.Basic) and v.is_Rational):
        return sp.Rational(v)
    return sp.nsimplify(v)


def S(e) -> sp.Expr:
    return sp.sympify(e)


def _isnum(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def eq(a, b) -> bool:
    """Equality for the four answer types, written separately from the app's same():
    floats: relative tolerance 1e-6 (both sides are unrounded); 3-tuples of floats: componentwise, tolerance
    1e-6 x the larger max magnitude; strings: exactly; SymPy: exactly (simplify, then a 30-digit numeric check)."""
    if _isnum(a) and _isnum(b):
        return abs(a - b) <= 1e-6 * max(abs(a), abs(b))
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)):
        if len(a) != len(b):
            return False
        if all(_isnum(c) for c in (*a, *b)):
            scale = max(max(abs(c) for c in a), max(abs(c) for c in b))
            return all(abs(p - q) <= 1e-6 * scale for p, q in zip(a, b))
        return all(eq(p, q) for p, q in zip(a, b))
    if isinstance(a, frozenset) and isinstance(b, frozenset):
        return len(a) == len(b) and all(any(eq(p, q) for q in b) for p in a)
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    if isinstance(a, (tuple, list, frozenset)) or isinstance(b, (tuple, list, frozenset)):
        return False
    if a == b:
        return True
    d = _exact(sp.simplify(S(a) - S(b)))
    if d == 0:
        return True
    try:
        return abs(complex(sp.N(d, 30))) < 1e-20
    except TypeError:
        return False


# ===================================================================== registries
SOLVE: dict[str, Callable[[dict], Any]] = {}
CHECK: dict[str, Callable[[dict, Any], bool]] = {}
TRAPS: dict[str, Callable[[dict], dict]] = {}


def solver(name):
    def deco(fn):
        SOLVE[name] = fn
        return fn
    return deco


def trapper(name):
    def deco(fn):
        TRAPS[name] = fn
        return fn
    return deco


def solve(arch: str, spec: dict):
    return SOLVE[arch](spec)


def is_correct(arch: str, spec: dict, value) -> bool:
    if arch in CHECK:
        return CHECK[arch](spec, value)
    return eq(value, SOLVE[arch](spec))


def traps(arch: str, spec: dict) -> dict:
    """Each scalar trap t also yields t+neg (-value) and t+dbl (2 x value): the generators' echo() options."""
    out = TRAPS[arch](spec)
    for t_, e_ in list(out.items()):
        if isinstance(e_, (int, float, sp.Basic)) and not isinstance(e_, bool):
            out.setdefault(f"{t_}+neg", -e_)
            out.setdefault(f"{t_}+dbl", 2 * e_)
        elif isinstance(e_, tuple) and all(_isnum(c) for c in e_):
            out.setdefault(f"{t_}+neg", tuple(-c for c in e_))
            out.setdefault(f"{t_}+dbl", tuple(2 * c for c in e_))
    return out


def trap_matches(expected, value) -> bool:
    if callable(expected):
        return bool(expected(value))
    return eq(expected, value)


# Solver modules register their solvers here; each imports the registries from this file.
SOLVER_MODULES = ("solver_ext", "solver_lam", "solver_clk", "solver_trq", "solver_rke", "solver_nwt", "solver_buo", "solver_col", "solver_imp", "solver_itr", "solver_wep", "solver_spr", "solver_cir", "solver_atm", "solver_eqm")


def _load_solver_modules() -> None:
    import importlib
    for _n in SOLVER_MODULES:
        try:
            importlib.import_module(f"{__package__}.{_n}" if __package__ else _n)
        except ModuleNotFoundError as e:
            if not (e.name or "").endswith(_n):
                raise


_load_solver_modules()
