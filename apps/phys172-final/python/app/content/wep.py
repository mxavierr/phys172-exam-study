"""Slots WEP (PF11), SPE (PF12) and MTR (PF19): the energy principle for a point particle (work and kinetic energy) + tweaks.

  delta K = W            (point particle: net work of the surroundings), W = F . delta r
  spring:   W_spring = -(1/2) k (s_f^2 - s_i^2)     (s = stretch from the relaxed length; the relaxed length itself never enters)
  Earth:    W_Earth = <0, -m g, 0> . <0, y_f - y_i, 0>

  wep.spring_speed    PF12  horizontal spring released from a stretch: speed at a smaller stretch (lever 0)
  wep.spring_vertical PF12 final tweak: the spring and block hang vertically, delta K = W_Earth + W_spring (lever 5)
  wep.spring_vmax     PF12 final tweak: the MAXIMUM speed (at equilibrium) instead of the speed at a given stretch (lever 2)
  wep.vecwork         PF11  vector force over a vector displacement, final speed given: initial speed (lever 0)
  wep.motor           PF19  work by a motor against kinetic friction (mu_s is a distractor) (lever 0)
  wep.spring_maxstretch PF12 final tweak: the maximum stretch (speed zero there), horizontal or vertical spring (lever 2)
  wep.vecwork_forward PF11 final tweak: initial speed given, final speed asked (lever 2)
  wep.vecwork_segments PF11 final tweak: two forces, each acting along its own segment (lever 5)
  wep.motor_tweak     PF19 final tweak: lifted straight up, or pulled up a ramp with friction (lever 5)
Every archetype has a module-level make_*(spec) builder (tests/test_anchors_easyB.py rebuilds the exam numbers). The independent
solver is tests/solver_wep.py."""
from __future__ import annotations

import math
import random
import zlib

from . import constants
from .base import Archetype, Question, Retry, build, lever_name, opt, right
from .easyfmt import mixed, pick, sci, vin

SRC_SPRING = "Practice Final 12"
SRC_VERT = "Practice Final 12 (final tweak: the spring is vertical)"
SRC_VMAX = "Practice Final 12 (final tweak: the maximum speed, or the speed at equilibrium)"
SRC_VEC = "Practice Final 11"
SRC_MOTOR = "Practice Final 19"
G = constants.G_FIELD


def _cm(x: float) -> float:
    return round(x, 3)


def _sqrt(x: float) -> float:
    if x <= 1e-12:
        raise Retry
    return math.sqrt(x)


def _ok(cands: list, key: float) -> list:
    return [c for c in cands if c is not None]


def _o(v2: float, why: str, trap: str, unit="m/s"):
    """Speed option from a squared speed; None when the mistake would give an imaginary speed (that slip cannot happen)."""
    return opt(math.sqrt(v2), why, trap, unit=unit) if v2 > 1e-9 else None


def _pack(cands):
    return [c for c in cands if c is not None]


# ================================================================== PF12: horizontal spring, speed at a given stretch
def draw_spring_speed(rng: random.Random) -> dict:
    si = rng.randrange(4, 11)
    sf = rng.randrange(1, si)
    return {"m": float(rng.randrange(2, 9)), "k": float(rng.randrange(10, 31) * 50), "L0": round(rng.choice([0.15, 0.2, 0.25, 0.3, 0.4]), 2),
            "si": si / 100, "sf": sf / 100}


def make_spring_speed(sp_: dict) -> Question:
    m, k, L0, si, sf = (sp_[x] for x in ("m", "k", "L0", "si", "sf"))
    if not (0 < sf < si):
        raise Retry
    key = math.sqrt(k * (si * si - sf * sf) / m)
    cands = mixed(sp_, [
        _o(k * si * si / m, "Used only the initial spring energy: that is the speed at the relaxed length, not at this stretch", "only_init"),
        _o(k * sf * sf / m, "Used only the final spring energy (1/2) k s^2 as the kinetic energy", "only_final"),
        _o(k * (si * si + sf * sf) / m, "Added the two spring energies instead of subtracting them", "sum_sq"),
        _o(k * ((L0 + si) ** 2 - (L0 + sf) ** 2) / m, "Used the spring's lengths instead of its stretches ; the relaxed length does not belong in the energy", "lengths"),
    ], [
        _o(k * sf * sf / (2 * m), "Used only the final spring energy and wrote the kinetic energy as m v^2", "no_half_final"),
        _o(k * (si - sf) ** 2 / m, "Squared the difference of the stretches, (s_i - s_f)^2, instead of the difference of the squares", "diff_sq"),
        _o(k * (si * si - sf * sf) / (2 * m), "Dropped a factor 2: wrote the kinetic energy as m v^2 instead of (1/2) m v^2", "no_half"),
        _o(2 * k * (si * si - sf * sf) / m, "Forgot the 1/2 in the spring energy, so the energy difference came out doubled", "no_half_spring"),
    ])
    stem = (f"A ${sci(m)}\\ \\mathrm{{kg}}$ block is attached to a horizontal spring, which is attached to a wall. The spring has a stiffness of "
            f"${sci(k)}\\ \\mathrm{{N/m}}$ and a relaxed length of ${sci(L0)}\\ \\mathrm{{m}}$. You pull the mass until the stretch of the spring is "
            f"${sci(si)}\\ \\mathrm{{m}}$ and release it from rest. The block begins to oscillate with negligible friction. What is the block's speed "
            f"when the stretch of the spring is ${sci(sf)}\\ \\mathrm{{m}}$?")
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $k_s = {sci(k)}\\ \\mathrm{{N/m}}$, $L_0 = {sci(L0)}\\ \\mathrm{{m}}$",
             f"$s_i = {sci(si)}\\ \\mathrm{{m}}$ (released from rest)", f"$s_f = {sci(sf)}\\ \\mathrm{{m}}$", "negligible friction"]
    return Question(
        archetype="wep.spring_speed", topic="SPE", stem=stem, given=given, find="$v$ at the smaller stretch",
        options=pick(sp_, right(key, unit="m/s"), *cands),
        worked=(f"$\\tfrac12 m v^2 = \\tfrac12 k_s (s_i^2 - s_f^2)$, so $\\F{{v}} = \\sqrt{{\\dfrac{{\\G{{{sci(k)}}}\\,(\\G{{{sci(si)}}}^2 - \\G{{{sci(sf)}}}^2)}}{{\\G{{{sci(m)}}}}}}} "
                f"= \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source=SRC_SPRING,
        method=["System: the block and the spring; nothing does work on them (negligible friction, the wall does not move): $W_{\\text{surr}} = 0$",
                "Energy principle: $\\Delta K + \\Delta U_{\\text{spring}} = 0$, so $\\tfrac12 m v_f^2 - 0 + \\tfrac12 k_s (s_f^2 - s_i^2) = 0$",
                "Use the STRETCH $s$, not the length; the relaxed length cancels and is not needed"])


def gen_spring_speed(rng):
    return make_spring_speed(draw_spring_speed(rng))


# ------------------------------------------------------------------ lever 5: the spring and block hang vertically (E2 P10)
def draw_vertical(rng: random.Random) -> dict:
    s_eq = rng.choice([4, 5, 6, 8, 10, 12, 15])                         # cm: equilibrium stretch m g / k
    k = float(rng.choice([100, 150, 200, 250, 300, 400]))
    m = _cm(s_eq / 100 * k / G)
    lo, hi = 0, 2 * s_eq
    si = rng.choice([c for c in range(lo, hi) if c != s_eq])
    a, b = sorted((si, 2 * s_eq - si))
    sf = rng.choice([c for c in range(max(a, 0), b + 1) if a < c < b and c != s_eq and c != si] or [None])
    if sf is None:
        raise Retry
    return {"m": m, "k": k, "L0": round(rng.choice([0.2, 0.3, 0.4, 0.5]), 2), "si": si / 100, "sf": sf / 100, "g": G}


def make_spring_vertical(sp_: dict) -> Question:
    m, k, L0, si, sf, g = (sp_[x] for x in ("m", "k", "L0", "si", "sf", "g"))
    kk = k / m
    v2 = 2 * g * (sf - si) + kk * (si * si - sf * sf)               # dK = W_Earth + W_spring (the stretch grows downward)
    key = _sqrt(v2)
    cands = mixed(sp_, [
        _o(kk * abs(si * si - sf * sf), "Left out the work done by Earth (used the horizontal-spring result)", "no_earth"),
    ], [
        _o(2 * g * abs(sf - si), "Left out the work done by the spring and used only the work done by Earth", "no_spring"),
        _o(kk * (si * si - sf * sf) - 2 * g * (sf - si), "Gave Earth's work the wrong sign (a block moving down is slowed by gravity)", "earth_sign"),
        _o(v2 / 2, "Wrote the kinetic energy as m v^2 instead of (1/2) m v^2", "no_half"),
        _o(2 * g * (sf - si) - kk * (si * si - sf * sf), "Gave the spring's work the wrong sign", "spring_sign"),
        _o(kk * abs(si * si - sf * sf) + 2 * g * abs(sf - si), "Added the sizes of the two works instead of using their signs", "add_abs"),
        _o(2 * g * sf + kk * (si * si - sf * sf), "Took Earth's work from the final stretch s_f instead of the change in position", "sf_for_drop"),
        _o(g * (sf - si) + kk * (si * si - sf * sf), "Left a factor 2 out of the work of gravity (used m g d / 2)", "half_g"),
    ])
    if si == 0:
        hold = "You hold the block so that the spring is at its relaxed length and release it from rest. "
    else:
        hold = f"You hold the block so that the spring is stretched by ${sci(si)}\\ \\mathrm{{m}}$ and release it from rest. "
    stem = (f"A ${sci(m)}\\ \\mathrm{{kg}}$ block hangs from a vertical spring that is attached to the ceiling. The spring has a stiffness of "
            f"${sci(k)}\\ \\mathrm{{N/m}}$ and a relaxed length of ${sci(L0)}\\ \\mathrm{{m}}$. " + hold +
            f"The magnitude of the acceleration due to gravity is $g = {sci(g)}\\ \\mathrm{{m/s^2}}$. Take the block as the system. "
            f"What is the block's speed when the stretch of the spring is ${sci(sf)}\\ \\mathrm{{m}}$?")
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $k_s = {sci(k)}\\ \\mathrm{{N/m}}$, $L_0 = {sci(L0)}\\ \\mathrm{{m}}$, $g = {sci(g)}\\ \\mathrm{{m/s^2}}$",
             f"$s_i = {sci(si)}\\ \\mathrm{{m}}$ (released from rest)", f"$s_f = {sci(sf)}\\ \\mathrm{{m}}$", "vertical spring, negligible friction"]
    return Question(
        archetype="wep.spring_vertical", topic="SPE", stem=stem, given=given, find="$v$ at the given stretch",
        options=pick(sp_, right(key, unit="m/s"), *cands),
        worked=(f"$\\Delta K = W_{{\\text{{Earth}}}} + W_{{\\text{{spring}}}}$: $\\tfrac12 m v^2 = m g (s_f - s_i) + \\tfrac12 k_s (s_i^2 - s_f^2)$, "
                f"so $\\F{{v}} = \\sqrt{{2\\G{{{sci(g)}}}(\\G{{{sci(sf)}}} - \\G{{{sci(si)}}}) + \\tfrac{{\\G{{{sci(k)}}}}}{{\\G{{{sci(m)}}}}}(\\G{{{sci(si)}}}^2 - \\G{{{sci(sf)}}}^2)}} = \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source=SRC_VERT,
        twist=(f"{lever_name(5)}: the spring and block hang vertically, so Earth does work too: "
               "$\\Delta K = W_{\\text{Earth}} + W_{\\text{spring}}$ with $W_{\\text{Earth}} = \\langle 0,-mg,0\\rangle\\cdot\\langle 0,\\Delta y,0\\rangle$."),
        method=["System: the block; surroundings: Earth and the spring. $\\Delta K = W_{\\text{Earth}} + W_{\\text{spring}}$",
                "A block that moves down by $s_f - s_i$ (stretch increasing) gets $W_{\\text{Earth}} = +m g (s_f - s_i)$",
                "$W_{\\text{spring}} = -\\tfrac12 k_s (s_f^2 - s_i^2)$ with stretches measured from the relaxed length"])


def gen_spring_vertical(rng):
    return make_spring_vertical(draw_vertical(rng))


# ------------------------------------------------------------------ lever 2: maximum speed (E2 P12)
def draw_vmax(rng: random.Random) -> dict:
    if rng.random() < 0.5:
        si = rng.randrange(4, 13)
        return {"form": "horizontal", "m": float(rng.randrange(2, 9)), "k": float(rng.randrange(10, 31) * 50),
                "L0": round(rng.choice([0.15, 0.2, 0.25, 0.3, 0.4]), 2), "d": si / 100, "g": G}
    s_eq = rng.choice([4, 5, 6, 8, 10, 12, 15])
    k = float(rng.choice([100, 150, 200, 250, 300, 400]))
    d = rng.randrange(2, s_eq + 1)
    return {"form": "vertical", "m": _cm(s_eq / 100 * k / G), "k": k, "L0": round(rng.choice([0.2, 0.3, 0.4, 0.5]), 2), "d": d / 100, "g": G}


def make_spring_vmax(sp_: dict) -> Question:
    m, k, L0, d, g, form = (sp_[x] for x in ("m", "k", "L0", "d", "g", "form"))
    w = math.sqrt(k / m)
    key = d * w
    if form == "horizontal":
        cands = mixed(sp_, [
            _o((L0 * w) ** 2, "Used the relaxed length as the amplitude", "relaxed"),
        ], [
            _o((d * w) ** 2 / 2, "Dropped a factor 2: wrote the kinetic energy as m v^2 instead of (1/2) m v^2", "no_half"),
            _o(((L0 + d) * w) ** 2, "Used the stretched length instead of the stretch as the amplitude", "length"),
            _o(2 * (d * w) ** 2, "Forgot the 1/2 in the spring energy, so the energy came out doubled", "no_half_spring"),
            _o((d * w) ** 2 * 0.75, "Took the speed at half the original stretch, not the maximum (at the relaxed length)", "half_stretch"),
            _o((d * w / 2) ** 2, "Took half the stretch as the amplitude", "half_amp"),
        ])
        stem = (f"A ${sci(m)}\\ \\mathrm{{kg}}$ block is attached to a horizontal spring, which is attached to a wall. The spring has a stiffness of "
                f"${sci(k)}\\ \\mathrm{{N/m}}$ and a relaxed length of ${sci(L0)}\\ \\mathrm{{m}}$. You pull the mass until the stretch of the spring is "
                f"${sci(d)}\\ \\mathrm{{m}}$ and release it from rest. The block begins to oscillate with negligible friction. What is the block's "
                "maximum speed?")
        given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $k_s = {sci(k)}\\ \\mathrm{{N/m}}$, $L_0 = {sci(L0)}\\ \\mathrm{{m}}$",
                 f"$s_i = {sci(d)}\\ \\mathrm{{m}}$ (released from rest)", "negligible friction"]
        method = ["The speed is largest where the net force is zero: at the relaxed length of a horizontal spring ($s = 0$)",
                  "Energy principle from release to $s = 0$: $\\tfrac12 m v_{\\max}^2 = \\tfrac12 k_s s_i^2$",
                  "The relaxed length $L_0$ is not needed"]
        worked = (f"$\\tfrac12 m v_{{\\max}}^2 = \\tfrac12 k_s s_i^2$, so $\\F{{v_{{\\max}}}} = s_i\\sqrt{{k_s/m}} = \\G{{{sci(d)}}}\\sqrt{{\\G{{{sci(k)}}}/\\G{{{sci(m)}}}}} = \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$")
        twist_txt = "the question asks for the maximum speed (where the net force is zero), not the speed at a given stretch"
    else:
        s_eq = m * g / k
        cands = mixed(sp_, [
            _o(((s_eq + d) * w) ** 2, "Used the total stretch from the relaxed length as the amplitude", "total_stretch"),
        ], [
            _o(d * d * k / m + 2 * g * d, "Added the work of gravity on top of the spring energy", "plus_grav"),
            _o((s_eq * w) ** 2, "Used the equilibrium stretch m g / k as the amplitude", "eq_amp"),
            _o(d * d * k / m - 2 * g * d, "Subtracted the work of gravity from the spring energy", "minus_grav"),
            _o((d * w) ** 2 / 2, "Dropped a factor 2: wrote the kinetic energy as m v^2 instead of (1/2) m v^2", "no_half"),
            _o(2 * (d * w) ** 2, "Forgot the 1/2 in the spring energy, so the energy came out doubled", "no_half_spring"),
        ])
        stem = (f"A light vertical spring of stiffness ${sci(k)}\\ \\mathrm{{N/m}}$ and relaxed length ${sci(L0)}\\ \\mathrm{{m}}$ hangs from the ceiling. "
                f"A ${sci(m)}\\ \\mathrm{{kg}}$ block is attached to the end of the spring and comes to rest. With the block at rest, you very slowly pull "
                f"it down an additional ${sci(d)}\\ \\mathrm{{m}}$ and then release it from rest. The magnitude of the acceleration due to gravity is "
                f"$g = {sci(g)}\\ \\mathrm{{m/s^2}}$. What is the block's maximum speed?")
        given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $k_s = {sci(k)}\\ \\mathrm{{N/m}}$, $L_0 = {sci(L0)}\\ \\mathrm{{m}}$, $g = {sci(g)}\\ \\mathrm{{m/s^2}}$",
                 f"pulled an additional ${sci(d)}\\ \\mathrm{{m}}$ below the equilibrium position, then released from rest"]
        method = ["The speed is largest where the net force is zero: at the equilibrium position, $k_s s_{\\text{eq}} = m g$",
                  "Energy principle from release to equilibrium, $\\Delta K = W_{\\text{Earth}} + W_{\\text{spring}}$: the gravity terms and the equilibrium "
                  "stretch cancel and leave $\\tfrac12 m v_{\\max}^2 = \\tfrac12 k_s d^2$",
                  "The relaxed length and $g$ are not needed: only the distance $d$ from equilibrium matters"]
        worked = (f"$s_{{\\text{{eq}}}} = m g / k_s = {sci(s_eq)}\\ \\mathrm{{m}}$; $\\Delta K = W_{{\\text{{Earth}}}} + W_{{\\text{{spring}}}}$ from the release point to equilibrium gives "
                  f"$\\tfrac12 m v_{{\\max}}^2 = \\tfrac12 k_s d^2$, so $\\F{{v_{{\\max}}}} = d\\sqrt{{k_s/m}} = \\G{{{sci(d)}}}\\sqrt{{\\G{{{sci(k)}}}/\\G{{{sci(m)}}}}} = \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$")
        twist_txt = "the question asks for the maximum speed, which is at the equilibrium position, instead of the speed at a given stretch"
    return Question(
        archetype="wep.spring_vmax", topic="SPE", stem=stem, given=given, find="$v_{\\max}$",
        options=pick(sp_, right(key, unit="m/s"), *cands), worked=worked,
        answer=key, meta={"spec": dict(sp_)}, source=SRC_VMAX, method=method,
        twist=f"{lever_name(2)}: {twist_txt}.")


def gen_spring_vmax(rng):
    return make_spring_vmax(draw_vmax(rng))


# ================================================================== PF11: work by a constant vector force, initial speed
def draw_vecwork(rng: random.Random) -> dict:
    m = float(rng.randrange(5, 16))
    ri = tuple(float(rng.randrange(-3, 4)) for _ in range(3))
    dr = tuple(float(rng.randrange(-2, 7)) for _ in range(3))
    F = tuple(float(rng.randrange(1, 11)) * rng.choice([1, 1, 1, -1]) for _ in range(3))
    vf = rng.randrange(20, 61) / 10
    return {"m": m, "ri": ri, "rf": tuple(a + b for a, b in zip(ri, dr)), "F": F, "vf": vf}


def make_vecwork(sp_: dict) -> Question:
    m, ri, rf, F, vf = sp_["m"], tuple(sp_["ri"]), tuple(sp_["rf"]), tuple(sp_["F"]), sp_["vf"]
    dr = tuple(b - a for a, b in zip(ri, rf))
    W = sum(f * d for f, d in zip(F, dr))
    vi2 = vf * vf - 2 * W / m
    if not (0.6 * vf * vf >= vi2 >= 1.0 and abs(W) > 5):
        raise Retry
    key = math.sqrt(vi2)
    Wmag = math.sqrt(sum(f * f for f in F)) * math.sqrt(sum(d * d for d in dr))
    Wfin = sum(f * r for f, r in zip(F, rf))
    cands = mixed(sp_, [
        opt(vf, "Ignored the work: took the initial speed equal to the final speed", "ignore_work", unit="m/s"),
    ], [
        _o(vf * vf + 2 * W / m, "Sign error: added the work to v_f^2 instead of subtracting it", "sign"),
        _o(vf * vf - 2 * F[0] * dr[0] / m, "Used only the x-component of the work, F_x Δx", "x_only"),
        _o(vf * vf - 2 * Wmag / m, "Multiplied the magnitudes |F||Δr| instead of taking the dot product", "mag"),
        _o(vf * vf - 2 * Wfin / m, "Dotted the force with the final position instead of the displacement", "final_pos"),
        opt(vf - 2 * W / m, "Forgot to square the speeds: (1/2) m (v_f - v_i) = W", "no_square", unit="m/s") if vf - 2 * W / m > 0.2 else None,
        _o(vf * vf - W / m, "Dropped the 1/2 of the kinetic energy (m v^2 instead of (1/2) m v^2)", "no_half"),
    ])
    stem = (f"An object with mass ${sci(m)}\\ \\mathrm{{kg}}$ moved in outer space from location $\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$ to a location "
            f"$\\vec r_f = {vin(rf)}\\ \\mathrm{{m}}$. A single constant force $\\vec F = {vin(F)}\\ \\mathrm{{N}}$ acted on the object while the object moved, "
            f"so that its final speed is ${sci(vf)}\\ \\mathrm{{m/s}}$. What was its initial speed?")
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$", f"$\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$, $\\vec r_f = {vin(rf)}\\ \\mathrm{{m}}$",
             f"$\\vec F = {vin(F)}\\ \\mathrm{{N}}$ (constant, the only force)", f"$v_f = {sci(vf)}\\ \\mathrm{{m/s}}$"]
    return Question(
        archetype="wep.vecwork", topic="WEP", stem=stem, given=given, find="$v_i$",
        options=pick(sp_, right(key, unit="m/s"), *cands),
        worked=(f"$W = \\vec F\\cdot\\Delta\\vec r = {vin(F)}\\cdot{vin(dr)} = \\G{{{sci(W)}}}\\ \\mathrm{{J}}$; $\\tfrac12 m v_i^2 = \\tfrac12 m v_f^2 - W$, so "
                f"$\\F{{v_i}} = \\sqrt{{v_f^2 - 2W/m}} = \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$"),
        answer=key, meta={"spec": {**sp_, "ri": list(ri), "rf": list(rf), "F": list(F)}}, source=SRC_VEC,
        method=["Point particle in space: $\\Delta K = W = \\vec F\\cdot\\Delta\\vec r$ with $\\Delta\\vec r = \\vec r_f - \\vec r_i$",
                "Dot product: $W = F_x\\Delta x + F_y\\Delta y + F_z\\Delta z$",
                "$\\tfrac12 m v_f^2 - \\tfrac12 m v_i^2 = W$, so $v_i^2 = v_f^2 - 2W/m$"])


def gen_vecwork(rng):
    return make_vecwork(draw_vecwork(rng))


# ================================================================== PF19: motor against kinetic friction
def draw_motor(rng: random.Random) -> dict:
    muk = rng.randrange(30, 71) / 100
    return {"M": float(rng.randrange(5, 21)), "mus": round(muk + rng.randrange(8, 26) / 100, 2), "muk": muk,
            "vf": rng.randrange(10, 31) / 10, "d": rng.randrange(10, 31) / 10, "g": G}


def make_motor(sp_: dict) -> Question:
    M, mus, muk, vf, d, g = (sp_[x] for x in ("M", "mus", "muk", "vf", "d", "g"))
    dK = 0.5 * M * vf * vf
    fk, fs = muk * M * g * d, mus * M * g * d
    key = dK + fk
    cands = mixed(sp_, [
        opt(dK + fs, "Used the coefficient of static friction instead of kinetic: the crate is sliding", "mus", unit="J"),
    ], [
        opt(dK + 2 * fk, "Counted the kinetic-friction work twice", "double_muk", unit="J"),
        opt(dK + (mus + muk) * M * g * d, "Added the friction work of both coefficients", "both_mu", unit="J"),
        opt(dK - fs, "Used the static coefficient and subtracted the friction work (sign error)", "mus_sub", unit="J"),
        opt(dK - fk, "Subtracted the work of friction instead of adding it to the kinetic energy", "sign", unit="J"),
        opt(dK + 2 * fs, "Counted the static-friction work twice", "double_mus", unit="J"),
        opt(dK, "Ignored friction: the motor's work taken as the kinetic energy only", "no_fric", unit="J"),
        opt(fk, "Forgot the change in kinetic energy: friction work alone", "fric_only", unit="J"),
        opt(2 * dK + fk, "Wrote the kinetic energy as M v^2 instead of (1/2) M v^2", "no_half", unit="J"),
    ])
    stem = (f"A crate of mass $M = {sci(M)}\\ \\mathrm{{kg}}$ is pulled on a horizontal surface using a motor. The coefficients of static and kinetic friction "
            f"between the block and the surface are $\\mu_s = {sci(mus)}$ and $\\mu_k = {sci(muk)}$ respectively. The block starts from rest and reaches a speed of "
            f"$v_f = {sci(vf)}\\ \\mathrm{{m/s}}$ after it has moved a distance $d = {sci(d)}\\ \\mathrm{{m}}$ along the horizontal surface. "
            f"What is the work done by the motor? The magnitude of the acceleration due to gravity is $g = {sci(g)}\\ \\mathrm{{m/s^2}}$.")
    given = [f"$M = {sci(M)}\\ \\mathrm{{kg}}$, $g = {sci(g)}\\ \\mathrm{{m/s^2}}$", f"$\\mu_s = {sci(mus)}$, $\\mu_k = {sci(muk)}$",
             f"from rest to $v_f = {sci(vf)}\\ \\mathrm{{m/s}}$ over $d = {sci(d)}\\ \\mathrm{{m}}$"]
    return Question(
        archetype="wep.motor", topic="MTR", stem=stem, given=given, find="$W_{\\text{motor}}$",
        options=pick(sp_, right(key, unit="J"), *cands),
        worked=(f"$\\Delta K = W_{{\\text{{motor}}}} + W_{{\\text{{fric}}}}$ with $W_{{\\text{{fric}}}} = -\\mu_k M g d = -{sci(fk)}\\ \\mathrm{{J}}$ and "
                f"$\\Delta K = \\tfrac12 M v_f^2 = {sci(dK)}\\ \\mathrm{{J}}$; $\\F{{W_{{\\text{{motor}}}}}} = {sci(dK)} + {sci(fk)} = \\C{{{sci(key)}\\ \\mathrm{{J}}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source=SRC_MOTOR,
        method=["System: the crate; the motor and the floor are in the surroundings. Energy principle: $\\Delta K = W_{\\text{motor}} + W_{\\text{fric}}$",
                "The crate is sliding, so the friction is kinetic: $W_{\\text{fric}} = -\\mu_k M g\\,d$ ($\\mu_s$ is a distractor)",
                "$W_{\\text{motor}} = \\Delta K - W_{\\text{fric}} = \\tfrac12 M v_f^2 + \\mu_k M g d$"])


def gen_motor(rng):
    return make_motor(draw_motor(rng))


# ================================================================== final P11 tweaks: forward question; several forces on segments
SRC_VEC_FWD = "Practice Final 11 (final tweak: initial speed given, find the final speed)"
SRC_VEC_SEG = "Practice Final 11 (final tweak: several forces, each acting along its own segment)"


def draw_vecwork_forward(rng: random.Random) -> dict:
    d = draw_vecwork(rng)
    return {"m": d["m"], "ri": d["ri"], "rf": d["rf"], "F": d["F"], "vi": rng.randrange(10, 51) / 10}


def make_vecwork_forward(sp_: dict) -> Question:
    m, ri, rf, F, vi = sp_["m"], tuple(sp_["ri"]), tuple(sp_["rf"]), tuple(sp_["F"]), sp_["vi"]
    dr = tuple(b - a for a, b in zip(ri, rf))
    W = sum(f * d for f, d in zip(F, dr))
    vf2 = vi * vi + 2 * W / m
    if not (vf2 >= 1.0 and abs(W) > 5 and abs(vf2 - vi * vi) > 0.3 * vi * vi):
        raise Retry
    key = math.sqrt(vf2)
    Wmag = math.sqrt(sum(f * f for f in F)) * math.sqrt(sum(d * d for d in dr))
    Wfin = sum(f * r for f, r in zip(F, rf))
    cands = mixed(sp_, [
        opt(vi, "Ignored the work: took the final speed equal to the initial speed", "ignore_work", unit="m/s"),
    ], [
        _o(vi * vi - 2 * W / m, "Sign error: subtracted the work instead of adding it", "sign"),
        _o(vi * vi + 2 * F[0] * dr[0] / m, "Used only the x-component of the work, F_x Δx", "x_only"),
        _o(vi * vi + 2 * Wmag / m, "Multiplied the magnitudes |F||Δr| instead of taking the dot product", "mag"),
        _o(vi * vi + 2 * Wfin / m, "Dotted the force with the final position instead of the displacement", "final_pos"),
        opt(vi + 2 * W / m, "Forgot to square the speeds: (1/2) m (v_f - v_i) = W", "no_square", unit="m/s") if vi + 2 * W / m > 0.2 else None,
        _o(vi * vi + W / m, "Dropped the 1/2 of the kinetic energy (m v^2 instead of (1/2) m v^2)", "no_half"),
    ])
    stem = (f"An object with mass ${sci(m)}\\ \\mathrm{{kg}}$ moves in outer space from location $\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$ to a location "
            f"$\\vec r_f = {vin(rf)}\\ \\mathrm{{m}}$. A single constant force $\\vec F = {vin(F)}\\ \\mathrm{{N}}$ acts on the object while it moves. "
            f"Its initial speed is ${sci(vi)}\\ \\mathrm{{m/s}}$. What is its final speed?")
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$", f"$\\vec r_i = {vin(ri)}\\ \\mathrm{{m}}$, $\\vec r_f = {vin(rf)}\\ \\mathrm{{m}}$",
             f"$\\vec F = {vin(F)}\\ \\mathrm{{N}}$ (constant, the only force)", f"$v_i = {sci(vi)}\\ \\mathrm{{m/s}}$"]
    return Question(
        archetype="wep.vecwork_forward", topic="WEP", stem=stem, given=given, find="$v_f$",
        options=pick(sp_, right(key, unit="m/s"), *cands),
        worked=(f"$W = \\vec F\\cdot\\Delta\\vec r = {vin(F)}\\cdot{vin(dr)} = \\G{{{sci(W)}}}\\ \\mathrm{{J}}$; $\\tfrac12 m v_f^2 = \\tfrac12 m v_i^2 + W$, so "
                f"$\\F{{v_f}} = \\sqrt{{v_i^2 + 2W/m}} = \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$"),
        answer=key, meta={"spec": {**sp_, "ri": list(ri), "rf": list(rf), "F": list(F)}}, source=SRC_VEC_FWD,
        twist=f"{lever_name(2)}: the initial speed is given and the final speed is asked.",
        method=["Point particle in space: $\\Delta K = W = \\vec F\\cdot\\Delta\\vec r$ with $\\Delta\\vec r = \\vec r_f - \\vec r_i$",
                "$\\tfrac12 m v_f^2 - \\tfrac12 m v_i^2 = W$, so $v_f^2 = v_i^2 + 2W/m$"])


def gen_vecwork_forward(rng):
    return make_vecwork_forward(draw_vecwork_forward(rng))


def draw_vecwork_segments(rng: random.Random) -> dict:
    comp = lambda lo, hi: float(rng.randrange(lo, hi))      # noqa: E731
    r0 = tuple(comp(-3, 4) for _ in range(3))
    r1 = tuple(a + comp(-2, 6) for a in r0)
    r2 = tuple(a + comp(-2, 6) for a in r1)
    F1 = tuple(float(rng.randrange(1, 11)) * rng.choice([1, 1, -1]) for _ in range(3))
    F2 = tuple(float(rng.randrange(1, 11)) * rng.choice([1, 1, -1]) for _ in range(3))
    return {"m": float(rng.randrange(4, 13)), "r0": r0, "r1": r1, "r2": r2, "F1": F1, "F2": F2,
            "ask": rng.choice(["vf", "vi"]), "v": rng.randrange(20, 61) / 10}


def make_vecwork_segments(sp_: dict) -> Question:
    m, r0, r1, r2, F1, F2, ask, v = (sp_[k] for k in ("m", "r0", "r1", "r2", "F1", "F2", "ask", "v"))
    r0, r1, r2, F1, F2 = (tuple(x) for x in (r0, r1, r2, F1, F2))
    d1 = tuple(b - a for a, b in zip(r0, r1))
    d2 = tuple(b - a for a, b in zip(r1, r2))
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))      # noqa: E731
    W1, W2 = dot(F1, d1), dot(F2, d2)
    W = W1 + W2
    sgn = 1 if ask == "vf" else -1
    v2 = v * v + sgn * 2 * W / m
    if not (v2 >= 1.0 and abs(W) > 5 and abs(W1) > 3 and abs(W2) > 3 and abs(2 * W / m) > 0.3 * v * v):
        raise Retry
    key = math.sqrt(v2)
    Fsum = tuple(a + b for a, b in zip(F1, F2))
    dtot = tuple(b - a for a, b in zip(r0, r2))
    cands = mixed(sp_, [
        _o(v * v + sgn * 2 * W1 / m, "Used only the work of the first force", "only1"),
        _o(v * v + sgn * 2 * W2 / m, "Used only the work of the second force", "only2"),
    ], [
        _o(v * v + sgn * 2 * dot(Fsum, dtot) / m, "Applied both forces over the whole trip, (F_1 + F_2)·(r_2 - r_0)", "whole_trip"),
        _o(v * v + sgn * 2 * (W1 - W2) / m, "Subtracted the second work instead of adding it", "minus2"),
        _o(v * v - sgn * 2 * W / m, "Sign error: the work went the wrong way in the energy principle", "sign"),
        _o(v * v + sgn * W / m, "Dropped the 1/2 of the kinetic energy", "no_half"),
        _o(v * v + sgn * 2 * dot(F1, dtot) / m, "Used the first force over the whole trip", "F1_whole"),
    ])
    known, unknown = ("initial", "final") if ask == "vf" else ("final", "initial")
    stem = (f"An object with mass ${sci(m)}\\ \\mathrm{{kg}}$ moves in outer space from $\\vec r_0 = {vin(r0)}\\ \\mathrm{{m}}$ to "
            f"$\\vec r_1 = {vin(r1)}\\ \\mathrm{{m}}$ while a single constant force $\\vec F_1 = {vin(F1)}\\ \\mathrm{{N}}$ acts on it. It then moves from "
            f"$\\vec r_1$ to $\\vec r_2 = {vin(r2)}\\ \\mathrm{{m}}$ while a different single constant force $\\vec F_2 = {vin(F2)}\\ \\mathrm{{N}}$ acts on it "
            f"($\\vec F_1$ no longer acts). Its {known} speed (at ${'\\vec r_0' if ask == 'vf' else '\\vec r_2'}$) is ${sci(v)}\\ \\mathrm{{m/s}}$. "
            f"What is its {unknown} speed?")
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$", f"$\\vec F_1 = {vin(F1)}\\ \\mathrm{{N}}$ from $\\vec r_0 = {vin(r0)}$ to $\\vec r_1 = {vin(r1)}\\ \\mathrm{{m}}$",
             f"$\\vec F_2 = {vin(F2)}\\ \\mathrm{{N}}$ from $\\vec r_1$ to $\\vec r_2 = {vin(r2)}\\ \\mathrm{{m}}$", f"${'v_i' if ask == 'vf' else 'v_f'} = {sci(v)}\\ \\mathrm{{m/s}}$"]
    fsym = "v_f" if ask == "vf" else "v_i"
    return Question(
        archetype="wep.vecwork_segments", topic="WEP", stem=stem, given=given, find=f"${fsym}$",
        options=pick(sp_, right(key, unit="m/s"), *cands),
        worked=(f"$W_1 = \\vec F_1\\cdot(\\vec r_1 - \\vec r_0) = {sci(W1)}\\ \\mathrm{{J}}$, $W_2 = \\vec F_2\\cdot(\\vec r_2 - \\vec r_1) = {sci(W2)}\\ \\mathrm{{J}}$; "
                f"$\\tfrac12 m v_f^2 - \\tfrac12 m v_i^2 = W_1 + W_2 = {sci(W)}\\ \\mathrm{{J}}$, so $\\F{{{fsym}}} = \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$"),
        answer=key, meta={"spec": {**sp_, "r0": list(r0), "r1": list(r1), "r2": list(r2), "F1": list(F1), "F2": list(F2)}}, source=SRC_VEC_SEG,
        twist=f"{lever_name(5)}: two forces act, each only along its own segment of the path, so the work is a sum of two dot products.",
        method=["Each force does work only along its own segment: $W_1 = \\vec F_1\\cdot\\Delta\\vec r_1$, $W_2 = \\vec F_2\\cdot\\Delta\\vec r_2$",
                "Energy principle for the whole trip: $\\tfrac12 m v_f^2 - \\tfrac12 m v_i^2 = W_1 + W_2$"])


def gen_vecwork_segments(rng):
    return make_vecwork_segments(draw_vecwork_segments(rng))


# ================================================================== final P12 tweak: maximum stretch (speed zero there), horizontal or vertical
SRC_SMAX = "Practice Final 12 (final tweak: the maximum displacement, where the speed is zero; spring horizontal or vertical)"


def draw_maxstretch(rng: random.Random) -> dict:
    form = rng.choice(["horizontal", "horizontal", "vertical"])
    k = float(rng.randrange(4, 25) * 50)
    m = float(rng.randrange(2, 9))
    s1 = rng.choice([0, 0, 1, 2, 3, 4, 5]) / 100
    return {"form": form, "m": m, "k": k, "L0": round(rng.choice([0.2, 0.25, 0.3, 0.4]), 2), "s1": s1,
            "v": rng.randrange(3, 16) / 10, "g": G}


def _smax_vert(m, k, s1, v, g, sg=1.0, half_k=0.5):
    """Largest root of (1/2) k s^2 - sg m g s = half_k m v^2 + (1/2) k s1^2 - sg m g s1 (stretch s measured downward)."""
    C = half_k * m * v * v + 0.5 * k * s1 * s1 - sg * m * g * s1
    disc = (sg * m * g) ** 2 + 2 * k * C
    return (sg * m * g + math.sqrt(disc)) / k if disc > 0 else None


def _lean(sp_: dict, key: float, must: list, pool: list) -> tuple[list, list]:
    """Keep at most one pool slip on one side of the key (side chosen from the spec), so the key's rank among the
    options varies instead of sitting in the middle."""
    side = zlib.crc32(repr(sorted(sp_.items())).encode()) % 3
    if side == 2:
        return must, pool
    hi = side == 0
    out, seen = [], 0
    for c in pool:
        if (c.value > key) == hi:
            seen += 1
            if seen > 1:
                continue
        out.append(c)
    return must, out


def make_spring_maxstretch(sp_: dict) -> Question:
    form, m, k, L0, s1, v, g = (sp_[x] for x in ("form", "m", "k", "L0", "s1", "v", "g"))
    hor = math.sqrt(s1 * s1 + m * v * v / k)
    if form == "horizontal":
        key = hor
        if key > 0.4 or key < 0.02:
            raise Retry
        cands = mixed(sp_, [
            opt(math.sqrt(m * v * v / k), "Left out the spring energy already stored at the given stretch", "no_s1", unit="m") if s1 else
            opt(math.sqrt(2 * m * v * v / k), "Dropped the 1/2 of the kinetic energy (m v^2)", "no_half_K", unit="m"),
        ], [
            opt(s1 + math.sqrt(m * v * v / k), "Added the stretches instead of the energies", "lin", unit="m") if s1 else None,
            opt(math.sqrt(s1 * s1 + 2 * m * v * v / k), "Dropped the 1/2 of the kinetic energy (m v^2)", "no_half_K", unit="m") if s1 else None,
            opt(math.sqrt(s1 * s1 + m * v * v / (2 * k)), "Dropped the 1/2 of the spring energy (k s^2)", "no_half_U", unit="m"),
            opt(L0 + key, "Gave the length of the spring, not its stretch", "length", unit="m"),
            opt(m * v * v / k + s1 * s1, "Forgot the square root", "no_sqrt", unit="m") if m * v * v / k + s1 * s1 > 0.005 else None,
            opt(math.sqrt(m * v * v / k) / 2 + s1, "Halved the amplitude", "half_amp", unit="m"),
            opt(2 * key, "Gave the distance between the two turning points (twice the maximum stretch)", "p2p", unit="m"),
        ])
        lean = _lean(sp_, key, *cands)
        where = ("at its relaxed length" if s1 == 0 else f"stretched by ${sci(s1)}\\ \\mathrm{{m}}$")
        stem = (f"A ${sci(m)}\\ \\mathrm{{kg}}$ block is attached to a horizontal spring, which is attached to a wall. The spring has a stiffness of "
                f"${sci(k)}\\ \\mathrm{{N/m}}$ and a relaxed length of ${sci(L0)}\\ \\mathrm{{m}}$. The block slides with negligible friction. When the spring is {where}, "
                f"the block is moving away from the wall with speed ${sci(v)}\\ \\mathrm{{m/s}}$. What is the maximum stretch of the spring?")
        worked = (f"At the maximum stretch the speed is zero: $\\tfrac12 m v^2 + \\tfrac12 k_s s_1^2 = \\tfrac12 k_s s_{{\\max}}^2$, so "
                  f"$\\F{{s_{{\\max}}}} = \\sqrt{{s_1^2 + m v^2/k_s}} = \\C{{{sci(key)}\\ \\mathrm{{m}}}}$")
        method = ["At the maximum displacement the block stops for an instant: $v = 0$ there", "Energy principle, block + spring: $\\tfrac12 m v^2 + \\tfrac12 k_s s_1^2 = \\tfrac12 k_s s_{\\max}^2$"]
        twist = f"{lever_name(2)}: the maximum displacement is asked; the final speed (zero) is implied."
    else:
        key = _smax_vert(m, k, s1, v, g)
        if key is None or key > 0.6 or key < 0.03:
            raise Retry
        em = _smax_vert(m, k, s1, v, g, sg=-1.0)
        cands = mixed(sp_, [
            opt(hor, "Left out the work done by Earth (used the horizontal-spring result)", "no_earth", unit="m"),
        ], [
            opt(em, "Gave gravity's work the wrong sign (Earth does positive work on a block moving down)", "earth_sign", unit="m") if em else None,
            opt(_smax_vert(m, k, s1, v, g, half_k=1.0), "Dropped the 1/2 of the kinetic energy", "no_half_K", unit="m"),
            opt(m * g / k + hor, "Added the equilibrium stretch m g / k to the horizontal-spring amplitude", "eq_plus", unit="m"),
            opt(2 * m * g / k, "Assumed it was released from rest at the relaxed length (2 m g / k)", "rest_relaxed", unit="m") if v > 0 else None,
            opt(L0 + key, "Gave the length of the spring, not its stretch", "length", unit="m"),
        ])
        where = ("at its relaxed length" if s1 == 0 else f"stretched by ${sci(s1)}\\ \\mathrm{{m}}$")
        stem = (f"A ${sci(m)}\\ \\mathrm{{kg}}$ block hangs from a vertical spring attached to the ceiling. The spring has a stiffness of ${sci(k)}\\ \\mathrm{{N/m}}$ "
                f"and a relaxed length of ${sci(L0)}\\ \\mathrm{{m}}$. When the spring is {where}, the block is moving downward with speed ${sci(v)}\\ \\mathrm{{m/s}}$. "
                f"The magnitude of the acceleration due to gravity is $g = {sci(g)}\\ \\mathrm{{m/s^2}}$. What is the maximum stretch of the spring?")
        worked = (f"Stretch $s$ measured downward. At the lowest point $v = 0$: $\\tfrac12 m v^2 + \\tfrac12 k_s s_1^2 - m g s_1 = \\tfrac12 k_s s^2 - m g s$; "
                  f"the larger root is $\\F{{s_{{\\max}}}} = \\C{{{sci(key)}\\ \\mathrm{{m}}}}$")
        method = ["At the lowest point the block stops for an instant: $v = 0$", "Block + spring + Earth: $K + U_{\\text{spring}} + U_{\\text{grav}}$ is constant, "
                  "with $U_{\\text{grav}} = -m g s$ when $s$ is measured downward", "Solve the quadratic in $s$ and keep the root below the starting point"]
        twist = f"{lever_name(2)}: the spring is vertical and the maximum stretch is asked; the speed there (zero) is implied."
    try:
        opts = pick(sp_, right(key, unit="m"), *(lean if form == "horizontal" else cands))
    except Retry:                                  # the one-sided pool lost too many near-duplicates: use every slip
        opts = pick(sp_, right(key, unit="m"), *cands)
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $k_s = {sci(k)}\\ \\mathrm{{N/m}}$, $L_0 = {sci(L0)}\\ \\mathrm{{m}}$",
             f"$v = {sci(v)}\\ \\mathrm{{m/s}}$ at stretch ${sci(s1)}\\ \\mathrm{{m}}$"] + ([f"$g = {sci(g)}\\ \\mathrm{{m/s^2}}$"] if form == "vertical" else [])
    return Question(
        archetype="wep.spring_maxstretch", topic="SPE", stem=stem, given=given, find="$s_{\\max}$",
        options=opts, worked=worked, answer=key, meta={"spec": dict(sp_)}, source=SRC_SMAX,
        twist=twist, method=method)


def gen_spring_maxstretch(rng):
    return make_spring_maxstretch(draw_maxstretch(rng))


# ================================================================== final P19 tweaks: motor lifts vertically, or pulls up a ramp with friction
SRC_MOTOR_T = "Practice Final 19 (final tweak: pulled up vertically, or along a ramp with friction)"


def draw_motor_tweak(rng: random.Random) -> dict:
    muk = rng.randrange(20, 51) / 100
    return {"form": rng.choice(["lift", "ramp", "ramp"]), "M": float(rng.randrange(5, 21)), "mus": round(muk + rng.randrange(8, 26) / 100, 2),
            "muk": muk, "th": float(rng.choice([20, 25, 30, 35, 40])), "vf": rng.randrange(10, 31) / 10, "d": rng.randrange(10, 31) / 10, "g": G}


def make_motor_tweak(sp_: dict) -> Question:
    form, M, mus, muk, th, vf, d, g = (sp_[x] for x in ("form", "M", "mus", "muk", "th", "vf", "d", "g"))
    dK = 0.5 * M * vf * vf
    if form == "lift":
        key = dK + M * g * d
        cands = mixed(sp_, [
            opt(dK, "Left out the work against gravity: the motor also raises the crate", "no_grav", unit="J"),
        ], [
            opt(M * g * d, "Forgot the kinetic energy: gravity work alone", "grav_only", unit="J"),
            opt(dK - M * g * d, "Gave gravity's work the wrong sign", "grav_sign", unit="J") if dK > M * g * d else None,
            opt(2 * dK + M * g * d, "Wrote the kinetic energy as M v^2 instead of (1/2) M v^2", "no_half", unit="J"),
            opt(dK + muk * M * g * d, "Added a friction term μ_k M g d: there is no surface pressing on a crate lifted straight up", "fric", unit="J"),
            opt(dK + 0.5 * M * g * d, "Used half the height for gravity's work", "half_h", unit="J"),
        ])
        stem = (f"A crate of mass $M = {sci(M)}\\ \\mathrm{{kg}}$ is lifted straight up by a motor and cable. The crate starts from rest and reaches a speed of "
                f"$v_f = {sci(vf)}\\ \\mathrm{{m/s}}$ after it has risen a height $h = {sci(d)}\\ \\mathrm{{m}}$. Neglect air resistance. What is the work done by the motor? "
                f"The magnitude of the acceleration due to gravity is $g = {sci(g)}\\ \\mathrm{{m/s^2}}$.")
        given = [f"$M = {sci(M)}\\ \\mathrm{{kg}}$, $g = {sci(g)}\\ \\mathrm{{m/s^2}}$", f"from rest to $v_f = {sci(vf)}\\ \\mathrm{{m/s}}$ over a rise $h = {sci(d)}\\ \\mathrm{{m}}$"]
        worked = (f"$\\Delta K = W_{{\\text{{motor}}}} + W_{{\\text{{grav}}}}$ with $W_{{\\text{{grav}}}} = -M g h = -{sci(M * g * d)}\\ \\mathrm{{J}}$; "
                  f"$\\F{{W_{{\\text{{motor}}}}}} = {sci(dK)} + {sci(M * g * d)} = \\C{{{sci(key)}\\ \\mathrm{{J}}}}$")
        method = ["System: the crate. Energy principle: $\\Delta K = W_{\\text{motor}} + W_{\\text{grav}}$", "Gravity does negative work on a rising crate: $W_{\\text{grav}} = -M g h$",
                  "$W_{\\text{motor}} = \\tfrac12 M v_f^2 + M g h$"]
    else:
        t = math.radians(th)
        Wg, Wf = M * g * d * math.sin(t), muk * M * g * math.cos(t) * d
        key = dK + Wg + Wf
        cands = mixed(sp_, [
            opt(dK + Wg + muk * M * g * d, "Used N = M g on the ramp; the normal force is M g cos θ", "no_cos", unit="J"),
            opt(dK + Wg + mus * M * g * math.cos(t) * d, "Used the static coefficient; the crate is sliding", "mus", unit="J"),
        ], [
            opt(dK + M * g * d * math.cos(t) + muk * M * g * math.sin(t) * d, "Swapped sin θ and cos θ", "swap_trig", unit="J"),
            opt(dK + Wf, "Left out the work against gravity", "no_grav", unit="J"),
            opt(dK + M * g * d + Wf, "Used the distance along the ramp as the height", "h_is_d", unit="J"),
            opt(dK + Wg - Wf, "Subtracted the friction work instead of adding it", "fric_sign", unit="J"),
            opt(dK + Wg, "Ignored friction", "no_fric", unit="J"),
            opt(2 * dK + Wg + Wf, "Wrote the kinetic energy as M v^2 instead of (1/2) M v^2", "no_half", unit="J"),
        ])
        stem = (f"A crate of mass $M = {sci(M)}\\ \\mathrm{{kg}}$ is pulled up a ramp inclined at ${th:g}^\\circ$ to the horizontal by a motor, with the cable parallel to the ramp. "
                f"The coefficients of static and kinetic friction between the crate and the ramp are $\\mu_s = {sci(mus)}$ and $\\mu_k = {sci(muk)}$. The crate starts from rest "
                f"and reaches a speed of $v_f = {sci(vf)}\\ \\mathrm{{m/s}}$ after it has moved a distance $d = {sci(d)}\\ \\mathrm{{m}}$ along the ramp. What is the work done by the motor? "
                f"The magnitude of the acceleration due to gravity is $g = {sci(g)}\\ \\mathrm{{m/s^2}}$.")
        given = [f"$M = {sci(M)}\\ \\mathrm{{kg}}$, $g = {sci(g)}\\ \\mathrm{{m/s^2}}$, ramp at ${th:g}^\\circ$", f"$\\mu_s = {sci(mus)}$, $\\mu_k = {sci(muk)}$",
                 f"from rest to $v_f = {sci(vf)}\\ \\mathrm{{m/s}}$ over $d = {sci(d)}\\ \\mathrm{{m}}$ along the ramp"]
        worked = (f"$N = M g\\cos\\theta$; $\\Delta K = W_{{\\text{{motor}}}} - M g d\\sin\\theta - \\mu_k M g\\cos\\theta\\,d$, so "
                  f"$\\F{{W_{{\\text{{motor}}}}}} = {sci(dK)} + {sci(Wg)} + {sci(Wf)} = \\C{{{sci(key)}\\ \\mathrm{{J}}}}$")
        method = ["System: the crate. $\\Delta K = W_{\\text{motor}} + W_{\\text{grav}} + W_{\\text{fric}}$",
                  "On the ramp the normal force is $M g\\cos\\theta$, so kinetic friction is $\\mu_k M g\\cos\\theta$ ($\\mu_s$ is a distractor)",
                  "The crate rises $d\\sin\\theta$: $W_{\\text{grav}} = -M g d\\sin\\theta$"]
    return Question(
        archetype="wep.motor_tweak", topic="MTR", stem=stem, given=given, find="$W_{\\text{motor}}$",
        options=pick(sp_, right(key, unit="J"), *cands), worked=worked, answer=key, meta={"spec": dict(sp_)}, source=SRC_MOTOR_T, method=method,
        twist=f"{lever_name(5)}: " + ("the motor lifts the crate straight up, so gravity does work instead of friction." if form == "lift"
                                      else "the crate is pulled up a ramp, so gravity does work and the normal force is M g cos θ."))


def gen_motor_tweak(rng):
    return make_motor_tweak(draw_motor_tweak(rng))


ARCHETYPES = [
    Archetype("wep.spring_speed", "SPE", "Horizontal spring released from a stretch: speed at a smaller stretch", gen_spring_speed),
    Archetype("wep.vecwork", "WEP", "Constant vector force over a displacement: initial speed from the final speed", gen_vecwork),
    Archetype("wep.motor", "MTR", "Motor pulls a crate against kinetic friction: work by the motor", gen_motor),
    Archetype("wep.spring_vertical", "SPE", "Vertical spring and block: speed at a given stretch (Earth does work)", gen_spring_vertical,
              "vertical", 5),
    Archetype("wep.spring_vmax", "SPE", "Spring and block: maximum speed", gen_spring_vmax, "vmax", 2),
    Archetype("wep.spring_maxstretch", "SPE", "Spring and block, horizontal or vertical: maximum stretch", gen_spring_maxstretch, "max_stretch", 2),
    Archetype("wep.vecwork_forward", "WEP", "Constant vector force: final speed from the initial speed", gen_vecwork_forward, "forward", 2),
    Archetype("wep.vecwork_segments", "WEP", "Two forces on two segments of the path: final or initial speed", gen_vecwork_segments, "segments", 5),
    Archetype("wep.motor_tweak", "MTR", "Motor lifts a crate straight up, or pulls it up a ramp with friction: work by the motor", gen_motor_tweak, "lift_ramp", 5),
]

DIFFICULTY = {"wep.spring_speed": 1.8, "wep.vecwork": 2.0, "wep.motor": 2.2, "wep.spring_vertical": 2.6, "wep.spring_vmax": 2.2,
              "wep.spring_maxstretch": 2.4, "wep.vecwork_forward": 1.8, "wep.vecwork_segments": 2.4, "wep.motor_tweak": 2.6}
