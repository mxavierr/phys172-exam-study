"""Independent solvers for slot WEP (app/content/wep.py), re-derived from meta["spec"] alone. Route: write the energy principle
for the stated system as an equation and let sympy.solve isolate the unknown (the generators use the closed forms), with W = F . dr
as an explicit vector dot product and the equilibrium stretch from the momentum principle (net force = 0). Constants: data only."""
from __future__ import annotations

import math

import sympy as sp

from app.content import constants  # noqa: F401

from .solver import solver, trapper

v, WF, Wm = sp.symbols("v W_fric W_motor", real=True)
vp = sp.Symbol("vp", positive=True)


def F_(x):
    return sp.Float(float(x), 17)


def _pos(eq, sym=vp):
    sols = [s for s in sp.solve(eq, sym) if s.is_real and s > 0]
    return float(sols[0])


# ------------------------------------------------------------------ PF12 horizontal spring
@solver("wep.spring_speed")
def _(s):
    m, k, si, sf = (F_(s[x]) for x in ("m", "k", "si", "sf"))
    # block + spring, no work from outside: K_f + U_f = U_i
    return _pos(sp.Eq(m * vp ** 2 / 2 + k * sf ** 2 / 2, k * si ** 2 / 2))


@trapper("wep.spring_speed")
def _(s):
    m, k, L0, si, sf = (s[x] for x in ("m", "k", "L0", "si", "sf"))
    r = lambda x: math.sqrt(x)  # noqa: E731
    return {"only_init": r(k * si ** 2 / m), "only_final": r(k * sf ** 2 / m), "sum_sq": r(k * (si ** 2 + sf ** 2) / m),
            "lengths": r(k * ((L0 + si) ** 2 - (L0 + sf) ** 2) / m), "diff_sq": r(k * (si - sf) ** 2 / m),
            "no_half": r(k * (si ** 2 - sf ** 2) / (2 * m)), "no_half_final": r(k * sf ** 2 / (2 * m)), "no_half_spring": r(2 * k * (si ** 2 - sf ** 2) / m)}


# ------------------------------------------------------------------ tweak: vertical spring
@solver("wep.spring_vertical")
def _(s):
    m, k, g, si, sf = (F_(s[x]) for x in ("m", "k", "g", "si", "sf"))
    dy = -(sf - si)
    W_earth = sp.Matrix([0, -m * g, 0]).dot(sp.Matrix([0, dy, 0]))
    W_spring = -(k * sf ** 2 / 2 - k * si ** 2 / 2)
    return _pos(sp.Eq(m * vp ** 2 / 2, W_earth + W_spring))


@trapper("wep.spring_vertical")
def _(s):
    m, k, g, si, sf = (s[x] for x in ("m", "k", "g", "si", "sf"))
    kk = k / m
    out = {}
    for name, v2 in {"no_earth": kk * abs(si ** 2 - sf ** 2), "no_spring": 2 * g * abs(sf - si),
                     "earth_sign": kk * (si ** 2 - sf ** 2) - 2 * g * (sf - si),
                     "add_abs": kk * abs(si ** 2 - sf ** 2) + 2 * g * abs(sf - si),
                     "sf_for_drop": 2 * g * sf + kk * (si ** 2 - sf ** 2),
                     "half_g": g * (sf - si) + kk * (si ** 2 - sf ** 2),
                     "no_half": (2 * g * (sf - si) + kk * (si ** 2 - sf ** 2)) / 2,
                     "spring_sign": 2 * g * (sf - si) - kk * (si ** 2 - sf ** 2)}.items():
        out[name] = math.sqrt(v2) if v2 > 1e-9 else float("nan")
    return out


# ------------------------------------------------------------------ tweak: maximum speed
@solver("wep.spring_vmax")
def _(s):
    m, k, g, d = (F_(s[x]) for x in ("m", "k", "g", "d"))
    if s["form"] == "horizontal":
        # release at stretch d, the speed is largest where the net force vanishes: stretch 0
        return _pos(sp.Eq(m * vp ** 2 / 2, k * d ** 2 / 2 - 0))
    seq = sp.Symbol("seq", positive=True)
    seq_v = sp.solve(sp.Eq(k * seq - m * g, 0), seq)[0]             # momentum principle at equilibrium
    s_rel = seq_v + d                                              # release point (pulled an additional d)
    W_earth = sp.Matrix([0, -m * g, 0]).dot(sp.Matrix([0, d, 0]))   # moving up by d to equilibrium
    W_spring = -(k * seq_v ** 2 / 2 - k * s_rel ** 2 / 2)
    return _pos(sp.Eq(m * vp ** 2 / 2, W_earth + W_spring))


@trapper("wep.spring_vmax")
def _(s):
    m, k, L0, d, g = (s[x] for x in ("m", "k", "L0", "d", "g"))
    w = math.sqrt(k / m)
    seq = m * g / k
    out = {"no_half": math.sqrt((d * w) ** 2 / 2), "no_half_spring": math.sqrt(2 * (d * w) ** 2)}
    if s["form"] == "horizontal":
        out.update({"length": (L0 + d) * w, "relaxed": L0 * w, "half_stretch": math.sqrt(0.75 * (d * w) ** 2), "half_amp": d * w / 2})
    else:
        out.update({"total_stretch": (seq + d) * w, "plus_grav": math.sqrt(d * d * k / m + 2 * g * d), "eq_amp": seq * w})
        v2 = d * d * k / m - 2 * g * d
        out["minus_grav"] = math.sqrt(v2) if v2 > 1e-9 else float("nan")
    return out


# ------------------------------------------------------------------ PF11 vector work
def _W(s):
    ri, rf, F = (sp.Matrix([F_(c) for c in s[x]]) for x in ("ri", "rf", "F"))
    return F.dot(rf - ri), F, rf - ri, rf


@solver("wep.vecwork")
def _(s):
    m, vf = F_(s["m"]), F_(s["vf"])
    W = _W(s)[0]
    return _pos(sp.Eq(m * vf ** 2 / 2 - m * vp ** 2 / 2, W))


@trapper("wep.vecwork")
def _(s):
    m, vf = s["m"], s["vf"]
    W, F, dr, rf = _W(s)
    W = float(W)
    Wx = float(F[0] * dr[0])
    Wmag = float(F.norm() * dr.norm())
    Wfin = float(F.dot(rf))
    out = {"ignore_work": vf}
    for name, v2 in {"sign": vf ** 2 + 2 * W / m, "x_only": vf ** 2 - 2 * Wx / m, "mag": vf ** 2 - 2 * Wmag / m,
                     "final_pos": vf ** 2 - 2 * Wfin / m, "no_half": vf ** 2 - W / m}.items():
        out[name] = math.sqrt(v2) if v2 > 1e-9 else float("nan")
    out["no_square"] = vf - 2 * W / m
    return out


# ------------------------------------------------------------------ PF19 motor
@solver("wep.motor")
def _(s):
    M, mus, muk, vf, d, g = (F_(s[x]) for x in ("M", "mus", "muk", "vf", "d", "g"))
    N = sp.Symbol("N")
    Nv = sp.solve(sp.Eq(N - M * g, 0), N)[0]                       # no vertical acceleration
    W_fric = sp.Matrix([-muk * Nv, 0, 0]).dot(sp.Matrix([d, 0, 0]))      # kinetic friction opposes the displacement
    return float(sp.solve(sp.Eq(M * vf ** 2 / 2, Wm + W_fric), Wm)[0])


@trapper("wep.motor")
def _(s):
    M, mus, muk, vf, d, g = (s[x] for x in ("M", "mus", "muk", "vf", "d", "g"))
    K = M * vf ** 2 / 2
    return {"mus": K + mus * M * g * d, "mus_sub": K - mus * M * g * d, "sign": K - muk * M * g * d, "double_mus": K + 2 * mus * M * g * d,
            "no_fric": K, "fric_only": muk * M * g * d, "no_half": M * vf ** 2 + muk * M * g * d,
            "double_muk": K + 2 * muk * M * g * d, "both_mu": K + (mus + muk) * M * g * d}


# ------------------------------------------------------------------ final P11 tweaks
@solver("wep.vecwork_forward")
def _(s):
    m, vi = F_(s["m"]), F_(s["vi"])
    return _pos(sp.Eq(m * vp ** 2 / 2 - m * vi ** 2 / 2, _W(s)[0]))


@trapper("wep.vecwork_forward")
def _(s):
    m, vi = s["m"], s["vi"]
    W, F, dr, rf = _W(s)
    W = float(W)
    out = {"ignore_work": vi, "no_square": vi + 2 * W / m}
    for name, v2 in {"sign": vi ** 2 - 2 * W / m, "x_only": vi ** 2 + 2 * float(F[0] * dr[0]) / m, "mag": vi ** 2 + 2 * float(F.norm() * dr.norm()) / m,
                     "final_pos": vi ** 2 + 2 * float(F.dot(rf)) / m, "no_half": vi ** 2 + W / m}.items():
        out[name] = math.sqrt(v2) if v2 > 1e-9 else float("nan")
    return out


def _seg(s):
    M = lambda k: sp.Matrix([F_(c) for c in s[k]])      # noqa: E731
    r0, r1, r2, F1, F2 = (M(k) for k in ("r0", "r1", "r2", "F1", "F2"))
    return F1.dot(r1 - r0), F2.dot(r2 - r1), (F1 + F2).dot(r2 - r0), F1.dot(r2 - r0)


@solver("wep.vecwork_segments")
def _(s):
    m, v = F_(s["m"]), F_(s["v"])
    W1, W2, _, _ = _seg(s)
    if s["ask"] == "vf":
        return _pos(sp.Eq(m * vp ** 2 / 2 - m * v ** 2 / 2, W1 + W2))
    return _pos(sp.Eq(m * v ** 2 / 2 - m * vp ** 2 / 2, W1 + W2))


@trapper("wep.vecwork_segments")
def _(s):
    m, v = s["m"], s["v"]
    W1, W2, Wwhole, W1whole = (float(x) for x in _seg(s))
    sg = 1 if s["ask"] == "vf" else -1
    r = lambda W, half=2: math.sqrt(v * v + sg * half * W / m) if v * v + sg * half * W / m > 1e-9 else float("nan")      # noqa: E731
    return {"only1": r(W1), "only2": r(W2), "whole_trip": r(Wwhole), "minus2": r(W1 - W2), "sign": r(-(W1 + W2)),
            "no_half": r(W1 + W2, 1), "F1_whole": r(W1whole)}


# ------------------------------------------------------------------ final P12 tweak: maximum stretch
def _smax(s, earth=True, earth_sign=1, half_K=sp.Rational(1, 2)):
    m, k, s1, v, g = (F_(s[x]) for x in ("m", "k", "s1", "v", "g"))
    x = sp.Symbol("x", real=True)
    # energy of block + spring (+ Earth), height measured upward so a stretch x means height -x
    U = lambda z: k * z ** 2 / 2 + (earth_sign * m * g * (-z) if earth else 0)      # noqa: E731
    roots = [float(r) for r in sp.solve(sp.Eq(half_K * m * v ** 2 + U(s1), U(x)), x) if r.is_real]
    return max(roots) if roots else float("nan")


@solver("wep.spring_maxstretch")
def _(s):
    return _smax(s, earth=s["form"] == "vertical")


@trapper("wep.spring_maxstretch")
def _(s):
    m, k, s1, v, g, L0 = (s[x] for x in ("m", "k", "s1", "v", "g", "L0"))
    hor = math.sqrt(s1 * s1 + m * v * v / k)
    key = _smax(s, earth=s["form"] == "vertical")
    if s["form"] == "horizontal":
        return {"no_s1": math.sqrt(m * v * v / k), "no_half_K": math.sqrt(s1 * s1 + 2 * m * v * v / k), "lin": s1 + math.sqrt(m * v * v / k),
                "no_half_U": math.sqrt(s1 * s1 + m * v * v / (2 * k)), "length": L0 + key, "no_sqrt": m * v * v / k + s1 * s1,
                "half_amp": math.sqrt(m * v * v / k) / 2 + s1, "p2p": 2 * key}
    return {"no_earth": hor, "earth_sign": _smax(s, earth_sign=-1), "no_half_K": _smax(s, half_K=1), "eq_plus": m * g / k + hor,
            "rest_relaxed": 2 * m * g / k, "length": L0 + key}


# ------------------------------------------------------------------ final P19 tweaks: lift, ramp
def _motor_t(s, mu=None, N_cos=True, trig_swap=False, grav=True, fric=True, h_is_d=False, fric_sign=1, K_fac=sp.Rational(1, 2)):
    M, vf, d, g = (F_(s[x]) for x in ("M", "vf", "d", "g"))
    if s["form"] == "lift":
        Wg = sp.Matrix([0, -M * g, 0]).dot(sp.Matrix([0, d, 0]))
        return float(sp.solve(sp.Eq(K_fac * M * vf ** 2, Wm + Wg), Wm)[0])
    th = sp.rad(F_(s["th"]))
    sn, cs = (sp.cos(th), sp.sin(th)) if trig_swap else (sp.sin(th), sp.cos(th))
    mu = F_(s["muk"]) if mu is None else mu
    # axes along (x) and perpendicular (y) to the ramp; N from the perpendicular momentum principle
    N = sp.Symbol("N")
    Nv = sp.solve(sp.Eq(N - M * g * (cs if N_cos else 1), 0), N)[0]
    Wg = sp.Matrix([-M * g * (1 if h_is_d else sn), 0]).dot(sp.Matrix([d, 0])) if grav else 0
    Wf = fric_sign * sp.Matrix([-mu * Nv, 0]).dot(sp.Matrix([d, 0])) if fric else 0
    return float(sp.solve(sp.Eq(K_fac * M * vf ** 2, Wm + Wg + Wf), Wm)[0])


@solver("wep.motor_tweak")
def _(s):
    return _motor_t(s)


@trapper("wep.motor_tweak")
def _(s):
    M, vf, d, g, muk = (s[x] for x in ("M", "vf", "d", "g", "muk"))
    K = M * vf ** 2 / 2
    if s["form"] == "lift":
        return {"no_grav": K, "grav_only": M * g * d, "grav_sign": K - M * g * d, "no_half": _motor_t(s, K_fac=1),
                "fric": K + muk * M * g * d, "half_h": K + M * g * d / 2}
    return {"no_cos": _motor_t(s, N_cos=False), "mus": _motor_t(s, mu=F_(s["mus"])), "swap_trig": _motor_t(s, trig_swap=True),
            "no_grav": _motor_t(s, grav=False), "h_is_d": _motor_t(s, h_is_d=True), "fric_sign": _motor_t(s, fric_sign=-1),
            "no_fric": _motor_t(s, fric=False), "no_half": _motor_t(s, K_fac=1)}
