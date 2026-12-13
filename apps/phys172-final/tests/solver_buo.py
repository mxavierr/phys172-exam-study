"""Independent solvers for slot BUO (app/content/buo.py): the force balance (or the flotation equation) is written out with
SymPy symbols and solved with sympy.solve, instead of the generators' closed forms. Constants come from the spec only."""
from __future__ import annotations

import sympy as sp

from .solver import solver, trapper

T, Fh, x = sp.symbols("T Fh x")


def _R(v):
    return sp.Rational(str(round(float(v), 9)))     # exact decimal of the number shown in the stem (no float noise)


def _cork_T(m, ro, rL, g, f=1):
    """Equilibrium of a cork pulled down by a string: buoyancy (submerged volume f V) = weight + T."""
    V = _R(m) / _R(ro)
    sol = sp.solve(sp.Eq(_R(f) * V * _R(rL) * _R(g), _R(m) * _R(g) + T), T)[0]
    return float(sol)


@solver("buo.cork")
def _(sp_):
    return _cork_T(sp_["m"], sp_["rho_obj"], sp_["rho_L"], sp_["g"])


@trapper("buo.cork")
def _(sp_):
    m, ro, rL, g = sp_["m"], sp_["rho_obj"], sp_["rho_L"], sp_["g"]
    Fb = m / ro * rL * g
    W = m * g
    t = _cork_T(m, ro, rL, g)
    return {"half_fb": Fb / 2, "weight": W, "sum": Fb + W, "fb_only": Fb, "half_T": t / 2, "half_W": Fb - W / 2}


def _partial(sp_):
    form, m, ro, rL, f, g = sp_["form"], sp_["m"], sp_["rho_obj"], sp_["rho_L"], sp_["f"], sp_["g"]
    V = _R(m) / _R(ro)
    Fb = _R(f) * V * _R(rL) * _R(g)
    if form == "string":
        return float(sp.solve(sp.Eq(Fb, _R(m) * _R(g) + T), T)[0])
    # hand holds the block up: F_hand + F_b - M g = 0, y components
    return float(sp.solve(sp.Eq(Fh + Fb - _R(m) * _R(g), 0), Fh)[0])


@solver("buo.cork_partial")
def _(sp_):
    v = _partial(sp_)
    return v if sp_["form"] == "string" else (0.0, v, 0.0)


@trapper("buo.cork_partial")
def _(sp_):
    m, ro, rL, f, g = sp_["m"], sp_["rho_obj"], sp_["rho_L"], sp_["f"], sp_["g"]
    V = m / ro
    Fb, Ffull, W = f * V * rL * g, V * rL * g, m * g
    if sp_["form"] == "string":
        t = _partial(sp_)
        return {"fb_only": Fb, "full_sub": Ffull - W, "sum": Fb + W, "full_sum": Ffull + W, "weight": W, "half_T": t / 2,
                "above_frac": (1 - f) * Ffull - W, "sq_f": f * f * Ffull - W}
    t = _partial(sp_)
    v = lambda y: (0.0, y, 0.0)   # noqa: E731
    return {"weight": v(W), "fb_down": v(-Fb), "neg": v(-t), "fb_only": v(Fb), "sum": v(W + Fb)}
