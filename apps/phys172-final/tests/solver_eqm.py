"""Independent solvers for slot EQM (app/content/eqm.py): the rod's equilibrium is rebuilt from meta["spec"] as explicit forces at
explicit positions; tau = r x F and F_net are written out and sympy.solve finds the unknowns (cable tension or hand force, hinge
components). The cable-snap case solves tau = I alpha with I integrated over the rod. Symbolic answers use Symbol(name, positive=True)."""
from __future__ import annotations


import sympy as sp

from .solver import solver, trapper

Ms, gs, TH = (sp.Symbol(n, positive=True) for n in ("M", "g", "theta"))
Ls = sp.Symbol("L", positive=True)


def _tau_z(r, F):
    return sp.Matrix(r).cross(sp.Matrix(F))[2]


_m, _f = sp.symbols("m f", positive=True)
_T, _Hx, _Hy = sp.symbols("T Hx Hy", real=True)
_CACHE: dict = {}


def _general(hand: bool):
    """Solve tau = 0 and F = 0 once with symbolic M, L, g, theta, m, f; callers substitute numbers."""
    if hand not in _CACHE:
        th = TH
        forces = [((Ls / 2, 0, 0), (0, -Ms * gs, 0)), ((Ls, 0, 0), (0, -_m * gs, 0)), ((0, 0, 0), (_Hx, _Hy, 0))]
        forces.append(((_f * Ls, 0, 0), (0, _T, 0)) if hand else ((_f * Ls, 0, 0), (-_T * sp.cos(th), _T * sp.sin(th), 0)))
        eqs = [sum(_tau_z(r, F) for r, F in forces), sum(F[0] for _, F in forces), sum(F[1] for _, F in forces)]
        _CACHE[hand] = sp.solve(eqs, [_T, _Hx, _Hy], dict=True)[0]
    return _CACHE[hand]


def _rod(M, L, g, th_deg=None, m=0, f=1, hand=False):
    """Equilibrium of the rod: hinge at the origin, rod along +x. Returns ({T (or hand force), Hx, Hy}, symbols)."""
    th = th_deg if isinstance(th_deg, sp.Basic) else (sp.rad(th_deg) if th_deg is not None else 0)
    sub = {Ms: M, Ls: L, gs: g, TH: th, _m: m, _f: f}
    return {k: sp.simplify(v.subs(sub)) for k, v in _general(hand).items()}, (_T, _Hx, _Hy)


def _num(x):
    return float(sp.N(x))


def _rc(s):
    if s["mode"] == "sym":
        sol, (T, _, _) = _rod(Ms, Ls, gs, TH)
        return sp.simplify(sol[T])
    sol, (T, _, _) = _rod(s["M"], s["L"], s["g"], s["th"])
    return _num(sol[T])


solver("eqm.rod_cable")(_rc)


@trapper("eqm.rod_cable")
def _(s):
    M, g = (Ms, gs) if s["mode"] == "sym" else (s["M"], s["g"])
    th = TH if s["mode"] == "sym" else sp.rad(s["th"])
    out = {"arms": M * g * sp.sin(th), "cos": M * g / (2 * sp.cos(th)), "vertical_only": M * g, "cos_noarm": M * g * sp.cos(th) if s["mode"] == "sym" else M * g / sp.cos(th),
           "no_half": M * g / sp.sin(th), "half_weight": M * g / 2, "double": 2 * M * g / sp.sin(th)}
    return out if s["mode"] == "sym" else {k: _num(v) for k, v in out.items()}


def _tw(s):
    kind = s["kind"]
    if kind == "hand":
        sol, (T, _, _) = _rod(s["M"], s["L"], s["g"], hand=True, f=sp.nsimplify(s["f"]))
        return sol[T]
    sol, (T, Hx, Hy) = _rod(s["M"], s["L"], s["g"], s["th"], m=s["m"], f=sp.nsimplify(s["f"]))
    if s["ask"] == "H":
        return sp.sqrt(sol[Hx] ** 2 + sol[Hy] ** 2)                       # magnitude from both components (force balance)
    return {"T": sol[T], "Hy": sol[Hy], "Hx": abs(sol[Hx])}[s["ask"]]


solver("eqm.rod_tweak")(lambda s: _num(_tw(s)))


@trapper("eqm.rod_tweak")
def _(s):
    M, L, g, f = s["M"], s["L"], s["g"], sp.nsimplify(s["f"])
    if s["kind"] == "hand":
        return {k: _num(v) for k, v in {"times_f": f * M * g / 2, "end_arm": M * g / 2, "weight_end": M * g / f, "vertical_only": M * g,
                                         "leftover": M * g * (1 - f)}.items()}
    m, th = s["m"], s["th"]
    t = sp.rad(th)
    sol, (T, Hx, Hy) = _rod(M, L, g, th, m=m, f=f)
    sol0, (T0, _, _) = _rod(M, L, g, th, m=0, f=f)                         # no hanging mass
    solw, (Tw, _, _) = _rod(sp.Integer(0), L, g, th, m=M + m, f=f)         # the rod's weight moved to the far end
    solf, (Tf, _, _) = _rod(M, L, g, th, m=m, f=sp.Integer(1))             # attachment point ignored
    Tk, Tn, Tww, Tff = sol[T], sol0[T0], solw[Tw], solf[Tf]
    out = {"T": {"weight_end": Tww, "cos": (M / 2 + m) * g / (f * sp.cos(t)), "no_f": Tff, "vertical_only": (M + m) * g, "no_mass": Tn,
                 "no_sin": (M / 2 + m) * g / f},
           "Hy": {"forgot_T": (M + m) * g, "half": (M + m) * g / 2, "T_added": (M + m) * g + Tk * sp.sin(t), "T_horizontal": abs(sol[Hx]),
                  "no_mass": M * g - Tk * sp.sin(t), "weight_end": (M + m) * g - Tww * sp.sin(t), "T_full": Tk,
                  "cos_y": abs((M + m) * g - Tk * sp.cos(t))},
           "H": {"Hx_only": abs(sol[Hx]), "Hy_only": sol[Hy], "sum": abs(sol[Hx]) + sol[Hy], "T_full": Tk, "weights": (M + m) * g,
                 "forgot_T_y": sp.sqrt(sol[Hx] ** 2 + ((M + m) * g) ** 2)} if s["ask"] == "H" else {},
           "Hx": {"T_full": Tk, "T_sin": Tk * sp.sin(t), "weight_end": Tww * sp.cos(t), "no_f": Tff * sp.cos(t), "no_mass": Tn * sp.cos(t), "weights": (M + m) * g,
                  "Hy_instead": sol[Hy], "tan": Tk * sp.sin(t) / sp.cos(t)}}[s["ask"]]
    return {k: _num(v) for k, v in out.items()}
