"""Independent solvers for slot ITR (app/content/itr.py), re-derived from meta["spec"] alone. They differ from the generators
by working with SymPy matrices: the momentum principle p_f = p_i + F dt is SOLVED for p_f (sympy.solve), the net force is built
from geometry (rotation of gravity onto the incline, Hooke's law along the vector to the anchor, Newton's gravity along the
vector between the stars), and the traps are recomputed from the same pieces. Imports nothing from the app but constants."""
from __future__ import annotations

import sympy as sp

from app.content import constants  # noqa: F401  (data only; the stems state every constant they need)

from .solver import solver, trapper

PX = sp.Matrix(sp.symbols("px py pz"))


def _M(v):
    return sp.Matrix([sp.nsimplify(float(c), rational=False) if False else sp.Float(float(c), 17) for c in v])


def _t(M):
    return tuple(float(c) for c in M)


def _update(m, ri, vi, F, dt):
    """Momentum principle solved for p_f, then the position update with the NEW velocity."""
    sol = sp.solve(list(PX - (m * vi + F * dt)), list(PX), dict=True)[0]
    pf = PX.subs(sol)
    vf = pf / m
    return vf, ri + vf * dt


# ------------------------------------------------------------------ Earth
def _orbit(sp_):
    m, R, v0, F, dt = (sp.Float(sp_[k], 17) for k in ("m", "R", "v0", "F", "dt"))
    ri, vi, Fv = sp.Matrix([R, 0, 0]), sp.Matrix([0, v0, 0]), sp.Matrix([-F, 0, 0])      # toward the Sun at the origin
    vf, rf = _update(m, ri, vi, Fv, dt)
    return m, ri, vi, Fv, dt, vf, rf


@solver("itr.orbit_v")
def _(sp_):
    return _t(_orbit(sp_)[5])


@trapper("itr.orbit_v")
def _(sp_):
    m, ri, vi, Fv, dt, vf, rf = _orbit(sp_)
    dv = Fv * dt / m
    return {"dv_only": _t(dv), "away": _t(vi - dv), "flip_vi": _t(-vi + dv), "neg": _t(-vf),
            "swap": (float(vf[1]), float(vf[0]), 0.0), "half": _t(vi + dv / 2),
            "along_v": _t(vi + sp.Matrix([0, -abs(dv[0]), 0])), "away_dv": _t(-dv), "double_dv": _t(vi + 2 * dv)}


@solver("itr.orbit_r")
def _(sp_):
    return _t(_orbit(sp_)[6])


@trapper("itr.orbit_r")
def _(sp_):
    m, ri, vi, Fv, dt, vf, rf = _orbit(sp_)
    dv = Fv * dt / m
    return {"old_v": _t(ri + vi * dt), "no_move": _t(ri), "no_y": (float(rf[0]), 0.0, 0.0), "swap": (float(rf[1]), float(rf[0]), 0.0),
            "sign_dv": _t(ri + (vi - dv) * dt), "sign_no_y": (float((ri + (vi - dv) * dt)[0]), 0.0, 0.0), "no_ri": _t(vf * dt),
            "twice": _t(ri + (vi + 2 * dv) * dt), "twice_no_y": (float((ri + (vi + 2 * dv) * dt)[0]), 0.0, 0.0)}


# ------------------------------------------------------------------ tweak: other net forces
def _carrier(sp_):
    """-> (m, r_i, v_i, F_net, {trap: wrong F}) by vector geometry."""
    form = sp_["form"]
    f = lambda x: sp.Float(float(x), 17)  # noqa: E731
    if form == "incline":
        m, k, g, L0 = f(sp_["m"]), f(sp_["k"]), f(sp_["g"]), f(sp_["L0"])
        th = sp.rad(f(sp_["theta"]))
        e = sp.Matrix([sp.cos(th), sp.sin(th)])                       # up-slope unit vector in (horizontal, vertical)
        grav = sp.Matrix([0, -m * g])
        Fg = (grav.T * e)[0]                                          # component of the weight along the slope
        blk, anc = f(sp_["xi"]) * e, f(sp_["x_att"]) * e              # positions in the plane
        to_anchor = anc - blk
        dist = sp.sqrt((to_anchor.T * to_anchor)[0])
        Fsp = k * (dist - L0) * ((to_anchor / dist).T * e)[0]        # Hooke: toward the anchor when stretched
        Fp = (grav.T * sp.Matrix([-sp.sin(th), sp.cos(th)]))[0]         # perpendicular component (the cos trap)
        net = Fg + Fsp
        V = lambda x: sp.Matrix([x, 0, 0])  # noqa: E731
        wrong = {"no_spring": V(Fg), "full_g": V(Fsp - m * g), "spring_flip": V(Fg - Fsp),
                 "cos_g": V(Fsp - m * g * sp.cos(th))}
        return m, V(f(sp_["xi"])), V(f(sp_["vx"])), V(net), wrong
    if form == "star":
        M, G = f(sp_["M"]), f(sp_["G"])
        rB = sp.Matrix([f(c) for c in sp_["rB"]])
        d = (-rB) - rB                                                # r_A - r_B
        dist = sp.sqrt((d.T * d)[0])
        mag = G * M * M / dist ** 2
        u = d / dist
        net = mag * u
        half = G * M * M / (dist / 2) ** 2
        wrong = {"half_sep": half * u, "repel": -net, "swap_unit": sp.Matrix([mag * u[1], mag * u[0], 0])}
        return M, rB, sp.Matrix([f(c) for c in sp_["vB"]]), net, wrong
    if form == "sun":
        Ms, m, G = f(sp_["Ms"]), f(sp_["m"]), f(sp_["G"])
        rS, rE = sp.Matrix([f(c) for c in sp_["rS"]]), sp.Matrix([f(c) for c in sp_["rE"]])
        d = rS - rE                                                   # from the Earth to the Sun
        dist = sp.sqrt((d.T * d)[0])
        u = d / dist
        net = G * Ms * m / dist ** 2 * u
        wrong = {"origin_r": G * Ms * m / (rE.T * rE)[0] * u, "repel": -net, "r_not_sq": G * Ms * m / dist * u}
        return m, rE, sp.Matrix([f(c) for c in sp_["vE"]]), net, wrong
    if form == "spring":
        m, k, L0, s = f(sp_["m"]), f(sp_["k"]), f(sp_["L0"]), f(sp_["s"])
        r = sp.Matrix([L0 + s, 0, 0])
        rhat = r / sp.sqrt((r.T * r)[0])
        net = -k * (sp.sqrt((r.T * r)[0]) - L0) * rhat                # Hooke, directed from the block back to the wall
        wrong = {"len_as_stretch": -k * (L0 + s) * rhat, "push": k * s * rhat, "stretch_sq": -k * s ** 2 * rhat}
        return m, r, sp.zeros(3, 1), net, wrong
    F1, F2 = sp.Matrix([f(c) for c in sp_["F1"]]), sp.Matrix([f(c) for c in sp_["F2"]])
    return (f(sp_["m"]), sp.Matrix([f(c) for c in sp_["ri"]]), sp.Matrix([f(c) for c in sp_["vi"]]), F1 + F2,
            {"first_only": F1, "second_only": F2, "diff": F1 - F2})


@solver("itr.update_force")
def _(sp_):
    m, ri, vi, F, _w = _carrier(sp_)
    vf, rf = _update(m, ri, vi, F, sp.Float(sp_["dt"], 17))
    return _t(vf if sp_["ask"] == "v" else rf)


@trapper("itr.update_force")
def _(sp_):
    m, ri, vi, F, wrong = _carrier(sp_)
    dt = sp.Float(sp_["dt"], 17)
    vf, rf = _update(m, ri, vi, F, dt)
    dv = F * dt / m
    out = {}
    if sp_["ask"] == "v":
        out.update({"dv_only": _t(dv), "sub": _t(vi - dv), "neg": _t(-vf), "swap": (float(vf[1]), float(vf[0]), float(vf[2])),
                    "no_update": _t(vi)})
        for t, W in wrong.items():
            out[t] = _t(vi + W * dt / m)
    else:
        out.update({"old_v": _t(ri + vi * dt), "no_ri": _t(vf * dt), "sub": _t(ri + (vi - dv) * dt), "dv_only": _t(ri + dv * dt),
                    "swap": (float(rf[1]), float(rf[0]), float(rf[2])), "no_move": _t(ri), "neg_x": (-float(rf[0]), float(rf[1]), float(rf[2])),
                    "neg": _t(-rf)})
        for t, W in wrong.items():
            out[t] = _t(ri + (vi + W * dt / m) * dt)
    return out
