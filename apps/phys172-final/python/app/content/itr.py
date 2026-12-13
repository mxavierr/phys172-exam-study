"""Slot ITR: iterative prediction (momentum update, then position update). Practice-final problems 1-2 and tweaks.

  momentum principle:  p_f = p_i + F_net dt        (so v_f = v_i + F_net dt / m)
  position update:     r_f = r_i + v_f dt          (the NEW velocity, as the practice final's key does)

  itr.orbit_v      PF1  Earth around the Sun: new velocity after one time step (lever 0)
  itr.orbit_r      PF2  the same Earth: new position, which needs the new velocity first (lever 0)
  itr.update_force PF1-2 final tweaks: the Sun and Earth (or two stars) at other locations, force from G m1 m2 / r^2 (lever 1).
                   make_update_force still reads the older incline / spring / spacecraft specs.
Every archetype has a module-level make_*(spec) builder so tests/test_anchors_easyB.py can rebuild the exam's numbers.
The independent solver is tests/solver_itr.py."""
from __future__ import annotations

import math
import random
import zlib

from . import constants
from .base import Archetype, Question, Retry, build, lever_name, opt, right
from .easyfmt import pick, sci, vin

M_EARTH = 6e24
SRC_V = "Practice Final 1"
SRC_R = "Practice Final 2"
SRC_UF = "Practice Final 1-2 (final tweak: the two bodies are at other locations; the force comes from the gravitational force law)"


def _sig(x: float, n: int = 2) -> float:
    return float(f"{x:.{n - 1}e}")


def _add(a, b):
    return tuple(p + q for p, q in zip(a, b))


def _sub(a, b):
    return tuple(p - q for p, q in zip(a, b))


def _scale(a, k):
    return tuple(k * p for p in a)


def _v3(v):
    return tuple(float(c) + 0.0 for c in v)


# ================================================================== Earth around the Sun (PF 1-2)
def draw_orbit(rng: random.Random) -> dict:
    R = rng.choice([1.2, 1.4, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4]) * 1e11
    F = _sig(3.6e22 * (1.5e11 / R) ** 2)                    # Sun's pull, scaled from the PF's 3.6e22 N at 1.5e11 m
    v0 = _sig(3e4 * math.sqrt(1.5e11 / R))
    dt = rng.choice([1.2, 1.5, 1.8, 2.0, 2.2, 2.6, 2.6, 3.0]) * 1e6
    return {"m": M_EARTH, "R": R, "v0": v0, "F": F, "dt": dt}


def _orbit_ok(sp_: dict) -> tuple[float, tuple, tuple]:
    dv = sp_["F"] * sp_["dt"] / sp_["m"]
    vf = (-dv, sp_["v0"], 0.0)
    rf = (sp_["R"] + vf[0] * sp_["dt"], vf[1] * sp_["dt"], 0.0)
    if not (0.2 <= dv / sp_["v0"] <= 0.8) or rf[0] < 0.3 * sp_["R"]:
        raise Retry
    return dv, vf, rf


def _orbit_stem(sp_: dict, ask: str) -> tuple[str, list[str]]:
    R, v0, F, dt, m = sp_["R"], sp_["v0"], sp_["F"], sp_["dt"], sp_["m"]
    month = " (1 month)" if abs(dt - 2.6e6) < 1 else ""
    stem = (f"Modeling the motion of the Earth (mass $= {sci(m)}\\ \\mathrm{{kg}}$) around the Sun, the coordinate system is chosen so that "
            f"the origin is at the center of the Sun and the Earth orbits the Sun in the $x$-$y$ plane. At a particular instant the Earth's "
            f"position is $\\vec r = {vin((R, 0, 0))}\\ \\mathrm{{m}}$ and its velocity is $\\vec v = {vin((0, v0, 0))}\\ \\mathrm{{m/s}}$. "
            f"The magnitude of the force experienced by the Earth due to the Sun is ${sci(F)}\\ \\mathrm{{N}}$. ")
    stem += ("What is the velocity of the Earth after a time step of " if ask == "v" else "What is the position of the Earth after a time step of ")
    stem += f"$\\Delta t = {sci(dt)}\\ \\mathrm{{s}}${month}?"
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$", f"$\\vec r_i = {vin((R, 0, 0))}\\ \\mathrm{{m}}$, $\\vec v_i = {vin((0, v0, 0))}\\ \\mathrm{{m/s}}$",
             f"$|\\vec F_{{\\text{{Sun}}}}| = {sci(F)}\\ \\mathrm{{N}}$ (toward the Sun, at the origin)", f"$\\Delta t = {sci(dt)}\\ \\mathrm{{s}}$"]
    return stem, given


def make_orbit_v(sp_: dict) -> Question:
    dv, vf, _ = _orbit_ok(sp_)
    v0 = sp_["v0"]
    vi = (0.0, v0, 0.0)
    opts = pick(sp_, right(vf, unit="m/s"), [], [
        opt((-dv, 0.0, 0.0), "Gave only the change in velocity and forgot to add the initial velocity", "dv_only", unit="m/s"),
        opt((-2 * dv, v0, 0.0), "Counted the force for two time steps: used twice the velocity change", "double_dv", unit="m/s"),
        opt((dv, v0, 0.0), "Took the force to point away from the Sun, so the velocity change points along +x", "away", unit="m/s"),
        opt((-dv, -v0, 0.0), "Flipped the sign of the initial velocity before adding the change", "flip_vi", unit="m/s"),
        opt(_scale(vf, -1), "Negated the whole answer", "neg", unit="m/s"),
        opt((v0, -dv, 0.0), "Swapped the x and y components of the new velocity", "swap", unit="m/s"),
        opt((-dv / 2, v0, 0.0), "Took half the velocity change, as if the force acted for half the step", "half", unit="m/s"),
        opt((0.0, v0 - dv, 0.0), "Applied the force along the velocity (y) instead of toward the Sun", "along_v", unit="m/s"),
        opt((dv, 0.0, 0.0), "Gave only the change in velocity, with the force taken to point away from the Sun", "away_dv", unit="m/s"),
    ], vec=True)
    stem, given = _orbit_stem(sp_, "v")
    return Question(
        archetype="itr.orbit_v", topic="ITR", stem=stem, given=given, find="$\\vec v_f$ after one time step",
        options=opts,
        worked=(f"$\\Delta\\vec v = \\vec F\\,\\Delta t / m = \\langle -\\G{{{sci(sp_['F'])}}},0,0\\rangle\\G{{({sci(sp_['dt'])})}}/\\G{{{sci(sp_['m'])}}} = "
                f"{vin((-dv, 0, 0))}\\ \\mathrm{{m/s}}$; $\\F{{\\vec v_f}} = \\vec v_i + \\Delta\\vec v = \\C{{{vin(vf)}\\ \\mathrm{{m/s}}}}$"),
        answer=vf, meta={"spec": dict(sp_)}, source=SRC_V,
        method=["The force points toward the Sun, so at this instant it points along $-x$: $\\vec F = \\langle -|\\vec F|, 0, 0\\rangle$",
                "Momentum principle: $\\vec p_f = \\vec p_i + \\vec F_{\\text{net}}\\,\\Delta t$, so $\\vec v_f = \\vec v_i + \\vec F\\,\\Delta t / m$",
                "Add the change to the initial velocity; do not stop at $\\Delta\\vec v$"])


def make_orbit_r(sp_: dict) -> Question:
    dv, vf, rf = _orbit_ok(sp_)
    R, v0, dt = sp_["R"], sp_["v0"], sp_["dt"]
    ri = (R, 0.0, 0.0)
    opts = pick(sp_, right(rf, unit="m"), [
        opt((R, v0 * dt, 0.0), "Used the old velocity in the position update (r_i + v_i Δt)", "old_v", unit="m"),
    ], [
        opt((rf[0], 0.0, 0.0), "Dropped the y-motion: only the x-component of the new velocity was used", "no_y", unit="m"),
        opt((rf[1], rf[0], 0.0), "Swapped the x and y components of the new position", "swap", unit="m"),
        opt((R + dv * dt, rf[1], 0.0), "Took the force to point away from the Sun, so x increases", "sign_dv", unit="m"),
        opt((R, 0.0, 0.0), "Left the position unchanged: forgot to update it at all", "no_move", unit="m"),
        opt((R + dv * dt, 0.0, 0.0), "Both slips: force taken to point away from the Sun, and the y-motion dropped", "sign_no_y", unit="m"),
        opt((vf[0] * dt, vf[1] * dt, 0.0), "Forgot the initial position: gave only the displacement v_f Δt", "no_ri", unit="m"),
        opt((R - 2 * dv * dt, rf[1], 0.0), "Applied the velocity change twice before the position update", "twice", unit="m"),
        opt((R - 2 * dv * dt, 0.0, 0.0), "Applied the velocity change twice, and dropped the y-motion", "twice_no_y", unit="m"),
    ], vec=True)
    stem, given = _orbit_stem(sp_, "r")
    return Question(
        archetype="itr.orbit_r", topic="ITR", stem=stem, given=given, find="$\\vec r_f$ after one time step",
        options=opts,
        worked=(f"$\\Delta\\vec v = {vin((-dv, 0, 0))}\\ \\mathrm{{m/s}}$, $\\vec v_f = {vin(vf)}\\ \\mathrm{{m/s}}$; "
                f"$\\F{{\\vec r_f}} = \\vec r_i + \\vec v_f\\,\\Delta t = {vin(ri)} + {vin(vf)}\\G{{({sci(dt)})}} = \\C{{{vin(rf)}\\ \\mathrm{{m}}}}$"),
        answer=rf, meta={"spec": dict(sp_)}, source=SRC_R,
        method=["Momentum update first: $\\vec v_f = \\vec v_i + \\vec F\\,\\Delta t / m$ with $\\vec F$ along $-x$ (toward the Sun)",
                "Position update with the new velocity: $\\vec r_f = \\vec r_i + \\vec v_f\\,\\Delta t$",
                "Keep both components: the $y$-motion comes from $v_y\\,\\Delta t$"])


def gen_orbit_v(rng):
    return make_orbit_v(draw_orbit(rng))


def gen_orbit_r(rng):
    return make_orbit_r(draw_orbit(rng))


# ================================================================== lever 1: other objects, other net forces (E1 P14-15)
# One momentum update then one position update, but the net force comes from a different carrier. Each `_force_*` returns the
# net force vector and the named wrong forces (trap, why, vector) that students get from misreading the carrier.
def _unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def draw_update(rng: random.Random) -> dict:
    form = rng.choice(["star", "sun", "sun"])          # final P1-2 tweaks: bodies elsewhere, force from G m1 m2 / r^2
    ask = rng.choice(["v", "r"])
    if form == "sun":
        rS = (float(rng.randrange(-3, 4) * 5e10), float(rng.randrange(-3, 4) * 5e10), 0.0)
        a, b = rng.choice([(3, 4), (4, 3), (6, 8), (8, 6), (5, 12), (12, 5)])
        sx, sy = rng.choice([(1, 1), (1, -1), (-1, 1), (-1, -1)])
        k = rng.choice([1e10, 1.5e10, 2e10])
        rel = (sx * a * k, sy * b * k, 0.0)
        if math.hypot(*rel[:2]) < 6e10:
            raise Retry
        t = _unit((-rel[1], rel[0], 0.0)) if rng.random() < 0.5 else _unit((rel[1], -rel[0], 0.0))
        speed = rng.choice([2.5, 3.0, 3.5, 4.0]) * 1e4
        dt = rng.choice([1.3e6, 2.6e6, 2.6e6, 3.9e6])
        dv = 6.67e-11 * 2.0e30 * dt / (rel[0] ** 2 + rel[1] ** 2)
        if not 0.2 * speed <= dv <= 0.7 * speed:          # one step changes the velocity by about as much as on the practice final
            raise Retry
        return {"form": form, "ask": ask, "Ms": 2.0e30, "m": 6.0e24, "rS": rS, "rE": tuple(p + q for p, q in zip(rS, rel)),
                "vE": tuple(_sig(speed * c) if c else 0.0 for c in t), "G": 6.67e-11, "dt": dt}
    if form == "incline":
        theta = rng.choice([30.0, 60.0])
        m = float(rng.randrange(2, 8))
        k = float(rng.randrange(3, 11) * 10)
        L0 = rng.randrange(3, 9) * 0.1
        s = rng.choice([-0.2, -0.15, -0.1, -0.05, 0.05, 0.1, 0.15, 0.2])
        attach = rng.choice(["top", "top", "bottom"])
        if attach == "top":
            x_att = 0.0
            xi = -(L0 + s)
        else:
            x_att = -round(rng.randrange(14, 21) * 0.1, 1)
            xi = x_att + L0 + s
        return {"form": form, "ask": ask, "m": m, "theta": theta, "k": k, "L0": round(L0, 2), "attach": attach, "x_att": x_att,
                "xi": round(xi, 3), "vx": float(rng.choice([-2, -1, -1, 1, 2])), "dt": rng.choice([0.1, 0.1, 0.2]), "g": 10.0}
    if form == "star":
        a, b = rng.choice([(3, 4), (4, 3), (6, 8), (8, 6)])
        sx, sy = rng.choice([(1, 1), (1, -1), (-1, 1), (-1, -1)])
        rB = (sx * a * 1e9, sy * b * 1e9, 0.0)
        t = _unit((-rB[1], rB[0], 0.0))
        speed = rng.choice([6.5, 7.0, 7.5, 8.1, 8.5]) * 1e4
        vB = tuple(_sig(speed * c) if c else 0.0 for c in t)
        return {"form": form, "ask": ask, "M": rng.choice([1.0, 2.0, 2.0, 3.0, 4.0]) * 1e30, "rB": rB, "vB": vB, "G": 6.67e-11,
                "dt": rng.choice([1800.0, 3600.0, 3600.0, 7200.0])}
    if form == "spring":
        return {"form": form, "ask": ask, "m": rng.choice([0.2, 0.4, 0.5, 0.8]), "k": float(rng.choice([4, 5, 8, 10, 20])),
                "L0": rng.choice([0.5, 0.8, 1.0, 1.2, 1.5]), "s": rng.choice([0.1, 0.2, 0.3]), "dt": rng.choice([0.1, 0.1, 0.2])}
    obj = rng.choice(["spacecraft", "comet probe"])
    comp = lambda lim, st: float(rng.randrange(-lim, lim + 1) * st)  # noqa: E731
    F1 = (comp(8, 50), comp(8, 50), 0.0)
    F2 = (comp(8, 50), comp(8, 50), comp(2, 50))
    return {"form": form, "ask": ask, "obj": obj, "m": float(rng.choice([800, 1000, 1200, 1500, 2000])), "F1": F1, "F2": F2,
            "ri": (comp(10, 100), comp(10, 100), comp(4, 100)), "vi": (comp(10, 5), comp(10, 5), comp(4, 5)),
            "dt": float(rng.choice([5, 10, 20]))}


def _force(sp_: dict):
    """-> (m, r_i, v_i, F_net, wrong forces [(trap, why, F)]) for the form. Vectors are 3-tuples."""
    form = sp_["form"]
    if form == "incline":
        m, th, k, g = sp_["m"], math.radians(sp_["theta"]), sp_["k"], sp_["g"]
        xi, xa, L0 = sp_["xi"], sp_["x_att"], sp_["L0"]
        s = abs(xi - xa) - L0                                   # stretch (negative: compressed)
        u = 1.0 if xa > xi else -1.0                            # unit vector from the block toward the spring's fixed end
        Fs, Fg = k * s * u, -m * g * math.sin(th)
        wrong = [
            ("no_spring", "Left out the spring force: only the component of gravity along the incline", (Fg, 0.0, 0.0)),
            ("full_g", "Used the whole weight m g along the incline instead of its component m g sin θ", (Fs - m * g, 0.0, 0.0)),
            ("spring_flip", "Pointed the spring force the wrong way (stretched and compressed mixed up)", (Fg - Fs, 0.0, 0.0)),
            ("cos_g", "Used m g cos θ, the component perpendicular to the incline, along the incline", (Fs - m * g * math.cos(th), 0.0, 0.0)),
        ]
        return m, (xi, 0.0, 0.0), (sp_["vx"], 0.0, 0.0), (Fs + Fg, 0.0, 0.0), wrong
    if form == "star":
        M, G, rB, vB = sp_["M"], sp_["G"], sp_["rB"], sp_["vB"]
        d = 2 * math.sqrt(rB[0] ** 2 + rB[1] ** 2)              # star A sits at -rB
        u = _unit((-rB[0], -rB[1], 0.0))                        # from B toward A
        F = G * M * M / d ** 2
        wrong = [
            ("half_sep", "Used the distance from the origin (half the separation) as the distance between the stars", _scale(u, 4 * F)),
            ("repel", "Took the force on Star B to point away from Star A", _scale(u, -F)),
            ("swap_unit", "Swapped the components of the unit vector pointing from B to A", (F * u[1], F * u[0], 0.0)),
        ]
        return M, rB, vB, _scale(u, F), wrong
    if form == "sun":
        Ms, m, G, rS, rE = sp_["Ms"], sp_["m"], sp_["G"], sp_["rS"], sp_["rE"]
        d = _sub(rS, rE)
        dist = math.sqrt(sum(c * c for c in d))
        u = _scale(d, 1 / dist)
        F = G * Ms * m / dist ** 2
        wrong = [
            ("origin_r", "Used the Earth's distance from the origin instead of its distance from the Sun", _scale(u, G * Ms * m / sum(c * c for c in rE))),
            ("repel", "Took the force on the Earth to point away from the Sun", _scale(u, -F)),
            ("r_not_sq", "Divided by r instead of r^2", _scale(u, G * Ms * m / dist)),
        ]
        return m, tuple(rE), tuple(sp_["vE"]), _scale(u, F), wrong
    if form == "spring":
        m, k, L0, s, = sp_["m"], sp_["k"], sp_["L0"], sp_["s"]
        L = L0 + s
        wrong = [
            ("len_as_stretch", "Used the spring's length L as its stretch, ignoring the relaxed length", (-k * L, 0.0, 0.0)),
            ("push", "Took the spring to push the block away from the wall (force along +x)", (k * s, 0.0, 0.0)),
            ("stretch_sq", "Squared the stretch, as if the spring energy were the force", (-k * s * s, 0.0, 0.0)),
        ]
        return m, (L, 0.0, 0.0), (0.0, 0.0, 0.0), (-k * s, 0.0, 0.0), wrong
    F1, F2 = sp_["F1"], sp_["F2"]
    wrong = [
        ("first_only", "Used only the first force instead of the net force", F1),
        ("second_only", "Used only the second force instead of the net force", F2),
        ("diff", "Subtracted the second force from the first instead of adding the vectors", _sub(F1, F2)),
    ]
    return sp_["m"], sp_["ri"], sp_["vi"], _add(F1, F2), wrong


def _update_stem(sp_: dict, m, ri, vi, F) -> tuple[str, list[str]]:
    form, ask, dt = sp_["form"], sp_["ask"], sp_["dt"]
    q = (f"What is the velocity of the @O@ after a time step of ${sci(dt)}\\ \\mathrm{{s}}$?" if ask == "v"
         else f"What is the position of the @O@ after a time step of ${sci(dt)}\\ \\mathrm{{s}}$?")
    if form == "incline":
        att = "top" if sp_["attach"] == "top" else "bottom"
        stem = (f"A block of mass $m = {sci(m)}\\ \\mathrm{{kg}}$ slides on a frictionless incline of angle ${sci(sp_['theta'])}^\\circ$. A spring of "
                f"stiffness $k_s = {sci(sp_['k'])}\\ \\mathrm{{N/m}}$ and relaxed length $L_0 = {sci(sp_['L0'])}\\ \\mathrm{{m}}$ is attached to the "
                f"block and to the {att} of the incline, and it lies along the incline. The origin of the coordinate system is at the top of the "
                f"incline and the $x$ axis points along the incline, up the slope, so the spring's fixed end is at "
                f"$\\vec r = {vin((sp_['x_att'], 0, 0))}\\ \\mathrm{{m}}$. The block's initial position is $\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$ and "
                f"its initial velocity is $\\vec v_i = {vin(vi)}\\ \\mathrm{{m/s}}$. Use $g = {sci(sp_['g'])}\\ \\mathrm{{m/s^2}}$. ")
        given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $\\theta = {sci(sp_['theta'])}^\\circ$, $g = {sci(sp_['g'])}\\ \\mathrm{{m/s^2}}$",
                 f"$k_s = {sci(sp_['k'])}\\ \\mathrm{{N/m}}$, $L_0 = {sci(sp_['L0'])}\\ \\mathrm{{m}}$, fixed at the {att} of the incline",
                 f"$\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$, $\\vec v_i = {vin(vi)}\\ \\mathrm{{m/s}}$", f"$\\Delta t = {sci(dt)}\\ \\mathrm{{s}}$"]
        return stem + q.replace("@O@", "the block"), given
    if form == "star":
        rA = _scale(ri, -1)
        stem = (f"A binary star system consists of two stars, each of mass ${sci(m)}\\ \\mathrm{{kg}}$. The initial position of Star A is "
                f"$\\vec r_A = {vin(rA)}\\ \\mathrm{{m}}$ and the initial position of Star B is $\\vec r_B = {vin(ri)}\\ \\mathrm{{m}}$. "
                f"The universal gravitational constant is $G = {sci(sp_['G'])}\\ \\mathrm{{N\\,m^2/kg^2}}$. The initial velocity of Star B is "
                f"$\\vec v_B = {vin(vi)}\\ \\mathrm{{m/s}}$. ")
        given = [f"$m_A = m_B = {sci(m)}\\ \\mathrm{{kg}}$, $G = {sci(sp_['G'])}\\ \\mathrm{{N\\,m^2/kg^2}}$",
                 f"$\\vec r_A = {vin(rA)}\\ \\mathrm{{m}}$, $\\vec r_B = {vin(ri)}\\ \\mathrm{{m}}$", f"$\\vec v_B = {vin(vi)}\\ \\mathrm{{m/s}}$",
                 f"$\\Delta t = {sci(dt)}\\ \\mathrm{{s}}$"]
        return stem + q.replace("@O@", "Star B"), given
    if form == "sun":
        stem = (f"In a coordinate system whose origin is not at the Sun, the Sun (mass ${sci(sp_['Ms'])}\\ \\mathrm{{kg}}$) is at "
                f"$\\vec r_S = {vin(sp_['rS'])}\\ \\mathrm{{m}}$ and the Earth (mass ${sci(m)}\\ \\mathrm{{kg}}$) is at $\\vec r_E = {vin(ri)}\\ \\mathrm{{m}}$, "
                f"moving with velocity $\\vec v_E = {vin(vi)}\\ \\mathrm{{m/s}}$. The universal gravitational constant is "
                f"$G = {sci(sp_['G'])}\\ \\mathrm{{N\\,m^2/kg^2}}$. Treat the Sun as fixed and the force on the Earth as constant during the step. ")
        given = [f"$M_S = {sci(sp_['Ms'])}\\ \\mathrm{{kg}}$, $m_E = {sci(m)}\\ \\mathrm{{kg}}$, $G = {sci(sp_['G'])}\\ \\mathrm{{N\\,m^2/kg^2}}$",
                 f"$\\vec r_S = {vin(sp_['rS'])}\\ \\mathrm{{m}}$, $\\vec r_E = {vin(ri)}\\ \\mathrm{{m}}$", f"$\\vec v_E = {vin(vi)}\\ \\mathrm{{m/s}}$",
                 f"$\\Delta t = {sci(dt)}\\ \\mathrm{{s}}$"]
        return stem + q.replace("@O@", "Earth"), given
    if form == "spring":
        stem = (f"A spring with stiffness $k_s = {sci(sp_['k'])}\\ \\mathrm{{N/m}}$ lies horizontally on a frictionless table. One end of the spring "
                f"is attached to a block of mass $m = {sci(m)}\\ \\mathrm{{kg}}$ and the other end is attached to a wall at the origin. The relaxed "
                f"length of the spring is $L_0 = {sci(sp_['L0'])}\\ \\mathrm{{m}}$. You pull the block along the positive $x$ axis so that the length "
                f"of the spring is now $L = {sci(ri[0])}\\ \\mathrm{{m}}$. At this instant ($t = 0$) you gently release the block. ")
        given = [f"$k_s = {sci(sp_['k'])}\\ \\mathrm{{N/m}}$, $L_0 = {sci(sp_['L0'])}\\ \\mathrm{{m}}$, $m = {sci(m)}\\ \\mathrm{{kg}}$",
                 f"$L = {sci(ri[0])}\\ \\mathrm{{m}}$ (wall at $x = 0$), released from rest", f"$\\Delta t = {sci(dt)}\\ \\mathrm{{s}}$"]
        return stem + q.replace("@O@", "the block"), given
    F1, F2, obj = sp_["F1"], sp_["F2"], sp_["obj"]
    stem = (f"A {obj} of mass $m = {sci(m)}\\ \\mathrm{{kg}}$ is at position $\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$ with velocity "
            f"$\\vec v_i = {vin(vi)}\\ \\mathrm{{m/s}}$. Only two forces act on it: $\\vec F_1 = {vin(F1)}\\ \\mathrm{{N}}$ and "
            f"$\\vec F_2 = {vin(F2)}\\ \\mathrm{{N}}$. ")
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$", f"$\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$, $\\vec v_i = {vin(vi)}\\ \\mathrm{{m/s}}$",
             f"$\\vec F_1 = {vin(F1)}\\ \\mathrm{{N}}$, $\\vec F_2 = {vin(F2)}\\ \\mathrm{{N}}$", f"$\\Delta t = {sci(dt)}\\ \\mathrm{{s}}$"]
    return stem + q.replace("@O@", "the " + obj), given


_OBJ_TWIST = {
    "incline": "a block on an incline with a spring replaces the Earth, so the net force is gravity's component plus the spring force",
    "star": "a star of a binary system replaces the Earth; the force is G m1 m2 / r^2 along the line joining the stars",
    "sun": "the Sun is not at the origin and the force must be found from G M m / r^2, pointing from the Earth toward the Sun",
    "spring": "a block released on a spring replaces the Earth; the force is the spring force from the stretch (not the length)",
    "ship": "a spacecraft with two given force vectors replaces the Earth; the net force is their vector sum",
}


def make_update_force(sp_: dict) -> Question:
    m, ri, vi, F, wrong = _force(sp_)
    dt, ask, form = sp_["dt"], sp_["ask"], sp_["form"]
    dv = _scale(F, dt / m)
    vf = _add(vi, dv)
    rf = _add(ri, _scale(vf, dt))
    if form == "incline" and not (max(ri[0], rf[0]) < 0 and (sp_["attach"] == "top" or min(ri[0], rf[0]) > sp_["x_att"])):
        raise Retry                                            # the block stays on the incline, below its top (and above the bottom stop)
    if form == "spring" and not (0.3 * ri[0] < rf[0] < ri[0] and rf[0] > sp_["L0"] - 3 * sp_["s"]):
        raise Retry
    if form == "ship" and all(c == 0 for c in F):
        raise Retry
    if ask == "v":
        key, unit, find = vf, "m/s", "$\\vec v_f$ after one time step"
        generic = [
            opt(dv, "Gave only the change in velocity and forgot to add the initial velocity", "dv_only", unit=unit),
            opt(_sub(vi, dv), "Subtracted the velocity change instead of adding it", "sub", unit=unit),
        ]
        wr = [opt(_add(vi, _scale(w, dt / m)), why, t, unit=unit) for t, why, w in wrong]
        pool_extra = [opt(_scale(vf, -1), "Negated the whole answer", "neg", unit=unit),
                      opt((vf[1], vf[0], vf[2]), "Swapped the x and y components of the new velocity", "swap", unit=unit),
                      opt(vi, "Ignored the force: the velocity stays what it was", "no_update", unit=unit)]
        worked = (f"$\\Delta\\vec v = \\vec F_{{\\text{{net}}}}\\Delta t/m = {vin(F)}\\G{{({sci(dt)})}}/\\G{{{sci(m)}}} = {vin(dv)}\\ \\mathrm{{m/s}}$; "
                  f"$\\F{{\\vec v_f}} = \\vec v_i + \\Delta\\vec v = \\C{{{vin(vf)}\\ \\mathrm{{m/s}}}}$")
    else:
        key, unit, find = rf, "m", "$\\vec r_f$ after one time step"
        generic = [
            opt(_add(ri, _scale(vi, dt)), "Used the old velocity in the position update (r_i + v_i Δt)", "old_v", unit=unit),
            opt(_scale(vf, dt), "Forgot the initial position: gave only the displacement v_f Δt", "no_ri", unit=unit),
        ]
        wr = [opt(_add(ri, _scale(_add(vi, _scale(w, dt / m)), dt)), why + " (carried into the position)", t, unit=unit) for t, why, w in wrong]
        pool_extra = [opt(_add(ri, _scale(_sub(vi, dv), dt)), "Subtracted the velocity change instead of adding it, then updated the position", "sub", unit=unit),
                      opt(_add(ri, _scale(dv, dt)), "Used the velocity change alone as the velocity in the position update", "dv_only", unit=unit),
                      opt((rf[1], rf[0], rf[2]), "Swapped the x and y components of the new position", "swap", unit=unit),
                      opt(ri, "Left the position unchanged: forgot to update it at all", "no_move", unit=unit),
                      opt((-rf[0], rf[1], rf[2]), "Got the sign of the x-component of the new position wrong", "neg_x", unit=unit),
                      opt(_scale(rf, -1), "Negated the whole answer", "neg", unit=unit)]
        worked = (f"$\\vec v_f = \\vec v_i + \\vec F_{{\\text{{net}}}}\\Delta t/m = {vin(vf)}\\ \\mathrm{{m/s}}$; "
                  f"$\\F{{\\vec r_f}} = \\vec r_i + \\vec v_f\\,\\Delta t = {vin(ri)} + {vin(vf)}\\G{{({sci(dt)})}} = \\C{{{vin(rf)}\\ \\mathrm{{m}}}}$")
    kn = math.sqrt(sum(c * c for c in key))
    allc = [c for c in wr + generic + pool_extra if math.sqrt(sum(x * x for x in c.value)) > 1e-3 * kn]   # no all-zero options
    if form == "spring" and ask == "r":
        allc = [c for c in allc if c.value[0] > 0.2 * ri[0]]                                  # the block never passes through the wall
    must = allc[:1] if wr and allc and allc[0].trap == wr[0].trap else []
    pool = [c for c in allc if c not in must]
    stem, given = _update_stem(sp_, m, ri, vi, F)
    return Question(
        archetype="itr.update_force", topic="ITR", stem=stem, given=given, find=find,
        options=pick(sp_, right(key, unit=unit), must, pool, vec=True), worked=worked, answer=key, meta={"spec": _plain(sp_)}, source=SRC_UF,
        twist=f"{lever_name(1)}: {_OBJ_TWIST[form]}. The method (momentum update, then position update with the new velocity) does not change.",
        method=["Find the net force vector for this object (the only step that differs from the Earth problem)",
                "Momentum principle: $\\vec p_f = \\vec p_i + \\vec F_{\\text{net}}\\,\\Delta t$, so $\\vec v_f = \\vec v_i + \\vec F_{\\text{net}}\\Delta t/m$",
                "Position update with the new velocity: $\\vec r_f = \\vec r_i + \\vec v_f\\,\\Delta t$"])


def _plain(sp_: dict) -> dict:
    """spec with tuples as lists (what the app stores); the solver accepts either."""
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in sp_.items()}


def gen_update_force(rng):
    return make_update_force(draw_update(rng))


ARCHETYPES = [
    Archetype("itr.orbit_v", "ITR", "Earth around the Sun: velocity after one time step", gen_orbit_v),
    Archetype("itr.orbit_r", "ITR", "Earth around the Sun: position after one time step (new velocity)", gen_orbit_r),
    Archetype("itr.update_force", "ITR", "Momentum and position update: Sun and Earth (or two stars) elsewhere, force from G m1 m2 / r²",
              gen_update_force, "force", 1),
]

DIFFICULTY = {"itr.orbit_v": 1.6, "itr.orbit_r": 1.9, "itr.update_force": 2.4}
