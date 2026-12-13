"""Slot RKE: rotational kinetic energy and rolling (practice-final problems 17 and 20 and tweaks).

  rke.roll_incline    PF 17  sphere (or other shape) rolling up an incline: omega at a fraction of the maximum height (symbolic)
  rke.box_machinery   PF 20  box with rotating machinery pulled by a string: K_rot = F d - M g h - Delta K_trans (number)
  rke.bm_object       lever 1 other object with a given I (disk + four masses on ice; disk + rod + beads lifted): omega
  rke.yoyo            lever 5 yo-yo pulled up by its string (final P20 tweak): omega
  rke.roll_down       lever 5 final P17 tweak: rolls down a ramp from rest, speed after a distance d at angle theta

Module-level make_*(spec) builders feed tests/test_anchors_trqrke.py; the independent solver is tests/solver_rke.py
(energy equations solved with sympy, moments of inertia by summation / integration).
"""
from __future__ import annotations

import math
import random

import sympy as sp

from . import constants, figs
from .base import Archetype, Option, Question, Retry, build, fmt_num, lever_name, opt, qty, right

WI = sp.Symbol("omega_i", positive=True)
RAD = "rad/s"
K_ROT = r"K_{\text{rot}}"
K_TRANS = r"K_{\text{trans}}"


def _d(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}"


def _arrow(p0, p1, role="given"):
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    return figs.path([p0, mid, p1], role, arrow=True)


# ======================================================================================== rke.roll_incline (PF 17)
SHAPES = {"sphere": (sp.Rational(2, 5), "solid sphere", r"I_{\text{sphere}} = \tfrac{2}{5} M R^2"),
          "cylinder": (sp.Rational(1, 2), "solid cylinder", r"I_{\text{cyl}} = \tfrac{1}{2} M R^2"),
          "hoop": (sp.Integer(1), "thin hoop", r"I_{\text{hoop}} = M R^2")}


def _wtex(c: sp.Expr) -> str:
    """LaTeX for c * omega_i where c is a positive rational or the square root of one."""
    if c.is_Rational:
        return r"\omega_i" if c == 1 else rf"\frac{{{c.p}}}{{{c.q}}}\omega_i" if c.q != 1 else rf"{c.p}\,\omega_i"
    r = sp.nsimplify(c**2)
    n, m = r.p, r.q
    if n == 1:
        return rf"\frac{{\omega_i}}{{\sqrt{{{m}}}}}"
    return rf"\omega_i\sqrt{{\frac{{{n}}}{{{m}}}}}"


def _wopt(c, why: str, trap: str) -> Option:
    return Option(f"${_wtex(sp.sympify(c))}$", sp.sympify(c) * WI, why, trap)


def draw_roll(rng: random.Random) -> dict:
    return {"p": rng.choice([(1, 2), (1, 2), (1, 3), (2, 3), (3, 4), (1, 4)]), "shape": rng.choice(["sphere", "sphere", "cylinder", "hoop"])}


def make_roll_incline(sp_: dict) -> Question:
    pn, pd = sp_["p"]
    p = sp.Rational(pn, pd)
    kI, name, Itex = SHAPES[sp_["shape"]]
    r = 1 - p
    key = sp.sqrt(r)
    cand = _wopt
    cands = [
        cand(r, "Applied the energy ratio to ω itself (forgot the square root): K goes as ω², not ω", "no_root"),
        cand(r * r, "Squared the ratio instead of taking the square root", "square"),
        cand(sp.sqrt(r / (1 + 1 / kI)), "Counted only the rotational energy ½Iω_i² as the initial energy but the full rolling energy ½(I + MR²)ω² at the height", "krot_init"),
        cand(sp.sqrt(p), "Used h/h_f instead of the fraction of K still left, 1 - h/h_f", "p_not_left"),
        cand(sp.sqrt(1 - p * p), "Squared the height fraction inside the root", "sq_inside"),
    ]
    h_txt = r"\frac{h_f}{2}" if p == sp.Rational(1, 2) else rf"{sp.latex(p)}\,h_f"
    stem = (f"A {name} of mass $M$ and radius $R$ is given an initial angular speed $\\omega_i$ up an inclined plane. It rolls without slipping "
            f"and comes to rest at a height $h_f$ above its initial position. The moment of inertia of this object is ${Itex}$. "
            f"What is its angular speed $\\omega$ when it reaches a height $h = {h_txt}$ above its initial position?")
    given = [f"rolls without slipping, stops at height $h_f$", f"$h = {h_txt}$ above the start", f"${Itex}$", r"initial angular speed $\omega_i$"]
    # incline figure
    ps = [figs.path([(0, 0), (4, 0), (4, 2)], "muted"), figs.path([(0, 0), (4, 2)], "ink"), figs.path([(4.3, 0), (4.3, 2)], "given", dash=True)]
    hh = 2 * float(p)
    ps.append(figs.path([(4 * float(p) , 0), (4.3, hh)], "find", dash=True))
    labs = [figs.lab2(4.65, 1.0, "h_f", "given"), figs.lab2(4 * float(p) - 0.35, hh + 0.2, "h", "find")]
    fig = figs.plot2d(ps, labs, xr=[-0.5, 5.2], yr=[-0.6, 2.8])
    return Question(
        archetype="rke.roll_incline", topic="RKE", stem=stem, given=given, find=r"$\omega$ at $h$ (symbolic)",
        options=build(Option(f"${_wtex(key)}$", key * WI, "correct", ""), cands),
        worked=(f"$K_{{\\text{{rot}}}}+K_{{\\text{{trans}}}} = \\tfrac12(I+MR^2)\\omega^2$, $K_i = M g h_f$, so at $h$: $\\G{{\\tfrac12(I+MR^2)\\omega^2}} = K_i - M g h "
                f"= K_i\\,\\G{{(1 - h/h_f)}}$ and $\\F{{\\omega}} = \\omega_i\\sqrt{{1 - {sp.latex(p)}}} = \\C{{{_wtex(key)}}}$"),
        figure=fig, answer=key * WI, meta={"spec": {**sp_, "p": list(sp_["p"])}},
        source="Practice Final 17 (same item on S26 #10)",
        method=["Rolling without slipping: $K = \\tfrac12 I\\omega^2 + \\tfrac12 M v^2 = \\tfrac12(I + MR^2)\\omega^2$, a fixed multiple of $\\omega^2$ (so the shape drops out)",
                "Energy principle for sphere + Earth, no friction work: $K_i = M g h_f$ and $K = K_i - M g h$",
                r"Dividing, $\omega^2/\omega_i^2 = 1 - h/h_f$; take the square root"])


def gen_roll_incline(rng):
    return make_roll_incline(draw_roll(rng))


# ======================================================================================== rke.box_machinery (PF 20)
def draw_box(rng: random.Random) -> dict:
    return {"M": rng.choice([1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]), "F": rng.randrange(80, 201, 5), "d": round(rng.randrange(10, 31) * 0.05, 2),
            "h": round(rng.randrange(5, 21) * 0.01, 2), "g": constants.G_FIELD}


def make_box_machinery(sp_: dict) -> Question:
    M, F, d, h, g = (sp_[k] for k in ("M", "F", "d", "h", "g"))
    if not (F > M * g * 2 and h < d):
        raise Retry
    kt = (F - M * g) * h
    key = F * d - M * g * h - kt
    if key <= 0.2 * F * d:
        raise Retry
    cands = [
        opt(F * d, "Gave the total work F d as the rotational kinetic energy", "total_work", unit="J"),
        opt(M * g * h, "Gave only the gravitational energy M g h", "mgh_only", unit="J"),
        opt(F * d - M * g * h, "Forgot to subtract the translational kinetic energy of the box", "no_ktrans", unit="J"),
        opt(kt, "Gave the translational kinetic energy ΔK_trans as K_rot", "ktrans_as_krot", unit="J"),
        opt(F * h, "Used the work F h over the box's rise (the work on the center of mass)", "F_h", unit="J"),
    ]
    stem = (f"A box contains machinery that can rotate. The total mass of the box plus the machinery is $M = {M:g}\\ \\mathrm{{kg}}$. A string wound around the machinery "
            "comes out through a small hole in the top of the box. Initially the box sits on the ground and the machinery is not rotating. "
            f"You then pull upward on the string with a force of constant magnitude $F = {F}\\ \\mathrm{{N}}$. At an instant when your hand has moved a vertical distance "
            f"$d = {_d(d)}\\ \\mathrm{{m}}$, the box has risen a height $h = {_d(h)}\\ \\mathrm{{m}}$ and the machinery inside is rotating. "
            f"Use $g = {g:g}\\ \\mathrm{{m/s^2}}$. What is the rotational kinetic energy ${K_ROT}$ of the machinery at that instant?")
    given = [f"$M = {M:g}\\ \\mathrm{{kg}}$ (box + machinery)", f"$F = {F}\\ \\mathrm{{N}}$ (constant, upward)", f"hand moves $d = {_d(d)}\\ \\mathrm{{m}}$",
             f"box rises $h = {_d(h)}\\ \\mathrm{{m}}$", f"$g = {g:g}\\ \\mathrm{{m/s^2}}$"]
    return Question(
        archetype="rke.box_machinery", topic="RKE", stem=stem, given=given, find=f"${K_ROT}$", options=build(right(key, unit="J"), cands),
        worked=(f"$\\F{{{K_ROT}}} = \\G{{F}}\\G{{d}} - \\G{{M}}\\G{{g}}\\G{{h}} - (\\G{{F}} - \\G{{M}}\\G{{g}})\\G{{h}} = {fmt_num(F * d)} - {fmt_num(M * g * h)} - {fmt_num(kt)} = \\C{{{qty(key, 'J')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source="Practice Final 20 (mirrors practice exam 3 #1-2)",
        method=[r"Real system (box + machinery + Earth): $W_{\text{surr}} = F\,d$, done where the string is pulled (the hand moves $d$)",
                r"Point-particle (center of mass) system: $\Delta K_{\text{trans}} = (F - Mg)\,h$ since the center of mass rises only $h$",
                r"Energy principle: $F d = \Delta K_{\text{trans}} + \Delta K_{\text{rot}} + M g h$, so $K_{\text{rot}} = F d - M g h - \Delta K_{\text{trans}}$"])


def gen_box_machinery(rng):
    return make_box_machinery(draw_box(rng))


# ======================================================================================== rke.bm_object (lever 1)
def disk4_d(s: dict) -> float:
    """CM displacement of the free disk (plus four masses) when the string end has moved w + d.
    Newton: a = F / M_tot and alpha = F R / I, so the string end moves d (CM) + R theta with theta / d = alpha / a = M_tot R / I.
    Hence w = R theta = d M_tot R^2 / I, i.e. d = w I / (M_tot R^2): w and d are NOT independent."""
    M, R, m, b, w = (s[k] for k in ("M", "R", "m", "b", "w"))
    I = 0.5 * M * R * R + 4 * m * b * b
    return w * I / ((M + 4 * m) * R * R)


def draw_bm(rng: random.Random) -> dict:
    """Final P20 tweak: a wheel-like object pulled UP by a string (the toy). make_bm_object still reads the older "disk4" specs."""
    return {"obj": "toy", "MD": rng.choice([0.10, 0.14, 0.16, 0.20]), "R": rng.choice([0.02, 0.03, 0.04]), "ML": rng.choice([0.24, 0.30, 0.36, 0.40]),
            "L": rng.choice([0.10, 0.12, 0.16, 0.20]), "m": rng.choice([0.04, 0.05, 0.06]), "F": round(rng.randrange(80, 141) * 0.1, 1),
            "d": round(rng.randrange(30, 51) * 0.1, 2), "h": round(rng.randrange(20, 36) * 0.1, 2), "g": constants.G_FIELD}


def _bm_numbers(s: dict):
    """(I, K_rot, K_trans, W_surr, Mtot) from the generator's route."""
    if s["obj"] == "disk4":
        I = 0.5 * s["M"] * s["R"] ** 2 + 4 * s["m"] * s["b"] ** 2
        d = disk4_d(s)
        Wt = s["F"] * (s["w"] + d)
        Kt = s["F"] * d
        return I, Wt - Kt, Kt, Wt
    Mt = s["MD"] + s["ML"] + 2 * s["m"]
    I = 0.5 * s["MD"] * s["R"] ** 2 + s["ML"] * s["L"] ** 2 / 12 + 2 * s["m"] * (s["L"] / 2) ** 2
    Wt = s["F"] * s["d"]
    Kt = (s["F"] - Mt * s["g"]) * s["h"]
    return I, Wt - Mt * s["g"] * s["h"] - Kt, Kt, Wt


def make_bm_object(sp_: dict) -> Question:
    s = dict(sp_)
    if s["obj"] == "disk4":
        s["d"] = disk4_d(s)                          # always consistent with Newton's laws, whatever d the caller passed
    I, Kr, Kt, Wt = _bm_numbers(s)
    if Kr <= 0:
        raise Retry
    om = lambda K, I_=I: math.sqrt(2 * K / I_)      # noqa: E731
    key = om(Kr)
    if not (3 <= key <= 600):
        raise Retry
    if s["obj"] == "disk4":
        M, R, m, b, F, w, d = (s[k] for k in ("M", "R", "m", "b", "F", "w", "d"))
        I_disk_only = 0.5 * M * R * R
        cands = [
            opt(om(Wt), "Gave the whole work F(w + d) to the rotation (forgot the center of mass also gains K_trans)", "total_work", unit=RAD),
            opt(om(Kt), "Used the translational energy F d (the center-of-mass displacement) as K_rot", "k_trans_as_rot", unit=RAD),
            opt(om(Kr, I_disk_only), "Left the four attached masses out of I", "no_point_masses", unit=RAD),
            opt(om(Kr, I_disk_only + m * b * b), "Counted only one of the four attached masses in I", "one_mass", unit=RAD),
            opt(math.sqrt(Kr / I), "Dropped the 2 in K_rot = ½ I ω² when solving for ω", "no_two", unit=RAD),
            opt(om(Kr, M * R * R + 4 * m * b * b), "Used I = M R² for the disk instead of ½ M R²", "I_hoop", unit=RAD),
        ]
        stem = (f"Four small objects, each of mass $m = {m:g}\\ \\mathrm{{kg}}$, are attached to a disk of mass $M = {M:g}\\ \\mathrm{{kg}}$ and radius $R = {_d(R)}\\ \\mathrm{{m}}$, each at "
                f"a distance $b = {_d(b, 3)}\\ \\mathrm{{m}}$ from the axis of the disk. The system starts at rest on a frictionless horizontal surface. A string is wound around the disk, "
                f"and the end of the string is pulled with a constant force $F = {F}\\ \\mathrm{{N}}$ so that the disk both rotates and translates. When the end of the string has been "
                f"pulled a total distance $w + d$ (with $w = {w:g}\\ \\mathrm{{m}}$ and $d = {fmt_num(d)}\\ \\mathrm{{m}}$), the center of mass has moved $d$. "
                "Moments of inertia: $I_{\\text{disk}} = \\tfrac12 M R^2$ and, for each attached object, $I = m b^2$. What is the angular speed $\\omega$ of the system at this instant?")
        given = [f"$M = {M:g}\\ \\mathrm{{kg}}$, $R = {_d(R)}\\ \\mathrm{{m}}$; four masses $m = {m:g}\\ \\mathrm{{kg}}$ at $b = {_d(b, 3)}\\ \\mathrm{{m}}$",
                 f"$F = {F}\\ \\mathrm{{N}}$; string end moves $w + d = {fmt_num(w + d)}\\ \\mathrm{{m}}$, CM moves $d = {fmt_num(d)}\\ \\mathrm{{m}}$", "frictionless horizontal surface (no gravity term)"]
        worked = (f"$\\F{{\\omega}} = \\sqrt{{\\dfrac{{2K_{{\\text{{rot}}}}}}{{I}}}},\\ K_{{\\text{{rot}}}} = F(w+d) - F d = \\G{{F}}\\G{{w}} = {fmt_num(Kr)},\\ "
                  f"I = \\tfrac12 M R^2 + 4 m b^2 = {fmt_num(I)} \\Rightarrow \\C{{{qty(key, RAD)[1:-1]}}}$")
        method = [r"Real system: $W_{\text{surr}} = F\,(w+d)$, since the string's end (the point of application) moves $w + d$",
                  r"Center of mass (frictionless, horizontal): $\Delta K_{\text{trans}} = F\,d$, so $K_{\text{rot}} = F w$",
                  r"$I = \tfrac12 M R^2 + 4 m b^2$ (the attached masses count), then $\omega = \sqrt{2K_{\text{rot}}/I}$",
                  r"Check by Newton: $a = F/M_{\text{tot}}$ and $\alpha = F R/I$ over the same time give $w = d\,M_{\text{tot}}R^2/I$, the same $\omega$"]
        fig = figs.plot2d([figs.path(figs.circle2(0, 0, 1.0), "object")] + [figs.path(figs.circle2(0.6 * math.cos(a), 0.6 * math.sin(a), 0.08), "find", fill=True, closed=True)
                          for a in (0.6, 2.2, 3.7, 5.3)] + [_arrow((0, 1.0), (1.5, 1.0), "given")],
                          [figs.lab2(1.2, 1.28, "F", "given"), figs.lab2(0, 0.0, "•", "ink"), figs.lab2(0.45, -0.15, "b", "muted")], xr=[-1.4, 2.6], yr=[-1.5, 1.5])
        tw = f"{lever_name(1)}: a different object (disk with four attached masses) and a frictionless table instead of lifting, so no $Mgh$ term, but $I$ has extra terms and the string end moves farther than the center of mass."
    else:
        MD, R, ML, L, m, F, d, h, g = (s[k] for k in ("MD", "R", "ML", "L", "m", "F", "d", "h", "g"))
        Mt = MD + ML + 2 * m
        I_nb = I - 2 * m * (L / 2) ** 2
        if not (F > Mt * g and h < d):
            raise Retry
        cands = [
            opt(om(Wt), "Gave the total work F d to the rotation", "total_work", unit=RAD),
            opt(om(Wt - Kt), "Forgot the gravitational energy M g h", "no_potential", unit=RAD),
            opt(om(Wt - Mt * g * h), "Forgot to subtract the translational kinetic energy", "no_ktrans", unit=RAD),
            opt(om(Kr, I_nb), "Left the two beads out of I", "no_point_masses", unit=RAD),
            opt(math.sqrt(Kr / I), "Dropped the 2 in K_rot = ½ I ω² when solving for ω", "no_two", unit=RAD),
        ]
        stem = (f"A toy consists of a uniform disk of mass $M_D = {MD:g}\\ \\mathrm{{kg}}$ and radius $R = {_d(R)}\\ \\mathrm{{m}}$, with a slender rigid rod of mass "
                f"$M_L = {ML:g}\\ \\mathrm{{kg}}$ and length $L = {_d(L)}\\ \\mathrm{{m}}$ whose center is on the axis of the disk. Two beads (point masses), each $m = {m:g}\\ \\mathrm{{kg}}$, "
                "slide along the rod. The toy is initially at rest on the ground. A string wrapped around the disk is pulled vertically upward with a constant force "
                f"$F = {F}\\ \\mathrm{{N}}$, which makes the toy spin and lift off. When the string has unwound a distance $d = {d}\\ \\mathrm{{m}}$, the toy has risen "
                f"$h = {h}\\ \\mathrm{{m}}$ and the two beads are at the ends of the rod. Take $h \\gg R, L$ and $g = {g:g}\\ \\mathrm{{m/s^2}}$. "
                "Moments of inertia about the center: $I_{\\text{disk}} = \\tfrac12 M_D R^2$, $I_{\\text{rod}} = \\tfrac1{12} M_L L^2$, point masses $m r^2$. "
                "What is the angular speed $\\omega$ of the spinning toy at this instant?")
        given = [f"$M_D = {MD:g}\\ \\mathrm{{kg}}$, $R = {_d(R)}\\ \\mathrm{{m}}$; $M_L = {ML:g}\\ \\mathrm{{kg}}$, $L = {_d(L)}\\ \\mathrm{{m}}$; two beads $m = {m:g}\\ \\mathrm{{kg}}$ at the rod ends",
                 f"$F = {F}\\ \\mathrm{{N}}$ upward; string unwound $d = {d}\\ \\mathrm{{m}}$, toy risen $h = {h}\\ \\mathrm{{m}}$", f"$g = {g:g}\\ \\mathrm{{m/s^2}}$"]
        worked = (f"$\\F{{\\omega}} = \\sqrt{{2K_{{\\text{{rot}}}}/I}},\\ K_{{\\text{{rot}}}} = \\G{{F}}\\G{{d}} - M g\\G{{h}} - (\\G{{F}} - M g)\\G{{h}} = {fmt_num(Kr)},\\ "
                  f"I = {fmt_num(I)} \\Rightarrow \\C{{{qty(key, RAD)[1:-1]}}}$")
        method = [r"Real system: $W_{\text{surr}} = F\,d$ (string end moves $d$); the center of mass rises only $h$",
                  r"$\Delta K_{\text{trans}} = (F - Mg)\,h$ with $M = M_D + M_L + 2m$, so $K_{\text{rot}} = F d - M g h - \Delta K_{\text{trans}}$",
                  r"$I = \tfrac12 M_D R^2 + \tfrac1{12} M_L L^2 + 2 m (L/2)^2$ (beads count), then $\omega = \sqrt{2K_{\text{rot}}/I}$"]
        fig = figs.plot2d([figs.path(figs.circle2(0, 0, 0.35), "object"), figs.path([(-1.0, 0), (1.0, 0)], "ink"), figs.path(figs.circle2(-1.0, 0, 0.1), "find", fill=True, closed=True),
                           figs.path(figs.circle2(1.0, 0, 0.1), "find", fill=True, closed=True), _arrow((0, 0.35), (0, 1.6), "given")],
                          [figs.lab2(0.35, 1.2, "F", "given"), figs.lab2(-1.0, 0.3, "m", "find"), figs.lab2(1.0, 0.3, "m", "find")], xr=[-1.5, 1.5], yr=[-0.8, 1.9])
        tw = f"{lever_name(1)}: a different object (disk, rod and two beads) with its own $I$, lifted by the string, so the extended-system energy has $Mgh$ and $\\Delta K_{{\\text{{trans}}}}$."
    return Question(
        archetype="rke.bm_object", topic="RKE", stem=stem, given=given, find=r"$\omega$ (rad/s)", options=build(right(key, unit=RAD), cands),
        worked=worked, figure=fig, answer=key, meta={"spec": dict(s)},
        source="Practice Final 20 (final tweak: a wheel or other object pulled up by a string; find its angular speed)", method=method, twist=tw)


def gen_bm_object(rng):
    return make_bm_object(draw_bm(rng))


# ======================================================================================== rke.yoyo (lever 5)
def draw_yoyo(rng: random.Random) -> dict:
    """Final P20 tweak: a yo-yo pulled up by its string. make_yoyo still reads the older "drop" specs."""
    return {"mode": "held", "M": rng.choice([0.10, 0.15, 0.20, 0.25]), "I": rng.choice([1.0, 1.5, 2.0, 2.5, 3.0, 4.0]) * 1e-4,
            "w0": rng.choice([10, 15, 20, 25, 30]), "dy": rng.choice([0.20, 0.30, 0.40, 0.50, 0.60]), "g": constants.G_FIELD}


def make_yoyo(sp_: dict) -> Question:
    s = sp_
    g, M = s["g"], s["M"]
    if s["mode"] == "held":
        I, w0, dy = s["I"], s["w0"], s["dy"]
        key = math.sqrt(w0 * w0 + 2 * M * g * dy / I)
        sub = 2 * M * g * dy / I - w0 * w0
        if sub <= 0:
            raise Retry
        cands = [
            opt(math.sqrt(2 * M * g * dy / I), "Forgot the initial angular speed: used only the energy added", "forgot_w0", unit=RAD),
            opt(w0, "Subtracted the gravitational work M g Δy although the center of mass does not move (gravity does no work on it)", "gravity_work", unit=RAD),
            opt(math.sqrt(sub), "Subtracted ω₀² instead of adding it", "w0_sub", unit=RAD),
            opt(math.sqrt(w0 * w0 + M * g * dy / I), "Dropped the 2 in K_rot = ½ I ω²", "no_two", unit=RAD),
            opt(math.sqrt(2 * M * g * dy / I) + w0, "Added ω₀ to the new angular speed instead of adding the energies", "lin_add", unit=RAD),
        ]
        stem = (f"A string is wrapped around a yo-yo of mass $M = {M:g}\\ \\mathrm{{kg}}$ and moment of inertia $I = {I * 1e4:.1f}\\times10^{{-4}}\\ \\mathrm{{kg\\,m^2}}$. "
                "With your hand you pull the string straight up with a constant force $F$ such that the center of the yo-yo does not move up or down, "
                f"but the yo-yo spins faster and faster. When your hand is at height $y_0$ the angular speed is $\\omega_0 = {w0}\\ \\mathrm{{rad/s}}$. "
                f"Use $g = {g:g}\\ \\mathrm{{m/s^2}}$. What is the angular speed $\\omega$ when your hand has risen to $y = y_0 + \\Delta y$, with $\\Delta y = {dy:g}\\ \\mathrm{{m}}$?")
        given = [f"$M = {M:g}\\ \\mathrm{{kg}}$, $I = {I * 1e4:.1f}\\times10^{{-4}}\\ \\mathrm{{kg\\,m^2}}$", f"$\\omega_0 = {w0}\\ \\mathrm{{rad/s}}$ at $y_0$", f"hand rises $\\Delta y = {dy:g}\\ \\mathrm{{m}}$",
                 "center of the yo-yo stays still"]
        worked = (f"$F = M g$ (CM at rest), $W_{{\\text{{surr}}}} = F\\,\\Delta y = M g\\,\\Delta y = \\Delta K_{{\\text{{rot}}}}$, so $\\F{{\\omega}} = \\sqrt{{\\omega_0^2 + 2Mg\\Delta y/I}} "
                  f"= \\sqrt{{{w0}^2 + 2({M:g})({g:g})({dy:g})/({fmt_num(I)})}} = \\C{{{qty(key, RAD)[1:-1]}}}$")
        method = [r"The yo-yo's center of mass does not move, so $F_{\text{net}} = 0$ and $F = Mg$",
                  r"All of the work done at the point of application goes into rotation: $F\,\Delta y = \Delta K_{\text{rot}}$ (gravity acts on the CM, which does not move, so it does no work)",
                  r"$\tfrac12 I\omega^2 = \tfrac12 I\omega_0^2 + M g\,\Delta y$, so $\omega = \sqrt{\omega_0^2 + 2Mg\Delta y/I}$"]
        fig = figs.plot2d([figs.path(figs.circle2(0, 0, 0.5), "object"), figs.path([(0.5, 0), (0.5, 2.0)], "ink"), _arrow((0.5, 1.2), (0.5, 2.2), "given"),
                           _arrow((0, 0), (0, -1.0), "find")],
                          [figs.lab2(0.85, 1.7, "F", "given"), figs.lab2(0.45, -0.7, "Mg", "find")], xr=[-1.2, 1.6], yr=[-1.4, 2.6])
        tw = f"{lever_name(5)}: the center of mass stays fixed, so $F = Mg$ and all of $F\\,\\Delta y$ goes into rotation."
    else:
        R, h = s["R"], s["h"]
        key = math.sqrt(4 * g * h / 3) / R
        cands = [
            opt(math.sqrt(4 * g * h) / R, "Put all of M g h into rotation (the yo-yo also moves down, so K_trans takes a share)", "rot_only", unit=RAD),
            opt(math.sqrt(2 * g * h) / R, "Used the free-fall speed √(2gh) with ω = v/R (the string slows the fall; energy is shared)", "free_fall", unit=RAD),
            opt(math.sqrt(g * h) / R, "Used I = M R² instead of ½ M R²", "hoop", unit=RAD),
            opt(math.sqrt(0.8 * g * h) / R, "Counted K_trans as M v² (forgot the ½)", "ktrans_full", unit=RAD),
        ]
        stem = (f"A yo-yo is a solid cylindrical disk of mass $M = {M:g}\\ \\mathrm{{kg}}$ and radius $R = {_d(R)}\\ \\mathrm{{m}}$ with $I = \\tfrac12 M R^2$. A string is wrapped "
                "around it and the other end of the string is tied to the ceiling. The yo-yo hangs from the string and is released from rest with the string vertical. "
                f"Use $g = {g:g}\\ \\mathrm{{m/s^2}}$. What is its angular speed $\\omega$ after it has fallen a vertical distance $h = {h:g}\\ \\mathrm{{m}}$?")
        given = [f"$M = {M:g}\\ \\mathrm{{kg}}$, $R = {_d(R)}\\ \\mathrm{{m}}$, $I = \\tfrac12 M R^2$", f"released from rest, falls $h = {h:g}\\ \\mathrm{{m}}$", "string fixed at the top, does not slip: $v = \\omega R$"]
        worked = (f"$M g h = \\tfrac12 M v^2 + \\tfrac12 I\\omega^2 = \\tfrac34 M R^2\\omega^2$, so $\\F{{\\omega}} = \\dfrac1R\\sqrt{{\\dfrac{{4 g h}}{{3}}}} = "
                  f"\\dfrac{{1}}{{{_d(R)}}}\\sqrt{{\\dfrac{{4({g:g})({h:g})}}{{3}}}} = \\C{{{qty(key, RAD)[1:-1]}}}$")
        method = [r"The string's end is fixed, so the point of application does not move: the string does no work, $W_{\text{surr}} = 0$",
                  r"Yo-yo + Earth: $M g h = \Delta K_{\text{trans}} + \Delta K_{\text{rot}} = \tfrac12 M v^2 + \tfrac12 I\omega^2$",
                  r"The string does not slip, so $v = \omega R$ and $K = \tfrac34 M R^2\omega^2$; solve for $\omega$"]
        fig = figs.plot2d([figs.path(figs.circle2(0, 0, 0.5), "object"), figs.path([(0.5, 0), (0.5, 2.0)], "ink"), figs.path([(0.2, 2.0), (0.8, 2.0)], "muted"),
                           _arrow((-0.9, 0.8), (-0.9, -0.6), "find")], [figs.lab2(-1.2, 0.1, "h", "find")], xr=[-1.4, 1.4], yr=[-1.0, 2.5])
        tw = f"{lever_name(5)}: the yo-yo falls from a string whose end is fixed, so the string does no work and gravity supplies both $K_{{\\text{{trans}}}}$ and $K_{{\\text{{rot}}}}$."
    return Question(
        archetype="rke.yoyo", topic="RKE", stem=stem, given=given, find=r"$\omega$ (rad/s)", options=build(right(key, unit=RAD), cands),
        worked=worked, figure=fig, answer=key, meta={"spec": dict(s)}, source="Practice Final 20 (final tweak: a yo-yo pulled up by its string; find its angular speed)",
        method=method, twist=tw)


def gen_yoyo(rng):
    return make_yoyo(draw_yoyo(rng))


# ======================================================================================== final P17 tweak: rolls DOWN a ramp, find the speed (lever 5)
SRC_DOWN = "Practice Final 17 (final tweak: rolls down the ramp; distance along the ramp and angle given, find the speed)"
_KF = {"sphere": 0.4, "cylinder": 0.5, "hoop": 1.0}


def draw_roll_down(rng: random.Random) -> dict:
    return {"shape": rng.choice(["sphere", "sphere", "cylinder", "hoop"]), "M": float(rng.randrange(1, 9)), "R": rng.choice([0.05, 0.1, 0.15, 0.2, 0.25]),
            "d": float(rng.randrange(10, 61) / 10), "th": float(rng.choice([15, 20, 25, 30, 35, 40, 45, 50])), "g": float(constants.G_FIELD)}


def make_roll_down(sp_: dict) -> Question:
    shape, M, R, d, th, g = (sp_[k] for k in ("shape", "M", "R", "d", "th", "g"))
    c = _KF[shape]
    _, name, Itex = SHAPES[shape]
    h = d * math.sin(math.radians(th))
    v = lambda num, den: math.sqrt(num / den)      # noqa: E731
    key = v(2 * g * h, 1 + c)
    other = {"sphere": 0.5, "cylinder": 0.4, "hoop": 0.5}[shape]
    cands = [
        opt(math.sqrt(2 * g * h), "Ignored the rotation: all the energy went into translation (a sliding block)", "no_rot", unit="m/s"),
        opt(v(2 * g * d * math.cos(math.radians(th)), 1 + c), "Used cos θ for the height lost instead of sin θ", "cos", unit="m/s"),
        opt(v(2 * g * d, 1 + c), "Used the distance along the ramp as the height lost", "d_as_h", unit="m/s"),
        opt(v(2 * g * h, c), "Put all the energy into rotation", "rot_only", unit="m/s"),
        opt(v(2 * g * h, 1 + other), "Used the moment of inertia of a different shape", "wrong_I", unit="m/s"),
        opt(v(g * h, 1 + c), "Dropped the factor 2 (wrote K = m v^2)", "no_two", unit="m/s"),
        opt(2 * g * h / (1 + c), "Forgot the square root", "no_sqrt", unit="m/s"),
    ]
    stem = (f"A {name} of mass $M = {M:g}\\ \\mathrm{{kg}}$ and radius $R = {R:g}\\ \\mathrm{{m}}$ is released from rest on a ramp inclined at ${th:g}^\\circ$ to the horizontal. "
            f"It rolls without slipping down the ramp. The moment of inertia of this object about its center is ${Itex}$. The magnitude of the acceleration due to gravity is "
            f"$g = {g:g}\\ \\mathrm{{m/s^2}}$. What is the speed of its center after it has rolled a distance $d = {d:g}\\ \\mathrm{{m}}$ along the ramp?")
    given = [f"{name}, $M = {M:g}\\ \\mathrm{{kg}}$, $R = {R:g}\\ \\mathrm{{m}}$, ${Itex}$", f"ramp at ${th:g}^\\circ$, released from rest", f"$d = {d:g}\\ \\mathrm{{m}}$ along the ramp",
             "rolls without slipping"]
    return Question(
        archetype="rke.roll_down", topic="RKE", stem=stem, given=given, find="$v_{\\text{CM}}$",
        options=build(right(key, unit="m/s"), cands),
        worked=(f"Height lost $h = d\\sin\\theta = {fmt_num(h)}\\ \\mathrm{{m}}$; $M g h = \\tfrac12 M v^2 + \\tfrac12 I\\omega^2 = \\tfrac12 M v^2(1 + {c:g})$ with $\\omega = v/R$, so "
                f"$\\F{{v}} = \\sqrt{{\\dfrac{{2 g h}}{{1 + {c:g}}}}} = \\C{{{qty(key, 'm/s')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source=SRC_DOWN,
        twist=f"{lever_name(5)}: the object rolls down from rest and the speed after a given distance along the ramp is asked.",
        method=["Object + Earth, rolling without slipping: static friction does no work", "The height lost is $d\\sin\\theta$",
                "$K = \\tfrac12 M v^2 + \\tfrac12 I\\omega^2$ with $\\omega = v/R$: $M g h = \\tfrac12 M v^2 (1 + I/MR^2)$"])


def gen_roll_down(rng):
    return make_roll_down(draw_roll_down(rng))


ARCHETYPES = [
    Archetype("rke.roll_incline", "RKE", "Rolling object up an incline: omega at a fraction of the maximum height", gen_roll_incline),
    Archetype("rke.roll_down", "RKE", "Object rolls down a ramp from rest: speed after a distance along the ramp", gen_roll_down, "down", 5),
    Archetype("rke.box_machinery", "RKE", "Box with rotating machinery pulled by a string: rotational KE", gen_box_machinery),
    Archetype("rke.bm_object", "RKE", "Wheel-like object with its own I pulled up by a string: angular speed", gen_bm_object, "object", 1),
    Archetype("rke.yoyo", "RKE", "Yo-yo pulled up by its string (center held fixed): angular speed", gen_yoyo, "yoyo", 5),
]

# audit rubric means (docs/DIFFICULTY_AUDIT.md section 4, rounded to 0.1)
DIFFICULTY = {"rke.roll_down": 2.2, "rke.roll_incline": 2.0, "rke.box_machinery": 2.2, "rke.bm_object": 3.0, "rke.yoyo": 2.4}
