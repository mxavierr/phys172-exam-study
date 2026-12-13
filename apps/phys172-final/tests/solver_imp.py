"""Independent solvers for slot IMP (app/content/imp.py), from meta["spec"] alone and by another route than the generators:
the momentum principle written as a SymPy equation per component (kick, direction of the change in momentum), and constant-
acceleration kinematics (v_f = v_i - a t, d = v_i t - a t^2/2, F = m a [+ m g]) solved as a system for the crash problems,
instead of the generators' v_avg / delta-t closed form."""
from __future__ import annotations

import math

import sympy as sp

from .solver import solver, trapper


def _R(v):
    return sp.Rational(str(round(float(v), 9)))     # exact decimal of the number shown in the stem (no float noise)


def _kick_v(sp_):
    m, dt = _R(sp_["m"]), _R(sp_["dt"])
    out = []
    for c in sp_["F"]:
        v = sp.Symbol("v")
        # momentum principle from rest: m v - 0 = F dt
        out.append(float(sp.solve(sp.Eq(m * v - 0, _R(c) * dt), v)[0]))
    return tuple(out)


def _unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def _neg(v):
    return tuple(-c for c in v)


@solver("imp.kick_v")
def _(sp_):
    return _kick_v(sp_)


@trapper("imp.kick_v")
def _(sp_):
    m, dt, F = sp_["m"], sp_["dt"], sp_["F"]
    v = _kick_v(sp_)
    sw = lambda a: (a[2], a[1], a[0])      # noqa: E731
    return {"neg": _neg(v), "neg_swap": _neg(sw(v)), "swap": sw(v), "half": tuple(c / 2 for c in v),
            "no_dt": tuple(c / m for c in F), "no_m": tuple(c * dt for c in F), "dbl": tuple(2 * c for c in v)}


def _after_kick_dir(sp_):
    """The ball leaves the kick with velocity v (along F); once rolling, the only net force is the resistance, opposite v."""
    return _neg(_unit(_kick_v(sp_)))


def _roll_traps(key, vdir, swap, v0_form=False, raw=None):
    one = (-key[0], key[1], key[2])
    out = {"kick_dir": vdir, "swap": swap(key), "one_sign": one, "gravity": (0.0, -1.0, 0.0)}
    if v0_form:
        out.update({"unnorm": raw, "unnorm_pos": _neg(raw)})
    else:
        out["kick_swap"] = swap(vdir)
    return out


@solver("imp.fnet_dir")
def _(sp_):
    return _after_kick_dir(sp_)


@trapper("imp.fnet_dir")
def _(sp_):
    key = _after_kick_dir(sp_)
    return _roll_traps(key, _neg(key), lambda a: (a[2], a[1], a[0]))


# ---------------------------------------------------------------- crash tests: constant deceleration
def _stop(m, v, d):
    """Constant deceleration a to rest over distance d: 0 = v - a t, d = v t - a t^2 / 2. Returns (a, t, force m a)."""
    a, t = sp.symbols("a t", positive=True)
    sol = sp.solve([sp.Eq(0, _R(v) - a * t), sp.Eq(_R(d), _R(v) * t - a * t**2 / 2)], [a, t], dict=True)[0]
    return float(sol[a]), float(sol[t]), float(_R(m) * sol[a])


@solver("imp.crash")
def _(sp_):
    return _stop(sp_["m"], sp_["v"], sp_["L0"] - sp_["Lf"])[2]


@trapper("imp.crash")
def _(sp_):
    m, v, L0, Lf = sp_["m"], sp_["v"], sp_["L0"], sp_["Lf"]
    d = L0 - Lf
    K = _stop(m, v, d)[2]
    return {"v_i_time": 2 * K, "half_p": K / 2, "rebound": 4 * K, "rebound_half_d": 8 * K, "length0": _stop(m, v, L0)[2],
            "lengthf": _stop(m, v, Lf)[2], "multiplied": m * v / (d * v / 2)}


def _crush(sp_):
    return sp_["d"] if "d" in sp_ else sp_["L0"] - sp_["Lf"]


@solver("imp.crash_object")
def _(sp_):
    m, v, d = sp_["m"], sp_["v"], _crush(sp_)
    a, t, N = _stop(m, v, d)
    if sp_["form"] == "vertical":
        # Newton's second law on the object, up positive: N - m g = m a
        Nn = sp.Symbol("N")
        return float(sp.solve(sp.Eq(Nn - _R(m) * _R(sp_["g"]), _R(m) * _R(a)), Nn)[0])
    return N


@trapper("imp.crash_object")
def _(sp_):
    m, v, g = sp_["m"], sp_["v"], sp_["g"]
    d = _crush(sp_)
    K = _stop(m, v, d)[2]
    out = {}
    if "d" not in sp_:
        L0, Lf = sp_["L0"], sp_["Lf"]
        out = {"length0": _stop(m, v, L0)[2] + (m * g if sp_["form"] == "vertical" else 0), "lengthf": _stop(m, v, Lf)[2]}
    if sp_["form"] == "horizontal":
        return {**out, "v_i_time": 2 * K, "half_p": K / 2, "rebound": 4 * K, "rebound_half_d": 8 * K,
                "energy_only": m * v * v / 2, "p_over_d": m * v / d}
    W = m * g
    return {**out, "no_weight": K, "minus_weight": K - W, "v_i_time": 2 * K + W, "half_p": K / 2 + W,
            "weight_twice": K + 2 * W, "rebound": 4 * K + W}


# ---------------------------------------------------------------- imp.kick_moving: momentum principle with p_i != 0
def _moving(sp_):
    """Per component, sympy.solve on p_f = p_i + F dt; returns (impulse, v_f)."""
    m, dt = _R(sp_["m"]), _R(sp_["dt"])
    imp_, vf = [], []
    for v0, F in zip(sp_["v0"], sp_["F"]):
        pf = sp.Symbol("pf")
        p = sp.solve(sp.Eq(pf, m * _R(v0) + _R(F) * dt), pf)[0]
        imp_.append(float(p - m * _R(v0)))
        vf.append(float(p / m))
    return tuple(imp_), tuple(vf)


@solver("imp.kick_moving")
def _(sp_):
    imp_, vf = _moving(sp_)
    return {"dp": imp_, "vf": vf, "vhat": _unit(vf)}[sp_["ask"]]


@trapper("imp.kick_moving")
def _(sp_):
    imp_, vf = _moving(sp_)
    m, v0, F = sp_["m"], sp_["v0"], sp_["F"]
    pi = tuple(m * c for c in v0)
    dv = tuple(c / m for c in imp_)
    sw = lambda a: (a[2], a[1], a[0])      # noqa: E731
    add = lambda a, b, k=1: tuple(x + k * y for x, y in zip(a, b))      # noqa: E731
    if sp_["ask"] == "dp":
        return {"pf": add(pi, imp_), "dv": dv, "neg": _neg(imp_), "swap": sw(imp_), "minus_pi": add(imp_, pi, -1), "no_dt": tuple(F)}
    if sp_["ask"] == "vf":
        return {"no_vi": dv, "minus": add(v0, dv, -1), "no_m": add(v0, imp_), "swap": sw(vf), "half": add(v0, dv, 0.5), "neg": _neg(vf)}
    u = _unit(vf)
    return {"kick_dir": _unit(F), "vi_dir": _unit(v0), "neg": _neg(u), "swap": sw(u), "minus": _unit(add(v0, dv, -1)), "no_m": _unit(add(v0, imp_))}
