"""Geometry/kinematics screen for a possible LEGO-stock axially retreating nose.

It does not add a geometry joint to the robot, check the rail, assert a
holding force, or authorize hardware. The head stands at zero roll in park.
The only moving bound is an adjacent rotating mechanism's original mesh.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np

NORMAL = {"L": (0, -1), "R": (0, 1), "F": (2, 1), "B": (2, -1)}
CUBE_EDGE = 56.


def lower(box, normal):
    axis, sign = normal
    return box[0][axis] if sign > 0 else -box[1][axis]


def upper(box, normal):
    axis, sign = normal
    return box[1][axis] if sign > 0 else -box[0][axis]


def surface_boxes(bodies, rotor_axis=None):
    out = []
    for item in bodies:
        p = item["triangles_mm"].reshape((-1, 3))
        l, h = p.min(0), p.max(0)
        if rotor_axis is not None:
            lateral = [i for i in range(3) if i != rotor_axis]
            r = np.linalg.norm(p[:, lateral], axis=1).max()
            l[lateral], h[lateral] = -r, r
        out.append(((l, h), item["id"]))
    return out


def screen(models, margin_mm):
    parked = {a: surface_boxes(p) for a, p in models.items()}
    rotating = {a: surface_boxes(p, NORMAL[a][0]) for a, p in models.items()}

    def plane(target):
        best = max((float(target + margin_mm - lower(box, NORMAL[a])), a, id)
                   for a, items in parked.items() for box, id in items)
        return {"retraction_mm": max(0.0, best[0]), "arm": best[1], "limiting_instance": best[2]}

    travel = (0.0, "", "", "", "")
    for park_arm, items in parked.items():
        normal = NORMAL[park_arm]
        lateral = [i for i in range(3) if i != normal[0]]
        for rotate_arm, rotor in rotating.items():
            if NORMAL[rotate_arm][0] == normal[0]:
                continue
            for x, x_id in items:
                for y, y_id in rotor:
                    # Already-separated intervals remain separated in lateral dimensions.
                    if any(max(y[0][i] - x[1][i], x[0][i] - y[1][i]) > margin_mm for i in lateral):
                        continue
                    t = float(upper(y, normal) - lower(x, normal) + margin_mm)
                    if t > travel[0]:
                        travel = (t, park_arm, x_id, rotate_arm, y_id)
    return {"vertical_feed_plane": plane(CUBE_EDGE / 2.),
            "single_horizontal_axis_cube_turn_plane": plane(CUBE_EDGE / math.sqrt(2.)),
            "adjacent_full_spin_pair_boxes": {"retraction_mm": travel[0],
                "park_arm": travel[1], "park_part": travel[2],
                "rotating_arm": travel[3], "rotating_part": travel[4]}}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    basepath = Path(__file__).resolve().parents[1]
    ap.add_argument("--model-dir", type=Path, default=basepath / "one")
    ap.add_argument("--b2-dir", type=Path, default=basepath / "one" / "b2")
    ap.add_argument("--reserve-mm", type=float, default=1.)
    ap.add_argument("--engineering-travel-mm", type=float, default=32.)
    a = ap.parse_args()
    if not math.isfinite(a.reserve_mm) or a.reserve_mm < 0 or not (0 < a.engineering_travel_mm < 200):
        ap.error("nonnegative finite reserve and 0–200 mm target required")
    sys.path[:0] = [str(a.model_dir), str(a.b2_dir)]
    import stock_head as h
    import b2_head as b
    m1 = {arm: h.parts("B-dogbone", arm, 0., 0., "ldraw", False) for arm in NORMAL}
    m2 = {arm: b.parts(arm, 0., 0., "ldraw", False) for arm in NORMAL}
    rack = []
    for teeth in (12, 16, 20):
        pitch_r = teeth / 2.
        rack.append({"teeth": teeth, "assumed_module_mm": 1., "pitch_radius_mm": pitch_r,
                     "ideal_travel_at_270_deg_mm": pitch_r * math.radians(270.),
                     "ideal_travel_at_180_deg_mm": pitch_r * math.pi,
                     "ideal_degrees_for_engineering_target": math.degrees(a.engineering_travel_mm / pitch_r)})
    out = {
        "status": "ARCHITECTURE_SCREEN_ONLY",
        "sources_sha256": {q.name: sha256(q.read_bytes()).hexdigest() for q in
                         (a.model_dir / "stock_head.py", a.b2_dir / "b2_head.py")},
        "assumed_reserve_mm": a.reserve_mm,
        "engineering_travel_target_mm": a.engineering_travel_mm,
        "stock_B": screen(m1, a.reserve_mm),
        "stock_B2": screen(m2, a.reserve_mm),
        "illustrative_rack_kinematics": rack,
        "scope": "Conservative axis-plane and per-part radial box release thresholds, 56 mm sharp ideal cube, rotating portions only. No actual rail, sliding spline, fixed frame, cabinet, tray, clip fit, forces, available servo travel, or loaded verification. Values are sufficient bounds under this limited geometry, not a physical machining requirement."
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
