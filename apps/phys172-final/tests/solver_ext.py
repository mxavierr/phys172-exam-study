"""Independent solvers for slot EXT (app/content/ext.py), re-derived from meta["spec"] alone and by another route than
the generators' closed forms: kinematics (v^2 = 2 a s with a = F/m) for kinetic energy, and sympy.solve on the
energy-principle equation for the internal energy. Constants come from the shared data module only."""
from __future__ import annotations

from functools import lru_cache

import sympy as sp

from app.content import constants

from .solver import solver, trapper


# ---------------------------------------------------------------- shared symbolic pieces (solved once)
@lru_cache(maxsize=None)
def _push_model():
    m, F, d, dr, a, v, K, E = sp.symbols("m F d dr a v K E", positive=True)
    # translational KE by Newton's 2nd law + constant-acceleration kinematics over the CM displacement (m cancels)
    v2 = sp.Symbol("v2", positive=True)
    kin = sp.solve([sp.Eq(a, F / m), sp.Eq(v2, 2 * a * dr), sp.Eq(K, m * v2 / 2)], [a, v2, K], dict=True)[0]
    Kexpr = sp.simplify(kin[K])
    # real-system energy principle: W_surr (point of application moves d) = dK_trans + dE_int
    Eexpr = sp.solve(sp.Eq(F * d, Kexpr + E), E)[0]
    return Kexpr, Eexpr, (F, d, dr)


def _k(F, dr):
    Kx, _, (sF, sd, sdr) = _push_model()
    return float(Kx.subs({sF: F, sdr: dr}))


def _eint(F, d, dr):
    _, Ex, (sF, sd, sdr) = _push_model()
    return float(Ex.subs({sF: F, sd: d, sdr: dr}))


@solver("ext.jello_k")
def _(sp_):
    return _k(sp_["F"], sp_["dr"])


@trapper("ext.jello_k")
def _(sp_):
    F, d, dr = sp_["F"], sp_["d"], sp_["dr"]
    return {"d_for_dr": _k(F, d),                      # CM displacement replaced by the hand's
            "eint_as_k": _eint(F, d, dr),
            "sum": _k(F, d + dr),
            "half_d": _k(F, d) / 2,
            "half_diff": _eint(F, d, dr) / 2,
            "avg_disp": _k(F, (d + dr) / 2),
            "half_k": _k(F, dr) / 2}


@solver("ext.jello_eint")
def _(sp_):
    return _eint(sp_["F"], sp_["d"], sp_["dr"])


@trapper("ext.jello_eint")
def _(sp_):
    F, d, dr = sp_["F"], sp_["d"], sp_["dr"]
    return {"w_total": _eint(F, d, 0.0),                    # dr -> 0: nothing subtracted
            "k_as_eint": _k(F, dr),
            "sum": _eint(F, d, -dr),                    # sign of the K term flipped
            "half_w": _eint(F, d, 0.0) / 2,
            "order": _k(F, dr) - _eint(F, d, 0.0),
            "half_eint": _eint(F, d, dr) / 2,
            "half_k": _k(F, dr) / 2}


# ---------------------------------------------------------------- dropped Jello
@lru_cache(maxsize=None)
def _drop_model():
    M, g, h, d, b, v2, K, dE, dU = sp.symbols("M g h d b v2 K dE dU", real=True)
    # free fall for the CM distance d, then K = M v^2 / 2
    K_sol = sp.solve([sp.Eq(v2, 2 * g * d), sp.Eq(K, M * v2 / 2)], [v2, K], dict=True)[0][K]
    # energy principle, W_surr = 0 (table's contact point is at rest), K = 0 at both ends: 0 = dU + dE_int
    sol = sp.solve([sp.Eq(dU, M * g * (b - h)), sp.Eq(0 + dU + dE, 0)], [dU, dE], dict=True)[0]
    return K_sol, sol[dE], (M, g, h, d, b)


def _dk(M, g, d):
    Ks, _, (sM, sg, sh, sd, sb) = _drop_model()
    return float(Ks.subs({sM: M, sg: g, sd: d}))


def _de(M, g, h, b):
    _, Es, (sM, sg, sh, sd, sb) = _drop_model()
    return float(Es.subs({sM: M, sg: g, sh: h, sb: b}))


@solver("ext.jello_drop")
def _(sp_):
    assert sp_["g"] in constants.G_SURFACE
    return _dk(sp_["M"], sp_["g"], sp_["d"]) if sp_["ask"] == "K" else _de(sp_["M"], sp_["g"], sp_["h"], sp_["b"])


@trapper("ext.jello_drop")
def _(sp_):
    M, g, h, d, b = sp_["M"], sp_["g"], sp_["h"], sp_["d"], sp_["b"]
    if sp_["ask"] == "K":
        return {"h_for_d": _dk(M, g, h), "eint_as_k": _de(M, g, h, b), "h_minus_d": _dk(M, g, h - d),
                "b_only": _dk(M, g, b), "half": _dk(M, g, d) / 2}
    return {"k_as_eint": _dk(M, g, d), "h_full": _de(M, g, h, 0.0), "b_only": _de(M, g, b, 0.0),
            "h_minus_d": _de(M, g, h - d, 0.0), "sign": -_de(M, g, h, b)}


# ================================================================== two blocks and a spring (PF 15-16)
@lru_cache(maxsize=None)
def _two_model():
    """Equal masses m. Newton + kinematics for the CM (the spring force is internal), then the energy principle."""
    m, F, a, v2, K, E, W, xr, xl = sp.symbols("m F a v2 K E W xr xl", positive=True)
    dcm, dxp = sp.symbols("dcm dxp", positive=True)
    kin = sp.solve([sp.Eq(2 * m * a, F), sp.Eq(v2, 2 * a * dcm), sp.Eq(K, 2 * m * v2 / 2)], [a, v2, K], dict=True)[0]
    Kx = sp.simplify(kin[K])
    Ex = sp.solve(sp.Eq(F * dxp, Kx + E), E)[0]
    return Kx, Ex, (F, dcm, dxp)


def _two(sp_):
    F = sp_["F"]
    dcm = ((sp_["xl_f"] + sp_["xr_f"]) - (sp_["xl_i"] + sp_["xr_i"])) / 2          # CM of identical masses from positions
    dxp = sp_["xr_f"] - sp_["xr_i"]
    return F, dcm, dxp, sp_["xl_f"] - sp_["xl_i"]


def _two_k(F, dcm):
    Kx, _, (sF, sdcm, sdxp) = _two_model()
    return float(Kx.subs({sF: F, sdcm: dcm}))


def _two_e(F, dcm, dxp):
    _, Ex, (sF, sdcm, sdxp) = _two_model()
    return float(Ex.subs({sF: F, sdcm: dcm, sdxp: dxp}))


@solver("ext.twomass_k")
def _(sp_):
    F, dcm, dxp, dl = _two(sp_)
    return _two_k(F, dcm)


@trapper("ext.twomass_k")
def _(sp_):
    F, dcm, dxp, dl = _two(sp_)
    return {"pulled_dx": _two_k(F, dxp), "eint_as_k": _two_e(F, dcm, dxp), "sum": _two_k(F, dcm) + F * dxp,
            "left_dx": _two_k(F, dl), "half_w": _two_k(F, dxp) / 2, "half_cm": _two_k(F, dcm) / 2,
            "pos": F * sp_["xr_f"], "pos_sep": F * (sp_["xr_f"] - sp_["xl_i"]), "w_dbl": 2 * _two_k(F, dxp)}


@solver("ext.twomass_eint")
def _(sp_):
    F, dcm, dxp, dl = _two(sp_)
    return _two_e(F, dcm, dxp)


@trapper("ext.twomass_eint")
def _(sp_):
    F, dcm, dxp, dl = _two(sp_)
    return {"w_total": _two_e(F, 0.0, dxp), "k_as_eint": _two_k(F, dcm), "sum": _two_e(F, -dcm, dxp),
            "half_w": _two_e(F, 0.0, dxp) / 2, "half_k": _two_k(F, dcm) / 2,
            "half_eint": _two_e(F, dcm, dxp) / 2, "left_dx": _two_k(F, dl),
            "pos": F * sp_["xr_f"], "w_dbl": 2 * _two_e(F, 0.0, dxp)}


# ---------------------------------------------------------------- symbolic string / chain
def _sym(name):
    return sp.Symbol(name, positive=True)


@lru_cache(maxsize=None)
def _box_model(fn, dn, wn):
    F, d, w, m, a, v2, K, W, E = _sym(fn), _sym(dn), _sym(wn), *sp.symbols("m a v2 K W E", positive=True)
    # box: Newton + kinematics over its CM displacement w; the hand's string end moves d + w
    sol = sp.solve([sp.Eq(m * a, F), sp.Eq(v2, 2 * a * w), sp.Eq(K, m * v2 / 2), sp.Eq(W, F * (d + w)), sp.Eq(W, K + E)],
                   [a, v2, K, W, E], dict=True)[0]
    return sol, K, E, (F, d, w)


@solver("ext.string_box")
def _(sp_):
    sol, K, E, _s = _box_model(sp_["F"], sp_["d"], sp_["w"])
    return sp.simplify(sol[E])


@trapper("ext.string_box")
def _(sp_):
    sol, K, E, (F, d, w) = _box_model(sp_["F"], sp_["d"], sp_["w"])
    Kx, Ex = sol[K], sol[E]
    W = F * (d + w)
    return {"w_total": W, "k_as_eint": Kx, "sign": F * (d - w), "half_w": W / 2, "order": F * w - F * d}


@lru_cache(maxsize=None)
def _chain_model(fn, ln, dn):
    F, L, d, m, a, v2, K, E, xcm = _sym(fn), _sym(ln), _sym(dn), *sp.symbols("m a v2 K E xcm", positive=True)
    # coil at the origin; at the end the chain is straight, its near end at d, far end at d - L, so x_cm = d - L/2
    sol = sp.solve([sp.Eq(xcm, (d + (d - L)) / 2), sp.Eq(m * a, F), sp.Eq(v2, 2 * a * xcm), sp.Eq(K, m * v2 / 2),
                    sp.Eq(F * d, K + E)], [xcm, a, v2, K, E], dict=True)[0]
    return sol, K, E, (F, L, d)


@solver("ext.chain_pull")
def _(sp_):
    sol, K, E, _s = _chain_model(sp_["F"], sp_["L"], sp_["d"])
    return sp.simplify(sol[E])


@trapper("ext.chain_pull")
def _(sp_):
    sol, K, E, (F, L, d) = _chain_model(sp_["F"], sp_["L"], sp_["d"])
    return {"w_total": F * d, "plus_L": F * (d + L), "cm_L": F * (d - L), "k_as_eint": sol[K], "all_k": sp.Integer(0)}


# ---------------------------------------------------------------- box lifted by a string
@lru_cache(maxsize=None)
def _lift_model():
    F, M, g, h, d, u, xh, a, v2, K, U, E = sp.symbols("F M g h d u xh a v2 K U E", positive=True)
    # u = string length unwound from the box, xh = hand displacement; string constraint: xh = u + h (box rise)
    sol = sp.solve([sp.Eq(xh, u + h), sp.Eq(M * a, F - M * g), sp.Eq(v2, 2 * a * h), sp.Eq(K, M * v2 / 2),
                    sp.Eq(U, M * g * h), sp.Eq(F * xh, K + U + E)], [xh, a, v2, K, U, E], dict=True)[0]
    return sol, (F, M, g, h, u), (K, U, E, xh)


def _lift(sp_, what="E"):
    assert sp_["g"] in constants.G_SURFACE
    sol, (F, M, g, h, u), (K, U, E, xh) = _lift_model()
    # "hand": d is the hand's displacement, so the unwound length is d - h; "unwound": d is the unwound length
    unw = sp_["d"] - sp_["h"] if sp_.get("mode", "hand") == "hand" else sp_["d"]
    vals = {F: sp_["F"], M: sp_["M"], g: sp_["g"], h: sp_["h"], u: unw}
    return float(sol[{"K": K, "U": U, "E": E, "X": xh}[what]].subs(vals))


@solver("ext.string_lift")
def _(sp_):
    return _lift(sp_)


@trapper("ext.string_lift")
def _(sp_):
    F, d, h = sp_["F"], sp_["d"], sp_["h"]
    dk, u, hand = _lift(sp_, "K"), _lift(sp_, "U"), _lift(sp_, "X")
    return {"w_total": F * hand, "f_h": F * h, "d_as_hand": F * (d - h), "weight": sp_["M"] * sp_["g"] * hand, "no_mgh": F * hand - dk, "no_dk": F * hand - u,
            "k_as_eint": dk}


# ---------------------------------------------------------------- ext.twomass_vertical: both energy principles as sympy equations
def _vert(sp_):
    m, F, g = (sp.nsimplify(sp_[k]) for k in ("m", "F", "g"))
    yb = (sp.nsimplify(sp_["yb_i"]), sp.nsimplify(sp_["yb_f"]))
    yt = (sp.nsimplify(sp_["yt_i"]), sp.nsimplify(sp_["yt_f"]))
    K, E = sp.symbols("K E", real=True)
    ycm = lambda i: (m * yb[i] + m * yt[i]) / (2 * m)      # noqa: E731
    dcm = ycm(1) - ycm(0)
    Kv = sp.solve(sp.Eq(K, (F - 2 * m * g) * dcm), K)[0]                               # point particle
    W_surr = F * (yt[1] - yt[0]) - m * g * (yb[1] - yb[0]) - m * g * (yt[1] - yt[0])     # each force times its own displacement
    Ev = sp.solve(sp.Eq(Kv + E, W_surr), E)[0]
    return float(Kv), float(Ev), float(dcm), float(yt[1] - yt[0])


@solver("ext.twomass_vertical")
def _(sp_):
    K, E, _, _ = _vert(sp_)
    return K if sp_["ask"] == "k" else E


@trapper("ext.twomass_vertical")
def _(sp_):
    K, E, dcm, dtop = _vert(sp_)
    m, F, g = sp_["m"], sp_["F"], sp_["g"]
    W = 2 * m * g
    if sp_["ask"] == "k":
        return {"no_grav": F * dcm, "pulled_dx": F * dtop - W * dcm, "one_weight": (F - m * g) * dcm, "eint_as_k": E,
                "grav_sign": (F + W) * dcm, "all_top": (F - W) * dtop}
    return {"no_dK": F * dtop - W * dcm, "k_as_eint": K, "fdcm_only": F * dtop - W * dcm - F * dcm, "w_total": F * dtop,
            "grav_twice": E - W * (dtop - dcm), "grav_top": F * dtop - W * dtop - K}
