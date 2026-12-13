"""Slot COL: collisions and the velocity of the center of mass (practice-final problem 7 and its published tweaks).

PF7: a truck (3000 kg, <0, 18, 0> m/s) and a car (1500 kg, <23, 0, 0> m/s) stick together: v_f = (m1 v1 + m2 v2)/(m1 + m2).
  col.stick2d        lever 0  the practice-final problem with new numbers (past final S23 #21 is the same problem with a puck and clay)
  col.stick_reverse  lever 2  past finals S22 #13, S25 #5: find the clay's initial velocity from the final CM velocity
Every archetype has a module-level make_*(spec) builder. The independent solver is tests/solver_col.py.
"""
from __future__ import annotations

import random
import zlib

from .base import Archetype, Option, Question, Retry, build, fmt_num, lever_name, opt, right, vecq

SRC_PF = "Practice Final 7"
SRC_REV = "Practice Final 7 (tweak seen on S22 #13, S25 #5)"
MS = "m/s"


def _mix(sp_: dict, must: list[Option], pool: list[Option]) -> list[Option]:
    rr = random.Random(zlib.crc32(repr(sorted((k, str(v)) for k, v in sp_.items())).encode()))
    pool = list(pool)
    rr.shuffle(pool)
    return must + pool


def _v(v) -> tuple:
    return tuple(float(c) for c in v)


def _vopt(v, why: str, trap: str) -> Option:
    return opt(_v(v), why, trap, text=vecq(_v(v), MS))


def _vt(v) -> str:
    """Vector as bare KaTeX (no dollars)."""
    return vecq(_v(v), MS)[1:-1]


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sc(k, a):
    return tuple(k * x for x in a)


def _swap(a):
    return (a[1], a[0], a[2])


# ------------------------------------------------------------------ PF7: truck and car stick (lever 0)
def draw_stick(rng: random.Random) -> dict:
    if rng.random() < 0.7:
        m1, m2 = float(rng.choice([1000, 1500, 2000, 2500, 3000, 3500])), float(rng.choice([1000, 1500, 2000, 2500]))
        if m1 == m2:
            raise Retry
        return {"form": "axes", "m1": m1, "m2": m2, "v1": (0.0, float(rng.randrange(10, 31)), 0.0), "v2": (float(rng.randrange(10, 31)), 0.0, 0.0)}
    m1, m2 = float(rng.randrange(1, 6)), float(rng.randrange(2, 7))
    if m1 == m2:
        raise Retry
    comp = lambda: float(rng.choice([-1, 1]) * rng.randrange(1, 9))      # noqa: E731
    return {"form": "general", "m1": m1, "m2": m2, "v1": (comp(), comp(), 0.0), "v2": (comp(), comp(), 0.0)}


def make_stick2d(sp_: dict, full: bool = True) -> Question:
    """full=True: the four printed practice-final mistakes always appear; the generator draws four of seven named mistakes."""
    m1, m2, v1, v2 = sp_["m1"], sp_["m2"], _v(sp_["v1"]), _v(sp_["v2"])
    M = m1 + m2
    p = _add(_sc(m1, v1), _sc(m2, v2))
    key = _sc(1 / M, p)
    if key[0] == key[1] or abs(key[0]) < 1e-9 or abs(key[1]) < 1e-9:
        raise Retry
    half = _sc(0.5, key)
    printed = [
        _vopt(_swap(key), "Swapped the x and y components of the result", "swap"),
        _vopt(half, "Divided by an extra factor of 2 (averaged instead of dividing by the total mass)", "half"),
        _vopt(_sc(-1, key), "Reversed the sign of the whole velocity", "neg"),
        _vopt(_swap(half), "Divided by an extra factor of 2 and swapped the components", "swap_half"),
    ]
    extra = [
        _vopt(_sc(0.5, _add(v1, v2)), "Averaged the two velocities without weighting by the masses", "plain_avg"),
        _vopt(_sc(1 / M, _add(_sc(m2, v1), _sc(m1, v2))), "Multiplied each velocity by the other vehicle's mass", "mass_swap"),
        _vopt(_sc(1 / m1, p), "Divided the total momentum by the first mass only, not the combined mass", "div_first"),
    ]
    cands = _mix(sp_, printed, extra) if full else _mix(sp_, [], printed + extra)
    if sp_["form"] == "axes":
        stem = (f"A pickup truck of mass $m_1 = {m1:g}\\ \\mathrm{{kg}}$ traveling with a velocity $\\vec v_1 = {_vt(v1)}$ collides with a car of mass "
                f"$m_2 = {m2:g}\\ \\mathrm{{kg}}$ traveling with a velocity $\\vec v_2 = {_vt(v2)}$. The two vehicles stick to form a single wreckage "
                "after the collision. What is the approximate final velocity of the center of mass of the combined wreckage just after they collide? "
                "Select the closest answer.")
        who = ("truck", "car")
    else:
        stem = (f"A puck of mass $m_1 = {m1:g}\\ \\mathrm{{kg}}$ sliding on a frictionless ice surface with initial velocity $\\vec v_1 = {_vt(v1)}$ collides "
                f"with a lump of clay of mass $m_2 = {m2:g}\\ \\mathrm{{kg}}$ moving with initial velocity $\\vec v_2 = {_vt(v2)}$. After the collision the two "
                "objects stick together. What is the velocity of the center of mass of the two objects stuck together just after the collision? Select the closest answer.")
        who = ("puck", "clay")
    given = [f"$m_1 = {m1:g}\\ \\mathrm{{kg}}$ ({who[0]}), $\\vec v_1 = {_vt(v1)}$", f"$m_2 = {m2:g}\\ \\mathrm{{kg}}$ ({who[1]}), $\\vec v_2 = {_vt(v2)}$",
             "the two objects stick together"]
    return Question(
        archetype="col.stick2d", topic="COL", stem=stem, given=given, find="final velocity of the center of mass",
        options=build(right(_v(key), text=vecq(_v(key), MS)), cands),
        worked=(f"$\\F{{\\vec v_f}} = \\dfrac{{m_1\\vec v_1 + m_2\\vec v_2}}{{m_1 + m_2}} = \\dfrac{{{fmt_num(m1)}\\,{vecq(v1, '')[1:-1]} "
                f"+ {fmt_num(m2)}\\,{vecq(v2, '')[1:-1]}}}{{{fmt_num(M)}}} = \\C{{{_vt(key)}}}$"),
        answer=_v(key), meta={"spec": {**sp_, "v1": _v(v1), "v2": _v(v2)}}, source=SRC_PF,
        method=["During the very short collision, outside forces are negligible: the total momentum of the system is the same just before and just after",
                "$m_1\\vec v_1 + m_2\\vec v_2 = (m_1 + m_2)\\vec v_f$ (the objects move together afterward)",
                "Work with the components: the $x$ components and the $y$ components separately"])


def gen_stick2d(rng):
    return make_stick2d(draw_stick(rng), full=False)


# ------------------------------------------------------------------ find the clay's initial velocity (lever 2)
def draw_reverse(rng: random.Random) -> dict:
    mP, mC = float(rng.randrange(1, 6)), float(rng.randrange(2, 8))
    if mP == mC:
        raise Retry
    comp = lambda: float(rng.choice([-1, 1]) * rng.randrange(1, 9))      # noqa: E731
    return {"mP": mP, "mC": mC, "vP": (comp(), comp(), 0.0), "vf": (comp(), comp(), 0.0)}


def make_stick_reverse(sp_: dict) -> Question:
    mP, mC, vP, vf = sp_["mP"], sp_["mC"], _v(sp_["vP"]), _v(sp_["vf"])
    M = mP + mC
    key = _sc(1 / mC, _add(_sc(M, vf), _sc(-mP, vP)))
    if max(abs(c) for c in key) > 40 or key[0] == key[1] or abs(key[0]) < 1e-9 or abs(key[1]) < 1e-9:
        raise Retry
    wm = _sc(1 / mP, _add(_sc(M, vf), _sc(-mP, vP)))
    sg = _sc(1 / mC, _add(_sc(M, vf), _sc(mP, vP)))
    sgw = _sc(1 / mP, _add(_sc(M, vf), _sc(mP, vP)))
    cands = _mix(sp_, [
        _vopt(wm, "Divided by the puck's mass instead of the clay's mass at the last step", "wrong_mass"),
        _vopt(_swap(wm), "Divided by the puck's mass and swapped the x and y components", "swap_wm"),
        _vopt(sg, "Added the puck's momentum instead of subtracting it", "sign_p"),
        _vopt(sgw, "Added the puck's momentum and divided by the puck's mass", "sign_wm"),
    ], [
        _vopt(_add(_sc(2, vf), _sc(-1, vP)), "Treated the two masses as equal: v_C = 2 v_f - v_P", "equal_mass"),
        _vopt(_swap(key), "Swapped the x and y components of the result", "swap"),
    ])
    stem = (f"A puck of mass $m_P = {mP:g}\\ \\mathrm{{kg}}$ sliding on a frictionless ice surface with initial velocity $\\vec v_P = {_vt(vP)}$ collides with a "
            f"lump of clay of mass $m_C = {mC:g}\\ \\mathrm{{kg}}$ moving with initial velocity $\\vec v_C$. After the collision the two objects stick together and the "
            f"final velocity of the center of mass is $\\vec v_f = {_vt(vf)}$. What is the approximate initial velocity of the clay, $\\vec v_C$, just before the "
            "collision? Select the closest answer.")
    given = [f"$m_P = {mP:g}\\ \\mathrm{{kg}}$, $\\vec v_P = {_vt(vP)}$", f"$m_C = {mC:g}\\ \\mathrm{{kg}}$", f"$\\vec v_f = {_vt(vf)}$ (stuck together)"]
    return Question(
        archetype="col.stick_reverse", topic="COL", stem=stem, given=given, find="initial velocity of the clay",
        options=build(right(_v(key), text=vecq(_v(key), MS)), cands),
        worked=(f"$m_P\\vec v_P + m_C\\vec v_C = (m_P + m_C)\\vec v_f \\Rightarrow \\F{{\\vec v_C}} = \\dfrac{{({fmt_num(M)})\\,{vecq(vf, '')[1:-1]} - {fmt_num(mP)}\\,{vecq(vP, '')[1:-1]}}}{{{fmt_num(mC)}}} "
                f"= \\C{{{_vt(key)}}}$"),
        answer=_v(key), meta={"spec": {**sp_, "vP": _v(vP), "vf": _v(vf)}}, source=SRC_REV,
        twist=f"{lever_name(2)}: the final velocity of the center of mass is given and an initial velocity is asked.",
        method=["Momentum is conserved through the collision: $m_P\\vec v_P + m_C\\vec v_C = (m_P + m_C)\\vec v_f$",
                "Solve that equation for $\\vec v_C$, component by component",
                "$\\vec v_C = \\left[(m_P + m_C)\\vec v_f - m_P\\vec v_P\\right]/m_C$"])


def gen_stick_reverse(rng):
    return make_stick_reverse(draw_reverse(rng))


ARCHETYPES = [
    Archetype("col.stick2d", "COL", "Truck and car stick together: velocity of the CM (vector)", gen_stick2d),
    Archetype("col.stick_reverse", "COL", "Puck and clay stick: initial velocity of the clay from the final CM velocity", gen_stick_reverse, "reverse", 2),
]

DIFFICULTY = {"col.stick2d": 1.6, "col.stick_reverse": 2.1}
