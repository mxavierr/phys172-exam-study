"""Slot NWT: contact forces between blocks (practice-final problem 10 and its published tweaks).

PF10: three blocks pushed together on a frictionless table; F acts on the left block; the force block 2 exerts on block 3
is m3 a with a = F / (m1 + m2 + m3).
  nwt.blocks        lever 0  the practice-final problem with new numbers
  nwt.blocks_friction lever 5  final P10 tweak: friction between the surface and each block
  nwt.rope_chain    lever 1  final P10 tweak: moving vertically (boxes in a chain of ropes pulled up by F; F22 #5, F25 #3)
Every archetype has a module-level make_*(spec) builder (tests/test_anchors_easyA.py builds the exam numbers).
The independent solver is tests/solver_nwt.py (explicit Newton's-law equations solved with SymPy).
"""
from __future__ import annotations

import random
import zlib

from .base import Archetype, Option, Question, Retry, build, fmt_num, lever_name, opt, right, vecq

SRC_PF = "Practice Final 10"
SRC_ROPE = "Practice Final 10 (final tweak: moving vertically; seen on F22 #5, F25 #3)"


def _mix(sp_: dict, must: list[Option], pool: list[Option]) -> list[Option]:
    """Printed / always-shown named mistakes first, then the extra mistakes in an order fixed by the spec (crc32)."""
    rr = random.Random(zlib.crc32(repr(sorted((k, str(v)) for k, v in sp_.items())).encode()))
    pool = list(pool)
    rr.shuffle(pool)
    return must + pool


def _vx(x: float) -> tuple:
    return (float(x), 0.0, 0.0)


def _vtxt(x: float, unit: str = "N") -> str:
    return vecq(_vx(x), unit)


def _vopt(x: float, why: str, trap: str) -> Option:
    return opt(_vx(x), why, trap, text=_vtxt(x))


def _masses(m: list) -> str:
    return ", ".join(f"$m_{i + 1} = {m[i]:g}\\ \\mathrm{{kg}}$" for i in range(len(m)))


# ------------------------------------------------------------------ PF10: three blocks (lever 0)
def draw_blocks(rng: random.Random) -> dict:
    m = [float(rng.randrange(3, 11)) for _ in range(3)]
    if len(set(m)) < 3:
        raise Retry
    return {"m": m, "F": float(rng.randrange(2, 9) * 50)}          # 100 .. 400 N


def make_blocks(sp_: dict) -> Question:
    m1, m2, m3 = sp_["m"]
    F = sp_["F"]
    M = m1 + m2 + m3
    a = F / M
    key = m3 * a
    cands = _mix(sp_, [
        _vopt((m2 + m3) * a, "Gave the force of block 1 on block 2, which carries the mass of both blocks 2 and 3", "pair12"),
        _vopt(m1 * a, "Used the mass of block 1 only, the net force on block 1", "m1_a"),
        _vopt(F / 3, "Split the push equally among the three blocks, ignoring the masses", "equal_split"),
    ], [
        _vopt(m2 * a, "Used the mass of block 2 only, the net force on block 2", "m2_a"),
        _vopt(m3 * F / (m1 + m2), "Left block 3 out of the total mass when finding the acceleration", "excl3"),
        _vopt(F, "Used the whole applied force as the force on block 3", "all_F"),
        _vopt(-key, "Gave the force block 3 exerts on block 2: the direction is reversed", "neg"),
    ])
    stem = ("Three blocks, initially at rest, sit in contact in a row on a frictionless horizontal table, in the order "
            f"block 1 (left), block 2, block 3 (right). The blocks have masses {_masses([m1, m2, m3])}. "
            f"You exert a horizontal force $\\vec F = {vecq(_vx(F), 'N')[1:-1]}$ on the block on the left (block 1). "
            "What is the force that block 2 exerts on block 3? Select the closest answer.")
    given = [_masses([m1, m2, m3]), f"$\\vec F = {vecq(_vx(F), 'N')[1:-1]}$ on block 1 (left)",
             "frictionless table, blocks touching in the order 1, 2, 3"]
    return Question(
        archetype="nwt.blocks", topic="NWT", stem=stem, given=given, find="force of block 2 on block 3",
        options=build(right(_vx(key), text=_vtxt(key)), cands),
        worked=(f"$a = \\dfrac{{\\G{{F}}}}{{m_1+m_2+m_3}} = \\dfrac{{{F:g}}}{{{M:g}}} = {fmt_num(a)}\\ \\mathrm{{m/s^2}}$; "
                f"$\\F{{\\vec F_{{2\\to3}}}} = m_3 a\\,\\hat x = \\C{{{_vtxt(key)[1:-1]}}}$"),
        answer=_vx(key), meta={"spec": dict(sp_)}, source=SRC_PF,
        method=["All three blocks move together: same acceleration, $a = F_{\\text{net}}/m_{\\text{total}}$ for the whole stack",
                "Now take block 3 alone: the only horizontal force on it is the push of block 2",
                "$\\vec F_{\\text{net},3} = m_3\\vec a$, so $\\vec F_{2\\to3} = m_3\\,\\vec a$"])


def gen_blocks(rng):
    return make_blocks(draw_blocks(rng))


# ------------------------------------------------------------------ vertical chain of ropes (lever 1)
def draw_rope(rng: random.Random) -> dict:
    M = [float(rng.choice([4, 5, 6, 7, 8, 10, 12, 14])) for _ in range(3)]
    tot = sum(M)
    g = 10.0
    F = float(round(tot * g * (1 + rng.randrange(8, 36) / 100) / 10) * 10)       # 8 .. 35 % above the weight
    return {"M": M, "F": F, "g": g}


def _pair_text(t1: float, t2: float) -> str:
    return f"$T_1 = {fmt_num(t1)}\\ \\mathrm{{N}},\\ T_2 = {fmt_num(t2)}\\ \\mathrm{{N}}$"


def _popt(t1: float, t2: float, why: str, trap: str) -> Option:
    return opt((t1, t2), why, trap, text=_pair_text(t1, t2))


def _pair_build(correct: Option, cands: list[Option]) -> list[Option]:
    out = [correct]
    for c in cands:
        t = c.value
        if any(c.text == o.text or all(abs(t[i] - o.value[i]) <= 0.02 * max(abs(t[i]), abs(o.value[i])) for i in (0, 1)) for o in out):
            continue
        if min(t) <= 0:
            continue
        out.append(c)
        if len(out) == 5:
            return out
    raise Retry


def make_rope_chain(sp_: dict, full: bool = True) -> Question:
    """full=True always shows the mistakes printed on F22 #5 and F25 #3; the generator draws four of five named mistakes."""
    M1, M2, M3 = sp_["M"]
    F, g = sp_["F"], sp_["g"]
    tot = M1 + M2 + M3
    a = (F - tot * g) / tot
    if a <= 0.05 * g:
        raise Retry
    t2 = M3 * (g + a)
    t1 = (M2 + M3) * (g + a)
    a2 = F / tot
    printed = [
        _popt((M2 + M3) * a, M3 * a, "Left gravity out of both tensions: used only the mass times the acceleration", "ma_only"),
        _popt(t1, t1, "Gave both ropes the same tension, as if one rope carried all the load", "equal"),
        _popt(F / 2, F / 2, "Split the pull equally between the two ropes", "F_split"),
        _popt((M2 + M3) * g, M3 * g, "Treated the boxes as hanging at rest: tensions equal the weights below, ignoring the acceleration", "static"),
    ]
    extra = [_popt((M2 + M3) * (g + a2), M3 * (g + a2), "Found the acceleration from F alone, forgetting the weight of the boxes", "a_no_weight")]
    cands = _mix(sp_, printed, extra) if full else _mix(sp_, [printed[3]], printed[:3] + extra)
    stem = (f"The figure shows a system of three boxes of masses $M_1 = {M1:g}\\ \\mathrm{{kg}}$, $M_2 = {M2:g}\\ \\mathrm{{kg}}$, and "
            f"$M_3 = {M3:g}\\ \\mathrm{{kg}}$, connected by ropes of negligible mass: box 1 is on top, box 2 hangs from box 1 by rope 1 "
            f"(tension $T_1$), and box 3 hangs from box 2 by rope 2 (tension $T_2$). You are pulling straight up on the top box with a force of "
            f"magnitude $F = {F:g}\\ \\mathrm{{N}}$. Magnitude of acceleration due to gravity is $g = {g:g}\\ \\mathrm{{m/s^2}}$. "
            "What is the magnitude of the tension force in each rope, $T_1$ and $T_2$ respectively? Select the closest answer.")
    given = [f"$M_1 = {M1:g}\\ \\mathrm{{kg}}$ (top), $M_2 = {M2:g}\\ \\mathrm{{kg}}$, $M_3 = {M3:g}\\ \\mathrm{{kg}}$ (bottom)",
             f"$F = {F:g}\\ \\mathrm{{N}}$ straight up on box 1", f"$g = {g:g}\\ \\mathrm{{m/s^2}}$"]
    return Question(
        archetype="nwt.rope_chain", topic="NWT", stem=stem, given=given, find="$T_1$ and $T_2$",
        options=_pair_build(right((t1, t2), text=_pair_text(t1, t2)), cands),
        worked=(f"$a = \\dfrac{{\\G{{F}} - (M_1+M_2+M_3)\\G{{g}}}}{{M_1+M_2+M_3}} = {fmt_num(a)}\\ \\mathrm{{m/s^2}}$ (up); "
                f"box 3: $T_2 - M_3 g = M_3 a \\Rightarrow T_2 = M_3(g+a) = {fmt_num(t2)}\\ \\mathrm{{N}}$; "
                f"boxes 2 and 3: $T_1 = (M_2+M_3)(g+a) = {fmt_num(t1)}\\ \\mathrm{{N}}$ "
                f"$\\Rightarrow \\C{{{_pair_text(t1, t2)[1:-1]}}}$"),
        answer=(t1, t2), meta={"spec": dict(sp_)}, source=SRC_ROPE,
        twist=f"{lever_name(1)}: boxes hang in a vertical chain of ropes and gravity matters, instead of blocks pushed along a table.",
        method=["All three boxes accelerate together: $F_{\\text{net}} = F - (M_1+M_2+M_3)g = (M_1+M_2+M_3)a$",
                "Each rope holds everything below it: box 3 for $T_2$, boxes 2 and 3 together for $T_1$",
                "$T - m_{\\text{below}}\\,g = m_{\\text{below}}\\,a$, so $T = m_{\\text{below}}(g + a)$"])


def gen_rope_chain(rng):
    return make_rope_chain(draw_rope(rng), full=False)


# ------------------------------------------------------------------ final P10 tweak: friction under each block (lever 5)
SRC_FRIC = "Practice Final 10 (final tweak: friction between the surface and each block)"


def draw_blocks_friction(rng: random.Random) -> dict:
    m = [float(rng.randrange(3, 11)) for _ in range(3)]
    if len(set(m)) < 3:
        raise Retry
    same = rng.random() < 0.4
    mu = [rng.randrange(10, 41, 5) / 100] * 3 if same else [rng.randrange(10, 41, 5) / 100 for _ in range(3)]
    if not same and len(set(mu)) < 2:
        raise Retry
    return {"m": m, "mu": mu, "F": float(rng.randrange(4, 11) * 50), "ask": rng.choice(["23", "23", "12"]), "g": 10.0}


def make_blocks_friction(sp_: dict) -> Question:
    m, mu, F, g, ask = sp_["m"], sp_["mu"], sp_["F"], sp_["g"], sp_["ask"]
    M = sum(m)
    fr = [mu[i] * m[i] * g for i in range(3)]
    a = (F - sum(fr)) / M
    if a < 0.5:
        raise Retry
    a0 = F / M
    if ask == "23":
        key = m[2] * a + fr[2]
        cands = [
            _vopt(m[2] * a, "Forgot the friction on block 3: block 2 has to push against it as well as accelerate block 3", "no_fric3"),
            _vopt(m[2] * a + sum(fr), "Added the friction on all three blocks to the push on block 3", "all_fric"),
            _vopt((m[1] + m[2]) * a + fr[1] + fr[2], "Gave the force of block 1 on block 2 instead", "pair12"),
            _vopt(m[2] * a - fr[2], "Subtracted the friction on block 3 instead of adding it", "minus_fric"),
            _vopt(-key, "Gave the force block 3 exerts on block 2: the direction is reversed", "neg"),
            _vopt(F / 3, "Split the push equally among the three blocks, ignoring masses and friction", "equal_split"),
        ]
        if len(set(mu)) > 1:
            cands.insert(0, _vopt(m[2] * a0, "Ignored friction completely (frictionless answer)", "frictionless"))
        what, find = "block 2 exerts on block 3", "force of block 2 on block 3"
        worked = (f"$a = \\dfrac{{F - g(\\mu_1 m_1 + \\mu_2 m_2 + \\mu_3 m_3)}}{{m_1+m_2+m_3}} = \\dfrac{{{F:g} - {fmt_num(sum(fr))}}}{{{M:g}}} = {fmt_num(a)}\\ \\mathrm{{m/s^2}}$; "
                  f"block 3: $F_{{2\\to3}} - \\mu_3 m_3 g = m_3 a \\Rightarrow \\F{{\\vec F_{{2\\to3}}}} = \\C{{{_vtxt(key)[1:-1]}}}$")
        method = ["Whole row: $F - (f_1 + f_2 + f_3) = (m_1+m_2+m_3)\\,a$ with $f_i = \\mu_i m_i g$ (kinetic friction, opposite the motion)",
                  "Block 3 alone: block 2 pushes it forward and friction pulls back: $F_{2\\to3} - \\mu_3 m_3 g = m_3 a$"]
    else:
        key = (m[1] + m[2]) * a + fr[1] + fr[2]
        cands = [
            _vopt((m[1] + m[2]) * a, "Forgot the friction on blocks 2 and 3", "no_fric23"),
            _vopt(m[2] * a + fr[2], "Gave the force of block 2 on block 3 instead", "pair23"),
            _vopt((m[1] + m[2]) * a + fr[2], "Counted the friction on block 3 only", "fric3_only"),
            _vopt(F - fr[0], "Took the whole push minus the friction on block 1, forgetting block 1's own acceleration", "F_minus_f1"),
            _vopt(-key, "Gave the force block 2 exerts on block 1: the direction is reversed", "neg"),
            _vopt(m[1] * a + fr[1], "Used block 2 alone, leaving out block 3", "only2"),
        ]
        if len(set(mu)) > 1:
            cands.insert(0, _vopt((m[1] + m[2]) * a0, "Ignored friction completely (frictionless answer)", "frictionless"))
        what, find = "block 1 exerts on block 2", "force of block 1 on block 2"
        worked = (f"$a = \\dfrac{{F - g(\\mu_1 m_1 + \\mu_2 m_2 + \\mu_3 m_3)}}{{m_1+m_2+m_3}} = {fmt_num(a)}\\ \\mathrm{{m/s^2}}$; "
                  f"blocks 2 and 3 together: $F_{{1\\to2}} - (\\mu_2 m_2 + \\mu_3 m_3)g = (m_2+m_3)a \\Rightarrow \\F{{\\vec F_{{1\\to2}}}} = \\C{{{_vtxt(key)[1:-1]}}}$")
        method = ["Whole row: $F - (f_1 + f_2 + f_3) = (m_1+m_2+m_3)\\,a$ with $f_i = \\mu_i m_i g$",
                  "Blocks 2 and 3 as one system: block 1 pushes forward, friction on 2 and 3 pulls back"]
    if len(set(mu)) == 1:
        mu_txt = f"The coefficient of kinetic friction between the table and each block is $\\mu_k = {mu[0]:g}$."
        mu_given = f"$\\mu_k = {mu[0]:g}$ for every block"
    else:
        mu_txt = ("The coefficients of kinetic friction between the table and the blocks are "
                  f"$\\mu_1 = {mu[0]:g}$, $\\mu_2 = {mu[1]:g}$, $\\mu_3 = {mu[2]:g}$.")
        mu_given = f"$\\mu_1 = {mu[0]:g}$, $\\mu_2 = {mu[1]:g}$, $\\mu_3 = {mu[2]:g}$"
    stem = ("Three blocks sit in contact in a row on a horizontal table, in the order block 1 (left), block 2, block 3 (right). "
            f"The blocks have masses {_masses(m)}. {mu_txt} You exert a horizontal force $\\vec F = {vecq(_vx(F), 'N')[1:-1]}$ on block 1, "
            f"and the blocks slide to the right together. Magnitude of acceleration due to gravity is ${g:g}\\ \\mathrm{{m/s^2}}$. "
            f"What is the force that {what}? Select the closest answer.")
    given = [_masses(m), mu_given, f"$\\vec F = {vecq(_vx(F), 'N')[1:-1]}$ on block 1 (left)", f"$g = {g:g}\\ \\mathrm{{m/s^2}}$"]
    return Question(
        archetype="nwt.blocks_friction", topic="NWT", stem=stem, given=given, find=find,
        options=build(right(_vx(key), text=_vtxt(key)), _mix(sp_, [], cands)), worked=worked, answer=_vx(key),
        meta={"spec": dict(sp_)}, source=SRC_FRIC, method=method,
        twist=f"{lever_name(5)}: the table has friction, so each block feels a kinetic friction force $\\mu_k m g$ opposite the motion.")


def gen_blocks_friction(rng):
    return make_blocks_friction(draw_blocks_friction(rng))


ARCHETYPES = [
    Archetype("nwt.blocks", "NWT", "Three blocks pushed together: force of block 2 on block 3", gen_blocks),
    Archetype("nwt.blocks_friction", "NWT", "Three blocks pushed together with friction under each block: contact force", gen_blocks_friction,
              "friction", 5),
    Archetype("nwt.rope_chain", "NWT", "Boxes in a vertical chain of ropes pulled up: tensions", gen_rope_chain, "ropes", 1),
]

DIFFICULTY = {"nwt.blocks": 1.5, "nwt.rope_chain": 2.4, "nwt.blocks_friction": 2.4}
