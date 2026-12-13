"""Independent solvers for slot TRQ (app/content/trq.py), re-derived from meta["spec"] alone and by other routes than the
generators' closed forms: explicit r x F with sympy vectors, moments of inertia by integration, sympy.solve on Newton + torque
equations, and for the pulley equation sets a brute-force solve of every 3-subset of the six candidate equations.
Symbolic answers use Symbol(name, positive=True) with the same names as the generator."""
from __future__ import annotations

import itertools
from functools import lru_cache

import math

import sympy as sp

from app.content import constants

from .solver import solver, trapper

F1s, F2s, Ms, Rs, TH = (sp.Symbol(n, positive=True) for n in ("F_1", "F_2", "M", "R", "theta"))


# ---------------------------------------------------------------- moments of inertia by integration
@lru_cache(maxsize=None)
def _I_disk():
    M, R, r = sp.symbols("M R r", positive=True)
    return sp.simplify(sp.integrate(r**2 * (M / (sp.pi * R**2)) * 2 * sp.pi * r, (r, 0, R))), M, R


@lru_cache(maxsize=None)
def _I_rod_about_cm():
    M, L, x = sp.symbols("M L x", positive=True)
    return sp.simplify(sp.integrate(x**2 * M / L, (x, -L / 2, L / 2))), M, L


@lru_cache(maxsize=None)
def _I_rod_about_end():
    M, L, x = sp.symbols("M L x", positive=True)
    return sp.simplify(sp.integrate(x**2 * M / L, (x, 0, L))), M, L


@lru_cache(maxsize=None)
def _I_sphere():
    M, R, r, ph, th = sp.symbols("M R r ph th", positive=True)
    rho = 3 * M / (4 * sp.pi * R**3)
    return sp.simplify(sp.integrate(rho * (r * sp.sin(th))**2 * r**2 * sp.sin(th), (ph, 0, 2 * sp.pi), (th, 0, sp.pi), (r, 0, R))), M, R


def _Idisk(M, R):
    e, sM, sR = _I_disk()
    return float(e.subs({sM: M, sR: R}))


def _Irod_cm(M, L):
    e, sM, sL = _I_rod_about_cm()
    return float(e.subs({sM: M, sL: L}))


def _Irod_end(M, L):
    e, sM, sL = _I_rod_about_end()
    return float(e.subs({sM: M, sL: L}))


def _Isphere(M, R):
    e, sM, sR = _I_sphere()
    return float(e.subs({sM: M, sR: R}))


def _cross_z(r, F) -> float:
    return float(sp.Matrix(r).cross(sp.Matrix(F))[2])


# ---------------------------------------------------------------- trq.disk_pull
def _pull_omega(R, M, F, dt, I=None, arm=None, with_dt=True):
    I = _Idisk(M, R) if I is None else I
    arm = R if arm is None else arm
    tau = _cross_z((arm, 0, 0), (0, F, 0))                         # tangent force at r = arm
    alpha = tau / I
    return alpha * dt if with_dt else alpha


@solver("trq.disk_pull")
def _(s):
    return _pull_omega(s["R"], s["M"], s["F"], s["dt"])


@trapper("trq.disk_pull")
def _(s):
    R, M, F, dt = s["R"], s["M"], s["F"], s["dt"]
    key = _pull_omega(R, M, F, dt)
    return {"hoop": _pull_omega(R, M, F, dt, I=M * R * R), "no_lever": F * dt / _Idisk(M, R),
            "alpha_only": _pull_omega(R, M, F, dt, with_dt=False), "angle": 0.5 * _pull_omega(R, M, F, dt, with_dt=False) * dt**2,
            "diameter": _pull_omega(R, M, F, dt, arm=2 * R), "sphere": _pull_omega(R, M, F, dt, I=0.4 * M * R * R),
            "third": _pull_omega(R, M, F, dt, I=M * R * R / 3)}


# ---------------------------------------------------------------- trq.two_forces (symbolic)
def _tf_value(s, **kw):
    n, d = s["f"]
    f = sp.Rational(n, d)
    phi = sp.rad(s["phi"])
    q = sp.Symbol("q", positive=True)
    I = sp.integrate(q**2 * (Ms / (sp.pi * Rs**2)) * 2 * sp.pi * q, (q, 0, Rs))     # disk about its center, by integration
    tau1 = sp.Matrix([0, s["h"] * f * Rs, 0]).cross(sp.Matrix([s["d1"] * F1s, 0, 0]))[2]
    P = sp.Matrix([Rs * sp.cos(-phi), Rs * sp.sin(-phi), 0])
    tau2 = sp.simplify(P.cross(F2s * s["s2"] * sp.Matrix([-sp.sin(-phi), sp.cos(-phi), 0]))[2])
    s1 = sp.sign(tau1 / (F1s * Rs))                         # +1 CCW
    s2 = sp.sign(tau2 / (F2s * Rs))
    return I, tau1, tau2, s1, s2, f


@solver("trq.two_forces")
def _(s):
    I, tau1, tau2, s1, s2, f = _tf_value(s)
    return sp.simplify((tau1 + tau2) / I)


@trapper("trq.two_forces")
def _(s):
    I, tau1, tau2, s1, s2, f = _tf_value(s)
    mr = Ms * Rs
    return {"same_sense_armR": 2 * s1 * (F1s + F2s) / mr,
            "arm_R": 2 * (s1 * F1s + s2 * F2s) / mr,
            "sin_factor": 2 * (s1 * f * F1s + s2 * F2s * sp.sin(TH)) / mr,
            "sign_F2": 2 * (s1 * f * F1s - s2 * F2s) / mr,
            "same_sense": 2 * s1 * (f * F1s + F2s) / mr,
            "hoop_I": (s1 * f * F1s + s2 * F2s) / mr,
            "F1_no_torque": 2 * s2 * F2s / mr}


# ---------------------------------------------------------------- trq.pulley_eqs: brute-force the equation sets
T1, T2, A = sp.symbols("T1 T2 A", real=True)
NUM = {"m1": 2, "m2": 5, "M": 3, "g": 10, "R": sp.Rational(1, 2)}


def _masses(s):
    m1, m2 = (5, 2) if (s["layout"] == "atwood" and s["heavy"] == 1) else (2, 5)
    if s["layout"] == "table":
        m1, m2 = 2, 5
    return m1, m2


def _true_solution(s):
    m1, m2 = _masses(s)
    M, g, R = NUM["M"], NUM["g"], NUM["R"]
    # angular momentum of the whole system about the axle: net external torque = (total moment of inertia) * alpha, a = alpha R
    I_p = sp.Rational(1, 2) * M * R**2
    if s["layout"] == "table":
        tau = m2 * g * R
    else:
        tau = abs(m2 - m1) * g * R
    a = sp.nsimplify(tau / (m1 * R**2 + m2 * R**2 + I_p) * R)
    if s["layout"] == "table":
        t1, t2 = m1 * a, m2 * (g - a)
    elif s["heavy"] == 1:
        t1, t2 = m1 * (g - a), m2 * (g + a)
    else:
        t1, t2 = m1 * (g + a), m2 * (g - a)
    return {A: a, T1: t1, T2: t2}


def _equations(s):
    """Every candidate equation, built from the physics of each role (independent of the generator's strings)."""
    m1, m2 = _masses(s)
    M, g, R = NUM["M"], NUM["g"], NUM["R"]
    lay, heavy = s["layout"], s["heavy"]
    down1 = lay == "atwood" and heavy == 1
    e = {}
    # block equations: sum of forces along the motion = m a, 'up' tension positive for a hanging block
    if lay == "atwood":
        e["b1c"] = sp.Eq((m1 * g - T1) if down1 else (T1 - m1 * g), m1 * A)
        e["b2c"] = sp.Eq((T2 - m2 * g) if down1 else (m2 * g - T2), m2 * A)
        e["b1w"] = sp.Eq(T1 if s["b1w"] == "nograv" else (m1 * g + T1), m1 * A)
        e["b2w"] = sp.Eq(T2 if s["b2w"] == "nograv" else (T2 + m2 * g), m2 * A)
    else:
        e["b1c"] = sp.Eq(T1, m1 * A)
        e["b1w"] = sp.Eq(T1 - m1 * g, m1 * A)
        e["b2c"] = sp.Eq(m2 * g - T2, m2 * A)
        e["b2w"] = sp.Eq(T2 if s["b2w"] == "nograv" else (T2 + m2 * g), m2 * A)
    # pulley: tau_z = (T1 - T2) R = I alpha_z, alpha_z = +/- A/R with the sign of the rotation sense
    I_p = sp.Rational(1, 2) * M * R**2
    sense = +1 if down1 else -1
    e["pc"] = sp.Eq((T1 - T2) * R, sense * I_p * A / R)
    if s["pw"] == "ma":
        e["pw"] = sp.Eq((T1 - T2) if down1 else (T2 - T1), M * A)
    else:
        e["pw"] = sp.Eq((T1 if down1 else T2) * R, I_p * A / R)
    return e


def _solves(s, roles) -> bool:
    eqs = _equations(s)
    sol = sp.solve([eqs[r] for r in roles], [T1, T2, A], dict=True)
    return bool(sol) and all(sp.simplify(sol[0].get(k, sp.nan) - v) == 0 for k, v in _true_solution(s).items())


def _set_str(s, roles) -> str:
    num = {r: i + 1 for i, r in enumerate(s["order"])}
    return ", ".join(str(n) for n in sorted(num[r] for r in roles))


@lru_cache(maxsize=None)
def _good_roles(key):
    s = dict(key)
    s["order"] = tuple(s["order"])
    s["pick"] = tuple(s["pick"])
    good = [c for c in itertools.combinations(["b1c", "b1w", "pw", "pc", "b2c", "b2w"], 3) if _solves(s, c)]
    return good


def _freeze(s):
    return tuple(sorted((k, tuple(v) if isinstance(v, list) else v) for k, v in s.items()))


@solver("trq.pulley_eqs")
def _(s):
    good = _good_roles(_freeze(s))
    assert len(good) == 1, good
    return _set_str(s, good[0])


@trapper("trq.pulley_eqs")
def _(s):
    sets = {"no_grav": ("b1w", "pc", "b2w"), "no_pulley": ("b1w", "b2c", "b2w"), "pulley_block_nograv": ("b1w", "pw", "b2w"),
            "pulley_block": ("b1c", "pw", "b2c"), "block1_wrong": ("b1w", "pc", "b2c"), "block2_wrong": ("b1c", "pc", "b2w")}
    out = {}
    for k, roles in sets.items():
        assert not _solves(s, roles), (k, "set unexpectedly right")
        out[k] = _set_str(s, roles)
    return out


# ---------------------------------------------------------------- trq.disk_pull_obj
def _obj_I(s):
    if s["obj"] == "stick":
        return _Irod_cm(s["M"], s["L"])
    return _Isphere(s["M"], s["R"]) if s["obj"] == "sphere" else s["M"] * s["R"] ** 2


def _obj_arm(s):
    return s["L"] / 2 if s["obj"] == "stick" else s["R"]


def _obj_omega(s, I=None, arm=None, with_dt=True, no_arm=False):
    I = _obj_I(s) if I is None else I
    arm = _obj_arm(s) if arm is None else arm
    tau = s["F"] if no_arm else _cross_z((arm, 0, 0), (0, s["F"], 0))
    return tau / I * (s["dt"] if with_dt else 1)


@solver("trq.disk_pull_obj")
def _(s):
    return _obj_omega(s)


@trapper("trq.disk_pull_obj")
def _(s):
    out = {"alpha_only": _obj_omega(s, with_dt=False), "no_lever": _obj_omega(s, no_arm=True),
           "angle": 0.5 * _obj_omega(s, with_dt=False) * s["dt"] ** 2}
    if s["obj"] == "stick":
        L, M = s["L"], s["M"]
        out.update({"lever_L": _obj_omega(s, arm=L), "I_end": _obj_omega(s, I=_Irod_end(M, L)), "I_disk": _obj_omega(s, I=0.5 * M * L * L)})
    else:
        M, R = s["M"], s["R"]
        out.update({"I_disk": _obj_omega(s, I=_Idisk(M, R)), "I_sphere": _obj_omega(s, I=_Isphere(M, R)), "I_hoop": _obj_omega(s, I=M * R * R)})
    return out


# ---------------------------------------------------------------- trq.disk_pull_offset
@solver("trq.disk_pull_offset")
def _(s):
    R, M, F, dt = s["R"], s["M"], s["F"], s["dt"]
    I = _Idisk(M, R)
    if s["mode"] == "spool":
        tau = _cross_z((s["r"], 0, 0), (0, F, 0))
    else:
        th = sp.rad(s["theta"])                                      # force at angle theta from the outward radius at P = (R, 0)
        tau = _cross_z((R, 0, 0), (F * sp.cos(th), -F * sp.sin(th), 0))   # clockwise: magnitude R F sin(theta)
        tau = -tau
    return tau / I * dt


@trapper("trq.disk_pull_offset")
def _(s):
    R, M, F, dt = s["R"], s["M"], s["F"], s["dt"]
    I = _Idisk(M, R)
    if s["mode"] == "spool":
        r = s["r"]
        return {"arm_R": F * R / I * dt, "I_r": F * r / _Idisk(M, r) * dt, "alpha_only": F * r / I, "no_lever": F * dt / I, "hoop": F * r / (M * R * R) * dt}
    th = float(sp.rad(s["theta"]))
    sn, cs = float(sp.sin(th)), float(sp.cos(th))
    return {"ignore_angle": F * R / I * dt, "cos_arm": F * R * cs / I * dt, "alpha_only": F * R * sn / I, "hoop": F * R * sn / (M * R * R) * dt, "no_lever": F * sn / I * dt}


# ---------------------------------------------------------------- trq.two_forces_rod
def _rod(s, I_cm=False, gravity=True, cos=False, sign2=1, g_arm=0.5):
    M, L, g = s["M"], s["L"], s["g"]
    t1, t2 = sp.rad(s["th1"]), sp.rad(s["th2"])
    f = sp.cos if cos else sp.sin
    # components: F = F (c cos th, s sin th); torque = r x F
    F1v = (s["F1"] * s["c1"] * sp.cos(t1), s["F1"] * s["s1"] * sp.sin(t1), 0)
    F2v = (s["F2"] * s["c2"] * sp.cos(t2), s["F2"] * s["s2"] * sp.sin(t2), 0)
    if cos:                                                          # trap: cos for the perpendicular part
        F1v = (F1v[0], s["s1"] * s["F1"] * sp.cos(t1), 0)
        F2v = (F2v[0], s["s2"] * s["F2"] * sp.cos(t2), 0)
    F2v = (F2v[0], sign2 * F2v[1], 0)
    tau = _cross_z((L, 0, 0), F1v) + _cross_z((s["d"], 0, 0), F2v)
    if gravity:
        tau += _cross_z((g_arm * L, 0, 0), (0, -M * g, 0))
    I = _Irod_cm(M, L) if I_cm else _Irod_end(M, L)                  # integral about the pivot at the end
    return (0.0, 0.0, float(tau / I))


@solver("trq.two_forces_rod")
def _(s):
    return _rod(s)


@trapper("trq.two_forces_rod")
def _(s):
    return {"I_cm": _rod(s, I_cm=True), "no_gravity": _rod(s, gravity=False), "cos_for_sin": _rod(s, cos=True), "sign_F2": _rod(s, sign2=-1),
            "g_arm": _rod(s, g_arm=1.0)}


# ---------------------------------------------------------------- trq.pulley_accel (table or ramp; a, T1, T2 or alpha)
@lru_cache(maxsize=None)
def _pa_model():
    m1, m2, M, R, mu, g, sn, cs = sp.symbols("m1 m2 M R mu g sn cs", real=True)
    a, t1, t2, al = sp.symbols("a t1 t2 alpha", real=True)
    eqs = [sp.Eq(t1 - m1 * g * sn - mu * m1 * g * cs, m1 * a),       # block 1 along its surface (sn = 0, cs = 1 on the table)
           sp.Eq(m2 * g - t2, m2 * a),                               # hanging block
           sp.Eq((t2 - t1) * R, sp.Rational(1, 2) * M * R**2 * al),  # pulley: net torque = I alpha
           sp.Eq(a, al * R)]                                         # rope does not slip
    sol = sp.solve(eqs, [a, t1, t2, al], dict=True)[0]
    return sol, (m1, m2, M, R, mu, g, sn, cs), (a, t1, t2, al)


def _pa(s, mu=None, M=None, ask=None, sin_on=True, cos_on=True):
    sol, (m1, m2, Mm, R, mu_, g, sn, cs), (a, t1, t2, al) = _pa_model()
    th = sp.rad(sp.nsimplify(s.get("th", 0)))
    val = {m1: s["m1"], m2: s["m2"], Mm: s["M"] if M is None else M, R: s["R"], mu_: s["muk"] if mu is None else mu, g: s["g"],
           sn: sp.sin(th) if sin_on else 0, cs: sp.cos(th) if cos_on else 1}
    ask = s.get("ask", "a") if ask is None else ask
    return float(sol[{"a": a, "T1": t1, "T2": t2, "alpha": al}[ask]].subs(val))


@solver("trq.pulley_accel")
def _(s):
    return _pa(s)


@trapper("trq.pulley_accel")
def _(s):
    m1, m2, M, g, R = s["m1"], s["m2"], s["M"], s["g"], s["R"]
    ask = s.get("ask", "a")
    th = math.radians(s.get("th", 0.0))
    out = {"T_equal": _pa(s, M=0.0), "no_friction": _pa(s, mu=0.0), "mu_static": _pa(s, mu=s["mus"]), "pulley_block": _pa(s, M=2 * M),
           "no_sin": _pa(s, sin_on=False), "no_cos": _pa(s, cos_on=False)}
    a = _pa(s, ask="a")
    if ask == "a":
        out["fric_hanging"] = m2 * (1 - s["muk"]) * g / (m1 + m2 + M / 2)
    elif ask == "T1":
        out.update({"other_T": _pa(s, ask="T2"), "weight": m2 * g,
                    "partial": m1 * (a + s["muk"] * g * math.cos(th)) if s.get("form") == "incline" else m1 * a})
    elif ask == "T2":
        out.update({"other_T": _pa(s, ask="T1"), "weight": m2 * g, "plus_a": m2 * (g + a)})
    else:
        out.update({"aR": a * R, "diam": a / (2 * R), "a_as_alpha": a})
    return out


# ---------------------------------------------------------------- trq.disk_spin: L_f = L_i + tau dt with signed z-components
def _spin_w(s, I=None, arm=None, use_dt=True, sign=None, half=False):
    R, M, F, dt, w = (sp.nsimplify(s[k]) for k in ("R", "M", "F", "dt", "w"))
    I = sp.Rational(1, 2) * M * R**2 if I is None else sp.nsimplify(I)
    arm = R if arm is None else arm
    tau = sp.Matrix([arm, 0, 0]).cross(sp.Matrix([0, -F, 0]))[2]          # pull down at the right rim: clockwise, tau_z < 0
    dL = tau * (dt if use_dt else 1) * (sp.Rational(1, 2) if half else 1)
    wf_, wi_ = sp.symbols("wf wi", real=True)
    if s["ask"] == "wi":
        wf = -(w + abs(tau) * dt / (sp.Rational(1, 2) * M * R**2))         # the stated final speed, clockwise
        return float(abs(sp.solve(sp.Eq(I * wf, I * wi_ + dL), wi_)[0]))
    wz = -w if s["ask"] == "wf" else w                                     # spinning with (clockwise) or against the pull
    return float(abs(sp.solve(sp.Eq(I * wf_, I * wz + dL), wf_)[0]))


@solver("trq.disk_spin")
def _(s):
    return _spin_w(s)


@trapper("trq.disk_spin")
def _(s):
    R, M, F, dt, w = (s[k] for k in ("R", "M", "F", "dt", "w"))
    Id = _Idisk(M, R)
    dw = F * R * dt / Id
    if s["ask"] == "wf":
        return {"no_wi": dw, "minus": abs(w - dw), "hoop": _spin_w(s, I=M * R * R), "no_lever": w + F * dt / Id, "alpha_only": _spin_w(s, use_dt=False),
                "angle": w + 0.5 * F * R / Id * dt * dt}
    if s["ask"] == "wf_slow":
        return {"plus": w + dw, "no_wi": dw, "hoop": _spin_w(s, I=M * R * R), "no_lever": abs(w - F * dt / Id), "alpha_only": _spin_w(s, use_dt=False)}
    wf = w + dw
    return {"change": dw, "plus": wf + dw, "hoop": wf - F * dt / (M * R), "alpha_only": wf - F * R / Id, "half": wf - dw / 2}
