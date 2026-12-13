"""Independent solvers for slot LAM (app/content/lam.py), re-derived from meta["spec"] alone by another route than the
generators' closed forms: explicit position/velocity vectors and sympy cross products (L = sum r_i x m_i v_i with
v_i = omega x r_i), sympy integration for the rod and disk moments of inertia, and time differentiation of L(t) for dL/dt.
Imports nothing from the app except the shared constants module."""
from __future__ import annotations

import math

import sympy as sp

from app.content import constants  # noqa: F401  (g comes from the spec; kept for the shared-constants rule)

from .solver import solver, trapper

zv = sp.Matrix


def Q(x):
    """exact rational of the decimal the student sees"""
    return sp.Rational(repr(float(x)))


def _sym(name):
    return sp.Symbol(name, positive=True)


def _vz(a, b, c=0.0):
    return (float(a), float(b), float(c))


# ================================================================ barbell on an arm (symbolic)
def _barbell_L(spec, *, arm_len=None, carry_w=None, spin_w=0, spin_half=None):
    """Total L about B of two balls (mass k*m each) at +-half from the barbell center C = (arm, 0, 0).
    The center moves with angular velocity carry_w (vector along z); the balls also turn about C with spin_w."""
    k = int(spec["k"])
    m = k * _sym(spec["msym"])
    b, d = _sym("b"), _sym("d")
    arm = b if arm_len is None else arm_len
    half = d / 2 if spin_half is None else spin_half
    rc = zv([arm, 0, 0])
    v_c = carry_w.cross(rc)
    total = zv([0, 0, 0])
    for sgn_ in (+1, -1):
        rel = zv([0, sgn_ * d / 2, 0])                  # where the ball sits relative to C
        spin_v = spin_w.cross(rel) if (spin_w != 0 and spin_half is None) else zv([0, 0, 0])
        total += (rc + rel).cross(m * (v_c + spin_v))
    if spin_half is not None and spin_w != 0:             # a wrong-I variant: the spin part computed on its own, at arm `spin_half`
        for sgn_ in (+1, -1):
            rs = zv([0, sgn_ * spin_half, 0])
            total += rs.cross(m * spin_w.cross(rs))
    return sp.simplify(total[2])


def _bb_dirs(spec):
    return -1 if spec["cw"] else 1


@solver("lam.barbell")
def _(sp_):
    s = _bb_dirs(sp_)
    w = _sym("omega")
    return _barbell_L(sp_, carry_w=zv([0, 0, s * w]))


@trapper("lam.barbell")
def _(sp_):
    s = _bb_dirs(sp_)
    w, d = _sym("omega"), _sym("d")
    cw_ = zv([0, 0, s * w])
    return {"spin_same": _barbell_L(sp_, carry_w=cw_, spin_w=zv([0, 0, s * w])),
            "spin_opp": _barbell_L(sp_, carry_w=cw_, spin_w=zv([0, 0, -s * w])),
            "d_arm": _barbell_L(sp_, arm_len=d, carry_w=cw_),
            "spin_only": _barbell_L(sp_, carry_w=zv([0, 0, 0]), spin_w=zv([0, 0, s * w]))}


@solver("lam.barbell_spin")
def _(sp_):
    s1 = _bb_dirs(sp_)
    s2 = -s1 if sp_["spin_rel"] == "opposite" else s1
    w2 = _sym("omega1") if sp_["spin_rel"] == "welded" else _sym("omega2")      # welded: the barbell turns with the rod
    return _barbell_L(sp_, carry_w=zv([0, 0, s1 * _sym("omega1")]), spin_w=zv([0, 0, s2 * w2]))


@trapper("lam.barbell_spin")
def _(sp_):
    s1 = _bb_dirs(sp_)
    s2 = -s1 if sp_["spin_rel"] == "opposite" else s1
    w1, d = _sym("omega1"), _sym("d")
    w2 = w1 if sp_["spin_rel"] == "welded" else _sym("omega2")
    c1 = zv([0, 0, s1 * w1])
    return {"no_spin": _barbell_L(sp_, carry_w=c1),
            "spin_sign": _barbell_L(sp_, carry_w=c1, spin_w=zv([0, 0, -s2 * w2])),
            "spin_I": _barbell_L(sp_, carry_w=c1, spin_w=zv([0, 0, s2 * w2]), spin_half=d),
            "d_arm": _barbell_L(sp_, arm_len=d, carry_w=c1, spin_w=zv([0, 0, s2 * w2]))}


# ================================================================ falling ball about P
def _ball_vecs(sp_):
    r = zv([-sp_["xP"], sp_["h"], 0])                   # from P to the ball
    p = zv([0, -sp_["m"] * sp_["v"], 0])
    return r, p


@solver("lam.ball_point")
def _(sp_):
    r, p = _ball_vecs(sp_)
    return _vz(0, 0, r.cross(p)[2])


@trapper("lam.ball_point")
def _(sp_):
    r, p = _ball_vecs(sp_)
    L = float(r.cross(p)[2])
    mv = sp_["m"] * sp_["v"]
    sg = 1 if L > 0 else -1
    return {"zero": _vz(0, 0, 0), "sign": _vz(0, 0, -L),
            "r_mag": _vz(0, 0, sg * mv * float(sp.sqrt(r.dot(r)))), "height_arm": _vz(0, 0, sg * mv * sp_["h"])}


def _dldt(sp_):
    """dL_z/dt about P from L_z(t) of the free-falling ball, differentiated symbolically at t = 0."""
    t = sp.Symbol("t", real=True)
    m, h, v, g, xP = (Q(sp_[k]) for k in ("m", "h", "v", "g", "xP"))
    y = h - v * t - g * t**2 / 2
    vy = -v - g * t
    rx, ry, px, py = -xP, y, 0, m * vy
    Lz = rx * py - ry * px
    return float(sp.diff(Lz, t).subs(t, 0))


@solver("lam.ball_dldt")
def _(sp_):
    return _vz(0, 0, _dldt(sp_))


@trapper("lam.ball_dldt")
def _(sp_):
    tz = _dldt(sp_)
    sg = 1 if tz > 0 else -1
    mg = sp_["m"] * sp_["g"]
    r = zv([-sp_["xP"], sp_["h"], 0])
    return {"zero": _vz(0, 0, 0), "sign": _vz(0, 0, -tz), "r_mag": _vz(0, 0, sg * mg * float(sp.sqrt(r.dot(r)))),
            "height_arm": _vz(0, 0, sg * mg * sp_["h"])}


# ================================================================ projectile at the top, about the landing point X
def _proj(sp_):
    t = sp.Symbol("t", real=True)
    m, vx, vy, g = (Q(sp_[k]) for k in ("m", "vx", "vy", "g"))
    t_top, t_land = vy / g, 2 * vy / g
    x = vx * t
    y = vy * t - g * t**2 / 2
    xX = x.subs(t, t_land)                              # landing point (level ground)
    rx, ry = x - xX, y
    px, py = m * vx, m * (vy - g * t)
    Lz = rx * py - ry * px
    return {"L": float(Lz.subs(t, t_top)), "dLdt": float(sp.diff(Lz, t).subs(t, t_top)),
            "h": float(y.subs(t, t_top)), "d": float(x.subs(t, t_top)), "m": float(m), "vx": float(vx), "vy": float(vy), "g": float(g)}


@solver("lam.ball_proj")
def _(sp_):
    q = _proj(sp_)
    return q["L"] if sp_["ask"] == "L" else q["dLdt"]


@trapper("lam.ball_proj")
def _(sp_):
    q = _proj(sp_)
    m, vx, vy, g, h, d = q["m"], q["vx"], q["vy"], q["g"], q["h"], q["d"]
    rr = math.hypot(d, h)
    if sp_["ask"] == "L":
        return {"sign": -q["L"], "d_arm": -m * vx * d, "zero": 0.0, "vert_speed": -m * vy * h, "r_mag": -m * vx * rr,
                "init_speed": -m * math.hypot(vx, vy) * h}
    return {"sign": -q["dLdt"], "height_arm": m * g * h, "zero": 0.0, "full_range": m * g * 2 * d, "r_mag": m * g * rr}


# ================================================================ two balls on a light rod
