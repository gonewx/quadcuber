"""Independent targeted Euclidean distance on the two R hard-tip/cubie hotspots.

This program does not certify the whole motion or physical clearance. It
replaces a single max-axis projection bound with point/face and edge/edge
distance at each requested CAD pose, after testing triangle/box intersection.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path

import numpy as np
import sweep_rig as S

HERE = Path(__file__).resolve().parent
W = S.CUBE_HALF
V = np.array(list(itertools.product((-1.0, 1.0), repeat=3))) * W
EDGES = [(a, b) for i, a in enumerate(V) for b in V[i + 1:] if sum(a != b) == 1]


def dot(a, b):
    return (a * b).sum(-1)


def divide(n, d):
    return np.divide(n, d, out=np.zeros_like(n), where=abs(d) > 1e-12)


def segment_distance_sq(p, u, q, v):
    w = p - q
    a, b, c, d, e = dot(u, u), dot(u, v), dot(v, v), dot(u, w), dot(v, w)
    denominator = a * c - b * b
    s = divide(b * e - c * d, denominator)
    t = divide(a * e - b * d, denominator)
    inside = (denominator > 1e-12) & (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    vec = w + s[:, None] * u - t[:, None] * v
    best = np.where(inside, dot(vec, vec), np.inf)
    for s in (0., 1.):
        t = np.clip((e + b * s) / c, 0, 1)
        vec = w + s * u - t[:, None] * v
        best = np.minimum(best, dot(vec, vec))
    for t in (0., 1.):
        s = np.clip(divide(b * t - d, a), 0, 1)
        vec = w + s[:, None] * u - t * v
        best = np.minimum(best, dot(vec, vec))
    return best


def point_triangle_distance_sq(point, tri):
    x = tri[:, 1] - tri[:, 0]
    y = tri[:, 2] - tri[:, 0]
    w = point - tri[:, 0]
    xx, yy, xy, sx, sy = dot(x, x), dot(y, y), dot(x, y), dot(x, w), dot(y, w)
    den = xx * yy - xy**2
    a = divide(sx * yy - sy * xy, den)
    b = divide(sy * xx - sx * xy, den)
    project = (den > 1e-12) & (a >= 0) & (b >= 0) & (a + b <= 1)
    d = w - a[:, None] * x - b[:, None] * y
    best = np.where(project, dot(d, d), np.inf)
    for i in range(3):
        p = tri[:, i]; e = tri[:, (i + 1) % 3] - p; q = point - p
        t = np.clip(divide(dot(q, e), dot(e, e)), 0, 1)
        d = q - t[:, None] * e
        best = np.minimum(best, dot(d, d))
    return best


def box_distance(tri):
    """Euclidean distance from posed CAD triangle set to nominal centered cubie."""
    upper = float(np.linalg.norm(np.maximum(abs(tri) - W, 0), axis=-1).min())
    sep = np.maximum(np.maximum(tri.min(1) - W, -W - tri.max(1)), 0)
    tri = tri[np.linalg.norm(sep, axis=1) <= upper + 1e-8]
    for i in np.flatnonzero(S.sat.sat(tri, W) <= 1e-8):
        if S.sat.interior(tri[i], W) is not None:
            return 0., True
    result = upper**2
    for p in V:
        result = min(result, float(point_triangle_distance_sq(p, tri).min()))
    for j in range(3):
        a = tri[:, j]
        u = tri[:, (j + 1) % 3] - a
        for q, b in EDGES:
            result = min(result, float(segment_distance_sq(a, u, q, b - q).min()))
    return math.sqrt(result), False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-deg", type=float, default=69.)
    parser.add_argument("--to-deg", type=float, default=90.)
    parser.add_argument("--step-deg", type=float, default=.25)
    a = parser.parse_args()
    if not 0 <= a.from_deg < a.to_deg <= 90 or not 0 < a.step_deg <= 5:
        parser.error("Require 0 <= start < stop <= 90 and 0 < step <= 5 degrees.")
    ref = np.array([[[W[0] + 2, -1, -1], [W[0] + 2, 1, -1], [W[0] + 2, 0, 1]]])
    assert box_distance(ref) == (2., False)
    ph = next(p for p in S.P.phases(S.new.OPEN_STROKE_MM) if p.name == "turn-R-+90")
    targets = {(1, -1, 0), (1, -1, 1)}
    angles = np.linspace(a.from_deg, a.to_deg, math.ceil((a.to_deg - a.from_deg) / a.step_deg) + 1)
    results = []
    for pressure in ((1., 2., 0.), (-1., -2., 0.)):
        best, first = None, None
        for angle in angles:
            a0 = ph.at(angle / 90)
            part = next(
                p for p in S.arm_parts("bridge", "R", round(a0.strokes["R"], 9),
                round(a0.rolls["R"], 8), *pressure) if p.id == "R-upper-finger"
            )
            for cell in S.P.cubies(a0):
                if tuple(cell.i) not in targets:
                    continue
                dist, hit = box_distance((part.tri - cell.center) @ cell.rotation)
                r = {"distance_mm": dist, "angle_deg": float(angle), "cubie": [int(i) for i in cell.i]}
                if best is None or dist < best["distance_mm"]:
                    best = r
                if hit and first is None:
                    first = r
        results.append({"assumed_cross_mm_roll_deg_dy_mm": pressure, "closest_sample": best, "first_strict_witness": first})
    print(json.dumps({
        "head_model_sha256": sha256((HERE / "head_model.py").read_bytes()).hexdigest(),
        "scope": "Derived actual candidate triangles vs two nominal cubies for specific reported R+90 hotspots. No other pairs, continuous path, measured tolerance, elastic deformation or powered release.",
        "part": "R-upper-finger",
        "interval_deg": [float(angles[0]), float(angles[-1])],
        "maximum_step_deg": float(np.diff(angles).max()),
        "number_of_angles": len(angles),
        "results": results,
    }, indent=2))


if __name__ == "__main__":
    main()
