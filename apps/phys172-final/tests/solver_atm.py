"""Independent solvers for slot ATM (app/content/atm.py): explicit enumeration of every level and every downward transition with
exact rationals, from meta["spec"] alone. The choice-string answers are rebuilt here with their own formatter."""
from __future__ import annotations

import sympy as sp

from .solver import SOLVE, solver, trapper


def _R(x):
    return sp.Rational(str(x))


def _levels(s):
    if s.get("hydrogen"):
        return [sp.Rational(-136, 10) / n**2 for n in range(1, 6)]
    return [_R(E) for E in s["levels"]]


def _reach(L, K):
    """Highest 0-based index whose level is at or below E_1 + K, found by walking the whole table."""
    best = 0
    for n, E in enumerate(L):
        if E <= L[0] + K:
            best = n
    return best


def _jumps(L, top):
    """Every downward transition among levels 0..top (upper level a, lower level b)."""
    return sorted(L[a] - L[b] for a in range(top + 1) for b in range(a))


def _s(photons, e):
    return "Light: " + ", ".join(f"{float(p):.2f}" for p in sorted(photons)) + f" eV; electron: {float(e) + 0.0:.2f} eV"


@solver("atm.electron")
def _(s):
    L, K = _levels(s), _R(s["K"])
    t = _reach(L, K)
    return _s(_jumps(L, t), K - (L[t] - L[0]))


def _electron_traps(s):
    L, K = _levels(s), _R(s["K"])
    t = _reach(L, K)
    e_t = lambda tt: K - (L[tt] - L[0])                                        # noqa: E731
    full = _jumps(L, t)
    ground = [L[a] - L[0] for a in range(1, t + 1)]
    adj = [L[a] - L[a - 1] for a in range(1, t + 1)]
    return {
        "all_lost": _s(full, 0), "keeps_all": _s(full, K), "last_photon": _s(full, K - (L[t] - L[t - 1])),
        "ground_only": _s(ground, e_t(t)), "adjacent": _s(adj, e_t(t)), "high": _s(_jumps(L, t + 1), e_t(t)),
        "low": _s(_jumps(L, t - 1), e_t(t - 1)), "adj_zero": _s(adj, 0), "adj_keeps": _s(adj, K), "high_zero": _s(_jumps(L, t + 1), 0),
    }


SOLVE["atm.electron_h"] = SOLVE["atm.electron"]
trapper("atm.electron")(_electron_traps)
trapper("atm.electron_h")(_electron_traps)
