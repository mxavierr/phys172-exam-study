"""Slot CLK: clay (or a bullet) hits a hanging disk or stick, then it swings (practice-final problems 28-29 and tweaks).

PF 28  clk.argument         pick the correct student argument: L about the hinge in the collision, then energy with Earth in the system
PF 29  clk.equation         choose the equation (the swing energy equation or omega after the hit); I by the parallel axis theorem
tweaks clk.equation_stick (1), clk.argument_stick (1): another object and moment of inertia (final P29 tweak)

Every archetype has a module-level make_*(spec) builder (tests/test_anchors_lamclk.py rebuilds real exam questions from numbers).
The independent solver is tests/solver_clk.py (integrated moments of inertia, sympy.solve on the conservation equations, and a
numerical check of each student's recipe against the true swing). Symbolic equations are stored as LHS - RHS.
"""
from __future__ import annotations

import math
import random

import sympy as sp

from . import constants, figs
from .base import Archetype, Question, Retry, build, lever_name, opt, right

UW = "rad/s"


def gnum(x: float) -> str:
    return f"{x:g}"


def S(name: str) -> sp.Symbol:
    return sp.Symbol(name, positive=True)


m_, M_, R_, L_, v_, w_, th_, g_ = (S(n) for n in ("m", "M", "R", "L", "v", "omega", "theta", "g"))
CTEX = {0.5: r"\tfrac12", 0.4: r"\tfrac25"}
OBJNAME = {"disk": "a uniform disk", "sphere": "a uniform solid ball"}
SCENES = ["a grandfather clock's pendulum", "a hanging target in a lab demonstration", "a swinging gong"]


# ------------------------------------------------------------------ figures
def clock_fig(obj: str = "disk", angle_deg: float = 0.0) -> dict:
    """Hinge A at the origin; the disk (or stick) hangs straight down; the clay arrives from the left (at an angle if given)."""
    L = 3.0
    paths = [figs.path([(0, 0), (0, -L)], "ink" if obj != "stick" else "object")]
    if obj == "stick":
        paths.append(figs.path([(0.08, 0), (0.08, -L)], "object"))
    else:
        paths.append(figs.path(figs.circle2(0, -L, 0.9), "object", fill=True, closed=True))
    paths.append(figs.path(figs.circle2(0, 0, 0.13), "find", fill=True, closed=True))
    a = math.radians(angle_deg)
    tip = (-0.95 if obj != "stick" else -0.12, -L)
    start = (tip[0] - 2.6 * math.cos(a), tip[1] - 2.6 * math.sin(a))
    paths.append(figs.path([start, tip, tip], "given", arrow=True))
    paths.append(figs.path(figs.circle2(start[0], start[1], 0.2), "given", fill=True, closed=True))
    labels = [figs.lab2(0.55, 0.3, "A", "find"), figs.lab2(-0.45, -L / 2, "L", "ink"),
              figs.lab2(start[0], start[1] - 0.6, "clay, v" if obj != "stick" else "bullet, v", "given")]
    if obj != "stick":
        labels.append(figs.lab2(0.0, -L, "M,R", "ink"))
    else:
        labels.append(figs.lab2(0.7, -L / 2, "M", "object"))
    return figs.plot2d(paths, labels, xr=[-4.2, 2.2], yr=[-4.6, 1.2])


# ------------------------------------------------------------------ equation pieces
def _I_expr(obj: str, c: float):
    return (sp.Rational(str(c)) * M_ * R_**2 + (M_ + m_) * L_**2) if obj != "stick" else (M_ * L_**2 / 3 + m_ * L_**2)


def _I_tex(obj: str, c: float) -> str:
    return (rf"\left({CTEX[c]}MR^2+(M+m)L^2\right)" if obj != "stick" else r"\left(\tfrac13ML^2+mL^2\right)")


def _U_expr(obj: str):
    return (m_ + M_) * g_ * L_ * (1 - sp.cos(th_)) if obj != "stick" else (m_ * g_ * L_ + M_ * g_ * L_ / 2) * (1 - sp.cos(th_))


def _U_tex(obj: str) -> str:
    return (r"(m+M)\,gL\,(1-\cos\theta)" if obj != "stick" else r"mgL(1-\cos\theta)+Mg\,\tfrac{L}{2}(1-\cos\theta)")


def eq_opt(lhs, rhs, tex, why, trap):
    return opt(lhs - rhs, why, trap, text=f"${tex}$")


def eq_right(lhs, rhs, tex):
    return right(lhs - rhs, text=f"${tex}$")


def om_opt(expr, tex, why, trap):
    return opt(expr, why, trap, text=f"$\\omega = {tex}$")


def _scene_text(sp_: dict) -> str:
    obj = sp_["obj"]
    if obj == "stick":
        pj, bd = sp_.get("proj", "bullet"), sp_.get("body", "stick")
        return (f"A thin uniform {bd} of mass $M$ and length $L$ hangs at rest from a frictionless hinge $A$ at its top end. A {pj} of mass $m$ "
                f"moving horizontally with speed $v$ strikes the bottom end of the {bd} and embeds in it. ")
    scene = SCENES[sp_.get("scene", 0) % len(SCENES)]
    return (f"{scene[0].upper() + scene[1:]} is {OBJNAME[obj]} of mass $M$ and radius $R$ on a light rod, hanging at rest from a frictionless hinge $A$; "
            "the distance from $A$ to the center of the object is $L$. A lump of clay of mass $m$ moving horizontally with speed $v$ hits the center "
            "of the object and sticks to it. ")


def _I_given(sp_: dict) -> str:
    if sp_["obj"] == "stick":
        return "$I_{\\text{stick, cm}} = \\frac1{12}ML^2$ about the stick's center of mass"
    return f"$I_{{\\text{{cm}}}} = {CTEX[sp_['c']].replace('tfrac', 'frac')}MR^2$ for the object about its own center"


# =================================================================== PF 29 / lever 1: the equation
def draw_equation(rng: random.Random) -> dict:
    c = rng.choice([0.5, 0.5, 0.4])
    return {"obj": "disk" if c == 0.5 else "sphere", "c": c, "ask": rng.choice(["swing", "omega"]), "scene": rng.randrange(3)}


def draw_equation_stick(rng: random.Random) -> dict:
    return {"obj": "stick", "c": 0.5, "ask": rng.choice(["swing", "omega"]), "scene": 0,
            "proj": rng.choice(["bullet", "dart", "ball of putty"]), "body": rng.choice(["stick", "rod", "pole"])}


def make_equation(sp_: dict, archetype: str = "clk.equation") -> Question:
    obj, c, ask = sp_["obj"], float(sp_["c"]), sp_["ask"]
    stick = obj == "stick"
    I, Itex = _I_expr(obj, c), _I_tex(obj, c)
    U, Utex = _U_expr(obj), _U_tex(obj)
    half_w2 = w_**2 / 2
    if ask == "swing":
        key = eq_right(I * half_w2, U, rf"\tfrac12{Itex}\omega^2 = {Utex}")
        if not stick:
            cands = [
                eq_opt(m_ * v_**2 / 2 + I * half_w2, U, rf"\tfrac12mv^2+\tfrac12{Itex}\omega^2 = {Utex}",
                       "Added the clay's kinetic energy from before the collision on top of the swing energy: the collision is inelastic, that energy is not still there", "add_clay_ke"),
                eq_opt((M_ + m_) * (R_**2 + L_**2) * half_w2, U, rf"\tfrac12\left((M+m)R^2+(M+m)L^2\right)\omega^2 = {Utex}",
                       "Gave the clay the object's R^2 term: only the object has the R^2 (its own spin); the clay is a point at distance L", "clay_R2"),
                eq_opt((sp.Rational(str(c)) * M_ * R_**2 + m_ * L_**2) * half_w2, U, rf"\tfrac12\left({CTEX[c]}MR^2+mL^2\right)\omega^2 = {Utex}",
                       "Dropped the parallel-axis term M L^2: the object's I about the hinge is I_cm + M L^2, not I_cm alone", "no_parallel"),
                eq_opt(m_ * v_**2 / 2, U, rf"\tfrac12mv^2 = {Utex}",
                       "Kept the energy from the clay's initial motion through the collision: a sticking collision is inelastic, so use L about the hinge first", "energy_start"),
            ]
        else:
            cands = [
                eq_opt(M_ * L_**2 / 12 * half_w2, U, rf"\tfrac1{{24}}ML^2\omega^2 = {Utex}",
                       "Used only the stick's I about its own center, 1/12 M L^2: no parallel-axis term to move it to the hinge, and no bullet", "I_cm_only"),
                opt(half_w2 * I - (m_ * g_ * L_ + M_ * g_ * L_ / 2) * (1 - sp.sin(th_)),
                    "Wrote sin of the angle for the height gain: the height gained is L(1 - cos θ) when θ is measured from the vertical", "sin_for_cos",
                    text=rf"$\tfrac12{Itex}\omega^2 = mgL(1-\sin\theta)+Mg\,\tfrac{{L}}{{2}}(1-\sin\theta)$"),
                eq_opt((M_ * L_**2 / 12 + m_ * L_**2) * half_w2, U, rf"\tfrac12\left(\tfrac1{{12}}ML^2+mL^2\right)\omega^2 = {Utex}",
                       "Used the stick's I about its center (1/12) instead of about the hinge end: the parallel-axis term is missing", "no_parallel"),
                eq_opt(I * half_w2, (m_ + M_) * g_ * L_ * (1 - sp.cos(th_)), rf"\tfrac12{Itex}\omega^2 = (m+M)\,gL\,(1-\cos\theta)",
                       "Raised the stick's mass by L instead of L/2: the stick's center of mass is only at L/2", "U_L"),
                eq_opt(M_ * L_**2 / 3 * half_w2, U, rf"\tfrac12\left(\tfrac13ML^2\right)\omega^2 = {Utex}",
                       "Left out the bullet's m L^2 in the moment of inertia", "no_bullet_I"),
                eq_opt(m_ * v_**2 / 2, U, rf"\tfrac12mv^2 = {Utex}",
                       "Kept the bullet's initial kinetic energy through the embedding collision, which is inelastic", "energy_start"),
            ]
        find = "the equation you need to solve for $\\theta_{\\max}$"
        stem = (_scene_text(sp_) + f"The combined system then swings with angular speed $\\omega$ and rises to a maximum angle "
                f"$\\theta_{{\\max}}$ from the vertical before it starts to come down again. {_I_given(sp_)}. Use $g$ for the gravitational field. "
                "Which of the following equations will you need to solve to find $\\theta_{\\max}$?")
        worked = (rf"$\C{{\tfrac12{Itex}\omega^2 = {Utex}}}$ with $I = \G{{I_{{\text{{cm}}}}}} + \G{{M}}L^2 + \G{{m}}L^2$ about $A$"
                  if not stick else rf"$\C{{\tfrac12{Itex}\omega^2 = {Utex}}}$: stick's center of mass rises $\tfrac{{L}}{{2}}(1-\cos\theta)$, bullet rises $L(1-\cos\theta)$")
        method = ["After the collision: system = object + clay (or bullet) + rod + Earth, no work by the surroundings, so $\\Delta K + \\Delta U_g = 0$",
                  r"$K_{\text{after}} = \tfrac12 I\omega^2$ with $I$ about the hinge $A$ (parallel axis theorem for the object, $mL^2$ for the clay)" if not stick
                  else r"$K_{\text{after}} = \tfrac12 I\omega^2$ with $I = I_{\text{cm}} + M(L/2)^2 + mL^2 = \tfrac13ML^2 + mL^2$ about the hinge (parallel axis)",
                  r"$\Delta U_g = (m+M)gL(1-\cos\theta)$ (both centers of mass at $L$)" if not stick
                  else r"$\Delta U_g = mgL(1-\cos\theta) + Mg\tfrac{L}{2}(1-\cos\theta)$ (stick's center of mass at $L/2$)"]
        ans = key.value
        options = build(key, cands)
    else:
        key = right(m_ * v_ * L_ / I, text="$\\omega = \\dfrac{mvL}{" + (rf"{CTEX[c]}MR^2+(M+m)L^2" if not stick else r"\tfrac13ML^2+mL^2") + "}$")
        if not stick:
            cands = [
                om_opt(m_ * v_ * L_ / (sp.Rational(str(c)) * M_ * R_**2 + m_ * L_**2), rf"\dfrac{{mvL}}{{{CTEX[c]}MR^2+mL^2}}",
                       "Dropped the object's parallel-axis term M L^2 from I", "no_parallel"),
                om_opt(m_ * v_ * L_ / ((M_ + m_) * (R_**2 + L_**2)), r"\dfrac{mvL}{(M+m)(R^2+L^2)}",
                       "Gave the clay the object's R^2 term in I", "clay_R2"),
                om_opt(m_ * v_ / ((M_ + m_) * L_), r"\dfrac{mv}{(M+m)L}",
                       "Used linear momentum conservation, m v = (M + m) v_cm, and omega = v_cm / L: the hinge force makes linear momentum not conserved", "lin"),
                om_opt(m_ * v_ * L_ / (sp.Rational(str(c)) * M_ * R_**2 + M_ * L_**2), rf"\dfrac{{mvL}}{{{CTEX[c]}MR^2+ML^2}}",
                       "Left the clay out of I: the clay sticks, so m L^2 belongs in the moment of inertia", "no_clay_I"),
            ]
        else:
            cands = [
                om_opt(m_ * v_ * L_ / (M_ * L_**2 / 12 + m_ * L_**2), r"\dfrac{mvL}{\tfrac1{12}ML^2+mL^2}",
                       "Used the stick's I about its center (1/12) instead of about the hinge end: the parallel-axis term is missing", "I_center"),
                om_opt(m_ * v_ * L_ / (M_ * L_**2 / 3), r"\dfrac{mvL}{\tfrac13ML^2}", "Left the bullet out of I", "no_bullet_I"),
                om_opt(m_ * v_ * L_ / (M_ * L_**2 / 12), r"\dfrac{mvL}{\tfrac1{12}ML^2}", "Used only the stick's I about its own center: no parallel-axis term and no bullet", "I_cm_only"),
                om_opt(m_ * v_ / ((M_ + m_) * L_), r"\dfrac{mv}{(M+m)L}", "Used linear momentum conservation: the hinge force makes it not conserved", "lin"),
            ]
        find = "$\\omega$ just after the collision"
        stem = (_scene_text(sp_) + f"{_I_given(sp_)}. Which expression gives the angular speed $\\omega$ of the system just after the collision?")
        worked = rf"$\F{{\omega}} = \dfrac{{L_{{\text{{before}}}}}}{{I}} = \C{{\dfrac{{\G{{m}}\G{{v}}\G{{L}}}}{{{(rf'{CTEX[c]}MR^2+(M+m)L^2' if not stick else r'\tfrac13ML^2+mL^2')}}}}}$"
        method = ["Collision is short and the hinge's force has zero torque about the hinge: $\\vec L_A$ of clay + object is conserved (momentum is not)",
                  r"$L_{\text{before}} = mvL$ (lever arm $L$) and $L_{\text{after}} = I\omega$",
                  r"$I = I_{\text{cm}} + ML^2 + mL^2$ about $A$ (parallel axis for the object)" if not stick else r"$I = I_{\text{cm}} + M(L/2)^2 + mL^2 = \tfrac13ML^2 + mL^2$ about $A$ (parallel axis theorem for the stick)"]
        ans = key.value
        options = build(key, cands)
    tw = ""
    src = "Practice Final 29 (mirror: Practice Exam 3 #3, #15; seen on S24 #29-30, F24 #30, S25 #30)"
    if stick:
        tw = (f"{lever_name(1)}: the object is a stick with a bullet at its end and $I$ is given about the stick's center, so the parallel-axis step gives $I = \\tfrac13ML^2 + mL^2$ and the stick's center of mass sits at $L/2$ in $U$.")
        src = "Practice Final 29 (tweak seen on S22 #6, F25 #29, S26 #29)"
    return Question(
        archetype=archetype, topic="CLK", stem=stem, given=_equation_given(sp_), find=find, options=options, worked=worked,
        answer=ans, meta={"spec": dict(sp_)}, figure=clock_fig(obj), method=method, twist=tw, source=src)


def _equation_given(sp_: dict) -> list[str]:
    if sp_["obj"] == "stick":
        pj, bd = sp_.get("proj", "bullet"), sp_.get("body", "stick")
        return [f"{pj} $m$, speed $v$, hits the bottom end and embeds", f"{bd} $M$, length $L$, hinged at its top end $A$",
                "$I_{\\text{stick, cm}} = \\frac1{12}ML^2$ about the center of the stick", "collision is inelastic (sticks)"]
    return ["clay $m$, speed $v$, hits the center of the object and sticks", "object: mass $M$, radius $R$, center at distance $L$ from the hinge $A$",
            _I_given(sp_), "collision is inelastic (sticks)"]


def gen_equation(rng: random.Random) -> Question:
    return make_equation(draw_equation(rng), "clk.equation")


def make_equation_stick(sp_: dict) -> Question:
    return make_equation(sp_, "clk.equation_stick")


def gen_equation_stick(rng: random.Random) -> Question:
    return make_equation_stick(draw_equation_stick(rng))


# =================================================================== PF 28 / lever 1: the student argument
NAMES = [("Ana", "Ben", "Cleo"), ("Dev", "Eve", "Fay"), ("Gus", "Hal", "Ida"), ("Jo", "Kit", "Lee"), ("Mia", "Ned", "Oli"),
         ("Pat", "Quin", "Rae")]
CORRECT_TYPES = {"good", "good2"}


def _sentences(typ: str, sys_: str, col: str, pj: str = "clay", body: str = "rod") -> str:
    if typ == "good":
        return (f"During the collision the hinge pushes on the {body}, but its torque about the hinge is zero, so I conserve $\\vec L$ about the hinge for {col}: "
                "$\\vec L_{\\text{before}} = \\vec L_{\\text{after}}$. For the swing I take "
                f"{sys_} plus Earth as the system with nothing in the surroundings doing work, so $\\Delta K + \\Delta U_g = 0$ from just after the hit to the top.")
    if typ == "good2":
        return (f"The angular momentum of {col} about the hinge is the same just before and just after the hit, because the hinge force has no torque about the hinge. "
                f"Then for the swing I take only {sys_} as the system and count gravity as work by the surroundings, $\\Delta K = W_{{\\text{{Earth}}}}$ "
                "with $W_{\\text{Earth}} = -M_{\\text{tot}}\\,g\\,\\Delta y_{\\text{cm}}$.")
    if typ == "mom":
        return (f"Nothing outside pushes on {col} while the hit happens, so linear momentum is conserved through the collision, "
                "$\\vec p_{\\text{before}} = \\vec p_{\\text{after}}$. Then I take "
                f"{sys_} plus Earth as the system and use $\\Delta K + \\Delta U_g = 0$ for the swing.")
    if typ == "energy_first":
        return (f"One energy statement covers all of it: with {sys_} plus Earth as the system and no work from the surroundings, "
                f"the {pj}'s initial kinetic energy ends up as gravitational potential energy at the top, $K_{{\\text{{i}}}} = \\Delta U_g$.")
    return (f"I use angular momentum about the hinge through the collision. For the swing I take {sys_} as the system with Earth outside it, "
            "and I write $\\Delta K + \\Delta U_g = W_{\\text{Earth}}$ from just after the hit to the top.")


def names_join(names: list[str]) -> str:
    if not names:
        return "None of them"
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


_FLAW = {"mom": "the one who conserves linear momentum through the hit",
         "energy_first": "the one who applies energy through the sticking collision",
         "bad_swing": "the one who counts gravity twice in the swing"}


def _family(students: list[list[str]]):
    """[(trap id, why, index set)] in priority order for the distractors."""
    idx = lambda *ts: sorted(i for i, (_, t) in enumerate(students) if t in ts)      # noqa: E731
    key = idx(*CORRECT_TYPES)
    wrong = idx("mom", "energy_first", "bad_swing")
    return key, [
        ("only_mom", "Picked the student who assumes linear momentum is conserved; the hinge exerts an impulsive force, so it is not (angular momentum about the hinge is)", idx("mom")),
        ("only_energy", "Picked the student who applies energy through the collision; a sticking collision is inelastic, so mechanical energy is not conserved through it", idx("energy_first")),
        ("all_wrong", "Accepted only the flawed arguments (" + "; ".join(
            _FLAW[t] for t in dict.fromkeys(t for _, t in students) if t in _FLAW) + ")", wrong),
        ("plus_energy", "Added the energy-through-the-collision student to the correct one; the collision is inelastic", sorted(set(key) | set(idx("energy_first")))),
        ("plus_mom", "Added the linear-momentum student to the correct one; the hinge force means linear momentum is not conserved", sorted(set(key) | set(idx("mom")))),
        ("plus_swing", "Accepted the student who keeps Earth outside the system yet also counts the potential energy (gravity counted twice)", sorted(set(key) | set(idx("bad_swing")))),
        ("only_swing", "Picked only the student who counts gravity twice (Earth outside the system but still using the potential energy)", idx("bad_swing")),
        ("missed_std", "Accepted only the Earth-in-the-system argument; the equivalent version with gravity as work by the surroundings is also right", idx("good")),
        ("missed_alt", "Accepted only the gravity-as-work argument; the Earth-in-the-system version is also right", idx("good2")),
        ("everyone", "Accepted every argument", [0, 1, 2]),
        ("none", "Rejected every argument", []),
    ]


def make_argument(sp_: dict, archetype: str = "clk.argument") -> Question:
    students = sp_["students"]
    stick = sp_["obj"] == "stick"
    names = [n for n, _ in students]
    pj, body = ("bullet", "stick") if stick else ("clay", "rod")
    sys_ = "the bullet and the stick" if stick else "the clay, the disk and the rod"
    col = "the bullet and the stick" if stick else "the clay and the disk"
    key_idx, fam = _family(students)
    if not key_idx:
        raise Retry
    keystr = names_join([names[i] for i in key_idx])
    cands = []
    for trap, why, ids in fam:
        if ids == key_idx or (not ids and trap != "none"):
            continue
        cands.append(opt(names_join([names[i] for i in ids]), why, trap, text=names_join([names[i] for i in ids])))
    if stick:
        setup = ("A thin uniform stick of mass $M$ and length $L$ hangs from a frictionless hinge $A$ at its top end. A bullet of mass $m$ moving horizontally "
                 "with speed $v$ hits the bottom end and embeds in it; the stick and bullet then swing up to a maximum angle $\\theta_{\\max}$. ")
    else:
        setup = ("A lump of clay of mass $m$ moving horizontally with speed $v$ hits the center of a disk of mass $M$ and radius $R$ that hangs on a light rod of "
                 "length $L$ from a frictionless hinge $A$ (like a clock pendulum), and sticks to it. The system then swings up to a maximum angle $\\theta_{\\max}$. ")
    stem = (setup + "Three students outline how to get $\\theta_{\\max}$ from $m$, $v$ and the other givens. "
            + " ".join(f"**{n}:** {_sentences(t, sys_, col, pj, body)}" for n, t in students)
            + " Which student(s) give a valid strategy?")
    given = [f"collision: the {pj} sticks, so it is inelastic and very short", "hinge $A$ is frictionless but exerts a force during the hit",
             "swing: from just after the collision to the highest point", "only the validity of the strategy is asked (no numbers)"]
    tw = ""
    src = "Practice Final 28 (mirror: Practice Exam 3 #3, #15; seen on S24 #28)"
    if archetype == "clk.argument_stick":
        tw = (f"{lever_name(1)}: the object is a stick and bullet, and the statement set is rewritten so that more than one student can be right "
              "(Earth in the system and gravity as work by the surroundings are both valid).")
        src = "Practice Final 28 (tweak seen on S26 #27)"
    return Question(
        archetype=archetype, topic="CLK", stem=stem, given=given, find="the student(s) with a valid argument",
        options=build(right(keystr, text=keystr), cands),
        worked=(rf"Collision: $\vec L_A$ conserved (hinge torque is zero), not $\vec p$ and not $K$. Swing: $\Delta K + \Delta U_g = 0$ with Earth in the system "
                rf"(or $\Delta K = W_{{\text{{Earth}}}}$ with Earth outside). Correct: $\C{{\text{{{keystr}}}}}$"),
        answer=keystr, meta={"spec": {**sp_, "students": [list(s) for s in students]}}, figure=clock_fig("stick" if stick else "disk"),
        method=["Collision (clay sticks, very short): the hinge's force is unknown but its torque about the hinge is zero, so conserve $\\vec L$ about the hinge, not $\\vec p$ and not $K$",
                "Then the swing: energy principle with Earth in the system ($\\Delta K + \\Delta U_g = 0$), or Earth outside with $\\Delta K = W_{\\text{Earth}}$, but never both $\\Delta U_g$ and $W_{\\text{Earth}}$",
                "A strategy is correct only if every step uses a principle that applies there, in the right order"],
        twist=tw, source=src)


def draw_argument(rng: random.Random, lever: int = 0) -> dict:
    if lever == 0:
        wrong = rng.sample(["mom", "energy_first", "bad_swing"], 2)
        types = [*wrong, "good"]
    else:
        types = list(rng.choice([["good", "good2", "mom"], ["good", "good2", "energy_first"], ["good", "good2", "bad_swing"],
                                 ["good2", "mom", "energy_first"]]))
    rng.shuffle(types)
    names = rng.choice(NAMES)
    return {"students": [[n, t] for n, t in zip(names, types)], "obj": "disk" if lever == 0 else "stick",
            "m": rng.choice([0.1, 0.2, 0.3, 0.5]), "M": float(rng.choice([2, 3, 4, 5])), "R": rng.choice([0.2, 0.3, 0.4]),
            "L": rng.choice([0.6, 0.8, 1.0]), "v": float(rng.choice([4, 6, 8, 10, 12])), "c": 0.5, "g": constants.G_FIELD}


def gen_argument(rng: random.Random) -> Question:
    return make_argument(draw_argument(rng, 0), "clk.argument")


def make_argument_stick(sp_: dict) -> Question:
    return make_argument(sp_, "clk.argument_stick")


def gen_argument_stick(rng: random.Random) -> Question:
    return make_argument(draw_argument(rng, 1), "clk.argument_stick")


ARCHETYPES = [
    Archetype("clk.argument", "CLK", "Clay hits a hanging disk: pick the valid student argument", gen_argument),
    Archetype("clk.equation", "CLK", "After the hit: swing energy equation or omega (parallel axis theorem)", gen_equation),
    Archetype("clk.equation_stick", "CLK", "Bullet in a stick: swing energy equation or omega", gen_equation_stick, "twist", 1),
    Archetype("clk.argument_stick", "CLK", "Bullet and stick: argument with more than one valid student", gen_argument_stick, "twist", 1),
]

# audit rubric means (docs/DIFFICULTY_AUDIT.md section 4, rounded to 0.1)
DIFFICULTY = {"clk.argument": 2.2, "clk.equation": 2.5, "clk.equation_stick": 2.3, "clk.argument_stick": 2.6}
