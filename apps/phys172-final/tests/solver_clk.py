"""Independent solvers for slot CLK (app/content/clk.py), re-derived from meta["spec"] alone by another route than the generators:
moments of inertia by integrating over the body, the angular-momentum step as r x p, the swing step as the potential energy of
explicit mass positions, sympy.solve on the conservation equations (including the elastic pair), and, for the student-argument
questions, a numerical test of each student's recipe against the true swing (a recipe is correct when it predicts the true rise).
Imports nothing from the app except the shared constants module."""
from __future__ import annotations

from functools import lru_cache

import sympy as sp

from app.content import constants  # noqa: F401

from .solver import solver, trapper

m_, M_, R_, L_, v_, w_, th_, g_ = (sp.Symbol(n, positive=True) for n in ("m", "M", "R", "L", "v", "omega", "theta", "g"))
zv = sp.Matrix


def Q(x):
    """exact rational of the decimal the student sees"""
    return sp.Rational(repr(float(x)))


# ---------------------------------------------------------------- bodies
@lru_cache(maxsize=None)
def _I_disk_hinge():
    """Uniform disk (radius R, mass M) about a hinge a distance L from its center: integrate |r_hinge|^2 dm over the disk."""
    r, ph = sp.symbols("r ph", positive=True)
    integrand = (M_ / (sp.pi * R_**2)) * ((L_ + r * sp.cos(ph)) ** 2 + (r * sp.sin(ph)) ** 2) * r
    return sp.simplify(sp.integrate(sp.integrate(integrand, (r, 0, R_)), (ph, 0, 2 * sp.pi)))


@lru_cache(maxsize=None)
def _I_stick(a, b):
    x = sp.Symbol("x", real=True)
    return sp.integrate((M_ / L_) * x**2, (x, a, b))


@lru_cache(maxsize=None)
def _I_total(obj, c):
    """Object + clay (or bullet) about the hinge A."""
    if obj == "stick":
        return _I_stick(0, L_) + m_ * L_**2
    if Q(c) == sp.Rational(1, 2):
        return _I_disk_hinge() + m_ * L_**2
    return Q(c) * M_ * R_**2 + M_ * L_**2 + m_ * L_**2         # I_cm given in the stem + parallel axis term


@lru_cache(maxsize=None)
def _dU(obj):
    """Potential energy gained when the swing reaches angle theta, from explicit heights y = -l cos(theta) of the mass."""
    if obj == "stick":
        x = sp.Symbol("x", real=True)
        stick = sp.integrate((M_ / L_) * g_ * (-x * sp.cos(th_) + x), (x, 0, L_))
        return sp.simplify(stick + m_ * g_ * (-L_ * sp.cos(th_) + L_))
    return sp.simplify((M_ + m_) * g_ * (-L_ * sp.cos(th_) + L_))


def _lever_Lb():
    r, p = zv([0, -L_, 0]), zv([m_ * v_, 0, 0])
    return r.cross(p)[2]


# ================================================================ equation questions (clk.equation, clk.equation_stick)
def _swing_expr(obj, c, I=None, dU=None, extra=0):
    I = _I_total(obj, c) if I is None else I
    dU = _dU(obj) if dU is None else dU
    return sp.simplify(I * w_**2 / 2 + extra - dU)


def _omega_expr(obj, c, I=None):
    I = _I_total(obj, c) if I is None else I
    return sp.solve(sp.Eq(_lever_Lb(), I * w_), w_)[0]


def _eq_solve(sp_):
    obj, c = sp_["obj"], sp_["c"]
    return _swing_expr(obj, c) if sp_["ask"] == "swing" else _omega_expr(obj, c)


def _eq_traps(sp_):
    obj, c, ask = sp_["obj"], sp_["c"], sp_["ask"]
    cq = Q(c)
    if ask == "swing":
        if obj != "stick":
            return {"add_clay_ke": _swing_expr(obj, c, extra=m_ * v_**2 / 2),
                    "clay_R2": _swing_expr(obj, c, I=(M_ + m_) * (R_**2 + L_**2)),
                    "no_parallel": _swing_expr(obj, c, I=cq * M_ * R_**2 + m_ * L_**2),
                    "energy_start": sp.simplify(m_ * v_**2 / 2 - _dU(obj))}
        Icm = _I_stick(-L_ / 2, L_ / 2)                              # the I the stem gives: stick about its center
        return {"U_L": _swing_expr(obj, c, dU=(M_ + m_) * g_ * L_ * (1 - sp.cos(th_))),
                "I_cm_only": _swing_expr(obj, c, I=Icm),
                "no_parallel": _swing_expr(obj, c, I=Icm + m_ * L_**2),
                "sin_for_cos": _swing_expr(obj, c, dU=_dU(obj).subs(sp.cos(th_), sp.sin(th_)).subs(-L_ * sp.sin(th_) + L_, L_ - L_ * sp.sin(th_))),
                "no_bullet_I": _swing_expr(obj, c, I=_I_stick(0, L_)),
                "energy_start": sp.simplify(m_ * v_**2 / 2 - _dU(obj))}
    lin = sp.solve([sp.Eq((M_ + m_) * sp.Symbol("V", positive=True), m_ * v_), sp.Eq(w_, sp.Symbol("V", positive=True) / L_)],
                   [sp.Symbol("V", positive=True), w_], dict=True)[0][w_]
    if obj != "stick":
        return {"no_parallel": _omega_expr(obj, c, I=cq * M_ * R_**2 + m_ * L_**2),
                "clay_R2": _omega_expr(obj, c, I=(M_ + m_) * (R_**2 + L_**2)), "lin": lin,
                "no_clay_I": _omega_expr(obj, c, I=cq * M_ * R_**2 + M_ * L_**2)}
    return {"no_bullet_I": _omega_expr(obj, c, I=_I_stick(0, L_)),
            "I_cm_only": _omega_expr(obj, c, I=_I_stick(-L_ / 2, L_ / 2)),
            "I_center": _omega_expr(obj, c, I=_I_stick(-L_ / 2, L_ / 2) + m_ * L_**2), "lin": lin}


for _id in ("clk.equation", "clk.equation_stick"):
    solver(_id)(_eq_solve)
    trapper(_id)(_eq_traps)


# ================================================================ student arguments (clk.argument, clk.argument_stick)
def _rise_pred(sp_, typ):
    """Predicted 1 - cos(theta_max) of one student's recipe, numerically for the spec's numbers."""
    obj, c = sp_["obj"], sp_["c"]
    sub = {m_: Q(sp_["m"]), M_: Q(sp_["M"]), R_: Q(sp_["R"]), L_: Q(sp_["L"]), v_: Q(sp_["v"]), g_: Q(sp_["g"])}
    I = _I_total(obj, c).subs(sub)
    G = sp.simplify(_dU(obj) / (1 - sp.cos(th_))).subs(sub)          # delta U = G (1 - cos theta)
    m, M, L, v = (sub[k] for k in (m_, M_, L_, v_))
    x = sp.Symbol("x", positive=True)
    w = m * v * L / I                                                # angular momentum about the hinge through the collision
    if typ == "good":
        eq = sp.Eq(-I * w**2 / 2 + G * x, 0)                         # Earth in the system: dK + dU = 0
    elif typ == "good2":
        eq = sp.Eq(-I * w**2 / 2, -G * x)                            # Earth outside: dK = W_Earth
    elif typ == "mom":
        V = sp.solve(sp.Eq((M + m) * sp.Symbol("V", positive=True), m * v), sp.Symbol("V", positive=True))[0]
        eq = sp.Eq(-I * (V / L) ** 2 / 2 + G * x, 0)
    elif typ == "energy_first":
        eq = sp.Eq(-m * v**2 / 2 + G * x, 0)                         # clay's initial K all the way to U
    else:                                                            # bad_swing: dU and W_Earth both counted
        eq = sp.Eq(-I * w**2 / 2 + G * x, -G * x)
    return sp.solve(eq, x)[0], sp.solve(sp.Eq(-I * w**2 / 2 + G * x, 0), x)[0]


def _correct_ids(sp_):
    out = []
    for i, (_, typ) in enumerate(sp_["students"]):
        pred, true = _rise_pred(sp_, typ)
        if abs(pred - true) <= sp.Rational(1, 10**9) * abs(true):
            out.append(i)
    return out


def _names(sp_, ids):
    nm = [sp_["students"][i][0] for i in sorted(ids)]
    if not nm:
        return "None of them"
    return nm[0] if len(nm) == 1 else ", ".join(nm[:-1]) + " and " + nm[-1]


def _arg_solve(sp_):
    return _names(sp_, _correct_ids(sp_))


def _arg_traps(sp_):
    st = sp_["students"]
    key = set(_correct_ids(sp_))
    of = lambda *ts: {i for i, (_, t) in enumerate(st) if t in ts}      # noqa: E731
    sets = {"only_mom": of("mom"), "only_energy": of("energy_first"), "all_wrong": of("mom", "energy_first", "bad_swing"),
            "plus_energy": key | of("energy_first"), "plus_mom": key | of("mom"), "plus_swing": key | of("bad_swing"),
            "only_swing": of("bad_swing"), "missed_std": of("good"), "missed_alt": of("good2"),
            "everyone": {0, 1, 2}, "none": set()}
    return {t: _names(sp_, ids) for t, ids in sets.items() if ids != key and (ids or t == "none")}


for _id in ("clk.argument", "clk.argument_stick"):
    solver(_id)(_arg_solve)
    trapper(_id)(_arg_traps)
