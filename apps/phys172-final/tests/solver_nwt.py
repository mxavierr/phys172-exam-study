"""Independent solvers for slot NWT (app/content/nwt.py), from meta["spec"] alone and by another route than the generators'
closed forms: Newton's second law written for EVERY block with signed x-components (contact forces as unknowns, Newton's third
law built in) and solved together with sympy.solve, instead of 'a = F / m_total, then m_beyond a'."""
from __future__ import annotations

import sympy as sp

from app.content import constants

from .solver import solver, trapper


# ---------------------------------------------------------------- row of blocks on a table, x-components
def _R(v):
    return sp.Rational(str(round(float(v), 9)))


def _row(masses, F_on, a_idx):
    """Blocks i = 0..n-1 left to right; F_on = {block index: signed x-force}. Unknowns: a and f_i, the x-force of block i on
    block i+1 (so block i+1 pushes back with -f_i). Returns (a, [f_0 .. f_{n-2}])."""
    n = len(masses)
    a = sp.Symbol("a")
    f = [sp.Symbol(f"f{i}") for i in range(n - 1)]
    eqs = []
    for i in range(n):
        left = f[i - 1] if i > 0 else 0               # force by block i-1 on block i
        right = -f[i] if i < n - 1 else 0             # force by block i+1 on block i = -(force by i on i+1)
        eqs.append(sp.Eq(F_on.get(i, 0) + left + right, _R(masses[i]) * a))
    sol = sp.solve(eqs, [a, *f], dict=True)[0]
    return sol[a], [sol[x] for x in f]


def _force_by(masses, F_on, A, B):
    """x-component of the force block A exerts on neighbouring block B (0-based left-to-right indices)."""
    a, f = _row(masses, F_on, None)
    return float(f[A]) if B == A + 1 else float(-f[B])


@solver("nwt.blocks")
def _(sp_):
    m, F = sp_["m"], sp_["F"]
    return (_force_by(m, {0: _R(F)}, 1, 2), 0.0, 0.0)


@trapper("nwt.blocks")
def _(sp_):
    m, F = sp_["m"], sp_["F"]
    Fo = {0: _R(F)}
    a, f = _row(m, Fo, None)
    a = float(a)
    sub = _row(m[:2], Fo, None)                         # block 3 left out of the system: a = F / (m1 + m2)
    out = {"pair12": float(f[0]), "m1_a": m[0] * a, "equal_split": F / 3, "m2_a": m[1] * a,
           "excl3": m[2] * float(sub[0]), "all_F": F, "neg": -float(f[1])}
    return {k: (v, 0.0, 0.0) for k, v in out.items()}


# ---------------------------------------------------------------- vertical chain of ropes (y up)
def _ropes(M, F, g, F_on_top=True):
    a, T1, T2 = sp.symbols("a T1 T2")
    M1, M2, M3 = (_R(x) for x in M)
    Fs, gs = _R(F), _R(g)
    sol = sp.solve([sp.Eq(Fs - T1 - M1 * gs, M1 * a),                # top box
                    sp.Eq(T1 - T2 - M2 * gs, M2 * a),
                    sp.Eq(T2 - M3 * gs, M3 * a)], [a, T1, T2], dict=True)[0]
    return float(sol[a]), float(sol[T1]), float(sol[T2])


@solver("nwt.rope_chain")
def _(sp_):
    _, t1, t2 = _ropes(sp_["M"], sp_["F"], sp_["g"])
    return (t1, t2)


@trapper("nwt.rope_chain")
def _(sp_):
    M, F, g = sp_["M"], sp_["F"], sp_["g"]
    a, t1, t2 = _ropes(M, F, g)
    # gravity switched off in Newton's equations leaves only m a
    a_ng, u1, u2 = _ropes(M, F, 0.0)
    # F alone (no weight) fixes the acceleration, then the tensions as if g were still there
    a2 = F / sum(M)
    return {"ma_only": ((M[1] + M[2]) * a, M[2] * a),
            "static": ((M[1] + M[2]) * g, M[2] * g),
            "equal": (t1, t1),
            "a_no_weight": ((M[1] + M[2]) * (g + a2), M[2] * (g + a2)),
            "F_split": (F / 2, F / 2)}


# ---------------------------------------------------------------- two blocks, symbolic
_F, _M, _m = sp.symbols("F M m", positive=True)


# ---------------------------------------------------------------- nwt.blocks_friction: friction is one more x-force on each block
def _fric_row(sp_):
    m, mu, g = sp_["m"], sp_["mu"], _R(sp_["g"])
    Fo = {i: -_R(mu[i]) * _R(m[i]) * g for i in range(3)}
    Fo[0] += _R(sp_["F"])
    return _row(m, Fo, None)


@solver("nwt.blocks_friction")
def _(sp_):
    a, f = _fric_row(sp_)
    return (float(f[1] if sp_["ask"] == "23" else f[0]), 0.0, 0.0)


@trapper("nwt.blocks_friction")
def _(sp_):
    a, f = _fric_row(sp_)
    a = float(a)
    m, mu, g, F = sp_["m"], sp_["mu"], sp_["g"], sp_["F"]
    fr = [mu[i] * m[i] * g for i in range(3)]
    a0 = float(_row(m, {0: _R(F)}, None)[0])
    if sp_["ask"] == "23":
        out = {"no_fric3": m[2] * a, "all_fric": m[2] * a + sum(fr), "pair12": float(f[0]), "minus_fric": m[2] * a - fr[2],
               "neg": -float(f[1]), "equal_split": F / 3, "frictionless": m[2] * a0}
    else:
        out = {"no_fric23": (m[1] + m[2]) * a, "pair23": float(f[1]), "fric3_only": (m[1] + m[2]) * a + fr[2], "F_minus_f1": F - fr[0],
               "neg": -float(f[0]), "only2": m[1] * a + fr[1], "frictionless": (m[1] + m[2]) * a0}
    return {k: (v, 0.0, 0.0) for k, v in out.items()}
