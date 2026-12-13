"""Slot TRQ: torque, angular acceleration, massive pulleys (practice-final problems 21, 25, 26 and tweaks).

  trq.disk_pull         PF 21   disk pulled by a tangential string: tau = F R, I = 1/2 M R^2, omega = alpha dt
  trq.pulley_eqs        PF 25   choose the three equations (from a bank of six) that solve a massive pulley with two blocks
  trq.two_forces        PF 26   disk with two forces at different lever arms: alpha_z (symbolic), CW/CCW signs
  trq.disk_pull_obj     lever 1 other object (stick on ice, hoop, sphere) with its own I and lever arm
  trq.disk_pull_offset  lever 4 force at r < R (spool): the force applied at another point
  trq.disk_spin         lever 2 the disk already spins, or the final speed is given and the initial one asked (final P21 tweak)
  trq.two_forces_rod    lever 1 pivoted rod, two angled forces plus gravity, parallel axis
  trq.pulley_accel      lever 5 block on a rough table or ramp + hanging block over a massive pulley, solve for a, T1, T2 or alpha

Every archetype has a module-level make_*(spec) builder (tests/test_anchors_trqrke.py builds the exam numbers through
it). The independent solver is tests/solver_trq.py (explicit r x F, integrals for I, sympy.solve on Newton + torque).
Symbolic answers use Symbol(name, positive=True); the solver uses the same names and assumptions.
"""
from __future__ import annotations

import math
import random

import sympy as sp

from . import constants, figs
from .base import Archetype, Option, Question, Retry, build, echo, fmt_num, lever_name, opt, qty, right, vecq

TAU = r"\vec\tau_{\text{net}}"
RAD = "rad/s"
RAD2 = r"rad/s^2"


def _d(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}"


def _arrow(p0, p1, role="given"):
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    return figs.path([p0, mid, p1], role, arrow=True)


# ======================================================================================== trq.disk_pull (PF 21)
def draw_disk_pull(rng: random.Random) -> dict:
    return {"R": rng.choice([0.20, 0.25, 0.30, 0.40, 0.50]), "M": rng.randrange(40, 161, 4),
            "F": rng.randrange(50, 301, 10), "dt": rng.choice([2, 3, 4, 5])}


def _disk_fig(R: float) -> dict:
    ps = [figs.path(figs.circle2(0, 0, 1.0), "object"), figs.path([(0, 0), (1.0, 0)], "muted", dash=True),
          _arrow((1.0, 0), (1.0, -1.4), "given")]
    labs = [figs.lab2(0.5, 0.15, "R", "muted"), figs.lab2(1.3, -0.8, "F", "given"), figs.lab2(0, 0.0, "•", "ink")]
    return figs.plot2d(ps, labs, xr=[-1.5, 2.0], yr=[-1.8, 1.4])


def make_disk_pull(sp_: dict) -> Question:
    R, M, F, dt = sp_["R"], sp_["M"], sp_["F"], sp_["dt"]
    I = 0.5 * M * R * R
    tau = F * R
    alpha = tau / I
    key = alpha * dt
    if not (3 <= key <= 160):
        raise Retry
    cands = [
        opt(F * dt / (M * R), "Used I = M R² (a hoop) instead of ½ M R² for the disk", "hoop", unit=RAD),
        opt(F * dt / I, "Forgot the lever arm R in the torque (used F instead of F R)", "no_lever", unit=RAD),
        opt(alpha, "Stopped at the angular acceleration α and never multiplied by Δt", "alpha_only", unit=RAD),
        opt(0.5 * alpha * dt * dt, "Used ½ α Δt², which is the angle turned, not the angular speed", "angle", unit=RAD),
        opt(2 * key, "Used the diameter 2R as the lever arm of the string force", "diameter", unit=RAD),
        opt(F * R * dt / (0.4 * M * R * R), "Used I = ⅖ M R² (a sphere) for the disk", "sphere", unit=RAD),
        opt(F * R * dt / (M * R * R / 3), "Used I = ⅓ M R² for the disk", "third", unit=RAD),
    ]
    stem = (f"A uniform disk of radius $R = {_d(R)}\\ \\mathrm{{m}}$ and mass $M = {M}\\ \\mathrm{{kg}}$ is mounted on a nearly "
            "frictionless fixed axle through its center and is initially at rest. A string wrapped lightly around the rim is pulled "
            f"with a constant force of magnitude $F = {F}\\ \\mathrm{{N}}$ along the tangent, and does not slip. "
            f"The moment of inertia of a disk about its center is $I_{{\\text{{disk}}}} = \\tfrac{{1}}{{2}} M R^2$. "
            f"What is the angular speed $\\omega_f$ after a time interval $\\Delta t = {dt}\\ \\mathrm{{s}}$?")
    given = [f"$R = {_d(R)}\\ \\mathrm{{m}}$", f"$M = {M}\\ \\mathrm{{kg}}$", f"$F = {F}\\ \\mathrm{{N}}$ (tangent to the rim)",
             f"$\\Delta t = {dt}\\ \\mathrm{{s}}$, starts from rest", "$I_{\\text{disk}} = \\tfrac12 M R^2$"]
    return Question(
        archetype="trq.disk_pull", topic="TRQ", stem=stem, given=given, find=r"$\omega_f$ (rad/s)",
        options=build(right(key, unit=RAD), cands),
        worked=(f"$\\F{{\\omega_f}} = |\\alpha_z|\\,\\Delta t = \\dfrac{{\\G{{F}}\\,\\G{{R}}}}{{\\tfrac12\\G{{M}}\\G{{R}}^2}}\\,\\G{{\\Delta t}} "
                f"= \\dfrac{{{F}\\times{_d(R)}}}{{{fmt_num(I)}}}\\times{dt} = \\C{{{qty(key, RAD)[1:-1]}}}$"),
        figure=_disk_fig(R), answer=key, meta={"spec": dict(sp_)}, source="Practice Final 21 (same numbers-only item on F24, S24, S25, S26 #25)",
        method=[r"The string pulls down at the right rim, turning the disk clockwise. The torque magnitude about the axle is $|\tau_z| = FR$ because the force is perpendicular to $\vec r$",
                r"Use $|\alpha_z| = |\tau_z|/I$ with $I = \tfrac12 M R^2$",
                r"Constant torque from rest: $\omega_f = |\alpha_z|\,\Delta t$"])


def gen_disk_pull(rng):
    return make_disk_pull(draw_disk_pull(rng))


# ======================================================================================== trq.disk_spin (final P21 tweak, lever 2)
SRC_SPIN = "Practice Final 21 (final tweak: the disk already spins, or the final speed is given and the initial speed asked)"


def draw_disk_spin(rng: random.Random) -> dict:
    d = draw_disk_pull(rng)
    return {**d, "w": float(rng.randrange(5, 41)), "ask": rng.choice(["wf", "wf", "wf_slow", "wi"])}


def make_disk_spin(sp_: dict) -> Question:
    R, M, F, dt, w, ask = sp_["R"], sp_["M"], sp_["F"], sp_["dt"], sp_["w"], sp_["ask"]
    I = 0.5 * M * R * R
    al = F * R / I
    dw = al * dt
    if not (3 <= dw <= 120):
        raise Retry
    hoop, nolev = F * dt / (M * R), F * dt / I
    if ask == "wf":
        key = w + dw
        cands = [opt(dw, "Forgot the initial angular speed: α Δt is only the change", "no_wi", unit=RAD),
                 opt(abs(w - dw), "Subtracted the change instead of adding it", "minus", unit=RAD),
                 opt(w + hoop, "Used I = M R² (a hoop) for the disk", "hoop", unit=RAD),
                 opt(w + nolev, "Forgot the lever arm R in the torque", "no_lever", unit=RAD),
                 opt(w + al, "Added α instead of α Δt", "alpha_only", unit=RAD),
                 opt(w + 0.5 * al * dt * dt, "Added ½ α Δt², the angle turned", "angle", unit=RAD)]
        story = (f"The disk is already spinning at $\\omega_i = {w:g}\\ \\mathrm{{rad/s}}$ in the direction the string pulls it. ")
        q = f"What is the angular speed $\\omega_f$ after a time interval $\\Delta t = {dt}\\ \\mathrm{{s}}$?"
        worked = f"$\\omega_f = \\omega_i + |\\alpha|\\Delta t = {w:g} + {fmt_num(dw)} = \\C{{{qty(key, RAD)[1:-1]}}}$"
        find = r"$\omega_f$ (rad/s)"
    elif ask == "wf_slow":
        key = abs(w - dw)
        if key < 2 or abs(w - dw) < 0.1 * w:
            raise Retry
        cands = [opt(w + dw, "Added the change: the torque opposes the spin here, so it slows the disk", "plus", unit=RAD),
                 opt(dw, "Forgot the initial angular speed", "no_wi", unit=RAD),
                 opt(abs(w - hoop), "Used I = M R² (a hoop) for the disk", "hoop", unit=RAD),
                 opt(abs(w - nolev), "Forgot the lever arm R in the torque", "no_lever", unit=RAD),
                 opt(abs(w - al), "Subtracted α instead of α Δt", "alpha_only", unit=RAD)]
        story = (f"The disk is already spinning at $\\omega_i = {w:g}\\ \\mathrm{{rad/s}}$ in the direction opposite to the way the string pulls it. ")
        q = f"What is the angular speed of the disk after a time interval $\\Delta t = {dt}\\ \\mathrm{{s}}$?"
        worked = (f"$\\omega_{{z,f}} = \\omega_{{z,i}} + \\alpha_z\\Delta t$ with opposite signs: $|{w:g} - {fmt_num(dw)}| = \\C{{{qty(key, RAD)[1:-1]}}}$"
                  + (" (the disk has reversed)" if dw > w else ""))
        find = r"angular speed after $\Delta t$ (rad/s)"
    else:
        key = w
        wf = w + dw
        cands = [opt(dw, "Gave the change α Δt instead of the initial speed", "change", unit=RAD),
                 opt(wf + dw, "Added the change instead of subtracting it", "plus", unit=RAD),
                 opt(wf - hoop, "Used I = M R² (a hoop) for the disk", "hoop", unit=RAD) if wf - hoop > 0.5 else None,
                 opt(wf - al, "Subtracted α instead of α Δt", "alpha_only", unit=RAD),
                 opt(wf - 0.5 * dw, "Used half the change (average speed thinking)", "half", unit=RAD)]
        cands = [c for c in cands if c is not None]
        story = "The disk was already spinning in the direction the string pulls it when the pull began. "
        q = (f"After a time interval $\\Delta t = {dt}\\ \\mathrm{{s}}$ its angular speed is $\\omega_f = {fmt_num(wf)}\\ \\mathrm{{rad/s}}$. "
             "What was its initial angular speed $\\omega_i$?")
        worked = f"$\\omega_i = \\omega_f - |\\alpha|\\Delta t = {fmt_num(wf)} - {fmt_num(dw)} = \\C{{{qty(key, RAD)[1:-1]}}}$"
        find = r"$\omega_i$ (rad/s)"
    stem = (f"A uniform disk of radius $R = {_d(R)}\\ \\mathrm{{m}}$ and mass $M = {M}\\ \\mathrm{{kg}}$ is mounted on a nearly frictionless fixed axle through its center. "
            f"A string wrapped lightly around the rim is pulled with a constant force of magnitude $F = {F}\\ \\mathrm{{N}}$ along the tangent, and does not slip. "
            + story + "The moment of inertia of a disk about its center is $I_{\\text{disk}} = \\tfrac{1}{2} M R^2$. " + q)
    given = [f"$R = {_d(R)}\\ \\mathrm{{m}}$, $M = {M}\\ \\mathrm{{kg}}$", f"$F = {F}\\ \\mathrm{{N}}$ (tangent to the rim)", f"$\\Delta t = {dt}\\ \\mathrm{{s}}$",
             "$I_{\\text{disk}} = \\tfrac12 M R^2$"]
    return Question(
        archetype="trq.disk_spin", topic="TRQ", stem=stem, given=given, find=find, options=build(right(key, unit=RAD), cands),
        worked=f"$|\\alpha| = FR/I = {fmt_num(al)}\\ \\mathrm{{rad/s^2}}$, $|\\alpha|\\Delta t = {fmt_num(dw)}\\ \\mathrm{{rad/s}}$; " + worked,
        figure=_disk_fig(R), answer=key, meta={"spec": dict(sp_)}, source=SRC_SPIN,
        twist=f"{lever_name(2)}: the disk does not start from rest" + ("; the final speed is given and the initial one asked." if ask == "wi" else "."),
        method=[r"Angular momentum principle about the axle: $\Delta L_z = \tau_z\,\Delta t$, with $|\tau| = FR$ and $I = \tfrac12 M R^2$",
                r"$I\omega_{z,f} = I\omega_{z,i} + \tau_z\Delta t$: keep the signs (the pull speeds the disk up or slows it down)"])


def gen_disk_spin(rng):
    return make_disk_spin(draw_disk_spin(rng))


# ======================================================================================== trq.two_forces (PF 26)
F1s, F2s, Ms, Rs, TH = (sp.Symbol(n, positive=True) for n in ("F_1", "F_2", "M", "R", "theta"))


def _alpha_text(pref: int, inner) -> str:
    return rf"$\left\langle 0,\ 0,\ \dfrac{{{pref}}}{{M R}}\left({sp.latex(inner)}\right)\right\rangle$"


def draw_two_forces(rng: random.Random) -> dict:
    return {"f": rng.choice([(1, 2), (1, 2), (1, 3), (1, 4), (2, 3), (3, 4)]), "h": rng.choice([1, -1]),
            "d1": rng.choice([1, -1]), "phi": rng.choice([30, 45, 60]), "s2": rng.choice([1, -1])}


def _tf_fig(sp_: dict) -> dict:
    n, dd = sp_["f"]
    fr = n / dd
    h, d1, phi, s2 = sp_["h"], sp_["d1"], math.radians(sp_["phi"]), sp_["s2"]
    P = (math.cos(-phi), math.sin(-phi))                       # F2 acts on the rim, phi below the +x axis
    t = (s2 * math.sin(-phi) * -1, s2 * math.cos(-phi))        # CCW tangent is (-sin, cos); s2 = +1 CCW
    t = (-s2 * math.sin(-phi), s2 * math.cos(-phi))
    ps = [figs.path(figs.circle2(0, 0, 1.0), "object"),
          _arrow((0, h * fr), (d1 * 1.2, h * fr), "given"),
          _arrow(P, (P[0] + 0.9 * t[0], P[1] + 0.9 * t[1]), "find"),
          figs.path([(0, 0), P], "muted", dash=True)]
    labs = [figs.lab2(d1 * 0.7, h * fr + 0.18, "F1", "given"), figs.lab2(P[0] + 0.9 * t[0] + 0.15, P[1] + 0.9 * t[1] - 0.15, "F2", "find"),
            figs.lab2(0, 0, "•", "ink")]
    return figs.plot2d(ps, labs, xr=[-1.8, 2.0], yr=[-2.0, 2.0])


def _tf_expr(sp_: dict) -> sp.Expr:
    n, dd = sp_["f"]
    s1 = -sp_["h"] * sp_["d1"]
    return 2 * (s1 * sp.Rational(n, dd) * F1s + sp_["s2"] * F2s) / (Ms * Rs)


def make_two_forces(sp_: dict) -> Question:
    n, dd = sp_["f"]
    f = sp.Rational(n, dd)
    h, d1, phi, s2 = sp_["h"], sp_["d1"], sp_["phi"], sp_["s2"]
    s1 = -h * d1                                    # +1 when the offset force turns the disk counterclockwise
    key = _alpha_text(2, s1 * f * F1s + s2 * F2s)
    keyv = 2 * (s1 * f * F1s + s2 * F2s) / (Ms * Rs)

    def mk(pref, inner, why, trap):
        return Option(_alpha_text(pref, inner), pref * inner / (Ms * Rs), why, trap)
    cands = [
        mk(2, s1 * (F1s + F2s), "Gave F2 the same turning sense as F1 and used the full radius R as F1's lever arm", "same_sense_armR"),
        mk(2, s1 * F1s + s2 * F2s, f"Used the full radius R as F1's lever arm (it acts only {n}/{dd} of R from the center line)", "arm_R"),
        mk(2, s1 * f * F1s + s2 * F2s * sp.sin(TH), "Put an invented sin θ on F2 (the force is already perpendicular to the radius)", "sin_factor"),
        mk(2, s1 * f * F1s - s2 * F2s, "Reversed the sense of F2's torque (CW taken as CCW)", "sign_F2"),
        mk(2, s1 * (f * F1s + F2s), "Gave both torques the same turning sense (CW/CCW not tracked)", "same_sense"),
        mk(1, s1 * f * F1s + s2 * F2s, "Used I = M R² (hoop) instead of ½ M R²", "hoop_I"),
        mk(2, s2 * F2s, "Treated the offset horizontal force F1 as if it gave no torque", "F1_no_torque"),
    ]
    h_txt = "above" if h > 0 else "below"
    d1_txt = r"\langle -F_1,\ 0,\ 0\rangle" if d1 < 0 else r"\langle F_1,\ 0,\ 0\rangle"
    sg = "" if s2 > 0 else "-"
    f2vec = rf"\vec F_2 = F_2\langle {sg}\sin {phi}^\circ,\ {sg}\cos {phi}^\circ,\ 0\rangle"
    stem = (f"A uniform disk of mass $M$ and radius $R$ can rotate about a fixed axle through its center, and the $z$ axis points out of the page "
            f"(so clockwise is $-\\hat z$). Force $\\vec F_1 = {d1_txt}$ is horizontal and acts at a point on the vertical line through the center, "
            f"a distance ${sp.latex(f)}\\,R$ {h_txt} the center. Force $\\vec F_2$ of magnitude $F_2$ acts at the rim point "
            f"$\\theta = {phi}^\\circ$ below the $+x$ axis; its direction is ${f2vec}$. "
            "The moment of inertia of a disk about its center is $I_{\\text{disk}} = \\tfrac12 M R^2$. "
            "What is the angular acceleration $\\vec\\alpha$ of the disk about the axis through its center parallel to the $z$ axis?")
    given = [f"$\\vec F_1 = {d1_txt}$ at height ${sp.latex(h * f)}\\,R$", f"$F_2$ at the rim, $\\theta = {phi}^\\circ$ below $+x$; ${f2vec}$",
             "$I_{\\text{disk}} = \\tfrac12 M R^2$", "$\\hat z$ out of the page, clockwise $= -\\hat z$"]
    t1 = sp.latex(s1 * f * F1s)
    return Question(
        archetype="trq.two_forces", topic="TRQ", stem=stem, given=given, find=r"$\vec\alpha$ (symbolic)",
        options=build(Option(key, keyv, "correct", ""), cands),
        worked=(f"$\\F{{\\alpha_z}} = \\dfrac{{\\tau_{{1,z}} + \\tau_{{2,z}}}}{{\\tfrac12 M R^2}} = \\dfrac{{\\G{{{t1}}}R + \\G{{{sp.latex(s2 * F2s)}}}R}}{{\\tfrac12 M R^2}} "
                f"= \\C{{{sp.latex(sp.simplify(keyv))}}}$"),
        figure=_tf_fig(sp_), answer=keyv, meta={"spec": {**sp_, "f": list(sp_["f"])}},
        source="Practice Final 26 (same family on F22 #18, F24 #26, S24 #26, S25 #26)",
        method=[r"Each torque is $\vec r\times\vec F$ about the center: $F_1$'s lever arm is its perpendicular offset, not $R$",
                r"$F_2$'s direction is perpendicular to its radius ($\vec r\times\vec F_2$ gives $\pm R F_2$), so its lever arm is the full $R$ (no $\sin\theta$)",
                r"Sign each torque with the right-hand rule ($\hat z$ out of the page, clockwise $=-\hat z$), add, then divide by $I = \tfrac12 M R^2$"])


def gen_two_forces(rng):
    return make_two_forces(draw_two_forces(rng))


# ======================================================================================== trq.pulley_eqs (PF 25)
PF_ORDER = ["b1c", "b1w", "pw", "pc", "b2c", "b2w"]
TRAP_SETS = {
    "no_grav": ("b1w", "pc", "b2w"), "no_pulley": ("b1w", "b2c", "b2w"),
    "pulley_block_nograv": ("b1w", "pw", "b2w"), "pulley_block": ("b1c", "pw", "b2c"),
    "block1_wrong": ("b1w", "pc", "b2c"), "block2_wrong": ("b1c", "pc", "b2w")}
PF_PICK = ["no_grav", "no_pulley", "pulley_block_nograv", "pulley_block"]


def draw_pulley_eqs(rng: random.Random) -> dict:
    order = PF_ORDER[:]
    rng.shuffle(order)
    layout = rng.choice(["atwood", "atwood", "table"])
    return {"layout": layout, "heavy": rng.choice([1, 2]) if layout == "atwood" else 2, "order": order,
            "b1w": rng.choice(["nograv", "gravsign"]) if layout == "atwood" else "gravity",
            "b2w": rng.choice(["nograv", "gravsign"]), "pw": rng.choice(["ma", "one_t"]),
            "pick": rng.sample(list(TRAP_SETS), 4)}


def _bank_tex(sp_: dict) -> dict[str, str]:
    lay, heavy = sp_["layout"], sp_["heavy"]
    r = {}
    if lay == "atwood" and heavy == 1:          # block 1 (left) descends, pulley turns counterclockwise (+z)
        r["b1c"] = "m_1 g - T_1 = m_1 a"
        r["b2c"] = "T_2 - m_2 g = m_2 a"
        r["pc"] = r"T_1 R - T_2 R = +\tfrac12 M R\,a"
        r["pw"] = r"T_1 - T_2 = M a" if sp_["pw"] == "ma" else r"T_1 R = \tfrac12 M R\,a"
        r["b1w"] = "T_1 = m_1 a" if sp_["b1w"] == "nograv" else "m_1 g + T_1 = m_1 a"
        r["b2w"] = "T_2 = m_2 a" if sp_["b2w"] == "nograv" else "T_2 + m_2 g = m_2 a"
    else:                                         # block 2 (right) descends, pulley turns clockwise (-z)
        r["b2c"] = "m_2 g - T_2 = m_2 a"
        r["pc"] = r"T_1 R - T_2 R = -\tfrac12 M R\,a"
        r["pw"] = r"T_2 - T_1 = M a" if sp_["pw"] == "ma" else r"T_2 R = \tfrac12 M R\,a"
        r["b2w"] = "T_2 = m_2 a" if sp_["b2w"] == "nograv" else "m_2 g + T_2 = m_2 a"
        if lay == "atwood":
            r["b1c"] = "T_1 - m_1 g = m_1 a"
            r["b1w"] = "T_1 = m_1 a" if sp_["b1w"] == "nograv" else "T_1 + m_1 g = m_1 a"
        else:
            r["b1c"] = "T_1 = m_1 a"                       # horizontal frictionless block: no gravity term
            r["b1w"] = "T_1 - m_1 g = m_1 a"
    return r


def _pulley_fig(sp_: dict) -> dict:
    ps = [figs.path(figs.circle2(0, 0, 0.5), "object")]
    labs = [figs.lab2(0, 0, "M", "object")]
    if sp_["layout"] == "atwood":
        big1, big2 = (0.55, 0.4) if sp_["heavy"] == 1 else (0.4, 0.55)
        ps += [figs.path([(-0.5, 0), (-0.5, -1.8)], "ink"), figs.path([(0.5, 0), (0.5, -1.8)], "ink"),
               figs.path([(-0.5 - big1, -1.8), (-0.5 + big1, -1.8), (-0.5 + big1, -1.8 - 2 * big1), (-0.5 - big1, -1.8 - 2 * big1)], "given", closed=True, fill=True),
               figs.path([(0.5 - big2, -1.8), (0.5 + big2, -1.8), (0.5 + big2, -1.8 - 2 * big2), (0.5 - big2, -1.8 - 2 * big2)], "find", closed=True, fill=True)]
        labs += [figs.lab2(-0.5, -2.5, "m1", "given"), figs.lab2(0.5, -2.5, "m2", "find"), figs.lab2(-0.85, -0.9, "T1", "ink"), figs.lab2(0.85, -0.9, "T2", "ink")]
        if sp_["heavy"] == 1:
            ps += [_arrow((-1.4, -1.0), (-1.4, -2.0), "ink")]
            labs += [figs.lab2(-1.4, -0.7, "a", "ink")]
        else:
            ps += [_arrow((1.4, -1.0), (1.4, -2.0), "ink")]
            labs += [figs.lab2(1.4, -0.7, "a", "ink")]
        return figs.plot2d(ps, labs, xr=[-2.4, 2.4], yr=[-3.8, 1.0])
    ps += [figs.path([(-3.0, 0.5), (0, 0.5)], "muted"), figs.path([(-1.9, 0.5), (0, 0.5)], "ink"), figs.path([(0.5, 0), (0.5, -1.7)], "ink"),
           figs.path([(-2.5, 0.5), (-1.9, 0.5), (-1.9, 1.1), (-2.5, 1.1)], "given", closed=True, fill=True),
           figs.path([(0.15, -1.7), (0.85, -1.7), (0.85, -2.4), (0.15, -2.4)], "find", closed=True, fill=True),
           _arrow((-1.6, 1.4), (-0.8, 1.4), "ink"), _arrow((1.3, -1.0), (1.3, -2.0), "ink")]
    labs += [figs.lab2(-2.2, 1.35, "m1", "given"), figs.lab2(0.5, -2.7, "m2", "find"), figs.lab2(-1.0, 0.8, "T1", "ink"), figs.lab2(0.8, -0.9, "T2", "ink"),
             figs.lab2(-1.2, 1.7, "a", "ink")]
    return figs.plot2d(ps, labs, xr=[-3.2, 2.0], yr=[-3.2, 2.2])


def make_pulley_eqs(sp_: dict) -> Question:
    order = list(sp_["order"])
    num = {role: str(i + 1) for i, role in enumerate(order)}

    def setstr(roles):
        return ", ".join(sorted((num[r] for r in roles), key=int))
    bank = _bank_tex(sp_)
    rows = r"\\ ".join(rf"({i + 1}) &\ {bank[role]}" for i, role in enumerate(order))
    arr = rf"$\begin{{array}}{{ll}}{rows}\end{{array}}$"
    lay, heavy = sp_["layout"], sp_["heavy"]
    common = ("The pulley is a uniform disk of mass $M$ and radius $R$ on a fixed, frictionless axle, and the rope does not slip on it. "
              "The $z$ axis points out of the page, so clockwise is $-\\hat z$. Let $a$ be the magnitude of the acceleration of each block "
              "(the rope tension is $T_1$ on the block-1 side and $T_2$ on the block-2 side); the rope does not slip, so $|\\alpha| = a/R$ for the pulley.")
    if lay == "atwood":
        move = ("Block 1 (mass $m_1$, left) moves down and block 2 (mass $m_2$, right) moves up, so the pulley turns counterclockwise. " if heavy == 1 else
                "Block 1 (mass $m_1$, left) moves up and block 2 (mass $m_2$, right) moves down, so the pulley turns clockwise. ")
        lead = "Two blocks hang from the two ends of a rope that passes over the pulley. " + move
    else:
        lead = ("Block 1 (mass $m_1$) slides on a frictionless horizontal table and is joined by a rope over the pulley at the table edge to "
                "block 2 (mass $m_2$), which hangs and descends, so the pulley turns clockwise. ")
    stem = (lead + common + " Here are six equations: " + arr + " "
            "Which set of three equations will you need to solve for the tensions $T_1$, $T_2$ and the acceleration $a$?")
    key = setstr(("b1c", "pc", "b2c"))
    why = {
        "no_grav": "Chose the block equations with the wrong gravity term for both blocks, so the tensions are not fixed",
        "no_pulley": "Left out the pulley torque equation and used two equations for block 2 (block 1's with the wrong gravity term)",
        "pulley_block_nograv": "Wrong gravity terms in both block equations, and the pulley treated with a force equation instead of a torque equation",
        "pulley_block": "Treated the pulley like a block (net force = M a) instead of using the torque equation with both tensions",
        "block1_wrong": "Used the wrong gravity term for block 1 (kept the pulley torque equation)",
        "block2_wrong": "Used the wrong gravity term for block 2 (kept the pulley torque equation)"}
    cands = [Option(f"${setstr(TRAP_SETS[t])}$".replace("$", ""), setstr(TRAP_SETS[t]), why[t], t) for t in sp_["pick"]]
    if lay == "table":
        why_b = "On a horizontal table the block has no vertical acceleration, so its equation has no gravity term"
    else:
        why_b = "Each block's equation needs its own weight with the sign set by its direction of motion"
    heavy_txt = "" if lay == "table" else (" (block 1 heavier)" if heavy == 1 else " (block 2 heavier)")
    ans = Option(key, key, "correct", "")
    return Question(
        archetype="trq.pulley_eqs", topic="TRQ", stem=stem,
        given=["rope does not slip; pulley a uniform disk, $I = \\tfrac12 M R^2$, $\\alpha = a/R$", "$\\hat z$ out of the page, clockwise $= -\\hat z$",
               f"layout: {'two hanging blocks' if lay == 'atwood' else 'block on a frictionless table + hanging block'}{heavy_txt}"],
        find="the set of three equation numbers that solves for $T_1$, $T_2$, $a$",
        options=build(ans, cands),
        worked=f"$\\F{{\\text{{set}}}} = \\C{{{key}}}$: one Newton equation per block ($\\G{{m a}}$ with its own weight and tension) and the pulley torque equation $(T_1-T_2)R=I\\alpha_z$",
        figure=_pulley_fig(sp_), answer=key, meta={"spec": {**sp_, "order": order, "pick": list(sp_["pick"])}},
        source="Practice Final 25 (same bank on S22 #22, S24 #27; table layout on S23 #26)",
        method=["Three unknowns $T_1, T_2, a$: you need one equation for each block and one for the pulley",
                why_b,
                r"The pulley is not a block: its net force is zero, but the torques of the two (different) tensions give $\tau_z = (T_1 - T_2)R = I\alpha_z$ with the sign from clockwise $=-\hat z$"])


def gen_pulley_eqs(rng):
    return make_pulley_eqs(draw_pulley_eqs(rng))


# ======================================================================================== trq.disk_pull_obj (lever 1)
OBJ_TXT = {
    "stick": "stick", "hoop": "hoop", "sphere": "solid sphere"}


def draw_obj(rng: random.Random) -> dict:
    obj = rng.choice(["stick", "hoop", "sphere"])
    if obj == "stick":
        return {"obj": obj, "M": round(rng.randrange(4, 31) * 0.1, 1), "L": round(rng.randrange(8, 21) * 0.1, 1),
                "F": round(rng.randrange(10, 61) * 0.1, 1), "dt": round(rng.randrange(10, 31) * 0.1, 1)}
    return {"obj": obj, "M": rng.randrange(4, 41, 2), "R": rng.choice([0.10, 0.15, 0.20, 0.25, 0.30]),
            "F": rng.randrange(10, 81, 5), "dt": rng.choice([2, 3, 4, 5])}


def _obj_fig(sp_: dict) -> dict:
    if sp_["obj"] == "stick":
        ps = [figs.path([(-1.4, -0.1), (1.4, -0.1), (1.4, 0.1), (-1.4, 0.1)], "object", closed=True, fill=True),
              _arrow((1.4, 0.1), (1.4, 1.5), "given"), figs.path([(0, 0)], "ink")]
        ps = ps[:2]
        labs = [figs.lab2(1.75, 0.8, "F", "given"), figs.lab2(0, -0.4, "CM", "muted"), figs.lab2(0, 0.35, "L", "muted")]
        return figs.plot2d(ps, labs, xr=[-2.0, 2.2], yr=[-1.2, 1.8])
    ps = [figs.path(figs.circle2(0, 0, 1.0), "object"), _arrow((1.0, 0), (1.0, -1.4), "given")]
    if sp_["obj"] == "sphere":
        ps.append(figs.path([(-1.0, 0), (1.0, 0)], "muted", dash=True))
    labs = [figs.lab2(1.3, -0.8, "F", "given"), figs.lab2(0.5, 0.15, "R", "muted")]
    return figs.plot2d(ps, labs, xr=[-1.5, 2.0], yr=[-1.8, 1.4])


def make_disk_pull_obj(sp_: dict) -> Question:
    obj, M, F, dt = sp_["obj"], sp_["M"], sp_["F"], sp_["dt"]
    if obj == "stick":
        L = sp_["L"]
        I, arm = M * L * L / 12, L / 2
        stem = (f"A uniform stick of mass $M = {_d(M, 1)}\\ \\mathrm{{kg}}$ and length $L = {_d(L, 1)}\\ \\mathrm{{m}}$ lies flat at rest on frictionless ice "
                f"(viewed from above). You pull at one end, at right angles to the stick, with a constant force of magnitude $F = {_d(F, 1)}\\ \\mathrm{{N}}$, "
                "and you keep the force at right angles to the stick as it turns. "
                "The moment of inertia of a stick about its center of mass is $I_{\\text{cm}} = \\tfrac{1}{12} M L^2$. "
                f"What is the angular speed $\\omega$ of the stick about its center of mass at $\\Delta t = {_d(dt, 1)}\\ \\mathrm{{s}}$?")
        given = [f"$M = {_d(M, 1)}\\ \\mathrm{{kg}}$, $L = {_d(L, 1)}\\ \\mathrm{{m}}$", f"$F = {_d(F, 1)}\\ \\mathrm{{N}}$ at one end, perpendicular to the stick",
                 "$I_{\\text{cm}} = \\tfrac{1}{12} M L^2$", f"$\\Delta t = {_d(dt, 1)}\\ \\mathrm{{s}}$"]
        key = F * arm * dt / I
        I_end = opt(F * arm * dt / (M * L * L / 3), "Used the pivot-at-the-end I = ⅓ M L² (the stick turns about its center of mass)", "I_end", unit=RAD)
        cands = [
            opt(F * L * dt / I, "Took the lever arm as the whole length L (the torque is about the center of mass, so the arm is L/2)", "lever_L", unit=RAD),
            I_end,
            echo(I_end, "dbl", unit=RAD),
            opt(F * arm / I, "Stopped at α and never multiplied by Δt", "alpha_only", unit=RAD),
            opt(F * dt / I, "Forgot the lever arm in the torque", "no_lever", unit=RAD),
            opt(F * arm * dt / (0.5 * M * L * L), "Used the disk formula ½ M L² for the stick", "I_disk", unit=RAD),
        ]
        method = [r"The center of mass of a free stick is unconstrained: torque and $I$ are both taken about the center of mass",
                  r"Perpendicular force at the end: $\tau_z = F\,(L/2)$ (the lever arm is the distance from the CM)",
                  r"$\alpha = \tau/I_{\text{cm}}$, then $\omega = \alpha\,\Delta t$ from rest"]
        worked = (f"$\\F{{\\omega}} = \\dfrac{{\\G{{F}}\\,(\\G{{L}}/2)}}{{\\tfrac1{{12}}\\G{{M}}\\G{{L}}^2}}\\,\\G{{\\Delta t}} = \\C{{{qty(key, RAD)[1:-1]}}}$")
    else:
        R = sp_["R"]
        kI, name = (1.0, "hoop") if obj == "hoop" else (0.4, "solid sphere")
        I = kI * M * R * R
        stem = (f"A {name} of mass $M = {M}\\ \\mathrm{{kg}}$ and radius $R = {_d(R)}\\ \\mathrm{{m}}$ is mounted on a nearly frictionless fixed axle through its center "
                "and is initially at rest. A string wrapped lightly around "
                + ("its rim" if obj == "hoop" else "its equator")
                + f" is pulled with a constant tangential force of magnitude $F = {F}\\ \\mathrm{{N}}$, and does not slip. "
                + ("The moment of inertia of a hoop about its center is $I = M R^2$. " if obj == "hoop" else
                   "The moment of inertia of a solid sphere about its center is $I_{\\text{sphere}} = \\tfrac{2}{5} M R^2$. ")
                + f"What is the angular speed $\\omega$ after $\\Delta t = {dt}\\ \\mathrm{{s}}$?")
        given = [f"$M = {M}\\ \\mathrm{{kg}}$, $R = {_d(R)}\\ \\mathrm{{m}}$", f"$F = {F}\\ \\mathrm{{N}}$ tangent", f"$\\Delta t = {dt}\\ \\mathrm{{s}}$",
                 "$I = M R^2$" if obj == "hoop" else "$I = \\tfrac25 M R^2$"]
        key = F * R * dt / I
        if obj == "hoop":
            cands = [opt(F * R * dt / (0.5 * M * R * R), "Used the disk formula I = ½ M R² for the hoop", "I_disk", unit=RAD),
                     opt(F * dt / I, "Forgot the lever arm R in the torque", "no_lever", unit=RAD),
                     opt(F * R / I, "Stopped at α and never multiplied by Δt", "alpha_only", unit=RAD),
                     opt(F * R * dt / (0.4 * M * R * R), "Used the sphere formula ⅖ M R² for the hoop", "I_sphere", unit=RAD),
                     opt(0.5 * F * R * dt * dt / I, "Used ½ α Δt², the angle turned, not ω", "angle", unit=RAD)]
        else:
            cands = [opt(F * R * dt / (0.5 * M * R * R), "Used the disk formula I = ½ M R² for the sphere", "I_disk", unit=RAD),
                     opt(F * R * dt / (M * R * R), "Used I = M R² (all the mass at radius R) for the sphere", "I_hoop", unit=RAD),
                     opt(F * dt / I, "Forgot the lever arm R in the torque", "no_lever", unit=RAD),
                     opt(F * R / I, "Stopped at α and never multiplied by Δt", "alpha_only", unit=RAD),
                     opt(0.5 * F * R * dt * dt / I, "Used ½ α Δt², the angle turned, not ω", "angle", unit=RAD)]
        method = [r"The string force is tangent, so the lever arm is the full radius: $\tau_z = F R$",
                  "Use the moment of inertia stated for this shape, not the disk's",
                  r"$\alpha = \tau/I$, then $\omega = \alpha\,\Delta t$ from rest"]
        worked = (f"$\\F{{\\omega}} = \\dfrac{{\\G{{F}}\\,\\G{{R}}}}{{{'1' if obj == 'hoop' else '\\tfrac25'}\\,\\G{{M}}\\G{{R}}^2}}\\,\\G{{\\Delta t}} = \\C{{{qty(key, RAD)[1:-1]}}}$")
    if not (2 <= key <= 400):
        raise Retry
    return Question(
        archetype="trq.disk_pull_obj", topic="TRQ", stem=stem, given=given, find=r"$\omega$ (rad/s)", options=build(right(key, unit=RAD), cands),
        worked=worked, figure=_obj_fig(sp_), answer=key, meta={"spec": dict(sp_)},
        source="Practice Final 21 (tweak seen on F25 #25: stick on ice)", method=method,
        twist=f"{lever_name(1)}: the same pull on a different object, so the lever arm and the moment of inertia both change.")


def gen_disk_pull_obj(rng):
    return make_disk_pull_obj(draw_obj(rng))


# ======================================================================================== trq.disk_pull_offset (lever 4)
def draw_offset(rng: random.Random) -> dict:
    R = rng.choice([0.20, 0.30, 0.40, 0.50])
    base = {"R": R, "M": rng.randrange(40, 161, 4), "F": rng.randrange(50, 301, 10), "dt": rng.choice([2, 3, 4, 5])}
    # final P21 tweak: the force may be applied at another point (a smaller radius); make_disk_pull_offset still reads "angled" specs
    return {**base, "mode": "spool", "r": round(R * rng.choice([0.25, 0.4, 0.5, 0.6, 0.75]), 3)}


def make_disk_pull_offset(sp_: dict) -> Question:
    R, M, F, dt, mode = sp_["R"], sp_["M"], sp_["F"], sp_["dt"], sp_["mode"]
    I = 0.5 * M * R * R
    if mode == "spool":
        r = sp_["r"]
        key = F * r * dt / I
        stem = (f"A uniform disk of radius $R = {_d(R)}\\ \\mathrm{{m}}$ and mass $M = {M}\\ \\mathrm{{kg}}$ is mounted on a nearly frictionless fixed axle and starts "
                f"at rest. A string is wrapped around a small spool of radius $r = {_d(r, 3)}\\ \\mathrm{{m}}$ fixed to the disk and is pulled with a constant tangential "
                f"force $F = {F}\\ \\mathrm{{N}}$. The spool's mass is negligible, so the moment of inertia of the whole assembly is that of the disk, "
                f"$I = \\tfrac12 M R^2$. What is the angular speed $\\omega$ after $\\Delta t = {dt}\\ \\mathrm{{s}}$?")
        given = [f"$R = {_d(R)}\\ \\mathrm{{m}}$, $r = {_d(r, 3)}\\ \\mathrm{{m}}$ (string on the spool)", f"$M = {M}\\ \\mathrm{{kg}}$, $I = \\tfrac12 M R^2$",
                 f"$F = {F}\\ \\mathrm{{N}}$", f"$\\Delta t = {dt}\\ \\mathrm{{s}}$"]
        cands = [opt(F * R * dt / I, "Used the disk's radius R as the lever arm instead of the spool radius r", "arm_R", unit=RAD),
                 opt(F * r * dt / (0.5 * M * r * r), "Used I = ½ M r² with the spool radius (I belongs to the whole disk)", "I_r", unit=RAD),
                 opt(F * r / I, "Stopped at α and never multiplied by Δt", "alpha_only", unit=RAD),
                 opt(F * dt / I, "Forgot the lever arm in the torque", "no_lever", unit=RAD),
                 opt(F * r * dt / (M * R * R), "Used I = M R² for the disk", "hoop", unit=RAD)]
        method = [r"The string pulls tangentially at radius $r$ from the axle, so $\tau_z = F r$, not $F R$",
                  r"$I$ is the moment of inertia of the rotating body, $\tfrac12 M R^2$ (the spool adds nothing)",
                  r"$\alpha = \tau/I$, $\omega = \alpha\,\Delta t$ from rest"]
        worked = f"$\\F{{\\omega}} = \\dfrac{{\\G{{F}}\\,\\G{{r}}}}{{\\tfrac12\\G{{M}}\\G{{R}}^2}}\\,\\G{{\\Delta t}} = \\C{{{qty(key, RAD)[1:-1]}}}$"
        fig = figs.plot2d([figs.path(figs.circle2(0, 0, 1.0), "object"), figs.path(figs.circle2(0, 0, 0.4), "muted"), figs.path([(0, 0), (0.4, 0)], "muted", dash=True),
                           _arrow((0.4, 0), (0.4, -1.4), "given")],
                          [figs.lab2(0.7, -0.8, "F", "given"), figs.lab2(0.2, 0.15, "r", "muted"), figs.lab2(0.85, 0.35, "R", "muted")], xr=[-1.5, 1.8], yr=[-1.8, 1.4])
    else:
        th = sp_["theta"]
        key = F * R * math.sin(math.radians(th)) * dt / I
        stem = (f"A uniform disk of radius $R = {_d(R)}\\ \\mathrm{{m}}$ and mass $M = {M}\\ \\mathrm{{kg}}$ is mounted on a nearly frictionless fixed axle and starts at rest. "
                f"A cord attached to a point on the rim is pulled with a constant force of magnitude $F = {F}\\ \\mathrm{{N}}$ that makes an angle "
                f"$\\theta = {th}^\\circ$ with the radius drawn to that point (the angle stays the same as the disk turns). "
                f"The moment of inertia of the disk is $I = \\tfrac12 M R^2$. What is the angular speed $\\omega$ after $\\Delta t = {dt}\\ \\mathrm{{s}}$?")
        given = [f"$R = {_d(R)}\\ \\mathrm{{m}}$, $M = {M}\\ \\mathrm{{kg}}$, $I = \\tfrac12 M R^2$", f"$F = {F}\\ \\mathrm{{N}}$ at $\\theta = {th}^\\circ$ to the radius",
                 f"$\\Delta t = {dt}\\ \\mathrm{{s}}$"]
        s, c = math.sin(math.radians(th)), math.cos(math.radians(th))
        cands = [opt(F * R * dt / I, "Ignored the angle: used the full F R as if the force were perpendicular to the radius", "ignore_angle", unit=RAD),
                 opt(F * R * c * dt / I, "Used cos θ for the perpendicular part (θ is measured from the radius, so it is sin θ)", "cos_arm", unit=RAD),
                 opt(F * R * s / I, "Stopped at α and never multiplied by Δt", "alpha_only", unit=RAD),
                 opt(F * R * s * dt / (M * R * R), "Used I = M R² for the disk", "hoop", unit=RAD),
                 opt(F * s * dt / I, "Forgot the lever arm R in the torque", "no_lever", unit=RAD)]
        method = [r"Only the part of $\vec F$ perpendicular to the radius twists the disk: $\tau_z = R F\sin\theta$ ($\theta$ from the radius)",
                  r"$I = \tfrac12 M R^2$ as given",
                  r"$\alpha = \tau/I$, $\omega = \alpha\,\Delta t$ from rest"]
        worked = f"$\\F{{\\omega}} = \\dfrac{{\\G{{R}}\\,\\G{{F}}\\sin\\G{{{th}^\\circ}}}}{{\\tfrac12\\G{{M}}\\G{{R}}^2}}\\,\\G{{\\Delta t}} = \\C{{{qty(key, RAD)[1:-1]}}}$"
        rad = math.radians(th)
        P = (1.0, 0.0)
        end = (P[0] + 1.3 * math.cos(rad), P[1] - 1.3 * math.sin(rad))     # force at angle theta from the outward radius, turning clockwise
        fig = figs.plot2d([figs.path(figs.circle2(0, 0, 1.0), "object"), figs.path([(0, 0), (1.0, 0)], "muted", dash=True), _arrow(P, end, "given")],
                          [figs.lab2(end[0] + 0.1, end[1] - 0.3, "F", "given"), figs.lab2(0.5, 0.15, "R", "muted")], xr=[-1.5, 2.6], yr=[-1.9, 1.4])
    if not (3 <= key <= 200):
        raise Retry
    return Question(
        archetype="trq.disk_pull_offset", topic="TRQ", stem=stem, given=given, find=r"$\omega$ (rad/s)", options=build(right(key, unit=RAD), cands),
        worked=worked, figure=fig, answer=key, meta={"spec": dict(sp_)}, source="Practice Final 21 (tweak from the practice exam 3 'how to tweak' list: force at radius r < R)",
        method=method, twist=f"{lever_name(4)}: the force no longer acts tangentially at the rim, so the lever arm is not R.")


def gen_disk_pull_offset(rng):
    return make_disk_pull_offset(draw_offset(rng))


# ======================================================================================== trq.two_forces_rod (lever 1)
def draw_rod(rng: random.Random) -> dict:
    L = rng.choice([1.2, 1.4, 1.6, 1.8, 2.0])
    return {"M": rng.randrange(2, 9), "L": L, "F1": rng.randrange(40, 91, 5), "th1": rng.choice([15, 20, 25, 30, 35, 40]),
            "F2": rng.randrange(40, 91, 5), "th2": rng.choice([45, 50, 55, 60, 65]), "d": round(L * rng.choice([0.4, 0.5, 0.6, 0.65, 0.75]), 2),
            "s1": rng.choice([1, -1]), "s2": rng.choice([1, -1]), "c1": rng.choice([1, -1]), "c2": rng.choice([1, -1]), "g": 10.0}


def _rod_fig(sp_: dict) -> dict:
    L, d = sp_["L"], sp_["d"]
    sc = 0.45 * L
    def f(x, th, s, c):
        t = math.radians(th)
        return _arrow((x, 0), (x + c * sc * math.cos(t), s * sc * math.sin(t)), "given" if x == L else "find")
    ps = [figs.path([(0, 0), (L, 0)], "object"), f(L, sp_["th1"], sp_["s1"], sp_["c1"]), f(d, sp_["th2"], sp_["s2"], sp_["c2"])]
    labs = [figs.lab2(0, -0.25 * L, "A", "ink"), figs.lab2(L + 0.2 * L * sp_["c1"], sp_["s1"] * 0.5 * L, "F1", "given"),
            figs.lab2(d + 0.2 * L * sp_["c2"], sp_["s2"] * 0.5 * L, "F2", "find")]
    return figs.plot2d(ps, labs, xr=[-0.5 * L, 1.8 * L], yr=[-0.8 * L, 0.8 * L])


def _rod_alpha(sp_: dict, *, I_cm=False, gravity=True, trig="sin", sign2=1, g_arm=0.5) -> float:
    M, L, g = sp_["M"], sp_["L"], sp_["g"]
    fn = math.sin if trig == "sin" else math.cos
    tau = sp_["s1"] * sp_["F1"] * L * fn(math.radians(sp_["th1"])) + sign2 * sp_["s2"] * sp_["F2"] * sp_["d"] * fn(math.radians(sp_["th2"]))
    if gravity:
        tau -= M * g * L * g_arm
    I = M * L * L / 12 if I_cm else M * L * L / 3
    return tau / I


def make_two_forces_rod(sp_: dict) -> Question:
    M, L, g = sp_["M"], sp_["L"], sp_["g"]
    if not (0 < sp_["d"] < L):
        raise Retry
    key = _rod_alpha(sp_)
    if abs(key) < 2 or abs(key) > 150:
        raise Retry
    V = lambda a: (0.0, 0.0, a)      # noqa: E731
    cands = [
        opt(V(_rod_alpha(sp_, I_cm=True)), "Used I about the center of mass (M L²/12) although the rod turns about the pivot", "I_cm", unit=RAD2),
        opt(V(_rod_alpha(sp_, gravity=False)), "Left out the torque of the rod's weight about the pivot", "no_gravity", unit=RAD2),
        opt(V(_rod_alpha(sp_, trig="cos")), "Used cos θ for the perpendicular part of each force (θ is measured from the rod: sin θ)", "cos_for_sin", unit=RAD2),
        opt(V(_rod_alpha(sp_, sign2=-1)), "Got the turning sense of F2 backwards (CW/CCW slip)", "sign_F2", unit=RAD2),
        opt(V(_rod_alpha(sp_, g_arm=1.0)), "Put the rod's weight at the far end (lever arm L) instead of at its center (L/2)", "g_arm", unit=RAD2),
    ]
    def phr(s, c):
        return f"{'upward' if s > 0 else 'downward'} and {'away from' if c > 0 else 'toward'} the pivot"
    stem = (f"A uniform rod of mass $M = {M}\\ \\mathrm{{kg}}$ and length $L = {_d(L, 1)}\\ \\mathrm{{m}}$ lies along the $x$ axis, pivoted on a frictionless "
            f"hinge at its left end A (the origin); $\\hat z$ points out of the page. Force $\\vec F_1$ of magnitude ${sp_['F1']}\\ \\mathrm{{N}}$ acts at the right end and "
            f"makes $\\theta_1 = {sp_['th1']}^\\circ$ with the rod, pointing {phr(sp_['s1'], sp_['c1'])}. Force $\\vec F_2$ of magnitude ${sp_['F2']}\\ \\mathrm{{N}}$ acts at "
            f"$d = {_d(sp_['d'])}\\ \\mathrm{{m}}$ from the pivot and makes $\\theta_2 = {sp_['th2']}^\\circ$ with the rod, pointing {phr(sp_['s2'], sp_['c2'])}. "
            f"Gravity is $\\vec g = \\langle 0,\\ -{g:g},\\ 0\\rangle\\ \\mathrm{{m/s^2}}$ and the moment of inertia of a rod about its center of mass is "
            "$I_{\\text{cm}} = \\tfrac{1}{12} M L^2$. What is the angular acceleration of the rod about the pivot (at the instant shown)?")
    given = [f"$M = {M}\\ \\mathrm{{kg}}$, $L = {_d(L, 1)}\\ \\mathrm{{m}}$", f"$F_1 = {sp_['F1']}\\ \\mathrm{{N}}$ at the end, $\\theta_1 = {sp_['th1']}^\\circ$ to the rod",
             f"$F_2 = {sp_['F2']}\\ \\mathrm{{N}}$ at $d = {_d(sp_['d'])}\\ \\mathrm{{m}}$, $\\theta_2 = {sp_['th2']}^\\circ$ to the rod",
             f"$g = {g:g}\\ \\mathrm{{m/s^2}}$ (down)", "$I_{\\text{cm}} = \\tfrac{1}{12} M L^2$"]
    return Question(
        archetype="trq.two_forces_rod", topic="TRQ", stem=stem, given=given, find=r"$\vec\alpha$ about the pivot",
        options=build(Option(vecq(V(key), RAD2), V(key), "correct", ""), cands),
        worked=(f"$\\F{{\\alpha_z}} = \\dfrac{{\\tau_1+\\tau_2+\\tau_g}}{{I_{{\\text{{pivot}}}}}},\\ I_{{\\text{{pivot}}}} = \\tfrac1{{12}}\\G{{M}}\\G{{L}}^2 + \\G{{M}}(\\G{{L}}/2)^2 "
                f"= \\tfrac13 M L^2,\\ \\tau_g = -M g\\,L/2 \\Rightarrow \\C{{{fmt_num(key)}\\ \\mathrm{{rad/s^2}}}}$"),
        figure=_rod_fig(sp_), answer=V(key), meta={"spec": dict(sp_)},
        source="Practice Final 26 (tweak seen on F25 #26 and S26 #26: pivoted rod, parallel axis)",
        method=[r"Torque about the pivot from each force: $\tau_z = r\,F\sin\theta$ (angle measured from the rod), signed with $\hat z$ out of the page",
                r"The rod's weight acts at its center: $\tau_g = -M g\,(L/2)$",
                r"$I_{\text{pivot}} = I_{\text{cm}} + M(L/2)^2 = \tfrac13 M L^2$ (parallel axis), then $\alpha_z = \tau_{\text{net},z}/I$"],
        twist=f"{lever_name(1)}: a pivoted rod replaces the disk, so gravity counts and the moment of inertia is taken about the pivot (parallel axis).")


def gen_two_forces_rod(rng):
    return make_two_forces_rod(draw_rod(rng))


# ======================================================================================== trq.pulley_accel (lever 5)
def draw_pulley_accel(rng: random.Random) -> dict:
    muk = rng.choice([0.10, 0.15, 0.20, 0.25, 0.30])
    out = {"m1": rng.randrange(10, 41, 2), "m2": rng.randrange(20, 71, 2), "M": rng.randrange(10, 31, 1), "R": rng.choice([0.25, 0.30, 0.40, 0.50]),
           "muk": muk, "mus": round(muk + rng.choice([0.05, 0.10, 0.15]), 2), "g": constants.G_FIELD,
           "form": rng.choice(["table", "table", "incline"]), "ask": rng.choice(["a", "a", "T1", "T2", "alpha"])}
    if out["form"] == "incline":
        out["th"] = float(rng.choice([20, 25, 30, 35, 40]))
    return out


def _pa_parts(sp_: dict, mu=None, Mi=None, sin_on=True, cos_on=True):
    """(a, T1, T2) for block 1 on the table or incline (pulled up it), block 2 hanging, pulley a uniform disk (Mi = effective mass M/2)."""
    m1, m2, M, g = sp_["m1"], sp_["m2"], sp_["M"], sp_["g"]
    mu = sp_["muk"] if mu is None else mu
    Mi = M / 2 if Mi is None else Mi
    th = math.radians(sp_.get("th", 0.0))
    s_, c_ = (math.sin(th) if sin_on else 0.0), (math.cos(th) if cos_on else 1.0)
    a = (m2 - m1 * s_ - mu * m1 * c_) * g / (m1 + m2 + Mi)
    T1 = m1 * (a + g * s_ + mu * g * c_)
    T2 = m2 * (g - a)
    return a, T1, T2


def make_pulley_accel(sp_: dict) -> Question:
    m1, m2, M, R, muk, mus, g = (sp_[k] for k in ("m1", "m2", "M", "R", "muk", "mus", "g"))
    form, ask = sp_.get("form", "table"), sp_.get("ask", "a")
    th = sp_.get("th", 0.0)
    a, T1, T2 = _pa_parts(sp_)
    a_st = _pa_parts(sp_, mu=mus)[0]
    if a < 0.4 or a_st <= 0.05:
        raise Retry
    inc = form == "incline"
    pick_ = {"a": 0, "T1": 1, "T2": 2}
    U = {"a": "m/s^2", "T1": "N", "T2": "N", "alpha": RAD2}[ask]

    def val(parts):
        return parts[0] / R if ask == "alpha" else parts[pick_[ask]]

    key = val((a, T1, T2))
    cands = [
        opt(val(_pa_parts(sp_, Mi=0.0)), "Took T₁ = T₂, ignoring the massive pulley's inertia", "T_equal", unit=U),
        opt(val(_pa_parts(sp_, mu=0.0)), "Left out the friction on block 1", "no_friction", unit=U),
        opt(val(_pa_parts(sp_, mu=mus)), "Used the static coefficient for a block that is sliding", "mu_static", unit=U),
        opt(val(_pa_parts(sp_, Mi=M)), "Treated the pulley like a block (added M, not ½M, to the total mass)", "pulley_block", unit=U),
    ]
    if inc:
        cands += [opt(val(_pa_parts(sp_, sin_on=False)), "Left out the component of block 1's weight along the incline", "no_sin", unit=U),
                  opt(val(_pa_parts(sp_, cos_on=False)), "Used N = m₁g on the incline instead of m₁g cos θ", "no_cos", unit=U)]
    if ask == "a":
        if not inc:
            cands.append(opt((m2 * (1 - muk) * g) / (m1 + m2 + M / 2), "Put the friction on the hanging block instead of the table block", "fric_hanging", unit=U))
    elif ask == "T1":
        cands += [opt(T2, "Gave the tension on the hanging side, T₂", "other_T", unit=U),
                  opt(m2 * g, "Took the tension as the hanging block's weight", "weight", unit=U),
                  opt(m1 * (a + muk * g * math.cos(math.radians(th))) if inc else m1 * a, "Left out the forces opposing block 1 in its equation (gave m₁a only)" if not inc else "Left out the weight component along the incline in block 1's equation", "partial", unit=U)]
    elif ask == "T2":
        cands += [opt(T1, "Gave the tension on block 1's side, T₁", "other_T", unit=U),
                  opt(m2 * g, "Took the tension as the hanging block's weight (it accelerates, so T₂ < m₂g)", "weight", unit=U),
                  opt(m2 * (g + a), "Added m₂a instead of subtracting it", "plus_a", unit=U)]
    else:
        cands += [opt(a * R, "Multiplied a by R instead of dividing", "aR", unit=U),
                  opt(a / (2 * R), "Divided by the diameter", "diam", unit=U),
                  opt(a, "Gave the linear acceleration a as α", "a_as_alpha", unit=U)]
    if inc:
        where = (f"A block of mass $m_1 = {m1}\\ \\mathrm{{kg}}$ is on a ramp inclined at ${th:g}^\\circ$ to the horizontal. It is connected by a light rope that runs "
                 f"parallel to the ramp and over a cylindrical pulley at the top to a hanging block of mass $m_2 = {m2}\\ \\mathrm{{kg}}$, which pulls block 1 up the ramp. ")
        surf = "the ramp"
    else:
        where = (f"A block of mass $m_1 = {m1}\\ \\mathrm{{kg}}$ slides on a horizontal tabletop. It is connected by a light rope that runs parallel to the table "
                 f"and over a cylindrical pulley at the edge to a hanging block of mass $m_2 = {m2}\\ \\mathrm{{kg}}$. ")
        surf = "the table"
    question = {"a": "What is the magnitude of the acceleration $a$ of the blocks once they are moving?",
                "T1": "What is the tension $T_1$ in the rope between block 1 and the pulley once the blocks are moving?",
                "T2": "What is the tension $T_2$ in the rope between the pulley and the hanging block once the blocks are moving?",
                "alpha": "What is the magnitude of the angular acceleration $\\alpha$ of the pulley once the blocks are moving?"}[ask]
    stem = (where + f"The pulley is a uniform disk of mass $M = {M}\\ \\mathrm{{kg}}$ and radius $R = {_d(R)}\\ \\mathrm{{m}}$ on a frictionless axle; the rope does not slip on it. "
            f"The coefficients of friction between block 1 and {surf} are $\\mu_s = {_d(mus)}$ and $\\mu_k = {_d(muk)}$. The moment of inertia of the pulley is "
            f"$I = \\tfrac12 M R^2$. Use $g = {g:g}\\ \\mathrm{{m/s^2}}$. " + question)
    given = [f"$m_1 = {m1}\\ \\mathrm{{kg}}$ (on {surf}{f', {th:g}°' if inc else ''}), $m_2 = {m2}\\ \\mathrm{{kg}}$ (hanging)",
             f"pulley $M = {M}\\ \\mathrm{{kg}}$, $R = {_d(R)}\\ \\mathrm{{m}}$, $I = \\tfrac12 M R^2$", f"$\\mu_s = {_d(mus)}$, $\\mu_k = {_d(muk)}$", f"$g = {g:g}\\ \\mathrm{{m/s^2}}$"]
    fig = None
    if not inc:
        ps = [figs.path(figs.circle2(0, 0, 0.5), "object"), figs.path([(-3.0, 0.5), (0, 0.5)], "muted"), figs.path([(-1.9, 0.5), (0, 0.5)], "ink"),
              figs.path([(0.5, 0), (0.5, -1.7)], "ink"), figs.path([(-2.5, 0.5), (-1.9, 0.5), (-1.9, 1.1), (-2.5, 1.1)], "given", closed=True, fill=True),
              figs.path([(0.15, -1.7), (0.85, -1.7), (0.85, -2.4), (0.15, -2.4)], "find", closed=True, fill=True), _arrow((-1.6, 1.4), (-0.8, 1.4), "ink")]
        labs = [figs.lab2(-2.2, 1.35, "m1", "given"), figs.lab2(0.5, -2.7, "m2", "find"), figs.lab2(0, 0, "M", "object"), figs.lab2(-1.2, 1.7, "a", "ink")]
        fig = figs.plot2d(ps, labs, xr=[-3.2, 2.0], yr=[-3.2, 2.2])
    sn = "m_1 g\\sin\\theta + " if inc else ""
    cs = "\\cos\\theta" if inc else ""
    w = (f"$a = \\dfrac{{m_2 g - {sn}\\mu_k m_1 g{cs}}}{{m_1 + m_2 + \\tfrac12 M}} = {fmt_num(a)}\\ \\mathrm{{m/s^2}}$")
    w += {"a": f"$\\;\\Rightarrow\\; \\F{{a}} = \\C{{{qty(key, U)[1:-1]}}}$",
          "T1": f"; $\\F{{T_1}} = m_1(a + {'g\\sin\\theta + ' if inc else ''}\\mu_k g{cs}) = \\C{{{qty(key, U)[1:-1]}}}$",
          "T2": f"; $\\F{{T_2}} = m_2(g - a) = \\C{{{qty(key, U)[1:-1]}}}$",
          "alpha": f"; $\\F{{\\alpha}} = a/R = \\C{{{qty(key, U)[1:-1]}}}$"}[ask]
    twist_bits = []
    if inc:
        twist_bits.append("block 1 is pulled up a ramp with friction")
    else:
        twist_bits.append("block 1 slides on a table with friction")
    if ask != "a":
        twist_bits.append({"T1": "the tension T₁ is asked", "T2": "the tension T₂ is asked", "alpha": "the pulley's angular acceleration is asked"}[ask])
    return Question(
        archetype="trq.pulley_accel", topic="TRQ", stem=stem, given=given, find={"a": r"$a$", "T1": r"$T_1$", "T2": r"$T_2$", "alpha": r"$\alpha$"}[ask],
        options=build(right(key, unit=U), cands), worked=w, figure=fig, answer=key, meta={"spec": dict(sp_)},
        source="Practice Final 25 (final tweak: solve for the tensions, acceleration and angular acceleration; one block on a table or ramp with friction)",
        method=[(r"Block 1: $T_1 - m_1 g\sin\theta - \mu_k m_1 g\cos\theta = m_1 a$ (sliding up the ramp)" if inc else r"Block 1: $T_1 - \mu_k m_1 g = m_1 a$ (sliding, so kinetic friction)")
                + r"; block 2: $m_2 g - T_2 = m_2 a$",
                r"Pulley: $(T_2 - T_1)R = I\alpha = \tfrac12 M R^2\,(a/R)$, so $T_2 - T_1 = \tfrac12 M a$ (the tensions differ)",
                r"Add the three equations for $a$; then back-substitute for $T_1$, $T_2$, or $\alpha = a/R$"],
        twist=f"{lever_name(5)}: " + "; ".join(twist_bits) + ", and you solve the equations instead of choosing them.")


def gen_pulley_accel(rng):
    return make_pulley_accel(draw_pulley_accel(rng))


ARCHETYPES = [
    Archetype("trq.disk_pull", "TRQ", "Disk pulled by a tangential string: angular speed", gen_disk_pull),
    Archetype("trq.pulley_eqs", "TRQ", "Massive pulley and two blocks: choose the equation set", gen_pulley_eqs),
    Archetype("trq.two_forces", "TRQ", "Disk with two forces: angular acceleration (symbolic)", gen_two_forces),
    Archetype("trq.disk_pull_obj", "TRQ", "Same pull on another object (stick, hoop, sphere)", gen_disk_pull_obj, "object", 1),
    Archetype("trq.disk_pull_offset", "TRQ", "Pull at a smaller radius (another point of application)", gen_disk_pull_offset, "offset", 4),
    Archetype("trq.two_forces_rod", "TRQ", "Pivoted rod, two angled forces plus gravity", gen_two_forces_rod, "rod", 1),
    Archetype("trq.pulley_accel", "TRQ", "Block on a table or ramp with friction + hanging block over a massive pulley: a, T₁, T₂ or α", gen_pulley_accel, "friction", 5),
    Archetype("trq.disk_spin", "TRQ", "Disk already spinning (or initial speed asked) pulled by a string: angular speed", gen_disk_spin, "spinning", 2),
]

# audit rubric means (docs/DIFFICULTY_AUDIT.md section 4, rounded to 0.1)
DIFFICULTY = {"trq.disk_pull": 1.4, "trq.pulley_eqs": 2.4, "trq.two_forces": 2.4, "trq.disk_pull_obj": 2.0,
              "trq.disk_pull_offset": 2.0, "trq.two_forces_rod": 3.2, "trq.pulley_accel": 2.6, "trq.disk_spin": 1.8}
