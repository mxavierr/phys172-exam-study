"""Slot CIR: circular motion (the net force toward the center is M v^2 / R = M w^2 R). Practice-final problem 6 and tweaks.

  momentum principle, radial:  F_net,inward = M v^2 / R = M (2 pi / T)^2 R
  block on a spring on the verge of slipping RADIALLY INWARD: static friction is outward at its maximum, mu_s M g:
       k s - mu_s M g = M w^2 R     (s = R - L_0, the stretch)

  cir.spring_friction  PF6  unstretched length of the spring, verge of slipping inward (lever 0)
  cir.tension          PF6 final tweak: another source of the centripetal force: rotor ride, airplane vertical loop, car over a bump or
                       through a dip, bucket in a vertical circle, conical pendulum (lever 1)
The independent solver is tests/solver_cir.py."""
from __future__ import annotations

import math
import random

from . import constants
from .base import Archetype, Question, Retry, build, lever_name, opt, right
from .easyfmt import mixed, pick, sci

G = constants.G_FIELD
SRC_SF = "Practice Final 6"
SRC_TEN = "Practice Final 6 (final tweak: a different source of the centripetal force: rotor ride, vertical loop, bump or dip, bucket, conical pendulum)"


def draw_block(rng: random.Random) -> dict:
    mus = rng.randrange(25, 41) * 0.02
    return {"M": rng.randrange(10, 31) / 10, "k": float(rng.randrange(10, 26) * 10), "R": rng.randrange(10, 26) / 10, "T": rng.randrange(10, 21) / 10,
            "mus": round(mus, 2), "muk": round(mus - rng.randrange(8, 16) * 0.02, 2), "g": G}


def _block_text(sp_: dict, direction: str) -> tuple[str, list[str]]:
    M, k, R, T, mus, muk, g = (sp_[x] for x in ("M", "k", "R", "T", "mus", "muk", "g"))
    stem = (f"A small block of mass $M = {sci(M)}\\ \\mathrm{{kg}}$ is attached to a spring of stiffness $k = {sci(k)}\\ \\mathrm{{N/m}}$. The other end of the "
            f"spring is attached to a fixed point at the center of a circle on a horizontal table. The block slides on the table in a circular path of radius "
            f"$R = {sci(R)}\\ \\mathrm{{m}}$. The block moves in this circular path without slipping relative to the table, but it is on the verge of slipping "
            f"radially {direction}. The coefficient of static friction between the table and the block is $\\mu_s = {sci(mus)}$. The coefficient of kinetic friction "
            f"between the table and the block is $\\mu_k = {sci(muk)}$. The block takes $T = {sci(T)}\\ \\mathrm{{s}}$ to complete one full revolution. "
            f"What is the unstretched length of the spring? The magnitude of the acceleration due to gravity is ${sci(g)}\\ \\mathrm{{m/s^2}}$.")
    given = [f"$M = {sci(M)}\\ \\mathrm{{kg}}$, $k = {sci(k)}\\ \\mathrm{{N/m}}$, $R = {sci(R)}\\ \\mathrm{{m}}$, $T = {sci(T)}\\ \\mathrm{{s}}$",
             f"$\\mu_s = {sci(mus)}$, $\\mu_k = {sci(muk)}$, $g = {sci(g)}\\ \\mathrm{{m/s^2}}$", f"on the verge of slipping radially {direction}"]
    return stem, given


def _s_L0(sp_: dict, sign: int):
    """stretch and unstretched length: k s + sign * mu_s M g = M w^2 R (sign = -1: friction outward, inward slip)."""
    M, k, R, T, mus = (sp_[x] for x in ("M", "k", "R", "T", "mus"))
    w2R = (2 * math.pi / T) ** 2 * R
    return w2R, (M * w2R - sign * mus * M * sp_["g"]) / k


def make_spring_friction(sp_: dict) -> Question:
    M, k, R, T, mus, muk, g = (sp_[x] for x in ("M", "k", "R", "T", "mus", "muk", "g"))
    w2R = (2 * math.pi / T) ** 2 * R
    s = (M * w2R + mus * M * g) / k
    L0 = R - s
    if not (0.4 * R <= L0 <= 0.92 * R) or not muk < mus:
        raise Retry
    cands = mixed(sp_, [
        opt(R - (M * w2R + muk * M * g) / k, "Used the kinetic coefficient: on the verge of slipping, nothing slides yet, so the friction is static", "mu_k", unit="m"),
    ], [
        opt(R - M * w2R / k, "Ignored friction: balanced the spring force against M v^2 / R only", "no_fric", unit="m"),
        opt(R - mus * M * g / k, "Forgot the centripetal term: balanced the spring force against the friction only", "fric_only", unit="m"),
        opt(R - muk * M * g / k, "Forgot the centripetal term and used the kinetic coefficient", "fric_only_k", unit="m"),
        opt(R - (M * w2R - mus * M * g) / k, "Took the friction to point inward: on the verge of slipping inward it points outward", "dir_flip", unit="m"),
        opt(R + s, "Added the stretch to R instead of subtracting it", "plus_s", unit="m"),
        opt(R - (M * w2R + mus * M * g) / (2 * k), "Used half the spring force: wrote the spring force as (1/2) k s", "half_spring", unit="m"),
        opt(R - (M * w2R + 2 * mus * M * g) / k, "Counted the maximum static friction twice", "fric_twice", unit="m") if L0 > 0.45 * R and R - (M * w2R + 2 * mus * M * g) / k > 0.1 * R else None,
        opt(R - (M * w2R + M * g) / k, "Used the weight M g instead of the friction force mu_s M g", "weight_for_fric", unit="m") if R - (M * w2R + M * g) / k > 0.1 * R else None,
        opt(R - (2 * M * w2R + mus * M * g) / k, "Doubled the centripetal term: used 2 M v^2 / R", "twice_cent", unit="m") if R - (2 * M * w2R + mus * M * g) / k > 0.1 * R else None,
        opt(R - (M * w2R + (mus + muk) * M * g) / k, "Added the maximum static and the kinetic friction", "both_mu", unit="m") if R - (M * w2R + (mus + muk) * M * g) / k > 0.1 * R else None,
    ])
    stem, given = _block_text(sp_, "inward")
    return Question(
        archetype="cir.spring_friction", topic="CIR", stem=stem, given=given, find="$L_0$, the unstretched length of the spring",
        options=pick(sp_, right(L0, unit="m"), *cands),
        worked=(f"$\\omega = 2\\pi/T = {sci(2 * math.pi / T)}\\ \\mathrm{{rad/s}}$; inward: $k s - \\mu_s M g = M\\omega^2 R$, so "
                f"$s = (M\\omega^2R + \\mu_s M g)/k = ({sci(M * w2R)} + {sci(mus * M * g)})/\\G{{{sci(k)}}} = {sci(s)}\\ \\mathrm{{m}}$ and "
                f"$\\F{{L_0}} = R - s = \\G{{{sci(R)}}} - {sci(s)} = \\C{{{sci(L0)}\\ \\mathrm{{m}}}}$"),
        answer=L0, meta={"spec": dict(sp_)}, source=SRC_SF,
        method=["Block as the point particle; momentum principle along the radius: $F_{\\text{net,inward}} = M v^2/R = M\\omega^2 R$ with $\\omega = 2\\pi/T$",
                "Verge of slipping radially inward: the spring pulls inward harder than the circular motion needs, so STATIC friction is at its maximum and points OUTWARD: "
                "$k s - \\mu_s M g = M\\omega^2 R$ ($\\mu_k$ is a distractor)",
                "Stretch $s = R - L_0$, so $L_0 = R - s$"])


def gen_spring_friction(rng):
    return make_spring_friction(draw_block(rng))


# ================================================================== lever 1: tension (or the seat's force) in place of the normal force
def draw_tension(rng: random.Random) -> dict:
    """Final P6 tweak list: rotor ride, airplane vertical loop, car over a bump or through a dip, bucket in a vertical circle,
    conical pendulum. make_tension still reads the older vine / bob / plane specs."""
    form = rng.choice(["bucket", "dip", "bump", "loop_top", "loop_bottom", "rotor", "conical"])
    if form == "bucket":
        R = rng.randrange(8, 17) / 10
        return {"form": form, "m": rng.randrange(4, 25) / 2, "R": R, "v": float(round(math.sqrt(G * R) * rng.uniform(1.25, 2.0), 1)), "g": G}
    if form in ("loop_top", "loop_bottom"):
        R = float(rng.randrange(4, 13) * 50)
        lo, hi = (1.2, 1.8) if form == "loop_top" else (0.6, 1.6)
        return {"form": form, "m": float(rng.randrange(50, 101) // 5 * 5), "R": R, "v": float(round(math.sqrt(G * R) * rng.uniform(lo, hi))), "g": G}
    if form == "bump":
        R = float(rng.randrange(10, 41))
        return {"form": form, "m": float(rng.randrange(8, 31) * 100), "R": R, "v": float(round(math.sqrt(G * R) * rng.uniform(0.4, 0.85))), "g": G}
    if form == "rotor":
        return {"form": form, "m": float(rng.randrange(40, 101, 5)), "R": rng.randrange(20, 51) / 10, "T": rng.randrange(15, 41) / 10, "g": G,
                "ask": rng.choice(["mu", "mu", "N"])}
    if form == "conical":
        return {"form": form, "m": rng.randrange(2, 21) / 10, "L": rng.randrange(5, 21) / 10, "th": float(rng.choice([20, 25, 30, 35, 40, 45, 50, 55, 60])),
                "g": G, "ask": rng.choice(["T", "v"])}
    return {"form": form, "m": float(rng.randrange(8, 31) * 100), "R": float(rng.randrange(10, 41)), "v": float(rng.randrange(8, 25)), "g": G}


_TEN_TEXT = {
    "vine": ("Tarzan's mass is $m = {m}\\ \\mathrm{{kg}}$. The length of the vine is $L = {R}\\ \\mathrm{{m}}$. Tarzan swings on the vine, and his speed at the lowest point of "
             "the swing is $v = {v}\\ \\mathrm{{m/s}}$. The magnitude of the acceleration due to gravity is $g = {g}\\ \\mathrm{{m/s^2}}$. "
             "Find the magnitude of the tension in the vine at the lowest point.", "the tension in the vine", "Tarzan on a vine (lowest point)"),
    "bob": ("A pendulum bob, mass $m = {m}\\ \\mathrm{{kg}}$, hangs from a thin string of negligible mass. The length of the string is $L = {R}\\ \\mathrm{{m}}$. The speed of "
            "the bob at its lowest point is $v = {v}\\ \\mathrm{{m/s}}$. The magnitude of the acceleration due to gravity is $g = {g}\\ \\mathrm{{m/s^2}}$. "
            "Find the magnitude of the tension in the string at the lowest point.", "the tension in the string", "a pendulum bob (lowest point)"),
    "bucket": ("You swing a bucket of water, total mass $m = {m}\\ \\mathrm{{kg}}$, in a vertical circle of radius $R = {R}\\ \\mathrm{{m}}$ on a rope. At the top of "
               "the circle the bucket's speed is $v = {v}\\ \\mathrm{{m/s}}$ and the water stays in the bucket. The magnitude of the acceleration due to gravity is "
               "$g = {g}\\ \\mathrm{{m/s^2}}$. Find the magnitude of the tension in the rope at the top of the circle.", "the tension in the rope", "a bucket at the top of a vertical circle"),
    "plane": ("A passenger of mass $m = {m}\\ \\mathrm{{kg}}$ sits in an airplane that flies at speed $v = {v}\\ \\mathrm{{m/s}}$ along the top of a circular arc of "
              "radius $R = {R}\\ \\mathrm{{m}}$, so the center of the arc is below the plane. The magnitude of the acceleration due to gravity is "
              "$g = {g}\\ \\mathrm{{m/s^2}}$. Find the magnitude of the force the seat exerts on the passenger at the top of the arc.", "the force of the seat", "a passenger at the top of an arc"),
    "loop_top": ("A stunt plane flies a vertical loop of radius $R = {R}\\ \\mathrm{{m}}$. At the top of the loop the plane is upside down and moving at speed "
                 "$v = {v}\\ \\mathrm{{m/s}}$. A pilot of mass $m = {m}\\ \\mathrm{{kg}}$ is pressed into the seat. The magnitude of the acceleration due to gravity is "
                 "$g = {g}\\ \\mathrm{{m/s^2}}$. Find the magnitude of the force the seat exerts on the pilot at the top of the loop.", "the force of the seat",
                 "a pilot at the top of a vertical loop"),
    "loop_bottom": ("A stunt plane flies a vertical loop of radius $R = {R}\\ \\mathrm{{m}}$. At the bottom of the loop it moves at speed $v = {v}\\ \\mathrm{{m/s}}$. "
                    "The pilot's mass is $m = {m}\\ \\mathrm{{kg}}$. The magnitude of the acceleration due to gravity is $g = {g}\\ \\mathrm{{m/s^2}}$. "
                    "Find the magnitude of the force the seat exerts on the pilot at the bottom of the loop.", "the force of the seat", "a pilot at the bottom of a vertical loop"),
    "bump": ("A car (and its occupants) of total mass $M = {m}\\ \\mathrm{{kg}}$ drives over a bump in the road at constant speed $v = {v}\\ \\mathrm{{m/s}}$. "
             "Near its top the bump is a circular arc of radius $R = {R}\\ \\mathrm{{m}}$. Neglect air resistance. The magnitude of the acceleration due to gravity is "
             "$g = {g}\\ \\mathrm{{m/s^2}}$. Calculate the magnitude of the normal force the road exerts on the car at the top of the bump.", "the normal force",
             "a car at the top of a bump"),
    "dip": ("An automobile (and its occupants) of total mass $M = {m}\\ \\mathrm{{kg}}$ is moving through a curved dip in the road of radius $R = {R}\\ \\mathrm{{m}}$ at a "
            "constant speed $v = {v}\\ \\mathrm{{m/s}}$. For this analysis you can neglect air resistance. Consider the automobile (and its occupants) as the system of "
            "interest. The magnitude of the acceleration due to gravity is $g = {g}\\ \\mathrm{{m/s^2}}$. Calculate the magnitude of the normal force exerted by the road "
            "on the system.", "the normal force", "a car at the bottom of a dip")}


def make_tension(sp_: dict) -> Question:
    if sp_["form"] in ("rotor", "conical"):
        return _make_rotor_conical(sp_)
    form, m, R, v, g = sp_["form"], sp_["m"], sp_["R"], sp_["v"], sp_["g"]
    c = m * v * v / R
    w = m * g
    if form in ("vine", "bob", "dip", "loop_bottom"):
        key = c + w                                            # center is above: F_net = T - m g = m v^2 / R
        raw = [("no_weight", "Left out the weight: gave only m v^2 / R", c), ("weight_only", "Left out the centripetal term: gave only the weight m g", w),
               ("sub", "Subtracted the weight (the top-of-circle result): the center of the circle is above, so the weight adds to the force needed", c - w),
               ("half_cent", "Used (1/2) m v^2 / R, mixing up the centripetal term with kinetic energy", c / 2 + w),
               ("v_lin", "Used v instead of v^2 in the centripetal term", m * v / R + w),
               ("twice_cent", "Doubled the centripetal term: used 2 m v^2 / R", 2 * c + w),
               ("no_R", "Forgot to divide by R: used m v^2 in place of m v^2 / R", m * v * v + w)]
        sign = "$F_{\\text{net}} = T - m g = m v^2/R$ (the center of the circle is above, so up is toward the center)"
        eq = f"T = m g + m v^2/R"
        carrier = {"dip": "N", "loop_bottom": "F_{\\text{seat}}"}.get(form, "T")
        note = {"dip": "the normal force", "loop_bottom": "the seat's force"}.get(form, "the tension")
        if form == "loop_bottom":
            sign = sign.replace("T - m g", "F_{\\text{seat}} - m g")
            eq = "F_{\\text{seat}} = m g + m v^2/R"
        elif form == "dip":
            sign = sign.replace("T - m g", "N - m g")
            eq = "N = m g + m v^2/R"
    elif form in ("bucket", "loop_top"):
        key = c - w
        raw = [("add", "Added the weight, as at the bottom of the circle: at the top both the tension and the weight point toward the center", c + w),
               ("no_weight", "Left out the weight: gave only m v^2 / R", c), ("weight_only", "Left out the centripetal term: gave only the weight m g", w),
               ("half_cent", "Used (1/2) m v^2 / R, mixing up the centripetal term with kinetic energy", c / 2 - w),
               ("v_lin", "Used v instead of v^2 in the centripetal term", m * v / R - w)]
        sign = "$F_{\\text{net}} = T + m g = m v^2/R$ (at the top, the center is below, so down is toward the center)"
        eq, carrier, note = "T = m v^2/R - m g", "T", "the tension"
        if form == "loop_top":
            sign = "$F_{\\text{net}} = F_{\\text{seat}} + m g = m v^2/R$ (upside down at the top: the seat pushes down, toward the center below)"
            eq, carrier, note = "F_{\\text{seat}} = m v^2/R - m g", "F_{\\text{seat}}", "the seat's force"
    else:
        key = w - c
        raw = [("add", "Added the terms, as at the bottom of a dip: at the top of an arc the weight points toward the center and the seat force away from it", w + c),
               ("no_weight", "Left out the weight: gave only m v^2 / R", c), ("weight_only", "Left out the centripetal term: gave only the weight m g", w),
               ("half_cent", "Used (1/2) m v^2 / R, mixing up the centripetal term with kinetic energy", w - c / 2),
               ("v_lin", "Used v instead of v^2 in the centripetal term", w - m * v / R)]
        sign = "$F_{\\text{net}} = m g - F_{\\text{seat}} = m v^2/R$ (at the top, the center is below, so down is toward the center)"
        eq, carrier, note = "F_{\\text{seat}} = m g - m v^2/R", "F_{\\text{seat}}", "the seat's force"
        if form == "bump":
            sign = "$F_{\\text{net}} = m g - N = m v^2/R$ (at the top of the bump, the center is below, so down is toward the center)"
            eq, carrier, note = "N = m g - m v^2/R", "N", "the normal force"
    if key <= 0:
        raise Retry
    first, op, second = (w, "+", c) if form in ("vine", "bob", "dip", "loop_bottom") else ((c, "-", w) if form in ("bucket", "loop_top") else (w, "-", c))
    cands = [opt(val, why, trap, unit="N") for trap, why, val in raw if val > 1e-9]
    text, find, what = _TEN_TEXT[form]
    stem = text.format(m=sci(m), R=sci(R), v=sci(v), g=sci(g))
    rs = "L" if form in ("vine", "bob") else "R"
    given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, ${rs} = {sci(R)}\\ \\mathrm{{m}}$ (radius of the circle), $v = {sci(v)}\\ \\mathrm{{m/s}}$, $g = {sci(g)}\\ \\mathrm{{m/s^2}}$"]
    return Question(
        archetype="cir.tension", topic="CIR", stem=stem, given=given, find=f"{find} (N)",
        options=pick(sp_, right(key, unit="N"), cands[:1], cands[1:]),
        worked=(f"${eq}$: $\\F{{{carrier}}} = {sci(first)} {op} {sci(second)}\\ \\mathrm{{N}} = \\C{{{sci(key)}\\ \\mathrm{{N}}}}$ "
                f"(with $m g = {sci(w)}\\ \\mathrm{{N}}$ and $m v^2/R = {sci(c)}\\ \\mathrm{{N}}$)"),
        answer=key, meta={"spec": dict(sp_)}, source=SRC_TEN,
        twist=(f"{lever_name(1)}: {what} replaces the block on the spring, so {note} and the weight supply the net force toward the center; "
               "$m v^2/R$ still points toward the center, which is up or down depending on where the object is."),
        method=["Momentum principle along the radius: $F_{\\text{net, toward center}} = m v^2/R$ (for a vine or string, $R = L$); first decide whether the center is above or below the object",
                sign, f"Solve for {note}: ${eq}$"])


def _make_rotor_conical(sp_: dict) -> Question:
    form, m, g = sp_["form"], sp_["m"], sp_["g"]
    if form == "rotor":
        R, T, ask = sp_["R"], sp_["T"], sp_["ask"]
        w = 2 * math.pi / T
        N = m * w * w * R
        if ask == "mu":
            key = g / (w * w * R)
            if not 0.08 <= key <= 1.2:
                raise Retry
            cands = [opt(w * w * R / g, "Inverted the ratio: wrote μ = m v²/R divided by m g", "inverted"),
                     opt(g / (w * R), "Used ω R (the speed) instead of ω² R for the centripetal acceleration", "omega_R"),
                     opt(g * T * T / R, "Left out the 2π in ω = 2π/T", "no_2pi"),
                     opt(g / (w * w * R) / 2, "Halved the friction needed", "half"),
                     opt(g * T / (2 * math.pi * R), "Used v instead of v² in m v²/R", "v_lin")]
            q, find, unit = "What is the minimum coefficient of static friction between the rider and the wall so the rider does not slide down?", "$\\mu_{s,\\min}$", None
            worked = (f"$N = m\\omega^2 R$ (the wall's push is the centripetal force), $f_s = m g \\le \\mu_s N$, so "
                      f"$\\F{{\\mu_{{s,\\min}}}} = \\dfrac{{g}}{{\\omega^2 R}}$ with $\\omega = 2\\pi/T = {sci(w)}\\ \\mathrm{{rad/s}}$: $\\C{{{sci(key)}}}$")
            method = ["Radially, only the wall pushes: $N = m v^2/R = m\\omega^2 R$", "Vertically, static friction holds the rider up: $f_s = m g$",
                      "$f_s \\le \\mu_s N$ gives $\\mu_s \\ge g/(\\omega^2 R)$"]
        else:
            key = N
            cands = [opt(m * g, "Gave the weight: the wall's normal force is horizontal and supplies the centripetal force", "weight"),
                     opt(m * w * R, "Used ω R instead of ω² R", "omega_R", unit="N"),
                     opt(N + m * g, "Added the weight to the centripetal force", "plus_weight", unit="N"),
                     opt(m * R / (T * T), "Left out the 2π in ω = 2π/T", "no_2pi", unit="N"),
                     opt(abs(N - m * g), "Subtracted the weight from the centripetal force", "minus_weight", unit="N")]
            cands[0] = opt(m * g, "Gave the weight: the wall's normal force is horizontal and supplies the centripetal force", "weight", unit="N")
            q, find, unit = "What is the magnitude of the normal force the wall exerts on the rider?", "$N$ (N)", "N"
            worked = f"$\\F{{N}} = m\\omega^2 R = m(2\\pi/T)^2 R = \\C{{{sci(key)}\\ \\mathrm{{N}}}}$"
            method = ["Radially, only the wall pushes on the rider: $N = m v^2/R = m\\omega^2 R$", "$\\omega = 2\\pi/T$"]
        stem = (f"In an amusement park rotor ride, riders stand against the inside wall of a vertical cylinder of radius $R = {sci(R)}\\ \\mathrm{{m}}$ that spins about its axis, "
                f"making one revolution every $T = {sci(T)}\\ \\mathrm{{s}}$. When the floor drops away, a rider of mass $m = {sci(m)}\\ \\mathrm{{kg}}$ stays pinned to the wall. "
                f"The magnitude of the acceleration due to gravity is $g = {sci(g)}\\ \\mathrm{{m/s^2}}$. " + q)
        given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $R = {sci(R)}\\ \\mathrm{{m}}$, $T = {sci(T)}\\ \\mathrm{{s}}$ per revolution", f"$g = {sci(g)}\\ \\mathrm{{m/s^2}}$"]
        what = "a rider pinned to the wall of a rotor ride"
        note = "the wall's normal force supplies the centripetal force and static friction holds the rider up"
    else:
        L, th, ask = sp_["L"], sp_["th"], sp_["ask"]
        t = math.radians(th)
        if ask == "T":
            key = m * g / math.cos(t)
            cands = [opt(m * g * math.cos(t), "Multiplied by cos θ instead of dividing", "times_cos", unit="N"),
                     opt(m * g / math.sin(t), "Used sin θ: θ is measured from the vertical, so the vertical part of T is T cos θ", "sin", unit="N"),
                     opt(m * g, "Took the tension equal to the weight", "weight", unit="N"),
                     opt(m * g * math.tan(t), "Gave the horizontal (centripetal) force m g tan θ", "tan", unit="N"),
                     opt(m * g / math.cos(t) / 2, "Halved the tension", "half", unit="N")]
            q, find, unit = "What is the magnitude of the tension in the string?", "$T$ (N)", "N"
            worked = f"Vertical: $T\\cos\\theta = m g$, so $\\F{{T}} = \\dfrac{{m g}}{{\\cos\\theta}} = \\C{{{sci(key)}\\ \\mathrm{{N}}}}$"
            method = ["The bob moves in a horizontal circle: no vertical acceleration, so $T\\cos\\theta = m g$", "The horizontal part $T\\sin\\theta$ is the centripetal force"]
        else:
            r = L * math.sin(t)
            key = math.sqrt(g * r * math.tan(t))
            cands = [opt(math.sqrt(g * L * math.tan(t)), "Used the string length L as the radius of the circle (it is L sin θ)", "L_radius", unit="m/s"),
                     opt(math.sqrt(g * r / math.tan(t)), "Inverted tan θ (used T sin θ = m g)", "cot", unit="m/s"),
                     opt(math.sqrt(g * r), "Left out the tan θ: used m g as the centripetal force", "no_tan", unit="m/s"),
                     opt(g * r * math.tan(t), "Forgot the square root", "no_sqrt", unit="m/s"),
                     opt(math.sqrt(g * L * math.cos(t) * math.tan(t)), "Used L cos θ as the radius", "cos_radius", unit="m/s")]
            q, find, unit = "What is the speed of the bob?", "$v$ (m/s)", "m/s"
            worked = (f"$T\\cos\\theta = m g$ and $T\\sin\\theta = m v^2/r$ with $r = L\\sin\\theta = {sci(r)}\\ \\mathrm{{m}}$, so $\\tan\\theta = v^2/(g r)$ and "
                      f"$\\F{{v}} = \\sqrt{{g r\\tan\\theta}} = \\C{{{sci(key)}\\ \\mathrm{{m/s}}}}$")
            method = ["Vertical: $T\\cos\\theta = m g$; horizontal (toward the center): $T\\sin\\theta = m v^2/r$", "The radius of the circle is $r = L\\sin\\theta$, not $L$",
                      "Divide: $\\tan\\theta = v^2/(g r)$"]
        stem = (f"A small ball of mass $m = {sci(m)}\\ \\mathrm{{kg}}$ hangs from a light string of length $L = {sci(L)}\\ \\mathrm{{m}}$ and moves at constant speed in a horizontal circle "
                f"(a conical pendulum), with the string making an angle $\\theta = {th:g}^\\circ$ with the vertical. The magnitude of the acceleration due to gravity is "
                f"$g = {sci(g)}\\ \\mathrm{{m/s^2}}$. " + q)
        given = [f"$m = {sci(m)}\\ \\mathrm{{kg}}$, $L = {sci(L)}\\ \\mathrm{{m}}$", f"string at $\\theta = {th:g}^\\circ$ from the vertical", f"$g = {sci(g)}\\ \\mathrm{{m/s^2}}$"]
        what = "a conical pendulum"
        note = "the horizontal part of the tension supplies the centripetal force"
    return Question(
        archetype="cir.tension", topic="CIR", stem=stem, given=given, find=find, options=pick(sp_, right(key, unit=unit), cands[:1], cands[1:]),
        worked=worked, answer=key, meta={"spec": dict(sp_)}, source=SRC_TEN, method=method,
        twist=f"{lever_name(1)}: {what} replaces the block on the spring; {note}.")


def gen_tension(rng):
    return make_tension(draw_tension(rng))


ARCHETYPES = [
    Archetype("cir.spring_friction", "CIR", "Block on a spring in a horizontal circle, verge of slipping inward: unstretched length", gen_spring_friction),
    Archetype("cir.tension", "CIR", "Other sources of centripetal force: rotor, loop, bump or dip, bucket, conical pendulum", gen_tension,
              "tension", 1),
]

DIFFICULTY = {"cir.spring_friction": 2.2, "cir.tension": 2.3}
