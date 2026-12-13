"""Slot BUO: buoyancy and the string tension (practice-final problem 4 and its published tweaks).

PF4: a cork held fully under water by a string: T = V rho_L g - m g, with V = m / rho_cork.
  buo.cork          lever 0  the practice-final problem with new numbers
                             (past finals S22 #17, S23 #6, F24 #4)
  buo.cork_partial  lever 5  partly submerged object held by a string (F25 #4) or by your hand (F22 #1, vector)
Every archetype has a module-level make_*(spec) builder. The independent solver is tests/solver_buo.py.
"""
from __future__ import annotations

import random
import zlib

from .base import Archetype, Option, Question, Retry, build, fmt_num, lever_name, opt, qty, right, vecq

SRC_PF = "Practice Final 4"
SRC_PARTIAL = "Practice Final 4 (tweak seen on F22 #1, F25 #4)"
DENS, VOL = "kg/m^3", "m^3"


def _mix(sp_: dict, must: list[Option], pool: list[Option]) -> list[Option]:
    rr = random.Random(zlib.crc32(repr(sorted((k, str(v)) for k, v in sp_.items())).encode()))
    pool = list(pool)
    rr.shuffle(pool)
    return must + pool


def _pct(f: float) -> str:
    return f"{round(f * 100):g}\\%"


# ------------------------------------------------------------------ PF4: cork held under water (lever 0)
def draw_cork(rng: random.Random) -> dict:
    rho = rng.choice([100, 150, 200, 250, 300, 350, 400, 500, 600])
    rho_L = rng.choice([800, 900, 1000, 1000, 1100, 1200])
    if rho_L / rho < 1.8:
        raise Retry
    return {"m": round(rng.randrange(1, 11) * 0.005, 3), "rho_obj": float(rho), "rho_L": float(rho_L), "g": 10.0}


def make_cork(sp_: dict, full: bool = True) -> Question:
    """full=True always shows the four printed practice-final mistakes; the generator uses full=False, which draws four of the six named mistakes."""
    m, ro, rL, g = sp_["m"], sp_["rho_obj"], sp_["rho_L"], sp_["g"]
    V = m / ro
    Fb = V * rL * g
    W = m * g
    key = Fb - W
    if key <= 0.1 * W:
        raise Retry
    printed = [
        opt(Fb / 2, "Took half of the buoyant force", "half_fb", unit="N"),
        opt(W, "Gave the weight of the cork only", "weight", unit="N"),
        opt(Fb + W, "Added the weight to the buoyant force instead of subtracting it", "sum", unit="N"),
        opt(Fb, "Gave the buoyant force only and forgot the weight of the cork", "fb_only", unit="N"),
    ]
    extra = [
        opt(key / 2, "Halved the tension", "half_T", unit="N"),
        opt(Fb - W / 2, "Used half the weight of the cork", "half_W", unit="N"),
    ]
    cands = _mix(sp_, printed, extra) if full else _mix(sp_, [], printed + extra)
    stem = (f"A piece of cork (density ${ro:g}\\ \\mathrm{{kg/m^3}}$) of mass ${m:g}\\ \\mathrm{{kg}}$ is held in place under water "
            f"(density ${rL:g}\\ \\mathrm{{kg/m^3}}$) by a string tied to the bottom of the container. What is the tension, $T$, in the string? "
            f"Magnitude of acceleration due to gravity is ${g:g}\\ \\mathrm{{m/s^2}}$. Select the closest answer.")
    given = [f"cork: $m = {m:g}\\ \\mathrm{{kg}}$, density ${ro:g}\\ \\mathrm{{kg/m^3}}$", f"water density ${rL:g}\\ \\mathrm{{kg/m^3}}$",
             f"$g = {g:g}\\ \\mathrm{{m/s^2}}$", "cork fully submerged, at rest"]
    return Question(
        archetype="buo.cork", topic="BUO", stem=stem, given=given, find="tension $T$ in the string",
        options=build(right(key, unit="N"), cands),
        worked=(f"$V = \\dfrac{{m}}{{\\rho_{{\\text{{cork}}}}}} = {fmt_num(V)}\\ \\mathrm{{m^3}}$; $F_b = V\\rho_L g = {fmt_num(Fb)}\\ \\mathrm{{N}}$; "
                f"$F_{{\\text{{net}}}} = 0$: $\\F{{T}} = F_b - mg = {fmt_num(Fb)} - {fmt_num(W)} = \\C{{{qty(key, 'N')[1:-1]}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source=SRC_PF,
        method=["The cork is at rest: $\\vec F_{\\text{net}} = 0$ (buoyancy up, weight and tension down)",
                "Volume from the mass and the cork's density; buoyant force $F_b = V\\rho_{\\text{water}}\\,g$ (the cork is fully submerged)",
                "$F_b - mg - T = 0$, so $T = F_b - mg$"])


def gen_cork(rng):
    return make_cork(draw_cork(rng), full=False)


# ------------------------------------------------------------------ partly submerged, held by string or hand (lever 5)
def draw_partial(rng: random.Random) -> dict:
    """Final P4 tweak: the same string set-up, partly submerged with the submerged percentage given.
    make_cork_partial still reads the older "hand" specs."""
    ro = float(rng.choice([200, 250, 300, 350, 400, 450]))
    rL = float(rng.choice([800, 900, 1000, 1100, 1200]))
    f = rng.choice([0.3, 0.4, 0.45, 0.5, 0.51, 0.6, 0.65, 0.7, 0.75, 0.8])
    return {"form": "string", "m": round(rng.randrange(1, 11) * 0.01, 2), "rho_obj": ro, "rho_L": rL, "f": f, "g": 10.0}


def make_cork_partial(sp_: dict, full: bool = True) -> Question:
    """full=True keeps the four printed F25 #4 mistakes; the generator (full=False) mixes in smaller slips so the key's rank varies."""
    form, m, ro, rL, f, g = sp_["form"], sp_["m"], sp_["rho_obj"], sp_["rho_L"], sp_["f"], sp_["g"]
    V = m / ro
    Fb = f * V * rL * g
    Ffull = V * rL * g
    W = m * g
    if form == "string":
        key = Fb - W
        if key <= 0.12 * W or Ffull - W <= 1.15 * key or Fb <= 1.1 * key:
            raise Retry
        small = [opt(key / 2, "Halved the tension", "half_T", unit="N")]
        if (1 - f) * Ffull - W > 0.05 * W:
            small.append(opt((1 - f) * Ffull - W, "Used the fraction of the volume above the liquid instead of the submerged fraction", "above_frac", unit="N"))
        if f * f * Ffull - W > 0.05 * W:
            small.append(opt(f * f * Ffull - W, "Applied the submerged fraction twice", "sq_f", unit="N"))
        printed = [opt(Fb, "Gave the buoyant force only and forgot the weight", "fb_only", unit="N"),
                   opt(Ffull - W, "Used the whole volume for the buoyant force, ignoring that only part is submerged", "full_sub", unit="N"),
                   opt(Fb + W, "Added the weight to the buoyant force instead of subtracting it", "sum", unit="N"),
                   opt(Ffull + W, "Used the whole volume for the buoyant force and added the weight", "full_sum", unit="N")]
        extra = [opt(W, "Gave the weight of the object only", "weight", unit="N"), *small, *small]
        cands = _mix(sp_, printed, extra) if full else _mix(sp_, printed[:1], printed[1:] + extra)
        stem = (f"A string attached to the bottom of a cup is connected to a spherical cork (density ${ro:g}\\ \\mathrm{{kg/m^3}}$) of mass "
                f"${m:g}\\ \\mathrm{{kg}}$. The cork is partly submerged, with {_pct(f)} of its volume under a liquid (density ${rL:g}\\ \\mathrm{{kg/m^3}}$). "
                f"Magnitude of acceleration due to gravity is ${g:g}\\ \\mathrm{{m/s^2}}$. What is the magnitude of the tension in the string? Select the closest answer.")
        given = [f"cork: $m = {m:g}\\ \\mathrm{{kg}}$, density ${ro:g}\\ \\mathrm{{kg/m^3}}$", f"{_pct(f)} of its volume submerged in liquid of density ${rL:g}\\ \\mathrm{{kg/m^3}}$",
                 f"$g = {g:g}\\ \\mathrm{{m/s^2}}$", "cork at rest, string pulling down"]
        worked = (f"$V = m/\\rho_{{\\text{{cork}}}} = {fmt_num(V)}\\ \\mathrm{{m^3}}$; $F_b = ({f:g}V)\\rho_L g = {fmt_num(Fb)}\\ \\mathrm{{N}}$; "
                  f"$\\F{{T}} = F_b - mg = {fmt_num(Fb)} - {fmt_num(W)} = \\C{{{qty(key, 'N')[1:-1]}}}$")
        steps = ["At rest: buoyancy up; weight and string tension down", "Only the submerged part counts: $V_{\\text{sub}} = f\\,V$ with $V = m/\\rho_{\\text{obj}}$",
                 "$F_b = V_{\\text{sub}}\\rho_L g$, and $T = F_b - mg$"]
        find, answer, correct = "tension in the string", key, right(key, unit="N")
        twist = f"{lever_name(5)}: the cork is only partly submerged, so the buoyant force uses {_pct(f)} of its volume."
    else:
        key = W - Fb
        if key <= 0.1 * W or Fb <= 0.12 * W:
            raise Retry
        up = lambda x: (0.0, float(x), 0.0)          # noqa: E731
        def vo(x, why, trap):
            return opt(up(x), why, trap, text=vecq(up(x), "N"))
        cands = _mix(sp_, [
            vo(W, "Gave the weight only and forgot the buoyant force", "weight"),
            vo(-Fb, "Gave the buoyant force pointing down, the direction of gravity", "fb_down"),
            vo(-key, "Pointed the hand's force down: the sign of the force is reversed", "neg"),
        ], [
            vo(Fb, "Gave the buoyant force only and forgot the weight", "fb_only"),
            vo(W + Fb, "Added the buoyant force to the weight instead of subtracting it", "sum"),
        ])
        stem = (f"A block of mass $M = {m:g}\\ \\mathrm{{kg}}$ and density $\\rho_B = {ro:g}\\ \\mathrm{{kg/m^3}}$ is placed in a pool of liquid of density "
                f"$\\rho_L = {rL:g}\\ \\mathrm{{kg/m^3}}$. Acceleration due to gravity is $\\vec g = {vecq((0.0, -g, 0.0), 'm/s^2')[1:-1]}$. "
                f"What is the approximate force you must apply to hold it at rest with {_pct(f)} of its volume submerged below the surface of the liquid? "
                "Select the closest answer.")
        given = [f"$M = {m:g}\\ \\mathrm{{kg}}$, $\\rho_B = {ro:g}\\ \\mathrm{{kg/m^3}}$", f"$\\rho_L = {rL:g}\\ \\mathrm{{kg/m^3}}$",
                 f"$\\vec g = {vecq((0.0, -g, 0.0), 'm/s^2')[1:-1]}$", f"{_pct(f)} of the volume submerged, block at rest"]
        worked = (f"$V = M/\\rho_B = {fmt_num(V)}\\ \\mathrm{{m^3}}$; $F_b = ({f:g}V)\\rho_L g = {fmt_num(Fb)}\\ \\mathrm{{N}}$ up; weight ${fmt_num(W)}\\ \\mathrm{{N}}$ down; "
                  f"$\\F{{F_{{\\text{{hand}}}}}} = Mg - F_b = \\C{{{vecq(up(key), 'N')[1:-1]}}}$")
        steps = ["At rest: $\\vec F_{\\text{net}} = 0$ with buoyancy up, weight down, and your force", "Only the submerged part counts: $V_{\\text{sub}} = f\\,V$ with $V = M/\\rho_B$",
                 "Your force must make up the difference: $F_{\\text{hand}} = Mg - F_b$ (up, $+y$)"]
        find, answer, correct = "force you apply", up(key), right(up(key), text=vecq(up(key), "N"))
        twist = f"{lever_name(5)}: the block is held at rest by your hand while only {_pct(f)} of it is submerged, and the answer is a vector."
    return Question(
        archetype="buo.cork_partial", topic="BUO", stem=stem, given=given, find=find, options=build(correct, cands), worked=worked,
        answer=answer, meta={"spec": dict(sp_)}, source=SRC_PARTIAL, twist=twist, method=steps)


def gen_cork_partial(rng):
    return make_cork_partial(draw_partial(rng), full=False)


ARCHETYPES = [
    Archetype("buo.cork", "BUO", "Cork held fully under water by a string: tension", gen_cork),
    Archetype("buo.cork_partial", "BUO", "Partly submerged object held by a string (submerged percentage given)", gen_cork_partial, "partial", 5),
]

DIFFICULTY = {"buo.cork": 1.6, "buo.cork_partial": 2.4}
