"""Slot IMP: impulse and average force (practice-final problems 3, 8, 9 and their published tweaks).

PF8: a ball at rest is kicked with a constant force F for a time dt: v = F dt / m.
PF9: the net force on the ball once it is rolling is the resistance, opposite the velocity: -v_hat.
PF3: crash test: v_avg = v_i / 2, dt = d / v_avg, F = m v_i / dt.
  imp.kick_v        lever 0  PF8
  imp.fnet_dir      lever 0  PF9
  imp.kick_moving   lever 5  final P8-9 tweak: the ball is already moving; find the impulse, v_f or its unit vector
  imp.crash         lever 0  PF3
  imp.crash_object  lever 1  final P3 tweaks: another object, the compression d given directly, or a vertical drop (weight matters)
Every archetype has a module-level make_*(spec) builder. The independent solver is tests/solver_imp.py.
"""
from __future__ import annotations

import math
import random
import zlib

from .base import Archetype, Option, Question, Retry, build, fmt_num, lever_name, opt, qty, right, vecq

PUNIT = "kg\\cdot m/s"
SRC_V = "Practice Final 8"
SRC_DIR = "Practice Final 9"
SRC_CRASH = "Practice Final 3"
SRC_OBJ = "Practice Final 3 (final tweak: another object, the compression given directly, or a vertical drop)"


def _mix(sp_: dict, must: list[Option], pool: list[Option]) -> list[Option]:
    rr = random.Random(zlib.crc32(repr(sorted((k, str(v)) for k, v in sp_.items())).encode()))
    pool = list(pool)
    rr.shuffle(pool)
    return must + pool


def _spread(sp_: dict, small: list[Option], large: list[Option], ks=(1, 2, 3)) -> list[Option]:
    """Four distractors: k from the `small` list (answers below the key) and 4 - k from the `large` list (above it), k drawn
    uniformly from ks by the spec (crc32), so the key's rank among the options is not always the same."""
    rr = random.Random(zlib.crc32(repr(sorted((k, str(v)) for k, v in sp_.items())).encode()))
    k = rr.choice([x for x in ks if x <= len(small) and 4 - x <= len(large)])
    sm, lg = list(small), list(large)
    rr.shuffle(sm)
    rr.shuffle(lg)
    return sm[:k] + lg[:4 - k] + sm[k:] + lg[4 - k:]


def _v(v) -> tuple:
    return tuple(float(c) for c in v)


def _nrm(v) -> float:
    return math.sqrt(sum(c * c for c in v))


def _unit(v) -> tuple:
    n = _nrm(v)
    return tuple(c / n for c in v)


def _sw(v) -> tuple:                       # swap the x and z components (the ground plane of the kick problems)
    return (v[2], v[1], v[0])


def _sxy(v) -> tuple:                      # swap the x and y components
    return (v[1], v[0], v[2])


def _neg(v) -> tuple:
    return tuple(-c for c in v)


def _vtxt(v, unit: str = "", sig: int = 2) -> str:
    return vecq(_v(v), unit, sig)


def _vo(v, why: str, trap: str, unit: str = "") -> Option:
    return opt(_v(v), why, trap, text=_vtxt(v, unit))


def _pick_four(sp_, printed, extra, full):
    return _mix(sp_, printed, extra) if full else _mix(sp_, [], printed + extra)


# ------------------------------------------------------------------ PF8 / PF9: the kick
def draw_kick(rng: random.Random) -> dict:
    m = float(rng.randrange(1, 7))
    fx, fz = float(rng.randrange(3, 11)), float(rng.randrange(3, 11))
    if fx == fz:
        raise Retry
    sx, sz = rng.choice([1, -1]), rng.choice([1, -1])
    return {"m": m, "F": (sx * fx, 0.0, sz * fz), "dt": round(rng.randrange(1, 7) * 0.05, 2)}


def _kick_given(sp_: dict) -> str:
    m, F, dt = sp_["m"], _v(sp_["F"]), sp_["dt"]
    return (f"You kick a ball of mass $m = {m:.1f}\\ \\mathrm{{kg}}$ that was initially at rest with a force "
            f"$\\vec F = {vecq(F, 'N', 2)[1:-1]}$ so that the ball is now rolling on a horizontal grass field")


def make_kick_v(sp_: dict, full: bool = True) -> Question:
    m, F, dt = sp_["m"], _v(sp_["F"]), sp_["dt"]
    key = tuple(round(c * dt / m, 12) for c in F)
    if abs(abs(F[0]) - abs(F[2])) < 1e-9:
        raise Retry
    k = lambda x: tuple(x * c for c in key)      # noqa: E731
    printed = [
        _vo(k(-1), "Reversed the sign of the velocity", "neg", "m/s"),
        _vo(_neg(_sw(key)), "Reversed the sign and swapped the x and z components", "neg_swap", "m/s"),
        _vo(_sw(key), "Swapped the x and z components", "swap", "m/s"),
        _vo(k(0.5), "Used half the impulse, an extra factor of 2 in the denominator", "half", "m/s"),
    ]
    extra = [
        _vo(tuple(c / m for c in F), "Left out the duration of the kick: F/m", "no_dt", "m/s"),
        _vo(tuple(c * dt for c in F), "Gave the impulse $F\\,\\Delta t$ and forgot to divide by the mass", "no_m", "m/s"),
        _vo(k(2), "Doubled the answer (used twice the kick duration)", "dbl", "m/s"),
    ]
    stem = (f"{_kick_given(sp_)}. What is the velocity of the ball after the kick if the duration of the kick is $\\Delta t = {dt:g}\\ \\mathrm{{s}}$? "
            "Select the closest answer.")
    given = [f"$m = {m:.1f}\\ \\mathrm{{kg}}$, initially at rest", f"$\\vec F = {vecq(F, 'N', 2)[1:-1]}$ (constant during the kick)", f"$\\Delta t = {dt:g}\\ \\mathrm{{s}}$"]
    return Question(
        archetype="imp.kick_v", topic="IMP", stem=stem, given=given, find="velocity of the ball after the kick",
        options=build(right(_v(key), text=_vtxt(key, "m/s")), _pick_four(sp_, printed, extra, full)),
        worked=(f"$\\Delta\\vec p = \\vec F_{{\\text{{net}}}}\\Delta t \\Rightarrow m\\vec v = \\vec F\\,\\Delta t \\Rightarrow \\F{{\\vec v}} = \\dfrac{{{vecq(F, '', 2)[1:-1]}\\,({dt:g})}}{{{m:.1f}}} "
                f"= \\C{{{_vtxt(key, 'm/s')[1:-1]}}}$"),
        answer=_v(key), meta={"spec": {**sp_, "F": F}}, source=SRC_V,
        method=["The ball starts at rest, so $\\vec p_i = 0$ and $\\Delta\\vec p = \\vec p_f = m\\vec v_f$",
                "During the kick the force is constant: $\\Delta\\vec p = \\vec F_{\\text{net}}\\,\\Delta t$",
                "$\\vec v_f = \\vec F\\,\\Delta t/m$, component by component"])


def gen_kick_v(rng):
    return make_kick_v(draw_kick(rng), full=False)


def _roll_options(sp_, key, kick_dir, full, v0_form=False, raw=None):
    """Distractors for 'direction of the net force on the rolling ball / drag opposite the velocity'."""
    one = (-key[0], key[1], key[2])
    grav = _vo((0.0, -1.0, 0.0), "Gave the direction of the weight: the normal force cancels it, and the resistance is what acts" if not v0_form
               else "Gave the direction of the weight instead of the drag", "gravity")
    if v0_form:
        printed = [
            _vo(kick_dir, "Pointed the force along the velocity instead of against it", "kick_dir"),
            _vo(_sxy(key), "Swapped the x and y components of the direction", "swap"),
            _vo(raw, "Gave the opposite of the velocity without scaling it to a unit vector", "unnorm"),
            _vo(_neg(raw), "Gave the velocity itself, neither reversed nor scaled to a unit vector", "unnorm_pos"),
        ]
        extra = [grav, _vo(one, "Reversed only the sign of the x component", "one_sign")]
    else:
        printed = [
            _vo(kick_dir, "Pointed the force along the kick, the direction the ball is moving", "kick_dir"),
            _vo(_sw(key), "Swapped the x and z components of the direction", "swap"),
            _vo(_sw(kick_dir), "Pointed along the kick and swapped the x and z components", "kick_swap"),
            grav,
        ]
        extra = [_vo(one, "Reversed only the sign of the x component", "one_sign")]
    return _pick_four(sp_, printed, extra, full)


def make_fnet_dir(sp_: dict, full: bool = True) -> Question:
    m, F, dt = sp_["m"], _v(sp_["F"]), sp_["dt"]
    if abs(abs(F[0]) - abs(F[2])) < 1e-9:
        raise Retry
    fu = _unit(F)
    key = _neg(fu)
    stem = (f"{_kick_given(sp_)}. (The kick lasts $\\Delta t = {dt:g}\\ \\mathrm{{s}}$; the $y$ axis points up.) What is the direction of the net force "
            "acting on the rolling ball immediately after it is kicked? Select the closest answer.")
    given = [f"$m = {m:.1f}\\ \\mathrm{{kg}}$", f"kick: $\\vec F = {vecq(F, 'N', 2)[1:-1]}$ for $\\Delta t = {dt:g}\\ \\mathrm{{s}}$", "ball rolling on horizontal grass, $y$ up"]
    return Question(
        archetype="imp.fnet_dir", topic="IMP", stem=stem, given=given, find="direction of the net force on the rolling ball",
        options=build(right(_v(key), text=_vtxt(key)), _roll_options(sp_, key, fu, full)),
        worked=(f"after the kick the kick force is gone; weight and the normal force cancel; the grass resists the motion, opposite $\\vec v \\parallel \\vec F$: "
                f"$\\F{{\\hat F_{{\\text{{net}}}}}} = -\\dfrac{{\\vec F}}{{|\\vec F|}} = \\C{{{_vtxt(key)[1:-1]}}}$"),
        answer=_v(key), meta={"spec": {**sp_, "F": F}}, source=SRC_DIR,
        method=["Once the kick is over, the kick force is gone: it acts only during the contact",
                "Vertical forces (weight, normal force) cancel; the one horizontal force is the grass's resistance, opposite the velocity",
                "The ball's velocity is along the kick, so $\\hat F_{\\text{net}} = -\\hat v = -\\vec F/|\\vec F|$"])


def gen_fnet_dir(rng):
    return make_fnet_dir(draw_kick(rng), full=False)


# ------------------------------------------------------------------ tweak (final P8-9): the ball is already moving (lever 5)
SRC_MOVE = "Practice Final 8-9 (final tweak: initial velocity given; find the impulse, the final velocity or its unit vector)"


def draw_kick_moving(rng: random.Random) -> dict:
    d = draw_kick(rng)
    comp = lambda: rng.choice([-1, 1]) * rng.randrange(2, 13) / 10      # noqa: E731
    return {**d, "v0": (comp(), 0.0, comp()), "ask": rng.choice(["dp", "vf", "vf", "vhat"])}


def make_kick_moving(sp_: dict) -> Question:
    m, F, dt, v0, ask = sp_["m"], _v(sp_["F"]), sp_["dt"], _v(sp_["v0"]), sp_["ask"]
    imp_ = tuple(c * dt for c in F)
    dv = tuple(c / m for c in imp_)
    vf = tuple(a + b for a, b in zip(v0, dv))
    if _nrm(vf) < 0.15 or _nrm(dv) < 0.1:
        raise Retry
    g = (f"A ball of mass $m = {m:g}\\ \\mathrm{{kg}}$ is rolling on a horizontal grass field with velocity $\\vec v_i = {_vtxt(v0, 'm/s')[1:-1]}$ "
         f"($y$ points up). You kick it with a constant force $\\vec F = {vecq(F, 'N', 2)[1:-1]}$ that lasts $\\Delta t = {dt:g}\\ \\mathrm{{s}}$; "
         "during the kick the kicking force is much larger than any other horizontal force. ")
    given = [f"$m = {m:g}\\ \\mathrm{{kg}}$", f"$\\vec v_i = {_vtxt(v0, 'm/s')[1:-1]}$", f"$\\vec F = {vecq(F, 'N', 2)[1:-1]}$ for $\\Delta t = {dt:g}\\ \\mathrm{{s}}$"]
    pi = tuple(m * c for c in v0)
    if ask == "dp":
        key, unit = imp_, PUNIT
        cands = [
            _vo(tuple(a + b for a, b in zip(pi, imp_)), "Gave the final momentum $\\vec p_f = \\vec p_i + \\vec F\\Delta t$, not the change", "pf", PUNIT),
            _vo(dv, "Divided by the mass: that is the change in velocity, not in momentum", "dv", PUNIT),
            _vo(_neg(imp_), "Reversed the sign of the impulse", "neg", PUNIT),
            _vo(_sw(imp_), "Swapped the x and z components", "swap", PUNIT),
            _vo(tuple(a - b for a, b in zip(imp_, pi)), "Subtracted the initial momentum from $\\vec F\\Delta t$", "minus_pi", PUNIT),
            _vo(F, "Left out the duration: gave $\\vec F$ itself", "no_dt", PUNIT),
        ]
        stem = g + "What is the change in momentum $\\Delta\\vec p$ of the ball during the kick? Select the closest answer."
        find = "$\\Delta\\vec p$ during the kick"
        worked = f"$\\F{{\\Delta\\vec p}} = \\vec F_{{\\text{{net}}}}\\,\\Delta t = {vecq(F, '', 2)[1:-1]}({dt:g}) = \\C{{{_vtxt(key, PUNIT)[1:-1]}}}$ (the initial velocity does not matter)"
        method = ["Momentum principle: $\\Delta\\vec p = \\vec F_{\\text{net}}\\,\\Delta t$", "The impulse depends only on the force and its duration, not on how fast the ball was already moving"]
    elif ask == "vf":
        key, unit = vf, "m/s"
        cands = [
            _vo(dv, "Forgot the initial velocity: $\\vec F\\Delta t/m$ is only the change", "no_vi", "m/s"),
            _vo(tuple(a - b for a, b in zip(v0, dv)), "Subtracted the velocity change instead of adding it", "minus", "m/s"),
            _vo(tuple(a + b for a, b in zip(v0, imp_)), "Added the impulse $\\vec F\\Delta t$ to the velocity without dividing by the mass", "no_m", "m/s"),
            _vo(_sw(vf), "Swapped the x and z components", "swap", "m/s"),
            _vo(tuple(a + b / 2 for a, b in zip(v0, dv)), "Used half the impulse", "half", "m/s"),
            _vo(_neg(vf), "Reversed the sign of the answer", "neg", "m/s"),
        ]
        stem = g + "What is the velocity of the ball just after the kick? Select the closest answer."
        find = "$\\vec v_f$ just after the kick"
        worked = (f"$\\vec p_f = \\vec p_i + \\vec F\\Delta t \\Rightarrow \\F{{\\vec v_f}} = \\vec v_i + \\dfrac{{\\vec F\\,\\Delta t}}{{m}} = {_vtxt(v0)[1:-1]} + {_vtxt(dv)[1:-1]} "
                  f"= \\C{{{_vtxt(vf, 'm/s')[1:-1]}}}$")
        method = ["Momentum principle: $\\vec p_f = \\vec p_i + \\vec F_{\\text{net}}\\,\\Delta t$", "Divide by $m$: $\\vec v_f = \\vec v_i + \\vec F\\Delta t/m$, component by component"]
    else:
        key, unit = _unit(vf), ""
        cands = [
            _vo(_unit(F), "Gave the direction of the kick, as if the ball started at rest", "kick_dir"),
            _vo(_unit(v0), "Gave the direction of the initial velocity", "vi_dir"),
            _vo(_neg(_unit(vf)), "Reversed the sign", "neg"),
            _vo(_sw(_unit(vf)), "Swapped the x and z components", "swap"),
            _vo(_unit(tuple(a - b for a, b in zip(v0, dv))), "Subtracted the velocity change instead of adding it", "minus"),
            _vo(_unit(tuple(a + b for a, b in zip(v0, imp_))), "Added $\\vec F\\Delta t$ to the velocity without dividing by the mass", "no_m"),
        ]
        stem = g + "What is the unit vector in the direction of the ball's velocity just after the kick? Select the closest answer."
        find = "$\\hat v_f$ just after the kick"
        worked = (f"$\\vec v_f = \\vec v_i + \\vec F\\Delta t/m = {_vtxt(vf, 'm/s')[1:-1]}$, $|\\vec v_f| = {fmt_num(_nrm(vf))}\\ \\mathrm{{m/s}}$, "
                  f"$\\F{{\\hat v_f}} = \\vec v_f/|\\vec v_f| = \\C{{{_vtxt(key)[1:-1]}}}$")
        method = ["Find $\\vec v_f = \\vec v_i + \\vec F\\Delta t/m$ first", "A unit vector is the vector divided by its magnitude"]
    return Question(
        archetype="imp.kick_moving", topic="IMP", stem=stem, given=given, find=find,
        options=build(right(_v(key), text=_vtxt(key, unit)), _mix(sp_, [], cands)), worked=worked, answer=_v(key),
        meta={"spec": {**sp_, "F": F, "v0": v0}}, source=SRC_MOVE, method=method,
        twist=f"{lever_name(5)}: the ball is already moving before the kick, so the initial momentum is no longer zero.")


def gen_kick_moving(rng):
    return make_kick_moving(draw_kick_moving(rng))


# ------------------------------------------------------------------ PF3: crash test (lever 0)
def draw_crash(rng: random.Random) -> dict:
    d = rng.randrange(20, 81) / 100
    L0 = rng.randrange(290, 481) / 100
    return {"m": float(rng.randrange(20, 41) * 50), "v": float(rng.randrange(15, 26)), "L0": L0, "Lf": round(L0 - d, 2)}


def _crash_cands(sp_, m, v, d, L0, Lf, K, full):
    small = [
        opt(K / 2, "Used the average speed for the speed change too, a second factor of 1/2", "half_p", unit="N"),
        opt(m * v * v / (2 * L0), "Used the car's original length as the distance over which the force acts", "length0", unit="N"),
        opt(m * v * v / (2 * Lf), "Used the smashed car's length as the distance over which the force acts", "lengthf", unit="N"),
        opt(m * v / (d * v / 2), "Multiplied instead of dividing: time = distance times average speed", "multiplied", unit="N"),
    ]
    large = [
        opt(2 * K, "Used the initial speed instead of the average speed to find the time of the crash", "v_i_time", unit="N"),
        opt(4 * K, "Assumed the car rebounds at the same speed and used the initial speed for the time", "rebound", unit="N"),
        opt(8 * K, "Assumed a rebound, used the initial speed for the time, and used half the crushed distance", "rebound_half_d", unit="N"),
    ]
    if full:
        return [large[0], small[0], large[1], large[2]]          # the four practice-final options: 2K, K/2, 4K, 8K
    return _spread(sp_, small, large)


def make_crash(sp_: dict, full: bool = True) -> Question:
    m, v, L0, Lf = sp_["m"], sp_["v"], sp_["L0"], sp_["Lf"]
    d = L0 - Lf
    if d <= 0.05:
        raise Retry
    va = v / 2
    dt = d / va
    K = m * v / dt
    stem = (f"In a crash test, a car with a mass of ${m:g}\\ \\mathrm{{kg}}$ is initially moving at a speed of ${v:g}\\ \\mathrm{{m/s}}$ just before it collides with "
            f"a barrier. The final speed of the car after the collision is zero. The original length of the car is ${L0:.2f}\\ \\mathrm{{m}}$, but after the collision, "
            f"the smashed car is only ${Lf:.2f}\\ \\mathrm{{m}}$ long. Making the very rough approximation that the large force that the barrier exerts on the car "
            "is approximately constant during contact, determine the approximate magnitude of this force. Select the closest answer.")
    given = [f"$m = {m:g}\\ \\mathrm{{kg}}$, $v_i = {v:g}\\ \\mathrm{{m/s}}$, $v_f = 0$", f"length ${L0:.2f}\\ \\mathrm{{m}}$ before, ${Lf:.2f}\\ \\mathrm{{m}}$ after",
             "force from the barrier approximately constant during contact"]
    return Question(
        archetype="imp.crash", topic="IMP", stem=stem, given=given, find="magnitude of the barrier's force",
        options=build(right(K, unit="N"), _crash_cands(sp_, m, v, d, L0, Lf, K, full)),
        worked=(f"$v_{{\\text{{avg}}}} = \\dfrac{{{v:g} + 0}}{{2}} = {fmt_num(va)}\\ \\mathrm{{m/s}}$; $d = {L0:.2f} - {Lf:.2f} = {d:.2f}\\ \\mathrm{{m}}$; "
                f"$\\Delta t = d/v_{{\\text{{avg}}}} = {fmt_num(dt)}\\ \\mathrm{{s}}$; $\\F{{F_{{\\text{{avg}}}}}} = \\dfrac{{m\\,|\\Delta v|}}{{\\Delta t}} = \\dfrac{{({m:g})({v:g})}}{{{fmt_num(dt)}}} = \\C{{{qty(K, 'N')[1:-1]}}}$"),
        answer=K, meta={"spec": dict(sp_)}, source=SRC_CRASH,
        method=["Constant force: constant deceleration, so the average speed during the crash is $(v_i + v_f)/2$",
                "Time of the crash: $\\Delta t = d/v_{\\text{avg}}$ with $d$ the amount the car is crushed (original minus smashed length)",
                "$F_{\\text{avg}} = \\Delta p/\\Delta t = m\\,\\Delta v/\\Delta t$"])


def gen_crash(rng):
    return make_crash(draw_crash(rng), full=False)


# ------------------------------------------------------------------ other object / vertical impact (lever 1)
_HORIZ = [("a delivery truck", "a concrete barrier", [3500, 4000, 4500, 5000, 5500, 6000], (8, 16), (6.0, 8.0), (0.4, 1.0)),
          ("a go-kart", "a wall of stacked tires", [150, 170, 200, 220, 250], (8, 15), (1.8, 2.4), (0.10, 0.30)),
          ("an electric golf cart", "a padded wall", [400, 450, 500, 550, 600], (6, 10), (2.4, 3.0), (0.10, 0.30)),
          ("a loaded shopping cart", "a rigid post", [60, 70, 80, 90, 100], (3, 6), (0.9, 1.1), (0.04, 0.10))]
_VERT = [("a ripe watermelon", [3, 4, 5, 6, 8], (2.5, 4.0), (0.26, 0.34), (0.04, 0.12)),
         ("a sack of flour", [5, 8, 10, 12, 15, 20], (2.0, 4.0), (0.35, 0.45), (0.05, 0.15)),
         ("a hollow clay statue", [10, 15, 20, 25], (2.5, 4.5), (0.55, 0.70), (0.08, 0.20)),
         ("a crate of ripe tomatoes", [12, 16, 20, 24], (3.0, 5.0), (0.30, 0.40), (0.06, 0.18))]


def draw_object(rng: random.Random) -> dict:
    if rng.random() < 0.5:
        name, wall, ms, vr, Lr, dr = rng.choice(_HORIZ)
        L0 = round(rng.uniform(*Lr), 2)
        d = round(rng.uniform(*dr), 2)
        out = {"form": "horizontal", "obj": name, "wall": wall, "m": float(rng.choice(ms)), "v": float(rng.randrange(vr[0], vr[1] + 1)), "L0": L0, "Lf": round(L0 - d, 2), "g": 10.0}
        return _maybe_d(rng, out)
    name, ms, vr, Lr, dr = rng.choice(_VERT)
    L0 = round(rng.uniform(*Lr), 2)
    d = round(rng.uniform(*dr), 2)
    return _maybe_d(rng, {"form": "vertical", "obj": name, "m": float(rng.choice(ms)), "v": round(rng.uniform(*vr) * 2) / 2, "L0": L0, "Lf": round(L0 - d, 2), "g": 10.0})


def _maybe_d(rng: random.Random, sp_: dict) -> dict:
    """Final P3 tweak: about 40% of the time the compression d is given directly instead of the two lengths."""
    if rng.random() < 0.4:
        L0, Lf = sp_.pop("L0"), sp_.pop("Lf")
        sp_["d"] = round(L0 - Lf, 2)
    return sp_


def make_crash_object(sp_: dict) -> Question:
    form, name, m, v, g = sp_["form"], sp_["obj"], sp_["m"], sp_["v"], sp_["g"]
    direct = "d" in sp_
    L0, Lf = (None, None) if direct else (sp_["L0"], sp_["Lf"])
    d = sp_["d"] if direct else L0 - Lf
    if d <= 0.02:
        raise Retry
    K = m * v * v / (2 * d)
    W = m * g
    if form == "horizontal":
        key = K
        cands = _spread(sp_, [
            opt(K / 2, "Used the average speed for the speed change too, a second factor of 1/2", "half_p", unit="N"),
        ] + ([
            opt(m * v * v / 2, "Gave the kinetic energy (1/2) m v^2 and forgot to divide by the distance", "energy_only", unit="N"),
            opt(m * v / d, "Divided the momentum by the distance instead of by the time", "p_over_d", unit="N"),
        ] if direct else [
            opt(m * v * v / (2 * L0), "Used the object's original length as the distance over which the force acts", "length0", unit="N"),
            opt(m * v * v / (2 * Lf), "Used the crushed length as the distance over which the force acts", "lengthf", unit="N"),
        ]), [
            opt(2 * K, "Used the initial speed instead of the average speed to find the time of the crash", "v_i_time", unit="N"),
            opt(4 * K, "Assumed the object rebounds at the same speed and used the initial speed for the time", "rebound", unit="N"),
            opt(8 * K, "Assumed a rebound, used the initial speed for the time, and used half the crushed distance", "rebound_half_d", unit="N"),
        ])
        stem = (f"In a crash test, {name} with a mass of ${m:g}\\ \\mathrm{{kg}}$ is initially moving at a speed of ${v:g}\\ \\mathrm{{m/s}}$ just before it hits "
                f"{sp_['wall']}. The final speed of the object after the collision is zero. " + (f"During the collision the object is crushed by $d = {d:.2f}\\ \\mathrm{{m}}$. " if direct else
                f"Its original length is ${L0:.2f}\\ \\mathrm{{m}}$, but after the collision it is only ${Lf:.2f}\\ \\mathrm{{m}}$ long. ") + f"Making the very rough approximation that the large force that {sp_['wall']} exerts on it is approximately constant "
                "during contact, determine the approximate magnitude of this force. Select the closest answer.")
        given = [f"$m = {m:g}\\ \\mathrm{{kg}}$, $v_i = {v:g}\\ \\mathrm{{m/s}}$, $v_f = 0$", (f"crushed by $d = {d:.2f}\\ \\mathrm{{m}}$" if direct else f"length ${L0:.2f}\\ \\mathrm{{m}}$ before, ${Lf:.2f}\\ \\mathrm{{m}}$ after"), "force approximately constant during contact"]
        worked = (f"$v_{{\\text{{avg}}}} = {fmt_num(v / 2)}\\ \\mathrm{{m/s}}$; $d = {(f"{L0:.2f} - {Lf:.2f} = " if not direct else "")}{d:.2f}\\ \\mathrm{{m}}$; $\\Delta t = d/v_{{\\text{{avg}}}} = {fmt_num(d / (v / 2))}\\ \\mathrm{{s}}$; "
                  f"$\\F{{F_{{\\text{{avg}}}}}} = m\\,\\Delta v/\\Delta t = \\C{{{qty(key, 'N')[1:-1]}}}$")
        method = ["Constant force: constant deceleration, so $v_{\\text{avg}} = (v_i + v_f)/2$", "$\\Delta t = d/v_{\\text{avg}}$ with $d$ the amount the object is crushed",
                  "$F_{\\text{avg}} = m\\,\\Delta v/\\Delta t$"]
        twist = f"{lever_name(1)}: a different object ({name}) is crushed; the steps are the same as the car."
    else:
        if not 0.12 <= W / K <= 0.6:
            raise Retry
        key = K + W
        cands = _spread(sp_, [
            opt(K, "Forgot the weight: the ground's force also has to hold up the object's weight", "no_weight", unit="N"),
            opt(K - W, "Subtracted the weight instead of adding it", "minus_weight", unit="N"),
            opt(K / 2 + W, "Used the average speed for the speed change too, a second factor of 1/2", "half_p", unit="N"),
        ] + ([] if direct else [
            opt(m * v * v / (2 * L0) + W, "Used the object's original height as the distance over which the force acts", "length0", unit="N"),
        ]), [
            opt(2 * K + W, "Used the initial speed instead of the average speed to find the time of the crash", "v_i_time", unit="N"),
            opt(K + 2 * W, "Counted the weight twice", "weight_twice", unit="N"),
            opt(4 * K + W, "Assumed a rebound and used the initial speed for the time", "rebound", unit="N"),
        ])
        stem = (f"{name[0].upper() + name[1:]} of mass ${m:g}\\ \\mathrm{{kg}}$ hits the ground vertically, moving straight down at a speed of ${v:g}\\ \\mathrm{{m/s}}$ just before it "
                f"touches. It comes to rest as it is crushed" + (f" by $d = {d:.2f}\\ \\mathrm{{m}}$. " if direct else f": its height is ${L0:.2f}\\ \\mathrm{{m}}$ before and only ${Lf:.2f}\\ \\mathrm{{m}}$ at the end. ") + "Making the very rough "
                f"approximation that the force of the ground on it is approximately constant during contact, determine the approximate magnitude of this force. "
                f"Magnitude of acceleration due to gravity is ${g:g}\\ \\mathrm{{m/s^2}}$. Select the closest answer.")
        given = [f"$m = {m:g}\\ \\mathrm{{kg}}$, $v_i = {v:g}\\ \\mathrm{{m/s}}$ downward, $v_f = 0$", (f"crushed by $d = {d:.2f}\\ \\mathrm{{m}}$" if direct else f"height ${L0:.2f}\\ \\mathrm{{m}}$ before, ${Lf:.2f}\\ \\mathrm{{m}}$ after"),
                 f"$g = {g:g}\\ \\mathrm{{m/s^2}}$", "ground's force approximately constant during contact"]
        worked = (f"$d = {d:.2f}\\ \\mathrm{{m}}$, $v_{{\\text{{avg}}}} = {fmt_num(v / 2)}\\ \\mathrm{{m/s}}$, $\\Delta t = {fmt_num(d / (v / 2))}\\ \\mathrm{{s}}$; net force $F_{{\\text{{net}}}} = m\\,\\Delta v/\\Delta t = {fmt_num(K)}\\ \\mathrm{{N}}$ (up); "
                  f"$\\F{{F_{{\\text{{ground}}}}}} - mg = F_{{\\text{{net}}}} \\Rightarrow \\C{{{qty(key, 'N')[1:-1]}}}$")
        method = ["Constant deceleration: $v_{\\text{avg}} = v_i/2$, $\\Delta t = d/v_{\\text{avg}}$, so the net force is $F_{\\text{net}} = m\\,\\Delta v/\\Delta t$ (up)",
                  "Two forces act: the ground pushes up with $F_{\\text{ground}}$ and gravity pulls down with $mg$",
                  "$F_{\\text{ground}} - mg = F_{\\text{net}}$, so $F_{\\text{ground}} = m\\,\\Delta v/\\Delta t + mg$"]
        twist = f"{lever_name(1)}: the object lands vertically ({name}), so its weight adds to the momentum-change term in the ground's force."
    return Question(
        archetype="imp.crash_object", topic="IMP", stem=stem, given=given, find="magnitude of the force",
        options=build(right(key, unit="N"), cands), worked=worked, answer=key, meta={"spec": dict(sp_)}, source=SRC_OBJ, twist=twist, method=method)


def gen_crash_object(rng):
    return make_crash_object(draw_object(rng))


ARCHETYPES = [
    Archetype("imp.kick_v", "IMP", "Ball kicked from rest: velocity after the kick (vector)", gen_kick_v),
    Archetype("imp.fnet_dir", "IMP", "Rolling ball after the kick: direction of the net force (unit vector)", gen_fnet_dir),
    Archetype("imp.kick_moving", "IMP", "Ball already moving is kicked: impulse, final velocity or its unit vector", gen_kick_moving, "moving", 5),
    Archetype("imp.crash", "IMP", "Crash test: average force from the compression", gen_crash),
    Archetype("imp.crash_object", "IMP", "Other object crushed, or vertical impact on the ground: average force", gen_crash_object, "object", 1),
]

DIFFICULTY = {"imp.kick_v": 1.3, "imp.fnet_dir": 1.8, "imp.crash": 1.8, "imp.crash_object": 2.4, "imp.kick_moving": 2.0}
