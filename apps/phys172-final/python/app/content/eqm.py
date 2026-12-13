"""Slot EQM: static equilibrium of a hinged rod (practice-final problem 27 and tweaks).

  eqm.rod_cable   PF 27   uniform horizontal rod, hinge at the wall, cable at angle theta to the far end: tension, symbolic
                          M g/(2 sin th) or numeric (past finals F24, S24, S25, F25, S26 #23)
  eqm.rod_tweak   lever 4 final P27 tweaks: the hinge's force components or its magnitude (tau_net = 0 and F_net = 0 together).
                          make_rod_tweak also reads the older hand / hanging-mass / attachment-point specs.

Past finals covered (finals.toml): eqm.rod_cable PF26 #27, S24 #23, F24 #23, S25 #23, F25 #23, S26 #23; eqm.rod_tweak S26 #24.
Independent solver: tests/solver_eqm.py (sympy.solve on tau = 0 and F = 0 with explicit r x F).
"""
from __future__ import annotations

import math
import random

import sympy as sp

from . import constants, figs
from .base import Archetype, Question, Retry, build, fmt_num, lever_name, opt, qty, right, M as Msym

Ms, gs, TH = (sp.Symbol(n, positive=True) for n in ("M", "g", "theta"))
N, MG = "N", r"\,Mg"


def _fig(th_deg: float, d_frac: float = 1.0, hang: bool = False, hand: bool = False) -> dict:
    th = math.radians(th_deg)
    ln = min(d_frac * 3.0 / math.cos(th), 2.6 / math.sin(th), 3.4)
    P = (3.0 * d_frac, 0.0)
    Q = (P[0] - ln * math.cos(th), ln * math.sin(th))
    ps = [figs.path([(0, -0.8), (0, 3.0)], "muted"), figs.path([(0, 0), (3.0, 0)], "object")]
    labs = [figs.lab2(1.5, -0.35, "rod", "object")]
    if hand:
        ps.append(figs.path([(P[0], -1.1), (P[0], -0.15)], "find", arrow=True))
        labs.append(figs.lab2(P[0] + 0.3, -0.7, "F", "find"))
    else:
        ps.append(figs.path([P, Q], "given"))
        labs.append(figs.lab2(P[0] - 0.9, 0.2, "θ", "given"))
        labs.append(figs.lab2((P[0] + Q[0]) / 2 + 0.25, (P[1] + Q[1]) / 2 + 0.2, "cable", "given"))
    if hang:
        ps.append(figs.path([(2.75, -0.2), (3.25, -0.2), (3.25, -0.7), (2.75, -0.7)], "find", closed=True, fill=True))
        labs.append(figs.lab2(3.55, -0.5, "m", "find"))
    labs.append(figs.lab2(-0.2, 0.2, "hinge", "ink"))
    return figs.plot2d(ps, labs, xr=[-0.8, 4.2], yr=[-1.4, 3.4])


# ======================================================================================== eqm.rod_cable (PF 27)
def draw_rod_cable(rng: random.Random) -> dict:
    if rng.random() < 0.4:
        return {"mode": "sym", "frm": rng.choice(["horizontal", "rod"])}
    return {"mode": "num", "frm": rng.choice(["horizontal", "rod"]), "M": rng.randrange(8, 31), "L": rng.choice([1.2, 1.4, 1.6, 1.8, 2.0, 2.4]),
            "th": rng.choice([25, 30, 35, 40, 50, 55, 60, 65, 70, 75, 80]), "g": constants.G_FIELD}


def make_rod_cable(sp_: dict) -> Question:
    sym = sp_["mode"] == "sym"
    where = ("the cable connects to the ceiling, with the cable making angle $\\theta$ with the horizontal" if sp_["frm"] == "horizontal" else
             "the cable is attached to the wall and makes angle $\\theta$ with the rod")
    if sym:
        M_, g_, th = Ms, gs, TH
        key = M_ * g_ / (2 * sp.sin(th))
        cands = [opt(M_ * g_ * sp.sin(th), "Balanced torques with the wrong lever arms: it leaves out the factor from the weight acting at the middle", "arms"),
                 opt(M_ * g_ / (2 * sp.cos(th)), "Used the horizontal component of the tension for the torque (cosine instead of sine)", "cos"),
                 opt(M_ * g_, "Balanced only the vertical forces, as if the cable pulled straight up", "vertical_only"),
                 opt(M_ * g_ * sp.cos(th), "Wrong component and no lever arm at all", "cos_noarm")]
        stem = ("A uniform rod of mass $M$ and length $L$ is held horizontal, with one end anchored to the wall by a hinge $A$ that allows the rod to rotate "
                f"freely in the $x$-$y$ plane. The other end is fastened to a cable; {where}. Gravity is $g$. What is the magnitude of the tension force $F_T$ in the cable?")
        given = ["uniform rod: mass $M$, length $L$", r"cable at the far end, angle $\theta$", "rod is horizontal and at rest (equilibrium)"]
        options = build(right(key), cands)
        worked = ("Torques about the hinge (the unknown hinge force has zero lever arm): "
                  r"$\F{F_T}\sin\theta\,L - \G{M} g\,\tfrac{L}{2} = 0 \Rightarrow \C{F_T = \dfrac{Mg}{2\sin\theta}}$")
        th_deg, ans = 55, key
    else:
        M_, L_, th_deg, g_ = sp_["M"], sp_["L"], sp_["th"], sp_["g"]
        t = math.radians(th_deg)
        key = M_ * g_ / (2 * math.sin(t))
        pool = [("cos", M_ * g_ / (2 * math.cos(t)), "Used the horizontal component of the tension for the torque (cosine instead of sine)"),
                ("no_half", M_ * g_ / math.sin(t), "Treated the weight as acting at the far end, so the factor ½ from the middle is missing"),
                ("half_weight", M_ * g_ / 2, "Ignored the angle: took the cable's pull to be just half the weight"),
                ("vertical_only", M_ * g_, "Balanced only the vertical forces, as if the cable pulled straight up"),
                ("cos_noarm", M_ * g_ / math.cos(t), "Used the cosine and also dropped the ½ from the weight acting at the middle"),
                ("double", 2 * M_ * g_ / math.sin(t), "Used twice the rod's weight in the torque balance")]
        random.Random(f"{M_}{th_deg}{L_}").shuffle(pool)
        cands = [opt(v, w, tag, unit=N) for tag, v, w in pool]
        options = build(right(key, unit=N), cands)
        stem = (f"A uniform rod of mass $M = {M_}\\ \\mathrm{{kg}}$ and length $L = {L_:g}\\ \\mathrm{{m}}$ is held horizontal with one end anchored to the wall by a hinge "
                f"that allows the rod to rotate freely in the $x$-$y$ plane. The other end is fastened to a cable; {where.replace(chr(92) + 'theta', chr(92) + 'theta = ' + str(th_deg) + '^\\circ')}. "
                f"Use $g = {g_:g}\\ \\mathrm{{m/s^2}}$. What is the magnitude of the tension force $F_T$ in the cable? Select the closest answer.")
        given = [f"$M = {M_}\\ \\mathrm{{kg}}$, $L = {L_:g}\\ \\mathrm{{m}}$", f"$\\theta = {th_deg}^\\circ$", f"$g = {g_:g}\\ \\mathrm{{m/s^2}}$"]
        worked = (f"$\\F{{F_T}} = \\dfrac{{\\G{{M}} g}}{{2\\sin\\G{{\\theta}}}} = \\dfrac{{{M_}\\times{g_:g}}}{{2\\sin {th_deg}^\\circ}} = \\C{{{qty(key, N)[1:-1]}}}$ "
                  "(torques about the hinge; the weight acts at the middle)")
        ans = key
    return Question(
        archetype="eqm.rod_cable", topic="EQM", stem=stem, given=given, find=r"$|F_T|$" + ("" if sym else " (N)"), options=options, worked=worked,
        figure=_fig(th_deg), answer=ans, meta={"spec": dict(sp_)},
        source="Practice Final 27" + ("" if sym else " (numbers version: F24, S24, S25 #23)"),
        method=[r"Equilibrium: $\vec\tau_{\text{net}} = 0$ and $\vec F_{\text{net}} = 0$; take torques about the hinge so its unknown force drops out",
                r"Weight acts at the middle (lever arm $L/2$); only the vertical part of the tension, $F_T\sin\theta$, has a torque (lever arm $L$)",
                r"$F_T\sin\theta\,L = Mg\,L/2$"])


def gen_rod_cable(rng):
    return make_rod_cable(draw_rod_cable(rng))


# ======================================================================================== eqm.rod_tweak (lever 4)
def draw_rod_tweak(rng: random.Random) -> dict:
    """Final P27 tweaks only: the same rod and cable, asking the hinge force's components or its magnitude.
    make_rod_tweak still reads the older hand / hanging-mass / attachment-point specs."""
    return {"kind": "cable", "ask": rng.choice(["Hx", "Hy", "H", "H"]), "M": rng.randrange(8, 31, 2), "m": 0, "f": 1.0,
            "th": rng.choice([30, 35, 40, 50, 55, 60, 65]), "L": rng.choice([1.2, 1.5, 1.6, 1.8, 2.0, 2.4]), "g": constants.G_FIELD}


def _T(M_, m, f, th, g):
    return (M_ / 2 + m) * g / (f * math.sin(math.radians(th)))


def make_rod_tweak(sp_: dict) -> Question:
    M_, L, g_ = sp_["M"], sp_["L"], sp_["g"]
    if sp_["kind"] == "hand":
        f = sp_["f"]
        c = 1 / (2 * f)
        key = c * M_ * g_
        cands = [opt(f * M_ * g_ / 2, "Multiplied by the distance fraction instead of dividing by it", "times_f", unit=N),
                 opt(M_ * g_ / 2, "Treated the hand as if it held the far end (lever arm L)", "end_arm", unit=N),
                 opt(M_ * g_ / f, "Put the rod's weight at the far end, so the ½ from the middle is missing", "weight_end", unit=N),
                 opt(M_ * g_, "Balanced only the vertical forces and ignored the hinge's share", "vertical_only", unit=N),
                 opt(M_ * g_ * (1 - f), "Used the leftover length (1 − fraction) as the lever arm of the hand", "leftover", unit=N)]
        options = build(right(key, unit=N), cands)
        stem = (f"A uniform rod of mass $M = {M_}\\ \\mathrm{{kg}}$ and length $L = {L:g}\\ \\mathrm{{m}}$ is held horizontal, with one end anchored to the wall by a hinge "
                f"that allows the rod to rotate freely in the $x$-$y$ plane. Instead of a cable, a hand pushes straight up on the rod at a distance $d = {f * L:.2f}\\ \\mathrm{{m}}$ "
                f"from the hinge. Use $g = {g_:g}\\ \\mathrm{{m/s^2}}$. What is the magnitude of the upward force the hand exerts? Select the closest answer.")
        given = [f"$M = {M_}\\ \\mathrm{{kg}}$, $L = {L:g}\\ \\mathrm{{m}}$", f"hand at $d = {f * L:.2f}\\ \\mathrm{{m}}$ from the hinge, vertical", f"$g = {g_:g}\\ \\mathrm{{m/s^2}}$"]
        worked = (f"Torques about the hinge: $\\F{{F}}\\,\\G{{d}} = \\G{{M}} g\\,\\tfrac{{L}}{{2}} \\Rightarrow F = \\dfrac{{{M_}\\times{g_:g}\\times{L / 2:.2f}}}{{{f * L:.2f}}} = \\C{{{qty(key, N)[1:-1]}}}$")
        fig, ask = _fig(45, f, hand=True), "F"
        method = [r"Take torques about the hinge so its unknown force drops out",
                  r"The weight acts at the middle ($L/2$); the hand's force is vertical, so its lever arm is the full distance $d$",
                  r"$F\,d = Mg\,L/2$"]
        twist = f"{lever_name(4)}: a vertical hand force at a distance $d$ replaces the angled cable."
    else:
        m, f, th, ask = sp_["m"], sp_["f"], sp_["th"], sp_["ask"]
        t = math.radians(th)
        T = _T(M_, m, f, th, g_)
        Hy = (M_ + m) * g_ - T * math.sin(t)
        Hx = T * math.cos(t)
        if (m == 0 and f == 1.0 and ask == "T") or Hy < 0.1 * (M_ + m) * g_:
            raise Retry
        Tw = (M_ + m) * g_ / (f * math.sin(t))                              # weight of the rod put at the far end
        if ask == "T":
            key = T
            pool = [("weight_end", Tw, "Put the rod's weight at the far end instead of at its middle"),
                    ("cos", (M_ / 2 + m) * g_ / (f * math.cos(t)), "Used the horizontal component of the tension for the torque (cosine instead of sine)"),
                    ("no_f", (M_ / 2 + m) * g_ / math.sin(t), "Used the full length as the cable's lever arm although it is attached closer to the hinge"),
                    ("vertical_only", (M_ + m) * g_, "Balanced only the vertical forces, as if the cable pulled straight up"),
                    ("no_mass", M_ * g_ / (2 * f * math.sin(t)), "Left the hanging mass out of the torque balance"),
                    ("no_sin", (M_ / 2 + m) * g_ / f, "Forgot to take the vertical component of the tension")]
            fnd, what = r"$|F_T|$ (N)", "the magnitude of the tension force $F_T$ in the cable"
        elif ask == "Hy":
            key = Hy
            pool = [("forgot_T", (M_ + m) * g_, "Ignored the cable's vertical pull in the force balance"),
                    ("half", (M_ + m) * g_ / 2, "Assumed the hinge carries half the total weight"),
                    ("T_added", (M_ + m) * g_ + T * math.sin(t), "Added the cable's vertical pull to the weights instead of subtracting it"),
                    ("T_horizontal", Hx, "Gave the horizontal component of the hinge force instead of the vertical one"),
                    ("no_mass", M_ * g_ - T * math.sin(t), "Left the hanging mass out of the vertical force balance"),
                    ("weight_end", (M_ + m) * g_ - Tw * math.sin(t), "Used a tension found with the rod's weight at the far end"),
                    ("T_full", T, "Gave the cable tension instead of the hinge's vertical component"),
                    ("cos_y", abs((M_ + m) * g_ - T * math.cos(t)), "Used T cos θ as the cable's vertical part")]
            fnd, what = r"the upward component of the hinge force $F_{A,y}$ (N)", "the upward (vertical) component of the force the hinge exerts on the rod"
        elif ask == "H":
            key = math.hypot(Hx, Hy)
            pool = [("Hx_only", Hx, "Gave only the horizontal component of the hinge force"),
                    ("Hy_only", Hy, "Gave only the vertical component of the hinge force"),
                    ("sum", Hx + Hy, "Added the components instead of combining them with the Pythagorean theorem"),
                    ("T_full", T, "Gave the cable tension instead of the hinge force"),
                    ("weights", (M_ + m) * g_, "Gave the total weight instead of the hinge force"),
                    ("forgot_T_y", math.hypot(Hx, (M_ + m) * g_), "Ignored the cable's vertical pull when finding the vertical component")]
            fnd, what = r"$|\vec F_A|$ (N)", "the magnitude of the force the hinge exerts on the rod"
        else:
            key = Hx
            pool = [("T_full", T, "Gave the tension itself instead of its horizontal component"),
                    ("T_sin", T * math.sin(t), "Used the vertical component of the tension for the horizontal force balance"),
                    ("weight_end", Tw * math.cos(t), "Used a tension found with the rod's weight at the far end"),
                    ("no_f", (M_ / 2 + m) * g_ / math.sin(t) * math.cos(t), "Used a tension found without the cable's attachment point"),
                    ("no_mass", M_ * g_ / (2 * f * math.sin(t)) * math.cos(t), "Used a tension found without the hanging mass"),
                    ("weights", (M_ + m) * g_, "Gave the total weight instead of the horizontal force"),
                    ("Hy_instead", Hy, "Gave the vertical component of the hinge force instead of the horizontal one"),
                    ("tan", T * math.sin(t) / math.cos(t), "Used T sin θ / cos θ for the horizontal part")]
            fnd, what = r"the horizontal component of the hinge force $F_{A,x}$ (N)", "the horizontal component of the force the hinge exerts on the rod (magnitude)"
        pool = [p for p in pool if p[1] > 0.02 * (M_ + m) * g_ and not (p[0] in ("no_f",) and f == 1.0) and not (p[0] == "no_mass" and m == 0)]
        random.Random(f"{M_}{m}{f}{th}{ask}").shuffle(pool)
        options = build(right(key, unit=N), [opt(v, w, tag, unit=N) for tag, v, w in pool])
        att = "at the far end" if f == 1.0 else f"at a distance $d = {f * L:.2f}\\ \\mathrm{{m}}$ from the hinge"
        hang = f" A block of mass $m = {m}\\ \\mathrm{{kg}}$ hangs from the far end of the rod." if m else ""
        stem = (f"A uniform rod of mass $M = {M_}\\ \\mathrm{{kg}}$ and length $L = {L:g}\\ \\mathrm{{m}}$ is held horizontal, with one end anchored to the wall by a hinge "
                f"that allows the rod to rotate freely in the $x$-$y$ plane. A cable fastened to the rod {att} runs to the wall and makes angle $\\theta = {th}^\\circ$ with the rod.{hang} "
                f"Use $g = {g_:g}\\ \\mathrm{{m/s^2}}$. What is {what}? Select the closest answer.")
        given = [f"$M = {M_}\\ \\mathrm{{kg}}$, $L = {L:g}\\ \\mathrm{{m}}$", f"cable {att}, $\\theta = {th}^\\circ$"] + ([f"hanging $m = {m}\\ \\mathrm{{kg}}$ at the far end"] if m else []) + [f"$g = {g_:g}\\ \\mathrm{{m/s^2}}$"]
        tens = f"$\\F{{F_T}} = \\dfrac{{(M/2 + m)g}}{{f\\sin\\theta}} = {fmt_num(T)}\\ \\mathrm{{N}}$"
        worked = {"T": tens.replace("\\F{F_T}", "\\C{F_T}") + " (torques about the hinge)",
                  "Hy": f"Torques give $F_T = {fmt_num(T)}\\ \\mathrm{{N}}$; then $\\F{{F_{{A,y}}}} + F_T\\sin\\theta - (M + m)g = 0 \\Rightarrow F_{{A,y}} = \\C{{{qty(Hy, N)[1:-1]}}}$",
                  "Hx": f"Torques give $F_T = {fmt_num(T)}\\ \\mathrm{{N}}$; then $\\F{{F_{{A,x}}}} = F_T\\cos\\theta = \\C{{{qty(Hx, N)[1:-1]}}}$",
                  "H": (f"Torques give $F_T = {fmt_num(T)}\\ \\mathrm{{N}}$; $F_{{A,x}} = F_T\\cos\\theta = {fmt_num(Hx)}\\ \\mathrm{{N}}$, "
                        f"$F_{{A,y}} = (M + m)g - F_T\\sin\\theta = {fmt_num(Hy)}\\ \\mathrm{{N}}$; $\\F{{|\\vec F_A|}} = \\sqrt{{F_{{A,x}}^2 + F_{{A,y}}^2}} = \\C{{{qty(key, N)[1:-1]}}}$")}[ask]
        fig = _fig(th, f, hang=bool(m))
        method = [r"Torques about the hinge: weights at $L/2$ and $L$, the cable's vertical part $F_T\sin\theta$ at its attachment point",
                  r"Solve $F_T = (M/2 + m)g/(f\sin\theta)$ with $f = d/L$"] + \
            ([r"Then use $\vec F_{\text{net}} = 0$: the hinge supplies what the cable and the weights do not (components separately)"] if ask != "T" else [])
        if m == 0 and f == 1.0:
            twist = (f"{lever_name(4)}: same rod and cable, but the hinge's force is asked"
                     + (" (its magnitude)" if ask == "H" else "") + "; it needs both $\\tau_{\\text{net}} = 0$ and $\\vec F_{\\text{net}} = 0$.")
        else:
            twist = f"{lever_name(4)}: the attachment point and the forces change" + ("; the hinge's force needs both $\\tau_{\\text{net}} = 0$ and $F_{\\text{net}} = 0$." if ask != "T" else ".")
    return Question(
        archetype="eqm.rod_tweak", topic="EQM", stem=stem, given=given, find=fnd if sp_["kind"] != "hand" else r"$F$ (N)", options=options, worked=worked,
        figure=fig, answer=key, meta={"spec": dict(sp_)},
        source="Practice Final 27 (final tweak: the hinge force's horizontal and vertical components, or its magnitude)",
        method=method, twist=twist)


def gen_rod_tweak(rng):
    return make_rod_tweak(draw_rod_tweak(rng))


ARCHETYPES = [
    Archetype("eqm.rod_cable", "EQM", "Horizontal hinged rod held by a cable: tension", gen_rod_cable),
    Archetype("eqm.rod_tweak", "EQM", "Hinged rod and cable: hinge force components or magnitude", gen_rod_tweak, "attachment", 4),
]

DIFFICULTY = {"eqm.rod_cable": 2.0, "eqm.rod_tweak": 2.6}
