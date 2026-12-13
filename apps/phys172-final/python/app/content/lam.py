"""Slot LAM: angular momentum (practice-final problems 22-24 and tweaks).

PF 22  lam.barbell        barbell carried around B without turning: L_total = L_trans only (symbolic, z component)
PF 23  lam.ball_point     falling ball, L_trans = r x p about an offset point (vector)
PF 24  lam.ball_dldt      same ball, dL/dt = tau_net = r x F_grav about the point (vector)
tweaks lam.barbell_spin (5): welded or freely spinning barbell; lam.ball_proj (4): ball moving horizontally (final P22-24 tweaks)

Every archetype has a module-level make_*(spec) builder so tests/test_anchors_lamclk.py can rebuild a real exam
question from its numbers. The independent solver is tests/solver_lam.py (explicit sympy cross products).
Convention: zhat out of the page, clockwise = -zhat.
"""
from __future__ import annotations

import math
import random

import sympy as sp

from . import constants, figs
from .base import Archetype, Question, Retry, build, echo, fmt_num, lever_name, opt, right, vecq

UL = r"kg\cdot m^2/s"
ULT = r"kg\cdot m^2/s^2"
L_TRANS = r"\vec L_{\text{trans},P}"


def gnum(x: float) -> str:
    return f"{x:g}"


def vtex(a: float, b: float, c: float = 0.0) -> str:
    return r"\langle " + r",\ ".join(fmt_num(t) for t in (a, b, c)) + r"\rangle"


def sgn(x: float) -> int:
    return 1 if x > 0 else -1


# ------------------------------------------------------------------ symbolic z-component helper
def S(name: str) -> sp.Symbol:
    return sp.Symbol(name, positive=True)


def zform(terms) -> tuple[sp.Expr, str]:
    """terms: [(coef: Rational, sympy monomial, tex monomial)] -> (z-component expression, '$(...)\\,\\hat z$')."""
    expr = sum((sp.Rational(c) * e for c, e, _ in terms), sp.Integer(0))
    s = ""
    for i, (c, _, t) in enumerate(terms):
        c = sp.Rational(c)
        a = abs(c)
        co = "" if a == 1 else str(a.p) if a.q == 1 else rf"\tfrac{{{a.p}}}{{{a.q}}}"
        if i == 0:
            s += ("-" if c < 0 else "") + co + t
        else:
            s += (" - " if c < 0 else " + ") + co + t
    if len(terms) > 1:
        s = r"\left(" + s + r"\right)"
    return expr, f"${s}\\,\\hat z$"


def zopt(terms, why: str, trap: str):
    e, t = zform(terms)
    return opt(e, why, trap, text=t)


def zright(terms):
    e, t = zform(terms)
    return right(e, text=t)


# ------------------------------------------------------------------ figures
def _arc_arrow(r: float, a0: float, a1: float, role: str = "given") -> dict:
    pts = figs.param(lambda t: (r * math.cos(t), r * math.sin(t)), a0, a1, 12)
    return figs.path(pts + [pts[-1]], role, arrow=True)


def barbell_fig(b: float = 3.0, d: float = 2.0, cw: bool = True, spin: str | None = None) -> dict:
    """B at the origin, arm to the barbell centre C = (b, 0); the barbell stays vertical (shown at two positions)."""
    paths = [figs.path(figs.circle2(0, 0, b), "muted", dash=True),
             figs.path([(0, 0), (b, 0)], "ink"),
             figs.path([(b, -d / 2), (b, d / 2)], "object"),
             figs.path(figs.circle2(b, d / 2, 0.22), "object", fill=True, closed=True),
             figs.path(figs.circle2(b, -d / 2, 0.22), "object", fill=True, closed=True),
             figs.path([(0, -b - d / 2), (0, -b + d / 2)], "muted"),
             figs.path(figs.circle2(0, -b + d / 2, 0.18), "muted", closed=True),
             figs.path(figs.circle2(0, -b - d / 2, 0.18), "muted", closed=True)]
    paths.append(_arc_arrow(0.55 * b, -0.3, -1.1, "given") if cw else _arc_arrow(0.55 * b, -1.1, -0.3, "given"))
    labels = [figs.lab2(-0.45, 0.35, "B", "find"), figs.lab2(b / 2, 0.45, "b", "ink"), figs.lab2(b + 0.7, 0.0, "d", "ink"),
              figs.lab2(0.45 * b, -0.95 * b * 0.55, "ω", "given")]
    if spin:
        labels.append(figs.lab2(b + 0.9, d / 2 + 0.5, "spin", "find"))
    return figs.plot2d(paths, labels, xr=[-b - 1.2, b + 1.8], yr=[-b - 1.8, b + 1.5])


def ball_fig(h: float, xP: float, h_label: str = "h", dashed_r: bool = True) -> dict:
    ground = figs.path([(min(xP, 0) - 2.2, 0), (max(xP, 0) + 2.2, 0)], "muted")
    paths = [ground,
             figs.path(figs.circle2(0, h, 0.35), "object", fill=True, closed=True),
             figs.path([(0, h - 0.5), (0, h - 2.2), (0, h - 2.2)], "given", arrow=True),
             figs.path(figs.circle2(xP, 0, 0.25), "find", fill=True, closed=True)]
    if dashed_r:
        paths.append(figs.path([(xP, 0), (0, h)], "muted", dash=True))
    labels = [figs.lab2(xP, -0.9, "P", "find"), figs.lab2(0.9, h, "ball", "object"), figs.lab2(0.7, h - 1.4, "v", "given")]
    return figs.plot2d(paths, labels, xr=[min(xP, 0) - 2.5, max(xP, 0) + 2.5], yr=[-1.8, h + 1.5])


# =================================================================== PF 22: barbell, total L about B
def draw_barbell(rng: random.Random) -> dict:
    return {"cw": rng.random() < 0.7, "k": rng.choice([1, 1, 2, 3]), "msym": rng.choice(["m", "m", "M"])}


def _bb_stem(sp_: dict, spin: bool = False) -> tuple[str, list[str]]:
    ms, k = sp_["msym"], sp_["k"]
    km = f"{k}{ms}" if k > 1 else ms
    cw = sp_["cw"]
    sense = "clockwise" if cw else "counterclockwise"
    stem = (f"A barbell is made of two small balls, each of mass ${km}$, joined by a light rigid rod of length $d$. "
            f"The center of the barbell is held by a massless arm of length $b$ from a fixed point $B$; the figure is drawn in the "
            f"$xy$ plane with $\\hat z$ pointing out of the page. The arm turns {sense} about $B$ at angular speed "
            f"$\\omega{'_1' if spin else ''}$. ")
    given = [f"each ball: ${km}$", "rod between the balls: length $d$ (balls at $\\pm d/2$ from the center)",
             "center of the barbell is a distance $b$ from $B$",
             f"arm turns {sense} at $\\omega{'_1' if spin else ''}$ ($-\\hat z$ is clockwise)"]
    return stem, given


def make_barbell(sp_: dict) -> Question:
    cw, k, ms = sp_["cw"], int(sp_["k"]), sp_["msym"]
    s = -1 if cw else 1
    m, b, d, w = S(ms), S("b"), S("d"), S("omega")
    mt = ms
    ttrans = (rf"{mt}b^2\omega")
    tspin = (rf"{mt}d^2\omega")
    key = [(s * 2 * k, m * b**2 * w, ttrans)]
    cands = [
        zopt([(s * 2 * k, m * b**2 * w, ttrans), (s * sp.Rational(k, 2), m * d**2 * w, tspin)],
             "Added a spin term as if the barbell also turned about its own center; the barbell is carried without turning, so L_rot = 0",
             "spin_same"),
        zopt([(s * 2 * k, m * b**2 * w, ttrans), (-s * sp.Rational(k, 2), m * d**2 * w, tspin)],
             "Added a spin term of the opposite sense; there is no L_rot at all because the barbell does not turn", "spin_opp"),
        zopt([(s * 2 * k, m * d**2 * w, rf"{mt}d^2\omega")],
             "Used the rod length d as the lever arm instead of b, the distance of the center of mass from B", "d_arm"),
        zopt([(s * sp.Rational(k, 2), m * d**2 * w, tspin)],
             "Gave only the spin term about the barbell's own center and dropped the translational part", "spin_only"),
    ]
    stem, given = _bb_stem(sp_)
    stem += ("The apparatus is set in motion in such a way that although the arm rotates, the barbell maintains its vertical orientation. "
             "What is the total angular momentum $\\vec L_{\\text{total},B}$ of the barbell about $B$?")
    given.append("barbell maintains its vertical orientation as the arm rotates")
    e, _ = zform(key)
    return Question(
        archetype="lam.barbell", topic="LAM", stem=stem, given=given, find=r"$\vec L_{\text{total},B}$ in terms of the symbols",
        options=build(zright(key), cands),
        worked=(rf"$\F{{\vec L_{{\text{{total}},B}}}} = \vec L_{{\text{{trans}},B}} + \vec L_{{\text{{rot}}}} = \G{{({2 * k}{ms})}}\,\G{{b}}^2\,\G{{\omega}}\,"
                rf"({'-' if cw else '+'}\hat z) + 0 = \C{{{zform(key)[1][1:-1]}}}$"),
        answer=e, meta={"spec": dict(sp_)}, figure=barbell_fig(cw=cw),
        method=[r"$\vec L_{\text{total}} = \vec L_{\text{trans}} + \vec L_{\text{rot}}$: translational part about $B$ plus spin about the center",
                r"The barbell does not turn, so $\vec L_{\text{rot}} = 0$",
                rf"$\vec L_{{\text{{trans}},B}} = \vec r_{{\text{{cm}}}}\times M_{{\text{{tot}}}}\vec v$ with lever arm $b$ (not $d$) and $v = \omega b$; {'clockwise is $-\\hat z$' if cw else 'counterclockwise is $+\\hat z$'}"],
        source="Practice Final 22 (mirror: Practice Exam 3 #6-7; seen on F24 #12, S25 #12, F25-style)")


def gen_barbell(rng: random.Random) -> Question:
    return make_barbell(draw_barbell(rng))


# =================================================================== lever 5: barbell carried AND spinning
def draw_barbell_spin(rng: random.Random) -> dict:
    s1 = -1 if rng.random() < 0.7 else 1
    return {"cw": s1 < 0, "k": rng.choice([1, 1, 2]), "msym": rng.choice(["m", "m", "M"]), "spin_rel": rng.choice(["same", "opposite", "welded", "welded"])}


def make_barbell_spin(sp_: dict) -> Question:
    cw, k, ms, rel = sp_["cw"], int(sp_["k"]), sp_["msym"], sp_["spin_rel"]
    s1 = -1 if cw else 1
    welded = rel == "welded"
    s2 = -s1 if rel == "opposite" else s1
    m, b, d, w1, w2 = S(ms), S("b"), S("d"), S("omega1"), S("omega2")
    t1, t2, t2d = rf"{ms}b^2\omega_1", rf"{ms}d^2\omega_2", rf"{ms}d^2\omega_1"
    if welded:                       # final P22 tweak: welded to the rod, the barbell turns with it, so omega_rot = omega_1
        w2, t2 = w1, t2d
    key = [(s1 * 2 * k, m * b**2 * w1, t1), (s2 * sp.Rational(k, 2), m * d**2 * w2, t2)]
    cands = [
        zopt([(s1 * 2 * k, m * b**2 * w1, t1)], "Left out the barbell's own spin: L_rot is not zero when the barbell turns about its center", "no_spin"),
        zopt([(s1 * 2 * k, m * b**2 * w1, t1), (-s2 * sp.Rational(k, 2), m * d**2 * w2, t2)],
             "Gave the spin term the wrong sense; clockwise is -z and counterclockwise is +z for each turning motion separately", "spin_sign"),
        zopt([(s1 * 2 * k, m * b**2 * w1, t1), (s2 * 2 * k, m * d**2 * w2, t2)],
             "Used I = 2m d^2 for the spin (arm d instead of d/2 for each ball)", "spin_I"),
        zopt([(s1 * 2 * k, m * d**2 * w1, t2d), (s2 * sp.Rational(k, 2), m * d**2 * w2, t2)],
             "Used the rod length d as the lever arm for the translational part instead of b", "d_arm"),
    ]
    stem, given = _bb_stem(sp_, spin=True)
    sense2 = ("clockwise" if s2 < 0 else "counterclockwise")
    if welded:
        stem += ("Instead of keeping its orientation, the barbell is welded to the end of the rod and turns with it. "
                 "What is the total angular momentum $\\vec L_{\\text{total},B}$ of the barbell about $B$?")
        given.append("barbell welded to the rod: it turns with the rod at $\\omega_1$")
    else:
        stem += (f"At the same time the barbell spins about its own center, {sense2}, at angular speed $\\omega_2$. "
                 "What is the total angular momentum $\\vec L_{\\text{total},B}$ of the barbell about $B$?")
        given.append(f"barbell also spins {sense2} at $\\omega_2$ about its own center")
    e, _ = zform(key)
    return Question(
        archetype="lam.barbell_spin", topic="LAM", stem=stem, given=given, find=r"$\vec L_{\text{total},B}$ in terms of the symbols",
        options=build(zright(key), cands),
        worked=(rf"$\F{{\vec L_{{\text{{total}},B}}}} = \vec L_{{\text{{trans}}}} + \vec L_{{\text{{rot}}}} = \G{{{zform(key[:1])[1][1:-1]}}} + "
                rf"\G{{{zform(key[1:])[1][1:-1]}}} = \C{{{zform(key)[1][1:-1]}}}$"),
        answer=e, meta={"spec": dict(sp_)}, figure=barbell_fig(cw=cw, spin="y"),
        method=[r"$\vec L_{\text{total}} = \vec L_{\text{trans}} + \vec L_{\text{rot}}$: both parts are now present",
                rf"$\vec L_{{\text{{trans}},B}}$: total mass at the center, lever arm $b$, speed $\omega_1 b$; $\vec L_{{\text{{rot}}}} = I\vec\omega_2$ with $I = 2{'' if k == 1 else str(k)}{ms}(d/2)^2$",
                "Give each term its own sign from its own sense of turning (clockwise = $-\\hat z$)"],
        twist=(f"{lever_name(5)}: " + ("the barbell is welded to the rod, so it also rotates about its own center at the rod's rate; "
                                       r"$I\omega_1$ is added to the translational term." if welded else
                                       "the barbell also spins about its own center at its own rate, so a rotational term "
                                       r"$I\omega_2$ is added to the translational term.")),
        source="Practice Final 22 (final tweak: barbell welded to the rod, or spinning freely at its own given rate)")


def gen_barbell_spin(rng: random.Random) -> Question:
    return make_barbell_spin(draw_barbell_spin(rng))


# =================================================================== PF 23: L_trans of a falling ball about P
def draw_ball(rng: random.Random) -> dict:
    m = rng.choice([1, 2, 3, 4, 5])
    h = rng.randrange(3, 11)
    v = rng.randrange(2, 9)
    mag = rng.randrange(2, 9)
    if mag == h:
        raise Retry
    return {"m": float(m), "h": float(h), "v": float(v), "xP": float(-mag if rng.random() < 0.75 else mag), "g": constants.G_FIELD}


def _ball_stem(sp_: dict) -> tuple[str, list[str]]:
    m, h, v, xP = sp_["m"], sp_["h"], sp_["v"], sp_["xP"]
    stem = (f"A ball of mass $m = {gnum(m)}\\ \\mathrm{{kg}}$ falls straight down in the $xy$ plane ($\\hat z$ points out of the page). "
            f"At the instant of interest it is at $\\langle 0,\\ {gnum(h)},\\ 0\\rangle\\ \\mathrm{{m}}$ and moving with speed "
            f"$v = {gnum(v)}\\ \\mathrm{{m/s}}$ in the $-y$ direction. Point $P$ is on the ground at "
            f"$\\langle {gnum(xP)},\\ 0,\\ 0\\rangle\\ \\mathrm{{m}}$. Treat the ball as a point particle. ")
    given = [f"$m = {gnum(m)}\\ \\mathrm{{kg}}$", f"ball at $\\langle 0, {gnum(h)}, 0\\rangle\\ \\mathrm{{m}}$",
             f"$\\vec v = \\langle 0, {gnum(-v)}, 0\\rangle\\ \\mathrm{{m/s}}$", f"$P$ at $\\langle {gnum(xP)}, 0, 0\\rangle\\ \\mathrm{{m}}$"]
    return stem, given


def make_ball_point(sp_: dict) -> Question:
    m, h, v, xP = sp_["m"], sp_["h"], sp_["v"], sp_["xP"]
    if abs(xP) == h:
        raise Retry
    Lz = xP * m * v
    sg = sgn(Lz)
    cands = [
        opt((0.0, 0.0, 0.0), "Thought a ball moving straight down has no angular momentum about P; the offset from P gives a lever arm", "zero", unit=UL),
        opt((0.0, 0.0, -Lz), "Wrong sign from the right-hand rule: with P to the left and the ball moving down the sense is clockwise, -z" if xP < 0
            else "Wrong sign from the right-hand rule: with P to the right and the ball moving down the sense is counterclockwise, +z", "sign", unit=UL),
        opt((0.0, 0.0, sg * m * v * math.hypot(xP, h)), "Used |r| (the straight-line distance to P) instead of the perpendicular distance r_perp", "r_mag", unit=UL),
        opt((0.0, 0.0, sg * m * v * h), "Used the height of the ball as the lever arm; the lever arm is the horizontal offset from P", "height_arm", unit=UL),
    ]
    stem, given = _ball_stem(sp_)
    stem += f"What is the translational angular momentum ${L_TRANS}$ of the ball about point $P$ at this instant?"
    rx = -xP
    return Question(
        archetype="lam.ball_point", topic="LAM", stem=stem, given=given, find=rf"${L_TRANS}$ (vector)",
        options=build(right((0.0, 0.0, Lz), unit=UL), cands),
        worked=(rf"$\F{{{L_TRANS}}} = \vec r\times\vec p = {vtex(rx, h)}\times{vtex(0, -m * v)} = \C{{{vtex(0, 0, Lz)}\ \mathrm{{{UL}}}}}$"),
        answer=(0.0, 0.0, Lz), meta={"spec": dict(sp_)}, figure=ball_fig(h, xP),
        method=[r"Point particle: $\vec L_{\text{trans},P} = \vec r\times\vec p$ with $\vec r$ pointing from $P$ to the ball and $\vec p = m\vec v$",
                f"$\\vec p$ points straight down, so only the horizontal offset $r_x = {gnum(rx)}$ is the lever arm ($L_z = r_xp_y - r_yp_x$)",
                "Right-hand rule: " + ("ball to the right of P moving down gives clockwise, so $-\\hat z$" if xP < 0
                                       else "ball to the left of P moving down gives counterclockwise, so $+\\hat z$")],
        source="Practice Final 23 (mirror: Practice Exam 3 #7; seen on S24 #20, F24 #20, S25 #20, S26 #20)")


def gen_ball_point(rng: random.Random) -> Question:
    return make_ball_point(draw_ball(rng))


# =================================================================== PF 24: dL/dt = tau_net about P
def make_ball_dldt(sp_: dict) -> Question:
    m, h, v, xP, g = sp_["m"], sp_["h"], sp_["v"], sp_["xP"], sp_["g"]
    if abs(xP) == h:
        raise Retry
    tz = xP * m * g
    sg = sgn(tz)
    cands = [
        opt((0.0, 0.0, 0.0), "Thought L is constant because the speed is steady or only the velocity matters; gravity gives a net torque about P", "zero", unit=ULT),
        opt((0.0, 0.0, -tz), "Wrong sign from the right-hand rule on r x F_grav", "sign", unit=ULT),
        opt((0.0, 0.0, sg * m * g * math.hypot(xP, h)), "Used |r| times m g instead of the perpendicular lever arm r_perp", "r_mag", unit=ULT),
        opt((0.0, 0.0, sg * m * g * h), "Used the height as the lever arm (m g h); the force is vertical, so the lever arm is the horizontal offset", "height_arm", unit=ULT),
    ]
    stem, given = _ball_stem(sp_)
    stem += (f"Only gravity acts on the ball ($g = {gnum(g)}\\ \\mathrm{{m/s^2}}$). "
             f"What is the rate of change of the ball's angular momentum about $P$, $\\dfrac{{d{L_TRANS}}}{{dt}}$, at this instant?")
    given.append(f"$g = {gnum(g)}\\ \\mathrm{{m/s^2}}$, gravity is the only force")
    rx = -xP
    return Question(
        archetype="lam.ball_dldt", topic="LAM", stem=stem, given=given, find=rf"$\dfrac{{d{L_TRANS}}}{{dt}}$ (vector)",
        options=build(right((0.0, 0.0, tz), unit=ULT), cands),
        worked=(rf"$\F{{\dfrac{{d\vec L}}{{dt}}}} = \vec\tau_{{\text{{net}}}} = \vec r\times\vec F_{{\text{{grav}}}} = {vtex(rx, h)}\times{vtex(0, -m * g)} "
                rf"= \C{{{vtex(0, 0, tz)}\ \mathrm{{{ULT}}}}}$"),
        answer=(0.0, 0.0, tz), meta={"spec": dict(sp_)}, figure=ball_fig(h, xP),
        method=[r"Angular momentum principle: $\dfrac{d\vec L}{dt} = \vec\tau_{\text{net}}$ about the same point $P$",
                r"The only force is $\vec F_{\text{grav}} = \langle 0, -mg, 0\rangle$ acting at the ball, so $\vec\tau = \vec r\times\vec F$",
                f"Lever arm is the horizontal offset ${gnum(abs(xP))}\\ \\mathrm{{m}}$, so $|\\tau_z| = {gnum(abs(xP))}\\cdot mg$; sense by the right-hand rule"],
        source="Practice Final 24 (mirror: Practice Exam 3 #13; seen on S22 #10, S23 #19, S24 #21, F24 #21, S25 #21, S26 #21)")


def gen_ball_dldt(rng: random.Random) -> Question:
    return make_ball_dldt(draw_ball(rng))


# =================================================================== lever 4: projectile at the top, about the landing point
def draw_proj(rng: random.Random) -> dict:
    return {"m": float(rng.choice([1, 1.5, 2, 2.5, 3, 4])), "vx": float(rng.randrange(5, 13)), "vy": float(rng.choice([4, 6, 8, 10, 12])),
            "g": constants.G_FIELD, "ask": rng.choice(["L", "dLdt"])}


def make_ball_proj(sp_: dict) -> Question:
    m, vx, vy, g, ask = sp_["m"], sp_["vx"], sp_["vy"], sp_["g"], sp_["ask"]
    h = vy * vy / (2 * g)
    d = vx * vy / g                     # horizontal distance from the launch to the top
    if abs(d - h) < 0.1 * h:
        raise Retry
    vi = math.hypot(vx, vy)
    if ask == "L":
        key = -m * vx * h
        d_arm = opt(-m * vx * d, "Used the horizontal distance as the lever arm; the velocity is horizontal, so the lever arm is the height", "d_arm", unit=UL)
        cands = [
            opt(m * vx * h, "Wrong sign: the ball is moving in +x above the reference point X, which gives clockwise, -z", "sign", unit=UL),
            d_arm, echo(d_arm, "neg", unit=UL),
            opt(0.0, "Answered zero because the velocity is horizontal; the ball is still above X, so r_perp = h is not zero", "zero", unit=UL),
            opt(-m * vy * h, "Used the launch vertical speed instead of the horizontal speed at the top", "vert_speed", unit=UL),
            opt(-m * vx * math.hypot(d, h), "Used |r| from X instead of the perpendicular distance r_perp", "r_mag", unit=UL),
        ]
        ask_txt = (f"What is the $z$-component of the translational angular momentum $\\vec L_{{\\text{{trans}},X}}$ of the ball about "
                   "point $X$, the point where it will land, at this instant?")
        unit, find = UL, r"$L_{\text{trans},X,z}$"
        worked = (rf"$\F{{L_z}} = r_xp_y - r_yp_x = 0 - \G{{{gnum(h)}}}\times\G{{{gnum(m)}}}\times\G{{{gnum(vx)}}} = \C{{{fmt_num(key)}\ \mathrm{{{UL}}}}}$")
        method = [r"Point particle: $\vec L_{\text{trans},X} = \vec r\times\vec p$, $\vec r$ from the landing point $X$ to the ball; at the top $\vec v = \langle v_x, 0, 0\rangle$",
                  "Only $v_x$ is nonzero, so $L_z = -r_yp_x$: the lever arm is the height of the ball above the ground",
                  "Ball is above X moving in $+x$: clockwise, so $-\\hat z$"]
    else:
        key = m * g * d
        h_arm = opt(m * g * h, "Used the height as the lever arm; gravity is vertical, so the lever arm is the horizontal distance to X", "height_arm", unit=ULT)
        cands = [
            opt(-m * g * d, "Wrong sign: X is to the right of the ball, so r_x is negative and the torque is counterclockwise (+z)", "sign", unit=ULT),
            h_arm, echo(h_arm, "neg", unit=ULT),
            opt(0.0, "Answered zero because the velocity is horizontal; gravity still gives a torque about X", "zero", unit=ULT),
            opt(m * g * 2 * d, "Used the whole range 2d (launch to X) as the lever arm; the ball is only d from X at the top", "full_range", unit=ULT),
            opt(m * g * math.hypot(d, h), "Used |r| from X times m g instead of the perpendicular lever arm", "r_mag", unit=ULT),
        ]
        ask_txt = (f"What is the $z$-component of the rate of change of its translational angular momentum, "
                   "$d\\vec L_{\\text{trans},X}/dt$, about the landing point $X$ at this instant?")
        unit, find = ULT, r"$dL_{\text{trans},X,z}/dt$"
        worked = (rf"$\F{{\tau_z}} = r_xF_y = (-\G{{{gnum(d)}}})(-\G{{{gnum(m)}}}\times\G{{{gnum(g)}}}) = \C{{{fmt_num(key)}\ \mathrm{{{ULT}}}}}$")
        method = [r"Angular momentum principle: $d\vec L/dt = \vec\tau_{\text{net}}$ about $X$; the only force is gravity (no air resistance)",
                  r"$\vec\tau = \vec r\times\vec F_{\text{grav}}$ with $\vec r = \langle -d, h, 0\rangle$ and $\vec F = \langle 0, -mg, 0\rangle$; lever arm is the horizontal distance $d$",
                  "Ball is to the left of $X$ with gravity down: counterclockwise, so $+\\hat z$"]
    stem = (f"A ball of mass $m = {gnum(m)}\\ \\mathrm{{kg}}$ is launched from level ground and moves in the $xy$ plane ($\\hat z$ out of the page, "
            f"$+x$ to the right) with $g = {gnum(g)}\\ \\mathrm{{m/s^2}}$ and no air resistance. At the top of its path it is "
            f"$h = {gnum(h)}\\ \\mathrm{{m}}$ above the ground, a horizontal distance $d = {gnum(round(d, 3))}\\ \\mathrm{{m}}$ from the launch point, "
            f"and moving with speed $v = {gnum(vx)}\\ \\mathrm{{m/s}}$. It will land at the point $X$ on the ground (level with the launch point). " + ask_txt)
    given = [f"$m = {gnum(m)}\\ \\mathrm{{kg}}$", f"top of path: $h = {gnum(h)}\\ \\mathrm{{m}}$, $d = {gnum(round(d, 3))}\\ \\mathrm{{m}}$ from launch",
             f"speed at top $v = {gnum(vx)}\\ \\mathrm{{m/s}}$ (horizontal)", f"$g = {gnum(g)}\\ \\mathrm{{m/s^2}}$"]
    R = 2 * d
    fig = figs.plot2d([figs.path([(0, 0), (R + 1, 0)], "muted"),
                       figs.path(figs.param(lambda t: (t, h * (1 - ((t - d) / d) ** 2)), 0, R, 40), "muted", dash=True),
                       figs.path(figs.circle2(d, h, 0.3 * max(h, 1) * 0.3 + 0.1), "object", fill=True, closed=True),
                       figs.path([(d + 0.5, h), (d + 2.0, h), (d + 2.0, h)], "given", arrow=True),
                       figs.path(figs.circle2(R, 0, 0.25 * max(h, 1) * 0.3 + 0.1), "find", fill=True, closed=True)],
                      [figs.lab2(R, -0.9, "X", "find"), figs.lab2(d, h + 0.9, "top", "object"), figs.lab2(0, -0.9, "launch", "muted")],
                      xr=[-1.5, R + 2.0], yr=[-1.8, h + 2.0])
    return Question(
        archetype="lam.ball_proj", topic="LAM", stem=stem, given=given, find=find,
        options=build(right(key, unit=unit), cands), worked=worked, answer=key, meta={"spec": dict(sp_)}, figure=fig,
        method=method,
        twist=(f"{lever_name(4)}: the reference point moves to the landing point X, and the ball moves horizontally at the top of its path "
               "(so the lever arm swaps roles)."),
        source="Practice Final 23-24 (tweak seen on F25 #20-21; Practice Exam 3 #7 bullet 1)")


def gen_ball_proj(rng: random.Random) -> Question:
    return make_ball_proj(draw_proj(rng))


ARCHETYPES = [
    Archetype("lam.barbell", "LAM", "Barbell carried around B: total L is translational only", gen_barbell),
    Archetype("lam.ball_point", "LAM", "Falling ball: L_trans about an offset point", gen_ball_point),
    Archetype("lam.ball_dldt", "LAM", "Falling ball: dL/dt = tau_net about the point", gen_ball_dldt),
    Archetype("lam.barbell_spin", "LAM", "Barbell welded to the rod, or spinning at its own rate: L_trans + L_rot", gen_barbell_spin, "twist", 5),
    Archetype("lam.ball_proj", "LAM", "Projectile at the top of its path: L or dL/dt about the landing point", gen_ball_proj, "twist", 4),
]

# audit rubric means (docs/DIFFICULTY_AUDIT.md section 4, rounded to 0.1)
DIFFICULTY = {"lam.barbell": 2.2, "lam.ball_point": 2.0, "lam.ball_dldt": 2.0, "lam.barbell_spin": 2.4,
              "lam.ball_proj": 2.4}
