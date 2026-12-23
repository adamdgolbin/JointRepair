# -*- coding: utf-8 -*-
# jointrepair_core.py - JointRepair for FreeCAD, Moment Arm Tools (payhip.com/MomentArmTools)
# CAD-independent part: geometric signatures as plain tuples/dicts, matching and scoring.
# Keep this file in the same folder as JointRepair.FCMacro. License: MIT, see LICENSE.
import math

VERSION = "1.0"


# ---------------------------------------------------------------- small vector helpers
def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = norm(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-15 else (0.0, 0.0, 0.0)


def dist(a, b):
    return norm(sub(a, b))


def line_dist(p, q, d):
    """Distance of point q from the line through p with unit direction d."""
    v = sub(q, p)
    return norm(cross(v, d))


def parallel(d1, d2, ang_tol, same_sense=False):
    c = dot(unit(d1), unit(d2))
    if same_sense:
        return c >= math.cos(ang_tol)
    return abs(c) >= math.cos(ang_tol)


# ---------------------------------------------------------------- signatures
# A signature is a dict: {"kind": "Face"/"Edge"/"Vertex", "geom": "Plane"/"Cylinder"/..., numbers...}
# Built by the FreeCAD side (JointRepair.FCMacro, element_signature) in the moving part's own frame.

def same_carrier(s1, s2, lin_tol, ang_tol):
    """True when two elements lie on the same geometric carrier (same plane / axis+radius / point / circle),
    whatever their size. This is the test of 'the same face, renumbered'."""
    if s1 is None or s2 is None:
        return False
    if s1.get("kind") != s2.get("kind") or s1.get("geom") != s2.get("geom"):
        return False
    g = s1["geom"]
    if g == "Point":
        return dist(s1["p"], s2["p"]) <= lin_tol
    if g == "Plane":
        return parallel(s1["n"], s2["n"], ang_tol) and abs(dot(unit(s1["n"]), sub(s2["p"], s1["p"]))) <= lin_tol
    if g in ("Cylinder", "Line"):
        ok = parallel(s1["d"], s2["d"], ang_tol) and line_dist(s1["p"], s2["p"], unit(s1["d"])) <= lin_tol
        if g == "Cylinder":
            ok = ok and abs(s1["r"] - s2["r"]) <= lin_tol
        return ok
    if g in ("Circle", "Sphere", "Torus", "Cone"):
        ok = dist(s1["c"], s2["c"]) <= lin_tol and abs(s1.get("r", 0) - s2.get("r", 0)) <= lin_tol
        if "d" in s1 and "d" in s2:
            ok = ok and parallel(s1["d"], s2["d"], ang_tol)
        if g == "Torus":
            ok = ok and abs(s1.get("r2", 0) - s2.get("r2", 0)) <= lin_tol
        return ok
    # anything else (B-spline etc.): compare size and centre of mass only
    return dist(s1["com"], s2["com"]) <= lin_tol and _rel(s1.get("size", 0), s2.get("size", 0)) <= 1e-4


def _rel(a, b):
    m = max(abs(a), abs(b), 1e-12)
    return abs(a - b) / m


def identical(s1, s2, lin_tol, ang_tol):
    """Same carrier AND same extent (size and centre of mass): the element did not change at all."""
    if not same_carrier(s1, s2, lin_tol, ang_tol):
        return False
    return dist(s1["com"], s2["com"]) <= lin_tol and _rel(s1.get("size", 0), s2.get("size", 0)) <= 1e-4


def score(s_old, s_new):
    """Lower is closer. Only meaningful between elements on the same carrier."""
    return dist(s_old["com"], s_new["com"]) + 10.0 * _rel(s_old.get("size", 0), s_new.get("size", 0))


def pick(s_old, candidates, lin_tol, ang_tol):
    """candidates: list of (name, signature). Returns (status, name, info).
    status: 'identical' | 'same_carrier' | 'ambiguous' | 'none'."""
    ident = [(n, s) for n, s in candidates if identical(s_old, s, lin_tol, ang_tol)]
    if len(ident) == 1:
        return "identical", ident[0][0], []
    if len(ident) > 1:
        return "ambiguous", None, [n for n, _ in ident]
    same = [(score(s_old, s), n) for n, s in candidates if same_carrier(s_old, s, lin_tol, ang_tol)]
    same.sort()
    if len(same) == 1:
        return "same_carrier", same[0][1], []
    if len(same) > 1:
        # accept the closest only when it is clearly closer than the next one
        if same[0][0] < 0.25 * same[1][0]:
            return "same_carrier", same[0][1], [n for _, n in same[1:4]]
        return "ambiguous", None, [n for _, n in same[:6]]
    return "none", None, []


# ---------------------------------------------------------------- placements as (base, quaternion)
def quat_rotate(q, v):
    # q = (x, y, z, w) as FreeCAD's Rotation.Q
    x, y, z, w = q
    u = (x, y, z)
    t = cross(u, v)
    t = (2 * t[0], 2 * t[1], 2 * t[2])
    c = cross(u, t)
    return (v[0] + w * t[0] + c[0], v[1] + w * t[1] + c[1], v[2] + w * t[2] + c[2])


def plc_close(p1, p2, lin_tol, ang_tol):
    """p = (base, quat). Same origin and same X and Z axes."""
    if dist(p1[0], p2[0]) > lin_tol:
        return False
    for ax in ((1, 0, 0), (0, 0, 1)):
        if not parallel(quat_rotate(p1[1], ax), quat_rotate(p2[1], ax), ang_tol, same_sense=True):
            return False
    return True


def plc_delta(p1, p2):
    """(distance mm, angle deg between Z axes, angle deg between X axes)"""
    zd = dot(unit(quat_rotate(p1[1], (0, 0, 1))), unit(quat_rotate(p2[1], (0, 0, 1))))
    xd = dot(unit(quat_rotate(p1[1], (1, 0, 0))), unit(quat_rotate(p2[1], (1, 0, 0))))
    clamp = lambda c: max(-1.0, min(1.0, c))
    return dist(p1[0], p2[0]), math.degrees(math.acos(clamp(zd))), math.degrees(math.acos(clamp(xd)))


# ---------------------------------------------------------------- subnames
ELEMENT_PREFIXES = ("Face", "Edge", "Vertex")


def split_sub(sub):
    """'Body.Pad.;#a:1;:G0;XTR.Face6' -> ('Body.Pad.', 'Face6', True_if_mapped)
       'Face6' -> ('', 'Face6', False);   '?Face6' -> ('', 'Face6', True) (broken)
       'Body.' (whole object) -> ('Body.', '', False)"""
    if sub is None:
        return "", "", False
    names = sub.split(".")
    last = names[-1]
    mapped = False
    if last.startswith("?"):
        last = last[1:]
        mapped = True
    if len(names) >= 2 and names[-2].startswith(";"):
        names.pop(-2)
        mapped = True
    prefix = ".".join(names[:-1])
    if prefix:
        prefix += "."
    return prefix, last, mapped


def element_kind(name):
    for k in ELEMENT_PREFIXES:
        if name.startswith(k) and name[len(k):].isdigit():
            return k
    return ""


def is_broken_sub(sub):
    return sub is not None and "?" in sub
