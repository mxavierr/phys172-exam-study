"""Independent solvers for slot CIR (app/content/cir.py), re-derived from meta["spec"] alone. Route: write the momentum principle
along the radius as an explicit signed equation (forces as components on an axis pointing toward the center of the circle) and
let sympy.solve isolate the unknown, instead of the generators' closed forms. Constants: data only."""
from __future__ import annotations

import math

import sympy as sp

from app.content import constants  # noqa: F401

from .solver import solver, trapper

L0s, T_, Fs = sp.symbols("L0 T_ F_seat", real=True)


def F_(x):
    return sp.Float(float(x), 17)


def _block(s, friction_toward_center: int):
    """Unstretched length. Axis u points toward the center. Spring force on the block: +k (R - L0) (stretched, pulls in).
    Static friction at its maximum: along u if the block is about to slip OUTWARD (friction_toward_center = +1), against u otherwise."""
    M, k, R, T, mu, g = (F_(s[x]) for x in ("M", "k", "R", "T", "mus", "g"))
    w = 2 * sp.pi / T
    a_center = w ** 2 * R                                    # centripetal acceleration (toward the center)
    spring = k * (R - L0s)
    fric = friction_toward_center * mu * M * g
    return float(sp.solve(sp.Eq(spring + fric, M * a_center), L0s)[0])


@solver("cir.spring_friction")
def _(s):
    return _block(s, -1)                                     # slip inward: friction outward (negative along u)


@trapper("cir.spring_friction")
def _(s):
    M, k, R, T, mus, muk, g = (s[x] for x in ("M", "k", "R", "T", "mus", "muk", "g"))
    w2R = (2 * math.pi / T) ** 2 * R
    return {"no_fric": R - M * w2R / k, "fric_only": R - mus * M * g / k, "fric_only_k": R - muk * M * g / k,
            "mu_k": R - (M * w2R + muk * M * g) / k, "dir_flip": R - (M * w2R - mus * M * g) / k, "plus_s": R + (M * w2R + mus * M * g) / k,
            "half_spring": R - (M * w2R + mus * M * g) / (2 * k), "fric_twice": R - (M * w2R + 2 * mus * M * g) / k,
            "weight_for_fric": R - (M * w2R + M * g) / k, "twice_cent": R - (2 * M * w2R + mus * M * g) / k,
            "both_mu": R - (M * w2R + (mus + muk) * M * g) / k}


def _rotor_conical(s):
    m, g = F_(s["m"]), F_(s["g"])
    if s["form"] == "rotor":
        R, T = F_(s["R"]), F_(s["T"])
        N, mu = sp.symbols("N mu", positive=True)
        w = 2 * sp.pi / T
        Nv = sp.solve(sp.Eq(N, m * w ** 2 * R), N)[0]                          # radial: the wall is the only inward force
        if s["ask"] == "N":
            return float(Nv)
        return float(sp.solve(sp.Eq(mu * Nv, m * g), mu)[0])                   # vertical: max static friction just holds the weight
    L, th = F_(s["L"]), sp.rad(F_(s["th"]))
    T, v = sp.symbols("T v", positive=True)
    r = L * sp.sin(th)
    Tv = sp.solve(sp.Eq(T * sp.cos(th), m * g), T)[0]                        # vertical: no acceleration
    if s["ask"] == "T":
        return float(Tv)
    return float(sp.solve(sp.Eq(Tv * sp.sin(th), m * v ** 2 / r), v)[0])     # horizontal: toward the center of the circle


@solver("cir.tension")
def _(s):
    form = s["form"]
    if form in ("rotor", "conical"):
        return _rotor_conical(s)
    m, R, v, g = F_(s["m"]), F_(s["R"]), F_(s["v"]), F_(s["g"])
    # y axis points UP. The center of the circle is above for the bottom of an arc or loop, below for the top.
    up_to_center = 1 if form in ("vine", "bob", "dip", "loop_bottom") else -1
    weight_y = -m * g
    a_y = up_to_center * v ** 2 / R                         # acceleration points toward the center
    if form in ("plane", "bump"):
        # seat or road pushes UP on the object at the top of the arc
        return float(sp.solve(sp.Eq(Fs + weight_y, m * a_y), Fs)[0])
    # tension or seat force: at the bottom it pulls/pushes UP; at the top of a vertical circle (bucket, upside-down pilot) it acts DOWN
    sign = -1 if form in ("bucket", "loop_top") else 1
    return float(sp.solve(sp.Eq(sign * T_ + weight_y, m * a_y), T_)[0])


@trapper("cir.tension")
def _(s):
    form = s["form"]
    if form == "rotor":
        m, R, T, g = (s[x] for x in ("m", "R", "T", "g"))
        w = 2 * math.pi / T
        if s["ask"] == "mu":
            return {"inverted": w * w * R / g, "omega_R": g / (w * R), "no_2pi": g * T * T / R, "half": g / (w * w * R) / 2, "v_lin": g * T / (2 * math.pi * R)}
        N = m * w * w * R
        return {"weight": m * g, "omega_R": m * w * R, "plus_weight": N + m * g, "no_2pi": m * R / (T * T), "minus_weight": abs(N - m * g)}
    if form == "conical":
        m, L, g = s["m"], s["L"], s["g"]
        t = math.radians(s["th"])
        if s["ask"] == "T":
            return {"times_cos": m * g * math.cos(t), "sin": m * g / math.sin(t), "weight": m * g, "tan": m * g * math.tan(t), "half": m * g / math.cos(t) / 2}
        r = L * math.sin(t)
        return {"L_radius": math.sqrt(g * L * math.tan(t)), "cot": math.sqrt(g * r / math.tan(t)), "no_tan": math.sqrt(g * r), "no_sqrt": g * r * math.tan(t),
                "cos_radius": math.sqrt(g * L * math.cos(t) * math.tan(t))}
    m, R, v, g = s["m"], s["R"], s["v"], s["g"]
    c, w = m * v * v / R, m * g
    if form in ("vine", "bob", "dip", "loop_bottom"):
        return {"no_weight": c, "weight_only": w, "sub": c - w, "half_cent": c / 2 + w, "v_lin": m * v / R + w,
                "twice_cent": 2 * c + w, "no_R": m * v * v + w}
    if form in ("bucket", "loop_top"):
        return {"add": c + w, "no_weight": c, "weight_only": w, "half_cent": c / 2 - w, "v_lin": m * v / R - w}
    return {"add": w + c, "no_weight": c, "weight_only": w, "half_cent": w - c / 2, "v_lin": w - m * v / R}