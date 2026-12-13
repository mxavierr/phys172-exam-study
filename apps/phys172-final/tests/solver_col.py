"""Independent solvers for slot COL (app/content/col.py), from meta["spec"] alone and by another route than the generators:
SymPy equations for conservation of momentum (per component) and, for the elastic collision, conservation of kinetic energy
solved as a system (the root that is not 'no collision' is chosen), instead of the closed-form velocity formulas."""
from __future__ import annotations

import sympy as sp

from .solver import solver, trapper

X = ("x", "y", "z")


def _R(v):
    return sp.Rational(str(round(float(v), 9)))     # exact decimal of the number shown in the stem (no float noise)


def _stick_vf(m1, m2, v1, v2):
    out = []
    for i in range(3):
        vf = sp.Symbol(f"vf{X[i]}")
        out.append(float(sp.solve(sp.Eq(_R(m1) * _R(v1[i]) + _R(m2) * _R(v2[i]), (_R(m1) + _R(m2)) * vf), vf)[0]))
    return tuple(out)


@solver("col.stick2d")
def _(sp_):
    return _stick_vf(sp_["m1"], sp_["m2"], sp_["v1"], sp_["v2"])


@trapper("col.stick2d")
def _(sp_):
    m1, m2, v1, v2 = sp_["m1"], sp_["m2"], sp_["v1"], sp_["v2"]
    vf = _stick_vf(m1, m2, v1, v2)
    sw = lambda a: (a[1], a[0], a[2])      # noqa: E731
    half = tuple(c / 2 for c in vf)
    return {"swap": sw(vf), "half": half, "neg": tuple(-c for c in vf), "swap_half": sw(half),
            "plain_avg": tuple((a + b) / 2 for a, b in zip(v1, v2)),
            "mass_swap": _stick_vf(m2, m1, v1, v2),                       # masses attached to the other velocity
            "div_first": tuple((m1 * a + m2 * b) / m1 for a, b in zip(v1, v2))}


def _vc(sp_):
    mP, mC, vP, vf = sp_["mP"], sp_["mC"], sp_["vP"], sp_["vf"]
    out = []
    for i in range(3):
        vc = sp.Symbol("vc")
        out.append(float(sp.solve(sp.Eq(_R(mP) * _R(vP[i]) + _R(mC) * vc, (_R(mP) + _R(mC)) * _R(vf[i])), vc)[0]))
    return tuple(out)


@solver("col.stick_reverse")
def _(sp_):
    return _vc(sp_)


@trapper("col.stick_reverse")
def _(sp_):
    mP, mC, vP, vf = sp_["mP"], sp_["mC"], sp_["vP"], sp_["vf"]
    M = mP + mC
    key = _vc(sp_)
    sw = lambda a: (a[1], a[0], a[2])      # noqa: E731
    wm = tuple((M * f - mP * p) / mP for f, p in zip(vf, vP))
    return {"wrong_mass": wm, "swap_wm": sw(wm),
            "sign_p": tuple((M * f + mP * p) / mC for f, p in zip(vf, vP)),
            "sign_wm": tuple((M * f + mP * p) / mP for f, p in zip(vf, vP)),
            "equal_mass": tuple(2 * f - p for f, p in zip(vf, vP)),
            "swap": sw(key)}
