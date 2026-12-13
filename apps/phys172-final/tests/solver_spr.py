"""Independent solvers for slot SPR (app/content/spr.py). Route: build the network force-balance explicitly and let sympy.solve
find the displacement that carries the load, instead of the generators' closed form k_eq = N_p k / N_s: every spring of a set
shares the set's load, every set carries the whole load (series), and the network extension is the sum of the set extensions."""
from __future__ import annotations

import sympy as sp

from .solver import solver, trapper


def F_(x):
    return sp.Float(float(x), 17)


def _keq(k, Ns, Np):
    """Equivalent stiffness from the force balance: a force F on the network gives each set the force F; a set of Np identical
    springs stretches by x_set = F / (Np k); the Ns sets add their stretches, x = Ns x_set; k_eq = F / x."""
    F, x, xs = sp.symbols("F x x_set", positive=True)
    sol = sp.solve([sp.Eq(F, Np * k * xs), sp.Eq(x, Ns * xs)], [x, xs], dict=True)[0]
    return sp.simplify(F / sol[x])


@solver("spr.network")
def _(s):
    k_per_g = F_(s["m1"]) / F_(s["x1"])                    # m g / x1 with g stripped (it cancels), i.e. k / g
    keq = _keq(k_per_g, F_(s["Ns"]), F_(s["Np"]))
    return float(F_(s["n"]) * F_(s["m1"]) / keq)           # x = n m / (k_eq / g)


@trapper("spr.network")
def _(s):
    n, x1, Ns, Np = s["n"], s["x1"], s["Ns"], s["Np"]
    return {"swap": n * x1 * Np / Ns, "no_series": n * x1 / Np, "same": x1, "no_load": x1 * Ns / Np, "no_parallel": n * x1 * Ns,
            "load_only": n * x1, "np_twice": n * x1 * Ns / (Np * Np)}


@solver("spr.network_reverse")
def _(s):
    Ns, Np = F_(s["Ns"]), F_(s["Np"])
    if s["ask"] == "keff":
        return float(_keq(F_(s["k"]), Ns, Np))
    m1, x1, xn = F_(s["m1"]), F_(s["x1"]), F_(s["xn"])
    kg = m1 / x1                                            # k / g
    return float(_keq(kg, Ns, Np) * xn)                     # m = k_eq x / g


@trapper("spr.network_reverse")
def _(s):
    Ns, Np = s["Ns"], s["Np"]
    if s["ask"] == "keff":
        k = s["k"]
        return {"swap": k * Ns / Np, "single": k, "no_series": k * Np, "no_parallel": k / Ns, "all_parallel": k * Ns * Np,
                "all_series": k / (Ns * Np), "half": k / 2, "double": 2 * k}
    m1, x1, xn = s["m1"], s["x1"], s["xn"]
    r = m1 * xn / x1
    return {"swap": r * Ns / Np, "single": r, "no_series": r * Np, "no_parallel": r / Ns, "mul_series": r * Ns,
            "diff": m1 * (xn - x1) / x1, "div_parallel": r / Np}
