#!/usr/bin/env python3
"""Independent discrete angle counterexample: native clip-head points vs a real moving layer box.

The purpose is to find repeatable *positive* witnesses, not certify separation.
The measured object in the repository is a CAD model, not an actual LEGO sample.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import candidate as C  # noqa: E402

DEFAULT = [
    {"id": "nominal", "shift_mm": [0.0, 0.0, 0.0], "roll_deg": 0.0},
    {"id": "sensitivity-0p5mm-1deg", "shift_mm": [0.0, 0.0, 0.5], "roll_deg": -1.0},
    {"id": "counterexample-0p5mm-2deg", "shift_mm": [0.0, 0.0, 0.5], "roll_deg": -2.0},
    {"id": "mirror-counterexample", "shift_mm": [0.0, 0.0, -0.5], "roll_deg": 2.0},
]
RUBBER = {"50945.dat", "50945_nominal.dat"}


def sample_head():
    chunks, parts, idx = [], {}, []
    for i, part in enumerate(C.module(0.0, 0.0), 1):
        if not part.head:
            continue
        triangle = np.asarray(C.world(part)).reshape((-1, 3, 3))
        pts = np.vstack([
            triangle.reshape((-1, 3)),
            ((triangle + np.roll(triangle, 1, axis=1)) / 2).reshape((-1, 3)),
            triangle.mean(axis=1),
        ])
        chunks.append(pts)
        idx.append(np.full(len(pts), i))
        parts[i] = {"part": part.name, "description": part.note}
    return np.concatenate(chunks), np.concatenate(idx), parts


def scan_case(points, indices, parts, case, edge, angle_step, end):
    shift = np.asarray(case["shift_mm"], dtype=float)
    roll = float(case["roll_deg"])
    if shift.shape != (3,) or not np.all(np.isfinite(shift)) or not math.isfinite(roll):
        raise ValueError("shift_mm must contain three finite head-to-cube coordinates")
    a = math.radians(roll)
    c, s = math.cos(a), math.sin(a)
    moved = points @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]]) + shift
    face_half, seam = edge / 2.0, edge / 6.0
    # Pairs outside this cylinder are provably not *point* hits at a sampled angle.
    keep = np.hypot(moved[:, 0], moved[:, 1]) <= face_half * math.sqrt(2) + 8
    pts = moved[keep]
    labels = indices[keep]
    rubber = np.isin(labels, [k for k, v in parts.items() if v["part"] in RUBBER])
    evaluations = {}
    n = math.ceil(end / angle_step)
    for side in (-1, 1):
        slab_axial = np.minimum(side * pts[:, 2] - seam, face_half - side * pts[:, 2])
        for direction in (-1, 1):
            for name, mat in (("rigid", ~rubber), ("tire", rubber)):
                ids = np.flatnonzero(mat)
                if not len(ids):
                    continue
                x, y = pts[ids, 0], pts[ids, 1]
                slab = slab_axial[ids]
                first = peak = start = finish = None
                for k, value in enumerate(np.linspace(0, direction * end, n + 1)):
                    ang = math.radians(value)
                    c, s = math.cos(ang), math.sin(ang)
                    u, v = c*x+s*y, -s*x+c*y
                    scores = np.minimum(slab, face_half - np.maximum(abs(u), abs(v)))
                    winner = int(scores.argmax())
                    gap = float(scores[winner])
                    ii = ids[winner]
                    item = {
                        "angle_deg": round(float(value), 6),
                        "inside_distance_mm": round(gap, 7),
                        "instance": int(labels[ii]),
                        **parts[int(labels[ii])],
                        "point_cube_xyz_mm": [round(float(q), 7) for q in pts[ii]],
                    }
                    if k == 0:
                        start = item["inside_distance_mm"]
                    if k == n:
                        finish = item["inside_distance_mm"]
                    if peak is None or item["inside_distance_mm"] > peak["inside_distance_mm"]:
                        peak = item
                    if gap > 1e-6 and first is None:
                        first = item
                evaluations[f"{side:+d}Z / {direction:+d} angle / {name}"] = {
                    "start_sample_score_mm": start,
                    "end_sample_score_mm": finish,
                    "first_strict_inside_sample": first,
                    "best_sample": peak,
                }
    return {**case, "provenance": "CAD nominal" if not np.any(shift) and roll == 0
            else "ASSUMED error combination, not a measured deviation", "evaluations": evaluations}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases", type=Path, help="JSON list of {id, shift_mm:[x,y,z], roll_deg}")
    p.add_argument("--edge-mm", type=float, default=56.0)
    p.add_argument("--step-deg", type=float, default=0.25)
    p.add_argument("--end-deg", type=float, choices=(90.0, 180.0), default=90.0)
    a = p.parse_args()
    if not math.isfinite(a.edge_mm) or a.edge_mm <= 0 or not math.isfinite(a.step_deg) or a.step_deg <= 0:
        p.error("edge-mm and step-deg must be finite and positive")
    cases = json.loads(a.cases.read_text()) if a.cases else DEFAULT
    points, labels, parts = sample_head()
    out = {
        "source": "Frozen four-arm CAD: original clamp, full set of modules marked head in candidate.py, not the 10197 alternative.",
        "scope": "Discrete point witnesses only, no full mesh separation, radiused cube model, dynamic displacement, force or hardware acceptance.",
        "coordinates": "LDraw model mm: +Y down; fixed head local X roll, cube neighbor rotation around Z; positive head shift means head relative to cube.",
        "inside_distance": "Minimum distance to one of the six box bounding planes at this angle when positive. Negative values and no sampled hits do not prove full clearance.",
        "method": "Native triangles' vertices, edge midpoints and centroids, inverse mapped into both 56-mm nominal moving outer-layer boxes at each angle.",
        "head_part_instances": len(parts),
        "head_points_sampled": len(points),
        "nominal_cube_edge_mm": a.edge_mm,
        "angle_step_max_deg": a.step_deg,
        "end_deg": a.end_deg,
        "cases": [scan_case(points, labels, parts, c, a.edge_mm, a.step_deg, a.end_deg) for c in cases],
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
