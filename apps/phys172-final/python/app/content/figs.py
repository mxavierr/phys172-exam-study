"""Figure specs (rendered by frontend/src/Figure.tsx).

plot2d : {"kind":"plot2d","xr":[a,b],"yr":[c,d],"paths":[{"pts":[[x,y],..],"role","fill","closed","dash","arrow"}],
          "labels":[{"x","y","t","role"}]}
plot3d : {"kind":"plot3d","paths":[{"pts":[[x,y,z],..],"role","dash","fill","arrow"}],"labels":[{"p":[x,y,z],"t","role"}],"axes":L}
quiver : {"kind":"quiver","r":R,"vecs":[[x,y,u,v],..],"scale":s}   (scale shared across picture choices)
tables : {"kind":"tables","tables":[{"title","head":[..],"rows":[[..]]}]}
Roles: given (blue), find (orange), correct (green), object (amber), ink, muted.
"""
from __future__ import annotations

import math
from typing import Callable

R4 = lambda v: round(float(v), 4)  # noqa: E731


def path(pts, role="ink", **kw) -> dict:
    return {"pts": [[R4(c) for c in p] for p in pts], "role": role, **kw}


def param(f: Callable[[float], tuple], t0: float, t1: float, n: int = 48) -> list:
    return [f(t0 + (t1 - t0) * i / n) for i in range(n + 1)]


def circle2(cx, cy, r, t0=0.0, t1=2 * math.pi, n=64):
    return param(lambda t: (cx + r * math.cos(t), cy + r * math.sin(t)), t0, t1, n)


def plot2d(paths, labels=(), xr=None, yr=None) -> dict:
    if xr is None or yr is None:
        xs = [p[0] for pa in paths for p in pa["pts"]]
        ys = [p[1] for pa in paths for p in pa["pts"]]
        m = 0.15 * max(max(xs) - min(xs), max(ys) - min(ys), 1)
        xr = xr or [min(min(xs), 0) - m, max(max(xs), 0) + m]
        yr = yr or [min(min(ys), 0) - m, max(max(ys), 0) + m]
    return {"kind": "plot2d", "xr": [R4(v) for v in xr], "yr": [R4(v) for v in yr], "paths": list(paths), "labels": list(labels)}


def lab2(x, y, t, role="ink") -> dict:
    return {"x": R4(x), "y": R4(y), "t": t, "role": role}


# ------------------------------------------------------------------ 3D wireframes
def on_axis(pts, axis: str):
    """Points given as (u, v, w) with w along `axis` -> (x, y, z)."""
    out = []
    for u, v, w in pts:
        out.append((w, u, v) if axis == "x" else (v, w, u) if axis == "y" else (u, v, w))
    return out


def ring(r, w, axis="z", n=48, t0=0.0, t1=2 * math.pi):
    return on_axis(param(lambda t: (r * math.cos(t), r * math.sin(t), w), t0, t1, n), axis)


def surface_of_revolution(radius: Callable[[float], float], w0: float, w1: float, axis="z", role="object",
                          rings: int = 4, meridians: int = 8) -> list[dict]:
    """Wireframe of r = radius(w), w in [w0, w1], around `axis`."""
    out = []
    for i in range(rings + 1):
        w = w0 + (w1 - w0) * i / rings
        r = radius(w)
        if r > 1e-6:
            out.append(path(ring(r, w, axis), role))
    for k in range(meridians):
        th = 2 * math.pi * k / meridians
        pts = [(radius(w) * math.cos(th), radius(w) * math.sin(th), w) for w in
               [w0 + (w1 - w0) * i / 24 for i in range(25)]]
        out.append(path(on_axis(pts, axis), role))
    return out


def sphere_wire(R, role="object", cz=0.0, phi_max=math.pi) -> list[dict]:
    out = []
    for k in range(1, 6):
        ph = phi_max * k / 6
        if ph < math.pi:
            out.append(path([(x, y, z + cz) for x, y, z in ring(R * math.sin(ph), R * math.cos(ph))], role))
    for k in range(6):
        th = math.pi * k / 6
        pts = param(lambda p: (R * math.sin(p) * math.cos(th), R * math.sin(p) * math.sin(th), R * math.cos(p) + cz),
                    -phi_max, phi_max, 48)
        out.append(path(pts, role))
    return out


def curve3(f, t0, t1, role="given", n=96, arrow=True) -> dict:
    return path(param(f, t0, t1, n), role, arrow=arrow)


def plot3d(paths, labels=(), axes: float = 3.0) -> dict:
    return {"kind": "plot3d", "paths": list(paths), "labels": list(labels), "axes": R4(axes)}


def lab3(p, t, role="ink") -> dict:
    return {"p": [R4(c) for c in p], "t": t, "role": role}


# ------------------------------------------------------------------ vector fields
def quiver(field: Callable[[float, float], tuple], R: float = 2.0, n: int = 9) -> dict:
    vecs = []
    for i in range(n):
        for j in range(n):
            x = -R + 2 * R * i / (n - 1)
            y = -R + 2 * R * j / (n - 1)
            u, v = field(x, y)
            vecs.append([R4(x), R4(y), R4(u), R4(v)])
    return {"kind": "quiver", "r": R, "vecs": vecs, "scale": 1.0}


def share_scale(figs: list[dict]) -> None:
    """One arrow scale for a set of picture choices: the longest arrow in any plot sets it."""
    m = max((math.hypot(u, v) for f in figs for _, _, u, v in f["vecs"]), default=1.0) or 1.0
    for f in figs:
        f["scale"] = R4(m)
