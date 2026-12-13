"""Independent solvers for slot RKE (app/content/rke.py): the energy principle and Newton's second law solved with sympy.solve,
moments of inertia by integration / explicit sums. Symbolic answer uses Symbol("omega_i", positive=True) like the generator."""
from __future__ import annotations

import math
from functools import lru_cache

import sympy as sp

from app.content import constants

from .solver import solver, trapper

WI = sp.Symbol("omega_i", positive=True)
KI = {"sphere": sp.Rational(2, 5), "cylinder": sp.Rational(1, 2), "hoop": sp.Integer(1)}


# ---------------------------------------------------------------- rke.roll_incline
@lru_cache(maxsize=None)
def _roll_model():
    M, R, g, hf, h, w = sp.symbols("M R g h_f h w", positive=True)
    k = sp.Symbol("k", positive=True)
    I = k * M * R**2
    K = lambda om: sp.Rational(1, 2) * (I + M * R**2) * om**2                # noqa: E731   rolling: K_rot + K_trans, v = omega R
    sol = sp.solve([sp.Eq(K(WI), M * g * hf), sp.Eq(K(w), K(WI) - M * g * h)], [hf, w], dict=True)[0]
    return sol, (M, R, g, hf, h, w, k)


def _roll_w(s, kI=None, p=None):
    sol, (M, R, g, hf, h, w, k) = _roll_model()
    kI = KI[s["shape"]] if kI is None else kI
    p = sp.Rational(*s["p"]) if p is None else p
    # w depends on h and h_f: substitute h = p h_f, with h_f eliminated through K_i = M g h_f
    wexpr = sol[w].subs(h, p * sol[hf])
    return sp.simplify(wexpr.subs(k, kI))


@solver("rke.roll_incline")
def _(s):
    return sp.simplify(_roll_w(s))


@trapper("rke.roll_incline")
def _(s):
    p = sp.Rational(*s["p"])
    kI = KI[s["shape"]]
    r = 1 - p
    return {"no_root": WI * r, "square": WI * r**2, "krot_init": WI * sp.sqrt(r / (1 + 1 / kI)), "p_not_left": WI * sp.sqrt(p),
            "sq_inside": WI * sp.sqrt(1 - p**2)}


# ---------------------------------------------------------------- shared lifted / pulled models (energy principle + Newton)
@lru_cache(maxsize=None)
def _lift_model():
    """Vertical pull: Newton on the CM gives K_trans; energy principle F d = K_trans + K_rot + M g h gives K_rot."""
    F, d, h, M, g = sp.symbols("F d h M g", positive=True)
    a, v2, Kt, Kr = sp.symbols("a v2 Kt Kr", real=True)
    sol = sp.solve([sp.Eq(M * a, F - M * g), sp.Eq(v2, 2 * a * h), sp.Eq(Kt, M * v2 / 2), sp.Eq(F * d, Kt + Kr + M * g * h)], [a, v2, Kt, Kr], dict=True)[0]
    return sol[Kr], sol[Kt], (F, d, h, M, g)


def _lift(F, d, h, M, g):
    Kr, Kt, (sF, sd, sh, sM, sg) = _lift_model()
    sub = {sF: F, sd: d, sh: h, sM: M, sg: g}
    return float(Kr.subs(sub)), float(Kt.subs(sub))


@solver("rke.box_machinery")
def _(s):
    return _lift(s["F"], s["d"], s["h"], s["M"], s["g"])[0]


@trapper("rke.box_machinery")
def _(s):
    F, d, h, M, g = s["F"], s["d"], s["h"], s["M"], s["g"]
    kr, kt = _lift(F, d, h, M, g)
    return {"total_work": F * d, "mgh_only": M * g * h, "no_ktrans": F * d - M * g * h, "ktrans_as_krot": kt, "F_h": F * h}


# ---------------------------------------------------------------- rke.bm_object
@lru_cache(maxsize=None)
def _I_disk_int():
    M, R, r = sp.symbols("M R r", positive=True)
    return sp.integrate(r**2 * (M / (sp.pi * R**2)) * 2 * sp.pi * r, (r, 0, R)), M, R


@lru_cache(maxsize=None)
def _I_rod_int():
    M, L, x = sp.symbols("M L x", positive=True)
    return sp.integrate(x**2 * M / L, (x, -L / 2, L / 2)), M, L


def _Idisk(M, R):
    e, sM, sR = _I_disk_int()
    return float(e.subs({sM: M, sR: R}))


def _Irod(M, L):
    e, sM, sL = _I_rod_int()
    return float(e.subs({sM: M, sL: L}))


@lru_cache(maxsize=None)
def _horiz_model():
    """Free disk + four masses pulled tangentially on a frictionless table, solved by Newton and kinematics ONLY from d
    (the CM displacement): a = F / M_tot, d = a t^2 / 2, alpha = F R / I (torque about the CM), omega = alpha t.
    Returns omega, K_trans, K_rot, W (string end moves d + R theta) and w = R theta."""
    F, d, Mt, R, I = sp.symbols("F d M_t R I", positive=True)
    a, t, al, om, th, v = sp.symbols("a t alpha omega theta v", positive=True)
    sol = sp.solve([sp.Eq(Mt * a, F), sp.Eq(d, a * t**2 / 2), sp.Eq(I * al, F * R), sp.Eq(om, al * t), sp.Eq(th, al * t**2 / 2), sp.Eq(v, a * t)],
                   [a, t, al, om, th, v], dict=True)[0]
    Kt = Mt * sol[v] ** 2 / 2
    Kr = I * sol[om] ** 2 / 2
    return sol[om], Kt, Kr, R * sol[th], (F, d, Mt, R, I)


def _bm(s):
    """(I, K_rot, K_trans, W_surr, I_no_masses, I_one_mass)"""
    if s["obj"] == "disk4":
        om_e, Kt_e, Kr_e, w_e, (F, d, Mt, R, I_) = _horiz_model()
        Id = _Idisk(s["M"], s["R"])
        I = Id + 4 * s["m"] * s["b"] ** 2
        sub = {F: s["F"], d: s["d"], Mt: s["M"] + 4 * s["m"], R: s["R"], I_: I}
        Kr, Kt, w = float(Kr_e.subs(sub)), float(Kt_e.subs(sub)), float(w_e.subs(sub))
        # the stem's w and d must obey Newton's laws together (w = R theta from d), and the energy route must agree
        assert abs(w - s["w"]) <= 1e-6 * w, ("w and d contradict Newton's laws", w, s["w"])
        assert abs(s["F"] * s["w"] - Kr) <= 1e-6 * Kr, "energy route F w != K_rot from torque and time"
        return I, Kr, Kt, s["F"] * (s["w"] + s["d"]), Id, Id + s["m"] * s["b"] ** 2
    Mt = s["MD"] + s["ML"] + 2 * s["m"]
    Kr, Kt = _lift(s["F"], s["d"], s["h"], Mt, s["g"])
    Inb = _Idisk(s["MD"], s["R"]) + _Irod(s["ML"], s["L"])
    I = Inb + 2 * s["m"] * (s["L"] / 2) ** 2
    return I, Kr, Kt, s["F"] * s["d"], Inb, None


def _om(K, I):
    w = sp.Symbol("w", positive=True)
    return float(sp.solve(sp.Eq(sp.Rational(1, 2) * I * w**2, K), w)[0])


@solver("rke.bm_object")
def _(s):
    I, Kr, *_r = _bm(s)
    return _om(Kr, I)


@trapper("rke.bm_object")
def _(s):
    I, Kr, Kt, Wt, I_no, I_one = _bm(s)
    if s["obj"] == "disk4":
        M, R, m, b = s["M"], s["R"], s["m"], s["b"]
        return {"total_work": _om(Wt, I), "k_trans_as_rot": _om(Kt, I), "no_point_masses": _om(Kr, I_no), "one_mass": _om(Kr, I_one),
                "no_two": math.sqrt(Kr / I), "I_hoop": _om(Kr, M * R * R + 4 * m * b * b)}
    Mt = s["MD"] + s["ML"] + 2 * s["m"]
    return {"total_work": _om(Wt, I), "no_potential": _om(Wt - Kt, I), "no_ktrans": _om(Wt - Mt * s["g"] * s["h"], I),
            "no_point_masses": _om(Kr, I_no), "no_two": math.sqrt(Kr / I)}


# ---------------------------------------------------------------- rke.yoyo
@lru_cache(maxsize=None)
def _held_model():
    M, g, dy, I, w0, w = sp.symbols("M g dy I w0 w", positive=True)
    F, Kr = sp.symbols("F Kr", real=True)
    sol = sp.solve([sp.Eq(F, M * g),                                     # center of mass at rest
                    sp.Eq(F * dy, Kr),                                   # W_surr at the string's end = Delta K_rot (CM does not move)
                    sp.Eq(sp.Rational(1, 2) * I * w**2, sp.Rational(1, 2) * I * w0**2 + Kr)], [F, Kr, w], dict=True)
    wsol = [x[w] for x in sol if x[w].is_positive is not False][0]
    return wsol, (M, g, dy, I, w0)


@lru_cache(maxsize=None)
def _drop_model():
    M, g, h, R, v, w = sp.symbols("M g h R v w", positive=True)
    sol = sp.solve([sp.Eq(M * g * h, sp.Rational(1, 2) * M * v**2 + sp.Rational(1, 2) * (sp.Rational(1, 2) * M * R**2) * w**2), sp.Eq(v, w * R)], [v, w], dict=True)[0]
    return sol[w], (M, g, h, R)


@solver("rke.yoyo")
def _(s):
    if s["mode"] == "held":
        e, (M, g, dy, I, w0) = _held_model()
        return float(e.subs({M: s["M"], g: s["g"], dy: s["dy"], I: s["I"], w0: s["w0"]}))
    e, (M, g, h, R) = _drop_model()
    return float(e.subs({M: s["M"], g: s["g"], h: s["h"], R: s["R"]}))


@trapper("rke.yoyo")
def _(s):
    g, M = s["g"], s["M"]
    if s["mode"] == "held":
        I, w0, dy = s["I"], s["w0"], s["dy"]
        e, (sM, sg, sdy, sI, sw0) = _held_model()
        base = float(e.subs({sM: M, sg: g, sdy: dy, sI: I, sw0: 0.0}))               # w0 = 0: forgot the initial speed
        sub = 2 * M * g * dy / I - w0 * w0
        return {"forgot_w0": base, "gravity_work": w0, "w0_sub": math.sqrt(sub) if sub > 0 else float("nan"),
                "no_two": math.sqrt(w0 * w0 + M * g * dy / I), "lin_add": base + w0}
    R, h = s["R"], s["h"]
    w = sp.Symbol("w", positive=True)
    def solve_w(eq):
        return float(sp.solve(eq, w)[0])
    return {"rot_only": solve_w(sp.Eq(M * g * h, sp.Rational(1, 2) * (sp.Rational(1, 2) * M * R**2) * w**2)),
            "free_fall": solve_w(sp.Eq(M * g * h, sp.Rational(1, 2) * M * (w * R) ** 2)),
            "hoop": solve_w(sp.Eq(M * g * h, sp.Rational(1, 2) * M * (w * R) ** 2 + sp.Rational(1, 2) * (M * R**2) * w**2)),
            "ktrans_full": solve_w(sp.Eq(M * g * h, M * (w * R) ** 2 + sp.Rational(1, 2) * (sp.Rational(1, 2) * M * R**2) * w**2))}


# ---------------------------------------------------------------- rke.roll_down: energy equation with I from the shape, v = omega R
@solver("rke.roll_down")
def _(s):
    return _roll_down(s)


def _roll_down(s, kI=None, trig=sp.sin, height=None, trans=1, rot=1, two=2):
    M, R, d, g = (sp.nsimplify(s[k]) for k in ("M", "R", "d", "g"))
    th = sp.rad(sp.nsimplify(s["th"]))
    kI = KI[s["shape"]] if kI is None else kI
    v = sp.Symbol("v", positive=True)
    h = d * trig(th) if height is None else height
    I = kI * M * R**2
    eq = sp.Eq(M * g * h, trans * M * v**2 / two + rot * I * (v / R) ** 2 / two)
    return float(sp.solve(eq, v)[0])


@trapper("rke.roll_down")
def _(s):
    other = {"sphere": sp.Rational(1, 2), "cylinder": sp.Rational(2, 5), "hoop": sp.Rational(1, 2)}[s["shape"]]
    key = _roll_down(s)
    return {"no_rot": _roll_down(s, rot=0), "cos": _roll_down(s, trig=sp.cos), "d_as_h": _roll_down(s, height=sp.nsimplify(s["d"])),
            "rot_only": _roll_down(s, trans=0), "wrong_I": _roll_down(s, kI=other), "no_two": key / math.sqrt(2),             # (1/2) dropped on both sides of M g h = K
            "no_sqrt": key ** 2}
