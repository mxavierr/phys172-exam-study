"""Slot EXT: point-particle vs real system (practice-final problems 13-14 and tweaks).

Pushed Jello on frictionless ice: the hand's point of application moves d, the center of mass only dr_CM < d.
  point-particle system:  DeltaK_trans = F dr_CM          (the work that changes K_trans)
  real system:            W_surr = F d = DeltaK_trans + DeltaE_int
Every archetype has a module-level make_*(spec) builder, so a test can build the question from given numbers
(tests/test_anchors.py reproduces the practice-final key). The generators only draw a spec and call make_*.
The independent solver is tests/solver_ext.py; it re-derives each answer and trap by another route.
"""
from __future__ import annotations

import math
import random
import zlib

import sympy as sp

from . import constants
from .base import Archetype, Option, Question, Retry, build, fmt_num, lever_name, opt, qty, right

SRC_PF = "Practice Final 13-14"
SRC_DROP = "Practice Final 13-14 (tweak seen on F22 #13-14, S22 #1-2, S23 #22-23)"
E_TRANS = r"\Delta K_{\text{trans}}"
E_INT = r"\Delta E_{\text{int}}"


def _d2(x: float) -> str:
    return f"{x:.2f}"


def _mix(sp_: dict, must: list[Option], pool: list[Option]) -> list[Option]:
    """Candidate order: the practice-final distractors (`must`) first, then the extra named mistakes in an order fixed by the
    spec (crc32, so it is the same on every run). The key's position among the numeric options then varies from seed to seed."""
    rr = random.Random(zlib.crc32(repr(sorted(sp_.items())).encode()))
    pool = list(pool)
    rr.shuffle(pool)
    return must + pool


# ------------------------------------------------------------------ pushed Jello (lever 0)
def draw_push(rng: random.Random) -> dict:
    F = round(rng.randrange(4, 21) * 0.05, 2)                 # 0.20 .. 1.00 N
    d_cm = rng.randrange(6, 21)                               # 6 .. 20 cm
    dr_cm = rng.randrange(math.ceil(0.4 * d_cm), d_cm)        # CM moves 40% .. (d - 1 cm)
    return {"F": F, "d": round(d_cm / 100, 2), "dr": round(dr_cm / 100, 2)}


def _push_front(sp: dict, ask: str) -> tuple[str, list[str], str]:
    F, d, dr = sp["F"], sp["d"], sp["dr"]
    stem = (f"You push a piece of Jello across a horizontal, frictionless slab of ice with a constant horizontal force $F = {_d2(F)}\\ \\mathrm{{N}}$. "
            "Assume no thermal energy crosses the system boundary. "
            f"The side of the Jello where you push moves a distance $d = {_d2(d)}\\ \\mathrm{{m}}$, but the Jello compresses, "
            f"so its center of mass moves only $\\Delta r_{{\\text{{CM}}}} = {_d2(dr)}\\ \\mathrm{{m}}$. ")
    given = [f"$F = {_d2(F)}\\ \\mathrm{{N}}$ (constant, horizontal)", f"$d = {_d2(d)}\\ \\mathrm{{m}}$ (point of application)",
             f"$\\Delta r_{{\\text{{CM}}}} = {_d2(dr)}\\ \\mathrm{{m}}$", "frictionless ice, no thermal transfer"]
    return stem, given, ask


def make_jello_k(sp: dict) -> Question:
    F, d, dr = sp["F"], sp["d"], sp["dr"]
    if not (0 < dr < d):
        raise Retry
    key = F * dr
    cands = _mix(sp, [
        opt(F * d, "Used the distance the hand moved (d) instead of the center-of-mass displacement", "d_for_dr", unit="J"),
        opt(F * (d - dr), "Gave the change in internal energy instead of the translational kinetic energy", "eint_as_k", unit="J"),
        opt(F * (d + dr), "Added the work and the center-of-mass term, F(d + Δr_CM)", "sum", unit="J"),
    ], [
        opt(0.5 * F * d, "Took half of F d, as if the force ramped up like a spring", "half_d", unit="J"),
        opt(F * (d - dr) / 2, "Halved the difference of the two displacements", "half_diff", unit="J"),
        opt(F * (d + dr) / 2, "Averaged the hand's and the center of mass's displacements", "avg_disp", unit="J"),
        opt(0.5 * F * dr, "Took half of F Δr_CM, as if the force ramped up like a spring", "half_k", unit="J"),
    ])
    stem, given, _ = _push_front(sp, "")
    stem += f"What is the change in translational kinetic energy, ${E_TRANS}$, of the Jello?"
    return Question(
        archetype="ext.jello_k", topic="EXT", stem=stem, given=given, find=f"${E_TRANS}$",
        options=build(right(key, unit="J"), cands),
        worked=(f"$\\F{{{E_TRANS}}} = \\G{{F}}\\,\\G{{\\Delta r_{{\\text{{CM}}}}}} = \\G{{{_d2(F)}}}\\times\\G{{{_d2(dr)}}} "
                f"= \\C{{{qty(key, 'J')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp)}, source=SRC_PF,
        method=["Point-particle system: only the net force and the CM displacement matter",
                f"${E_TRANS} = F_{{\\text{{net}}}}\\,\\Delta r_{{\\text{{CM}}}}$, not the displacement of the hand",
                "Frictionless ice: the push is the net horizontal force"])


def make_jello_eint(sp: dict) -> Question:
    F, d, dr = sp["F"], sp["d"], sp["dr"]
    if not (0 < dr < d):
        raise Retry
    key = F * d - F * dr
    cands = _mix(sp, [
        opt(F * d, "Used the total work F d and forgot to subtract the translational kinetic energy", "w_total", unit="J"),
        opt(F * dr, "Gave the translational kinetic energy as the change in internal energy", "k_as_eint", unit="J"),
        opt(F * (d + dr), "Added instead of subtracted: F(d + Δr_CM)", "sum", unit="J"),
    ], [
        opt(0.5 * F * d, "Took half of the total work", "half_w", unit="J"),
        opt(-key, "Subtracted in the wrong order: ΔK_trans - W_surr", "order", unit="J"),
        opt(0.5 * key, "Halved the result, as if the internal energy were split between the Jello and the hand", "half_eint", unit="J"),
        opt(F * dr / 2, "Took half of the translational kinetic energy", "half_k", unit="J"),
    ])
    stem, given, _ = _push_front(sp, "")
    stem += f"Taking the Jello as the system, what is the change in internal energy, ${E_INT}$?"
    return Question(
        archetype="ext.jello_eint", topic="EXT", stem=stem, given=given, find=f"${E_INT}$",
        options=build(right(key, unit="J"), cands),
        worked=(f"$\\F{{{E_INT}}} = \\G{{F}}\\,\\G{{d}} - \\G{{F}}\\,\\G{{\\Delta r_{{\\text{{CM}}}}}} = "
                f"\\G{{{fmt_num(F * d)}}} - \\G{{{fmt_num(F * dr)}}} = \\C{{{qty(key, 'J')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp)}, source=SRC_PF,
        method=[f"Real system: $W_{{\\text{{surr}}}} = F\\,d$, done at the point of application",
                f"Energy principle: $W_{{\\text{{surr}}}} = {E_TRANS} + {E_INT}$",
                f"${E_TRANS} = F\\,\\Delta r_{{\\text{{CM}}}}$ from the point-particle system, so ${E_INT} = F d - F\\Delta r_{{\\text{{CM}}}}$"])


def gen_jello_k(rng: random.Random) -> Question:
    return make_jello_k(draw_push(rng))


def gen_jello_eint(rng: random.Random) -> Question:
    return make_jello_eint(draw_push(rng))


# ------------------------------------------------------------------ dropped Jello (lever 5)
def draw_drop(rng: random.Random) -> dict:
    M = round(rng.randrange(2, 13) * 0.05, 2)                  # 0.10 .. 0.60 kg
    h_cm = rng.randrange(15, 31)                               # release height of the CM, cm
    b_cm = rng.randrange(1, 4)                                 # final CM height, cm
    d_cm = rng.randrange(max(5, h_cm // 2), h_cm - b_cm - 1)   # CM fall before contact; CM is still > b above the table
    return {"M": M, "h": round(h_cm / 100, 2), "d": round(d_cm / 100, 2), "b": round(b_cm / 100, 2),
            "g": constants.G_FIELD, "ask": rng.choice(["K", "Eint"])}


def make_jello_drop(sp: dict) -> Question:
    M, h, d, b, g, ask = sp["M"], sp["h"], sp["d"], sp["b"], sp["g"], sp["ask"]
    if not (0 < b and d < h and h - d > b):
        raise Retry
    mg = M * g
    stem = (f"You hold a piece of compressible Jello of mass $M = {_d2(M)}\\ \\mathrm{{kg}}$ with its center of mass "
            f"$h = {_d2(h)}\\ \\mathrm{{m}}$ above a table top, and let go. Just before it reaches the table its center of mass "
            f"has fallen $d = {_d2(d)}\\ \\mathrm{{m}}$. After it lands the Jello comes to rest with its center of mass at height "
            f"$b = {_d2(b)}\\ \\mathrm{{m}}$ above the table. Use $g = {g:g}\\ \\mathrm{{m/s^2}}$. ")
    given = [f"$M = {_d2(M)}\\ \\mathrm{{kg}}$", f"$h = {_d2(h)}\\ \\mathrm{{m}}$ (start, CM above table)",
             f"$d = {_d2(d)}\\ \\mathrm{{m}}$ (CM fall before contact)", f"$b = {_d2(b)}\\ \\mathrm{{m}}$ (end, CM above table)",
             f"$g = {g:g}\\ \\mathrm{{m/s^2}}$"]
    if ask == "K":
        key = mg * d
        cands = [
            opt(mg * h, "Used the full release height h instead of the distance fallen d", "h_for_d", unit="J"),
            opt(mg * (h - b), "Gave the change in internal energy (from release to rest) instead of K just before impact", "eint_as_k", unit="J"),
            opt(mg * (h - d), "Used the height still left at contact, h - d, instead of the distance fallen", "h_minus_d", unit="J"),
            opt(mg * b, "Used the final CM height b as if it were the distance fallen", "b_only", unit="J"),
            opt(0.5 * mg * d, "Took half of M g d, as if it were a spring", "half", unit="J"),
        ]
        stem += f"What is ${E_TRANS}$ of the Jello from release to just before it touches the table?"
        find = f"${E_TRANS}$ (release to just before impact)"
        worked = (f"$\\F{{{E_TRANS}}} = \\G{{M}}\\,\\G{{g}}\\,\\G{{d}} = {_d2(M)}\\times{g:g}\\times{_d2(d)} "
                  f"= \\C{{{qty(key, 'J')[1:-1]}}}$")
        method = ["Before contact only gravity acts on the Jello, over the CM fall d",
                  f"Energy principle: ${E_TRANS} = M g d$",
                  "Use d (distance fallen), not h or the height left"]
        arch = "ext.jello_drop"
    else:
        key = mg * (h - b)
        cands = [
            opt(mg * d, "Gave K just before impact instead of the change in internal energy", "k_as_eint", unit="J"),
            opt(mg * h, "Measured the fall from h only and forgot that the CM ends at height b", "h_full", unit="J"),
            opt(mg * b, "Used the final CM height b as the energy change", "b_only", unit="J"),
            opt(mg * (h - d), "Used h - d, the height at the instant of contact, instead of h - b", "h_minus_d", unit="J"),
            opt(-key, "Wrong sign: the internal energy of the Jello goes up, it does not go down", "sign", unit="J"),
        ]
        stem += f"What is ${E_INT}$ of the Jello from release until it is at rest on the table?"
        find = f"${E_INT}$ (release to rest)"
        worked = (f"$\\F{{{E_INT}}} = \\G{{M}}\\,\\G{{g}}\\,(\\G{{h}} - \\G{{b}}) = {_d2(M)}\\times{g:g}\\times({_d2(h)} - {_d2(b)}) "
                  f"= \\C{{{qty(key, 'J')[1:-1]}}}$")
        method = [f"Real system, start and end at rest: ${E_TRANS} = 0$, and the table does no work (contact point is at rest)",
                  f"$0 = \\Delta U_g + {E_INT}$ with $\\Delta U_g = -M g\\,(h - b)$",
                  "The CM drops from h to b: all the lost gravitational energy becomes internal energy"]
        arch = "ext.jello_drop"
    return Question(
        archetype=arch, topic="EXT", stem=stem, given=given, find=find,
        options=build(right(key, unit="J"), cands),
        worked=worked, answer=key, meta={"spec": dict(sp)}, source=SRC_DROP,
        twist=(f"{lever_name(5)}: the Jello is dropped onto a table instead of pushed, so gravity supplies the energy "
               "and the table's force does no work (its contact point is at rest)."),
        method=method)


def gen_jello_drop(rng: random.Random) -> Question:
    return make_jello_drop(draw_drop(rng))


# ================================================================== two masses and a spring (PF 15-16)
def _clean(x: float, nd: int = 2) -> float:
    return round(x + 0.0, nd)


def draw_twomass(rng: random.Random) -> dict:
    F = rng.randrange(2, 9) * 50.0                          # 100 .. 400 N
    gap = rng.randrange(10, 41) * 0.05                      # initial separation 0.5 .. 2.0 m
    xl_i = 0.0
    dl = rng.randrange(2, 17) * 0.05                        # left mass moves 0.10 .. 0.80 m
    dr = dl + rng.randrange(8, 41) * 0.05                   # right mass moves further (spring stretches)
    return {"F": F, "xl_i": xl_i, "xl_f": _clean(xl_i + dl), "xr_i": _clean(xl_i + gap), "xr_f": _clean(xl_i + gap + dr)}


def _twomass_front(sp_: dict) -> tuple[str, list[str], float, float, float]:
    F, xl_i, xl_f, xr_i, xr_f = (sp_[k] for k in ("F", "xl_i", "xl_f", "xr_i", "xr_f"))
    dl, dr = xl_f - xl_i, xr_f - xr_i
    if not (0 < dl < dr):
        raise Retry
    stem = ("Two identical blocks sit at rest on a horizontal, frictionless surface, joined by a spring that starts out "
            f"unstretched. The left block is at $x = {_d2(xl_i)}\\ \\mathrm{{m}}$ and the right block at "
            f"$x = {_d2(xr_i)}\\ \\mathrm{{m}}$. You pull the right block with a constant horizontal force of magnitude "
            f"$F = {F:g}\\ \\mathrm{{N}}$ along $+x$. At a later moment the left block is at $x = {_d2(xl_f)}\\ \\mathrm{{m}}$ and the "
            f"right block is at $x = {_d2(xr_f)}\\ \\mathrm{{m}}$. The system is both blocks and the spring. ")
    given = [f"$F = {F:g}\\ \\mathrm{{N}}$ on the right block only", "identical blocks, frictionless surface",
             f"left block: ${_d2(xl_i)} \\to {_d2(xl_f)}\\ \\mathrm{{m}}$", f"right block: ${_d2(xr_i)} \\to {_d2(xr_f)}\\ \\mathrm{{m}}$"]
    return stem, given, dl, dr, F


def make_twomass_k(sp_: dict) -> Question:
    stem, given, dl, dr, F = _twomass_front(sp_)
    dcm = (dl + dr) / 2
    key = F * dcm
    w = F * dr
    cands = _mix(sp_, [
        opt(w, "Used the displacement of the pulled block (the point of application) instead of the center-of-mass displacement", "pulled_dx", unit="J"),
        opt(w - key, "Gave the change in internal energy (spring energy) instead of the translational kinetic energy", "eint_as_k", unit="J"),
        opt(w + key, "Added the work and the translational kinetic energy, W + ΔK_trans", "sum", unit="J"),
    ], [
        opt(F * dl, "Used the displacement of the block you are not pulling", "left_dx", unit="J"),
        opt(0.5 * w, "Took half the work at the hand, as if the force ramped up like a spring", "half_w", unit="J"),
        opt(0.5 * key, "Took half of F Δr_CM, as if the force ramped up like a spring", "half_cm", unit="J"),
        opt(F * sp_["xr_f"], "Used the final position of the pulled block instead of the center-of-mass displacement", "pos", unit="J"),
        opt(F * (sp_["xr_f"] - sp_["xl_i"]), "Used the final distance between the blocks' ends instead of the center-of-mass displacement", "pos_sep", unit="J"),
        opt(2 * w, "Doubled the work at the hand (the spring is not a second force)", "w_dbl", unit="J"),
    ])
    stem += f"What is the change in translational kinetic energy, ${E_TRANS}$, of the system?"
    return Question(
        archetype="ext.twomass_k", topic="EXT", stem=stem, given=given, find=f"${E_TRANS}$",
        options=build(right(key, unit="J"), cands),
        worked=(f"$\\Delta r_{{\\text{{CM}}}} = \\tfrac12(\\G{{{_d2(dl)}}} + \\G{{{_d2(dr)}}}) = {_d2(dcm)}\\ \\mathrm{{m}}$, so "
                f"$\\F{{{E_TRANS}}} = \\G{{{F:g}}}\\times {_d2(dcm)} = \\C{{{qty(key, 'J')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source="Practice Final 15",
        method=["Point-particle system: only the net external force and the CM displacement matter (the spring is internal)",
                "Identical blocks: the CM sits midway, so $\\Delta r_{\\text{CM}}$ is the average of the two displacements",
                f"${E_TRANS} = F\\,\\Delta r_{{\\text{{CM}}}}$, not $F$ times the displacement of the pulled block"])


def make_twomass_eint(sp_: dict) -> Question:
    stem, given, dl, dr, F = _twomass_front(sp_)
    dcm = (dl + dr) / 2
    w = F * dr
    key = w - F * dcm
    cands = _mix(sp_, [
        opt(w, "Used the total work F Δx at the hand and forgot to subtract the translational kinetic energy", "w_total", unit="J"),
        opt(F * dcm, "Gave the translational kinetic energy as the change in internal energy", "k_as_eint", unit="J"),
        opt(w + F * dcm, "Added instead of subtracted: W + ΔK_trans", "sum", unit="J"),
    ], [
        opt(0.5 * w, "Took half of the work at the hand", "half_w", unit="J"),
        opt(0.5 * F * dcm, "Took half of the translational kinetic energy", "half_k", unit="J"),
        opt(0.5 * key, "Halved the result, as if the internal energy were shared between the two blocks", "half_eint", unit="J"),
        opt(F * dl, "Used the displacement of the block you are not pulling as the energy", "left_dx", unit="J"),
        opt(F * sp_["xr_f"], "Used the final position of the pulled block instead of its displacement for the work", "pos", unit="J"),
        opt(2 * w, "Doubled the work at the hand (the spring is not a second force)", "w_dbl", unit="J"),
    ])
    stem += f"What is the change in internal energy, ${E_INT}$, of the system?"
    return Question(
        archetype="ext.twomass_eint", topic="EXT", stem=stem, given=given, find=f"${E_INT}$",
        options=build(right(key, unit="J"), cands),
        worked=(f"$W_{{\\text{{surr}}}} = \\G{{{F:g}}}\\times\\G{{{_d2(dr)}}} = {fmt_num(w)}\\ \\mathrm{{J}}$ and "
                f"${E_TRANS} = \\G{{{F:g}}}\\times\\G{{{_d2(dcm)}}} = {fmt_num(F * dcm)}\\ \\mathrm{{J}}$, so "
                f"$\\F{{{E_INT}}} = {fmt_num(w)} - {fmt_num(F * dcm)} = \\C{{{qty(key, 'J')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source="Practice Final 16",
        method=["Real system: the force acts at the right block, which moves $\\Delta x_{\\text{pulled}}$, so $W_{\\text{surr}} = F\\,\\Delta x_{\\text{pulled}}$",
                f"Point-particle system: ${E_TRANS} = F\\,\\Delta r_{{\\text{{CM}}}}$ with the average displacement",
                f"$W_{{\\text{{surr}}}} = {E_TRANS} + {E_INT}$; the stretched spring is part of ${E_INT}$ (no rotation, no thermal here)"])


def gen_twomass_k(rng):
    return make_twomass_k(draw_twomass(rng))


def gen_twomass_eint(rng):
    return make_twomass_eint(draw_twomass(rng))


# ------------------------------------------------------------------ final P15-16 tweak: the two blocks are pulled up vertically (lever 5)
SRC_VERT2 = "Practice Final 15-16 (final tweak: the blocks are pulled up and move vertically as the spring stretches)"


def draw_twomass_vertical(rng: random.Random) -> dict:
    m = float(rng.randrange(2, 7))
    F = float(rng.randrange(3, 11) * 50)
    if F < 2.6 * m * 10:
        raise Retry
    gap = rng.randrange(6, 21) * 0.05
    db = rng.randrange(2, 13) * 0.05
    dt_ = db + rng.randrange(4, 21) * 0.05
    return {"m": m, "F": F, "g": 10.0, "yb_i": 0.0, "yt_i": _clean(gap), "yb_f": _clean(db), "yt_f": _clean(gap + dt_), "ask": rng.choice(["k", "eint"])}


def make_twomass_vertical(sp_: dict) -> Question:
    m, F, g = sp_["m"], sp_["F"], sp_["g"]
    yb_i, yt_i, yb_f, yt_f = (sp_[k] for k in ("yb_i", "yt_i", "yb_f", "yt_f"))
    db, dtop = yb_f - yb_i, yt_f - yt_i
    if not (0 < db < dtop):
        raise Retry
    dcm = (db + dtop) / 2
    W = 2 * m * g
    dK = (F - W) * dcm
    dE = F * dtop - F * dcm
    stem = ("Two identical blocks, each of mass "
            f"$m = {m:g}\\ \\mathrm{{kg}}$, are joined by a vertical spring of negligible mass. Initially both blocks are held at rest with the spring unstretched, "
            f"the lower block at $y = {_d2(yb_i)}\\ \\mathrm{{m}}$ and the upper block at $y = {_d2(yt_i)}\\ \\mathrm{{m}}$. You let go and at the same instant start "
            f"pulling the upper block straight up with a constant force of magnitude $F = {F:g}\\ \\mathrm{{N}}$. At a later moment the lower block is at $y = {_d2(yb_f)}\\ \\mathrm{{m}}$ and the upper block is at "
            f"$y = {_d2(yt_f)}\\ \\mathrm{{m}}$. The system is both blocks and the spring; the Earth is in the surroundings. "
            f"The magnitude of the acceleration due to gravity is $g = {g:g}\\ \\mathrm{{m/s^2}}$. ")
    given = [f"$m = {m:g}\\ \\mathrm{{kg}}$ each, $g = {g:g}\\ \\mathrm{{m/s^2}}$", f"$F = {F:g}\\ \\mathrm{{N}}$ up, on the upper block only",
             f"lower block: ${_d2(yb_i)} \\to {_d2(yb_f)}\\ \\mathrm{{m}}$", f"upper block: ${_d2(yt_i)} \\to {_d2(yt_f)}\\ \\mathrm{{m}}$"]
    if sp_["ask"] == "k":
        key = dK
        cands = _mix(sp_, [
            opt(F * dcm, "Left out the work done by gravity on the two blocks", "no_grav", unit="J"),
            opt(F * dtop - W * dcm, "Used the displacement of the pulled block for the force's work", "pulled_dx", unit="J"),
        ], [
            opt((F - m * g) * dcm, "Counted the weight of only one block", "one_weight", unit="J"),
            opt(dE, "Gave the change in internal energy instead", "eint_as_k", unit="J"),
            opt((F + W) * dcm, "Added gravity's work instead of subtracting it", "grav_sign", unit="J"),
            opt(F * dtop - W * dtop, "Used the pulled block's displacement for both forces", "all_top", unit="J"),
        ])
        stem += f"What is the change in translational kinetic energy, ${E_TRANS}$, of the system?"
        find = f"${E_TRANS}$"
        worked = (f"$\\Delta y_{{\\text{{CM}}}} = \\tfrac12({_d2(db)} + {_d2(dtop)}) = {fmt_num(dcm)}\\ \\mathrm{{m}}$; "
                  f"$\\F{{{E_TRANS}}} = (F - 2mg)\\,\\Delta y_{{\\text{{CM}}}} = ({F:g} - {fmt_num(W)})({fmt_num(dcm)}) = \\C{{{qty(key, 'J')[1:-1]}}}$")
        method = ["Point-particle system: $\\Delta K_{\\text{trans}} = \\vec F_{\\text{net}}\\cdot\\Delta\\vec r_{\\text{CM}}$",
                  "The net external force is $F - 2mg$ (both weights act); the spring is internal",
                  "Identical blocks: $\\Delta y_{\\text{CM}}$ is the average of the two displacements"]
    else:
        key = dE
        cands = _mix(sp_, [
            opt(F * dtop - W * dcm, "Forgot to subtract the change in translational kinetic energy", "no_dK", unit="J"),
            opt(dK, "Gave the change in translational kinetic energy instead", "k_as_eint", unit="J"),
        ], [
            opt(F * dtop - W * dcm - F * dcm, "Subtracted F Δy_CM without the gravity part of ΔK_trans", "fdcm_only", unit="J"),
            opt(F * dtop, "Gave the force's work at the hand as the internal energy", "w_total", unit="J"),
            opt(dE - W * (dtop - dcm), "Subtracted gravity's work a second time using the upper block's displacement", "grav_twice", unit="J"),
            opt(F * dtop - W * dtop - dK, "Took gravity's work on the system from the upper block's displacement", "grav_top", unit="J"),
        ])
        stem += f"What is the change in internal energy, ${E_INT}$, of the system?"
        find = f"${E_INT}$"
        worked = (f"Real system: $W_{{\\text{{surr}}}} = F\\,\\Delta y_{{\\text{{top}}}} - 2mg\\,\\Delta y_{{\\text{{CM}}}} = {fmt_num(F * dtop - W * dcm)}\\ \\mathrm{{J}}$; "
                  f"point particle: ${E_TRANS} = (F - 2mg)\\Delta y_{{\\text{{CM}}}} = {fmt_num(dK)}\\ \\mathrm{{J}}$; "
                  f"$\\F{{{E_INT}}} = W_{{\\text{{surr}}}} - {E_TRANS} = \\C{{{qty(key, 'J')[1:-1]}}}$")
        method = ["Real system: $W_{\\text{surr}} = {E} + \\Delta K_{\\text{trans}}$, with $F$ acting through the upper block's displacement".replace("{E}", E_INT),
                  "Gravity acts on both blocks: its work on the system is $-2mg\\,\\Delta y_{\\text{CM}}$",
                  "Point-particle system gives $\\Delta K_{\\text{trans}} = (F - 2mg)\\Delta y_{\\text{CM}}$; subtract"]
    return Question(
        archetype="ext.twomass_vertical", topic="EXT", stem=stem, given=given, find=find,
        options=build(right(key, unit="J"), cands), worked=worked, answer=key, meta={"spec": dict(sp_)}, source=SRC_VERT2, method=method,
        twist=f"{lever_name(5)}: the blocks are pulled straight up, so the weights do work on the system as well as the pull.")


def gen_twomass_vertical(rng):
    return make_twomass_vertical(draw_twomass_vertical(rng))


# ================================================================== string and box (PF 18)
BOX_NAMES = [(f, d, w) for f in ("F", "T") for d in ("d", "s", "L", "ell") for w in ("w", "b", "x", "y")]


def _sy(name: str) -> sp.Symbol:
    return sp.Symbol(name, positive=True)


def draw_string_box(rng: random.Random) -> dict:
    f, d, w = rng.choice(BOX_NAMES)
    return {"F": f, "d": d, "w": w}


def _sopt(expr, why: str, trap: str) -> Option:
    return opt(expr, why, trap, text=f"${sp.latex(expr)}$")


def make_string_box(sp_: dict) -> Question:
    F, d, w = (_sy(sp_[k]) for k in ("F", "d", "w"))
    key = F * d
    cands = [
        _sopt(F * (d + w), "Used the total work and forgot to subtract the translational kinetic energy", "w_total"),
        _sopt(F * w, "Gave ΔK_trans as the change in internal energy", "k_as_eint"),
        _sopt(F * (d - w), "Sign error on the box's displacement: the string end moves by the sum, not the difference", "sign"),
        _sopt(F * (d + w) / 2, "Averaged the force as if it ramped up from zero", "half_w"),
        _sopt(F * (w - d), "Subtracted in the wrong order", "order"),
    ]
    fl, dl, wl = (sp.latex(x) for x in (F, d, w))
    stem = (f"A box of mass $M$ holds a coil of light string that passes through a tight hole in its side; friction at the hole makes it hard to "
            "pull the string out. The box starts at rest on a very slippery horizontal surface with a short length of string outside it. "
            f"You pull the string with a force of constant magnitude ${fl}$. A short time later you have drawn an additional length "
            f"${dl}$ of string out of the box, and the box has moved a distance ${wl}$. The string and box warm up because of the friction between them. "
            f"Take the box and string as the system. What is ${E_INT}$?")
    given = [f"constant pulling force ${fl}$", f"extra string drawn out of the box: ${dl}$", f"box displacement: ${wl}$", "slippery surface (no friction on the box)"]
    return Question(
        archetype="ext.string_box", topic="EXT", stem=stem, given=given, find=f"${E_INT}$ (symbolic)",
        options=build(Option(f"${sp.latex(key)}$", key, "correct", ""), cands),
        worked=(f"$W_{{\\text{{surr}}}} = \\G{{{fl}({dl} + {wl})}}$ (the string end moves ${dl} + {wl}$), ${E_TRANS} = \\G{{{fl}\\,{wl}}}$ (the CM moves ${wl}$), so "
                f"$\\F{{{E_INT}}} = {fl}({dl} + {wl}) - {fl}{wl} = \\C{{{sp.latex(key)}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source="Practice Final 18",
        method=[f"Real system: your hand is at the string's end, which moves ${dl} + {wl}$, so $W_{{\\text{{surr}}}} = {fl}({dl} + {wl})$",
                f"Point-particle system: only the box's CM moves, by ${wl}$, so ${E_TRANS} = {fl}\\,{wl}$",
                f"${E_INT} = W_{{\\text{{surr}}}} - {E_TRANS} = {fl}\\,{dl}$ (friction at the hole heats the box and string)"])


def gen_string_box(rng):
    return make_string_box(draw_string_box(rng))


# ------------------------------------------------------------------ box lifted by a string (lever 3)
def draw_string_lift(rng: random.Random) -> dict:
    M = rng.choice([0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5, 2.0])
    g = rng.choice([10.0, 10.0, 9.8])
    F = float(rng.randrange(10, 61, 5))
    h = rng.randrange(2, 9) * 0.05
    mode = rng.choice(["hand", "unwound"])
    # "hand": the hand's displacement d is given (d > h, since string also unwinds from the box)
    # "unwound": the extra string length d that has unwound from the box is given; the hand moves d + h
    d = _clean(h + rng.randrange(4, 25) * 0.05) if mode == "hand" else _clean(rng.randrange(4, 25) * 0.05)
    return {"M": M, "F": F, "d": d, "h": _clean(h), "g": g, "mode": mode}


def make_string_lift(sp_: dict) -> Question:
    M, F, d, h, g = (sp_[k] for k in ("M", "F", "d", "h", "g"))
    mode = sp_.get("mode", "hand")
    hand = d if mode == "hand" else d + h              # displacement of the point of application (your hand)
    if not (F > 1.5 * M * g and hand > h and d > h):
        raise Retry
    dK = (F - M * g) * h
    key = F * hand - dK - M * g * h
    if mode == "hand":
        cands = [
            opt(F * d, "Used the total work F d and forgot both ΔK_trans and the gravitational energy", "w_total", unit="J"),
            opt(F * h, "Used the lift height instead of the hand's displacement d for the work", "f_h", unit="J"),
            opt(M * g * d, "Used the weight M g instead of the pulling force F for the work at the hand", "weight", unit="J"),
            opt(F * d - dK, "Forgot the gravitational energy: Earth is in the system, so M g h comes out too", "no_mgh", unit="J"),
            opt(F * d - M * g * h, "Forgot to subtract the translational kinetic energy", "no_dk", unit="J"),
            opt(dK, "Gave ΔK_trans as the change in internal energy", "k_as_eint", unit="J"),
        ]
        motion = (f"At the moment the box has risen $h = {_d2(h)}\\ \\mathrm{{m}}$, your hand has moved a distance "
                  f"$d = {_d2(d)}\\ \\mathrm{{m}}$.")
        d_given = f"$d = {_d2(d)}\\ \\mathrm{{m}}$ (hand displacement)"
        w_line = "$W_{\\text{surr}} = F\\,d$ at your hand, which moves $d$"
    else:
        cands = [
            opt(F * hand, "Used the total work F(d + h) and forgot both ΔK_trans and the gravitational energy", "w_total", unit="J"),
            opt(F * (d - h), "Took the unwound length d as the hand's displacement, forgetting that the box rose too", "d_as_hand", unit="J"),
            opt(M * g * hand, "Used the weight M g instead of the pulling force F for the work at the hand", "weight", unit="J"),
            opt(F * hand - dK, "Forgot the gravitational energy: Earth is in the system, so M g h comes out too", "no_mgh", unit="J"),
            opt(F * hand - M * g * h, "Forgot to subtract the translational kinetic energy", "no_dk", unit="J"),
            opt(dK, "Gave ΔK_trans as the change in internal energy", "k_as_eint", unit="J"),
        ]
        motion = (f"At the moment the box has risen $h = {_d2(h)}\\ \\mathrm{{m}}$, an additional length "
                  f"$d = {_d2(d)}\\ \\mathrm{{m}}$ of string has unwound from the box.")
        d_given = f"$d = {_d2(d)}\\ \\mathrm{{m}}$ (extra string unwound)"
        w_line = "$W_{\\text{surr}} = F\\,(d + h)$: your hand moves the unwound length plus the box's rise"
    stem = (f"You lift a box of mass $M = {M:g}\\ \\mathrm{{kg}}$ from rest. The string runs out through a hole in the top of the box and "
            "unwinds from a coil inside it; you pull the free end straight up with a constant force "
            f"$F = {F:g}\\ \\mathrm{{N}}$. {motion} "
            f"The system is the box, the string and the Earth. Use $g = {g:g}\\ \\mathrm{{m/s^2}}$. "
            f"What is ${E_INT}$ of the system at that moment?")
    given = [f"$M = {M:g}\\ \\mathrm{{kg}}$", f"$F = {F:g}\\ \\mathrm{{N}}$ (constant, upward)", f"$h = {_d2(h)}\\ \\mathrm{{m}}$ (box rise)",
             d_given, f"$g = {g:g}\\ \\mathrm{{m/s^2}}$"]
    return Question(
        archetype="ext.string_lift", topic="EXT", stem=stem, given=given, find=f"${E_INT}$",
        options=build(right(key, unit="J"), cands),
        worked=(f"${E_TRANS} = (F - Mg)\\,h = {fmt_num(dK)}\\ \\mathrm{{J}}$; $\\Delta U_g = Mgh = {fmt_num(M * g * h)}\\ \\mathrm{{J}}$; "
                f"hand moves ${fmt_num(hand)}\\ \\mathrm{{m}}$; "
                f"$\\F{{{E_INT}}} = \\G{{F}}\\times{fmt_num(hand)} - {fmt_num(dK)} - {fmt_num(M * g * h)} = \\C{{{qty(key, 'J')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source="Practice Final 18 (tweak seen on S25 #8)",
        twist=f"{lever_name(3)}: the Earth is in the system (so $\\Delta U_g$ appears) and the box is lifted, with numbers given.",
        method=["Real system (box + string + Earth): " + w_line,
                f"Point-particle system: ${E_TRANS} = F_{{\\text{{net}}}}\\,h = (F - M g)\\,h$",
                f"$W_{{\\text{{surr}}}} = {E_TRANS} + \\Delta U_g + {E_INT}$ with $\\Delta U_g = M g h$"])


def gen_string_lift(rng):
    return make_string_lift(draw_string_lift(rng))


# ------------------------------------------------------------------ coiled chain (lever 1)
CHAIN_NAMES = [(f, L, d) for f in ("F", "T") for L in ("L", "ell", "h") for d in ("d", "s", "x")]


def draw_chain(rng: random.Random) -> dict:
    f, L, d = rng.choice(CHAIN_NAMES)
    return {"F": f, "L": L, "d": d}


def make_chain_pull(sp_: dict) -> Question:
    F, L, d = (_sy(sp_[k]) for k in ("F", "L", "d"))
    key = F * L / 2
    cands = [
        _sopt(F * d, "Forgot the kinetic energy of the chain's center of mass: that is the total work, not ΔE_int", "w_total"),
        _sopt(F * (d + L), "Added the chain length to the displacement instead of subtracting half of it", "plus_L"),
        _sopt(F * (d - L), f"Took the CM to be a full length {sp_['L'] if sp_['L'] != 'ell' else 'ℓ'} behind the hand, so the CM moved "
                           f"{sp_['d']} - {sp_['L'] if sp_['L'] != 'ell' else 'ℓ'}", "cm_L"),
        _sopt(F * (d - L / 2), "Gave ΔK_trans (the CM term) as the change in internal energy", "k_as_eint"),
        _sopt(sp.Integer(0), "Assumed all of F d becomes kinetic energy, so nothing is left for internal energy", "all_k"),
    ]
    fl, Ll, dl = (sp.latex(x) for x in (F, L, d))
    stem = (f"A chain of total mass $m$ and length ${Ll}$ lies in a tight coil on a low-friction table. You pull one end with a constant force of "
            f"magnitude ${fl}$; eventually the chain straightens out to its full length ${Ll}$, and you keep pulling until you have pulled your end of the chain "
            f"a total distance ${dl}$. Take the whole chain as the system. What is ${E_INT}$ of the chain?")
    given = [f"constant pulling force ${fl}$", f"chain length ${Ll}$", f"your end moves ${dl}$ in total", "low-friction table, chain starts as a tight coil at rest"]
    return Question(
        archetype="ext.chain_pull", topic="EXT", stem=stem, given=given, find=f"${E_INT}$ (symbolic)",
        options=build(Option(f"${sp.latex(key)}$", key, "correct", ""), cands),
        worked=(f"$W_{{\\text{{surr}}}} = \\G{{{fl}{dl}}}$; the CM starts at the coil and ends half a chain length behind your hand, so "
                f"$\\Delta r_{{\\text{{CM}}}} = {dl} - {Ll}/2$ and ${E_TRANS} = {fl}({dl} - {Ll}/2)$; "
                f"$\\F{{{E_INT}}} = {fl}{dl} - {fl}({dl} - {Ll}/2) = \\C{{{sp.latex(key)}}}$"),
        answer=key, meta={"spec": dict(sp_)},
        source="Practice Final 18 (tweak seen on S22 #24, S23 #27)",
        twist=f"{lever_name(1)}: a coiled chain is pulled out instead of a box with a string; the CM moves less than the hand.",
        method=[f"Real system: your hand moves ${dl}$, so $W_{{\\text{{surr}}}} = {fl}\\,{dl}$",
                f"Point-particle system: the chain's CM ends midway along the straightened chain, ${Ll}/2$ behind your hand, so $\\Delta r_{{\\text{{CM}}}} = {dl} - {Ll}/2$",
                f"${E_INT} = W_{{\\text{{surr}}}} - {E_TRANS} = {fl}\\,{Ll}/2$"])


def gen_chain_pull(rng):
    return make_chain_pull(draw_chain(rng))


ARCHETYPES = [
    Archetype("ext.jello_k", "EXT", "Pushed Jello: change in translational KE", gen_jello_k),
    Archetype("ext.jello_eint", "EXT", "Pushed Jello: change in internal energy", gen_jello_eint),
    Archetype("ext.jello_drop", "EXT", "Dropped Jello: K just before impact, or change in internal energy", gen_jello_drop,
              "dropped", 5),
    Archetype("ext.twomass_k", "EXT", "Two blocks and a spring: change in translational KE", gen_twomass_k),
    Archetype("ext.twomass_eint", "EXT", "Two blocks and a spring: change in internal energy", gen_twomass_eint),
    Archetype("ext.twomass_vertical", "EXT", "Two blocks and a spring pulled straight up: ΔK_trans or ΔE_int", gen_twomass_vertical, "vertical", 5),
    Archetype("ext.string_box", "EXT", "Box with a tight string: change in internal energy (symbolic)", gen_string_box),
    Archetype("ext.string_lift", "EXT", "Box lifted by a string, Earth in the system: ΔE_int", gen_string_lift, "lift", 3),
    Archetype("ext.chain_pull", "EXT", "Coiled chain pulled out: ΔE_int (symbolic)", gen_chain_pull, "chain", 1),
]

# audit rubric means (docs/DIFFICULTY_AUDIT.md section 4, rounded to 0.1)
DIFFICULTY = {"ext.jello_k": 1.6, "ext.jello_eint": 1.8, "ext.jello_drop": 2.0, "ext.twomass_k": 2.0,
              "ext.twomass_eint": 2.0, "ext.string_box": 2.2, "ext.twomass_vertical": 2.6,
              "ext.string_lift": 2.4, "ext.chain_pull": 2.1}
