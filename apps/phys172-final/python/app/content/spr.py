"""Slot SPR: springs in series and parallel. Practice-final problem 5 and its tweak.

  parallel (side by side):  k_eq = N k            series (end to end):  k_eq = k / N
  a set of N_p springs in parallel, N_s such sets in series:  k_eq = (N_p k) / N_s
  one spring: k = m g / x

  spr.network          PF5  the extension of the network under a multiple of the load (lever 0)
  spr.network_reverse  PF5 tweak (S22 #30, F22 #23, S23 #10, S25 #4): the REVERSED question: the equivalent stiffness of the
                       springs (series only, parallel only, or both), or the load that gives a stated extension (lever 2)
The independent solver is tests/solver_spr.py."""
from __future__ import annotations

import random

from .base import Archetype, Question, Retry, build, lever_name, opt, right
from .easyfmt import mixed, pick, sci

SRC_NET = "Practice Final 5"
SRC_REV = "Practice Final 5 (final tweak: find the new spring constant of the system)"
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}


def draw_network(rng: random.Random) -> dict:
    ns, np_ = rng.randrange(2, 7), rng.randrange(2, 9)
    return {"m1": float(rng.randrange(2, 6)), "x1": float(rng.randrange(5, 13)), "n": rng.choice([2, 2, 3, 4]), "Ns": ns, "Np": np_}


def make_network(sp_: dict) -> Question:
    m1, x1, n, Ns, Np = sp_["m1"], sp_["x1"], sp_["n"], sp_["Ns"], sp_["Np"]
    if Ns == Np:
        raise Retry
    key = n * x1 * Ns / Np                                  # x = n m g / k_eq with k_eq = Np k / Ns and k = m g / x1
    if abs(key - x1) < 0.08 * x1 or abs(key - n * x1) < 0.08 * key:
        raise Retry                                          # the key must not coincide with a "no network" slip
    cands = mixed(sp_, [
        opt(n * x1 * Np / Ns, "Swapped series and parallel: used k_eq = (N_series / N_parallel) k", "swap", unit="mm"),
    ], [
        opt(n * x1 / Np, "Ignored the series factor: used k_eq = (number in parallel) k", "no_series", unit="mm"),
        opt(x1, "Left the extension unchanged: ignored the network and the heavier load", "same", unit="mm"),
        opt(x1 * Ns / Np, "Forgot that the load is more than one mass", "no_load", unit="mm"),
        opt(n * x1 * Ns, "Ignored the parallel factor: used k_eq = k / (number in series)", "no_parallel", unit="mm"),
        opt(n * x1, "Ignored the network and used the heavier load only", "load_only", unit="mm"),
        opt(n * x1 * Ns / (Np * Np), "Divided the stiffness of the parallel set by the number in parallel twice", "np_twice", unit="mm"),
    ])
    mass = "mass" if n == 1 else "masses"
    stem = (f"When a mass of ${sci(m1)}\\ \\mathrm{{kg}}$ is suspended from a single spring, it extends a distance ${sci(x1)}\\ \\mathrm{{mm}}$. Now suppose "
            f"${n}$ of these {mass} were hung from a system of springs that contains ${Ns}$ sets of springs connected in series, where each set contains "
            f"${Np}$ springs connected in parallel. All the springs are identical to the single spring. What is the extension of the system of springs?")
    given = [f"one spring: ${sci(m1)}\\ \\mathrm{{kg}}$ gives ${sci(x1)}\\ \\mathrm{{mm}}$", f"load: ${n}$ of these masses",
             f"network: ${Ns}$ sets in series, each with ${Np}$ springs in parallel"]
    return Question(
        archetype="spr.network", topic="SPR", stem=stem, given=given, find="the extension of the system of springs, in mm",
        options=pick(sp_, right(key, unit="mm"), *cands),
        worked=(f"$k = m g/x_1$; a set of ${Np}$ in parallel has ${Np}k$; ${Ns}$ such sets in series: $k_{{\\text{{eq}}}} = {Np}k/{Ns}$. "
                f"$\\F{{x}} = {n}mg/k_{{\\text{{eq}}}} = \\G{{{n}}}\\cdot\\dfrac{{\\G{{{Ns}}}}}{{\\G{{{Np}}}}}\\G{{{sci(x1)}}}\\ \\mathrm{{mm}} = \\C{{{sci(key)}\\ \\mathrm{{mm}}}}$"),
        answer=key, meta={"spec": dict(sp_)}, source=SRC_NET,
        method=["One spring: $k = m g / x_1$",
                "Parallel springs add: a set of $N_p$ has stiffness $N_p k$. Series springs: $k_{\\text{eq}} = k_{\\text{set}} / N_s$",
                "$k_{\\text{eq}} = N_p k / N_s$; extension for a load $n m g$: $x = n m g / k_{\\text{eq}}$"])


def gen_network(rng):
    return make_network(draw_network(rng))


# ------------------------------------------------------------------ lever 2: ask the stiffness (or the load) instead of the extension
def draw_reverse(rng: random.Random) -> dict:
    ask = "keff"                     # final P5 tweak: the new spring constant (make_network_reverse still reads "load" specs)
    if ask == "keff":
        shape = rng.choice(["series", "parallel", "mixed"])
        Ns = rng.randrange(2, 7) if shape in ("series", "mixed") else 1
        Np = rng.randrange(2, 7) if shape in ("parallel", "mixed") else 1
        k = float(rng.randrange(30, 161) * 5 if shape != "mixed" else rng.randrange(10, 41) * 10)
        return {"ask": ask, "k": k, "Ns": Ns, "Np": Np}
    Ns, Np = rng.randrange(2, 6), rng.randrange(2, 7)
    return {"ask": ask, "m1": float(rng.randrange(2, 6)), "x1": float(rng.randrange(5, 13)), "Ns": Ns, "Np": Np,
            "xn": float(rng.randrange(12, 41))}


def make_network_reverse(sp_: dict) -> Question:
    ask, Ns, Np = sp_["ask"], sp_["Ns"], sp_["Np"]
    if Ns == Np and Ns > 1:
        raise Retry
    if ask == "keff":
        k = sp_["k"]
        key = k * Np / Ns
        cands = mixed(sp_, [
            opt(k * Ns / Np, "Swapped the rules: used the series rule for the parallel springs and the parallel rule for the series springs", "swap", unit="N/m"),
        ], [
            opt(k, "Gave the stiffness of a single spring", "single", unit="N/m"),
            opt(k * Np, "Ignored the series factor: only added the parallel springs", "no_series", unit="N/m"),
            opt(k / Ns, "Ignored the parallel factor: only combined the springs in series", "no_parallel", unit="N/m"),
            opt(k * Ns * Np, "Added all the springs, as if every one were in parallel", "all_parallel", unit="N/m"),
            opt(k / (Ns * Np), "Combined all the springs as if every one were in series", "all_series", unit="N/m"),
            opt(k / 2, "Used the two-spring series result k/2 whatever the number of springs", "half", unit="N/m"),
            opt(2 * k, "Used the two-spring parallel result 2k whatever the number of springs", "double", unit="N/m"),
        ])
        if Np == 1:
            stem = (f"{WORDS[Ns].capitalize()} identical springs, each with stiffness ${sci(k)}\\ \\mathrm{{N/m}}$, are connected in series (that is, end to end) "
                    "to hold up a heavy weight. If these springs were replaced by an equivalent single spring, what should be the stiffness of this single spring?")
            given = [f"${Ns}$ identical springs in series, each ${sci(k)}\\ \\mathrm{{N/m}}$"]
            method = ["Springs in series: $\\dfrac{1}{k_{\\text{eq}}} = \\dfrac{1}{k_1} + \\dfrac{1}{k_2} + \\dots$, so $N$ identical springs give $k/N$"]
            worked = f"$\\F{{k_{{\\text{{eq}}}}}} = \\G{{{sci(k)}}}/\\G{{{Ns}}} = \\C{{{sci(key)}\\ \\mathrm{{N/m}}}}$"
        elif Ns == 1:
            stem = (f"{WORDS[Np].capitalize()} identical springs, each with stiffness ${sci(k)}\\ \\mathrm{{N/m}}$, are connected in parallel (that is, side by side) "
                    "to hold up a heavy weight. If these springs were replaced by an equivalent single spring, what should be the stiffness of this single spring?")
            given = [f"${Np}$ identical springs in parallel, each ${sci(k)}\\ \\mathrm{{N/m}}$"]
            method = ["Springs in parallel share the load and add: $k_{\\text{eq}} = k_1 + k_2 + \\dots$, so $N$ identical springs give $N k$"]
            worked = f"$\\F{{k_{{\\text{{eq}}}}}} = \\G{{{Np}}}\\times\\G{{{sci(k)}}} = \\C{{{sci(key)}\\ \\mathrm{{N/m}}}}$"
        else:
            stem = (f"A system of springs contains ${Ns}$ sets of springs connected in series, where each set contains ${Np}$ identical springs connected in "
                    f"parallel. Each spring has stiffness ${sci(k)}\\ \\mathrm{{N/m}}$. If the system were replaced by an equivalent single spring, what should be "
                    "the stiffness of this single spring?")
            given = [f"{Ns} sets in series, each with {Np} springs in parallel", f"each spring ${sci(k)}\\ \\mathrm{{N/m}}$"]
            method = ["Parallel springs add: a set of $N_p$ has stiffness $N_p k$", "Sets in series: divide by the number of sets, $k_{\\text{eq}} = N_p k / N_s$"]
            worked = f"$\\F{{k_{{\\text{{eq}}}}}} = \\G{{{Np}}}\\G{{{sci(k)}}}/\\G{{{Ns}}} = \\C{{{sci(key)}\\ \\mathrm{{N/m}}}}$"
        find, unit = "$k_{\\text{eq}}$", "N/m"
    else:
        m1, x1, xn = sp_["m1"], sp_["x1"], sp_["xn"]
        key = m1 * (xn / x1) * Np / Ns                       # m = k_eq x / g, k = m1 g / x1, k_eq = Np k / Ns
        cands = mixed(sp_, [
            opt(m1 * (xn / x1) * Ns / Np, "Swapped series and parallel: used k_eq = (N_series / N_parallel) k", "swap", unit="kg"),
        ], [
            opt(m1 * xn / x1, "Ignored the network: the stiffness of a single spring", "single", unit="kg"),
            opt(m1 * (xn / x1) * Np, "Ignored the series factor: used k_eq = (number in parallel) k", "no_series", unit="kg"),
            opt(m1 * (xn / x1) / Ns, "Ignored the parallel factor: used k_eq = k / (number in series)", "no_parallel", unit="kg"),
            opt(m1 * xn / x1 * Ns, "Multiplied by the number of sets in series instead of dividing", "mul_series", unit="kg"),
            opt(m1 * (xn - x1) / x1, "Used only the extra extension beyond a single spring's, (x - x_1)", "diff", unit="kg"),
            opt(m1 * xn / (x1 * Np), "Divided by the number of parallel springs: wrong direction for the parallel set", "div_parallel", unit="kg"),
        ])
        stem = (f"When a mass of ${sci(m1)}\\ \\mathrm{{kg}}$ is suspended from a single spring, it extends a distance ${sci(x1)}\\ \\mathrm{{mm}}$. A system of springs "
                f"contains ${Ns}$ sets of springs connected in series, where each set contains ${Np}$ of these springs connected in parallel. What mass must be "
                f"hung from the system of springs so that it extends ${sci(xn)}\\ \\mathrm{{mm}}$?")
        given = [f"one spring: ${sci(m1)}\\ \\mathrm{{kg}}$ gives ${sci(x1)}\\ \\mathrm{{mm}}$", f"network: ${Ns}$ sets in series, each with ${Np}$ springs in parallel",
                 f"required extension ${sci(xn)}\\ \\mathrm{{mm}}$"]
        method = ["One spring: $k = m_1 g / x_1$; network: $k_{\\text{eq}} = N_p k / N_s$", "Load for an extension $x$: $m g = k_{\\text{eq}}\\,x$, so $m = k_{\\text{eq}} x / g$"]
        worked = (f"$k_{{\\text{{eq}}}} = {Np}k/{Ns}$; $\\F{{m}} = k_{{\\text{{eq}}}}\\,x/g = \\dfrac{{\\G{{{Np}}}}}{{\\G{{{Ns}}}}}\\cdot\\dfrac{{\\G{{{sci(xn)}}}}}{{\\G{{{sci(x1)}}}}}\\G{{{sci(m1)}}}\\ \\mathrm{{kg}} = \\C{{{sci(key)}\\ \\mathrm{{kg}}}}$")
        find, unit = "the mass to hang from the system", "kg"
    return Question(
        archetype="spr.network_reverse", topic="SPR", stem=stem, given=given, find=find,
        options=pick(sp_, right(key, unit=unit), *cands), worked=worked, answer=key, meta={"spec": dict(sp_)}, source=SRC_REV,
        twist=(f"{lever_name(2)}: the question is reversed. " + ("It asks for the stiffness of the equivalent single spring, not the extension."
               if ask == "keff" else "It asks for the load that gives a stated extension, not the extension of a given load.")),
        method=method)


def gen_network_reverse(rng):
    return make_network_reverse(draw_reverse(rng))


ARCHETYPES = [
    Archetype("spr.network", "SPR", "Series and parallel spring network: extension under a multiple of the load", gen_network),
    Archetype("spr.network_reverse", "SPR", "Series and parallel springs: the equivalent spring constant", gen_network_reverse,
              "reverse", 2),
]

DIFFICULTY = {"spr.network": 2.1, "spr.network_reverse": 2.0}
