"""Independent stock A/B point-event search; not a continuous or force check."""
import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

CUBE_HALF = 28.
SEAM = 56. / 6.
DEFAULT = [(0., 0., 0.), (0., 1., 2.), (0., -1., -2.),
           (0., 1., -2.), (0., -1., 2.), (0., 2., 3.)]


def rotate(points, angle_deg, axis):
    c, s = np.cos(np.radians(angle_deg)), np.sin(np.radians(angle_deg))
    out = points.copy()
    a, b = {0: (1, 2), 2: (0, 1)}[axis]
    out[:, a] = c * points[:, a] - s * points[:, b]
    out[:, b] = s * points[:, a] + c * points[:, b]
    return out


def plane_scores(points, lo, hi):
    return np.minimum(points - lo, hi - points).min(axis=1)


def sampled_materials(source):
    out = {}
    for i, body in enumerate(source):
        tri = body["triangles_mm"]
        points = np.vstack((tri.reshape(-1, 3),
                           ((tri + np.roll(tri, 1, axis=1)) * .5).reshape(-1, 3),
                           tri.mean(axis=1)))
        pair = out.setdefault(body["material"], ([], []))
        pair[0].append(points)
        pair[1].append(np.full(len(points), i))
    return {k: (np.vstack(a), np.concatenate(b)) for k, (a, b) in out.items()}


def case(source, arrays, angles, dy, dz, roll_error):
    r, t = CUBE_HALF, SEAM
    d = np.array([0., dy, dz])
    results = {}
    for material, (cloud, tags) in arrays.items():
        pts = rotate(cloud, roll_error, 0) + d
        tested = np.hypot(pts[:, 0], pts[:, 1]) <= 43.
        fixed_head, fixed_ids = pts[tested], tags[tested]
        slab = np.minimum(abs(fixed_head[:, 2]) - t, r - abs(fixed_head[:, 2]))
        potentially_active = (abs(cloud[:, 0]) <= 34.) & (np.hypot(cloud[:, 1], cloud[:, 2]) <= 43.)
        active, active_ids = cloud[potentially_active], tags[potentially_active]
        best = {}

        def score(name, scores, ids, coordinates, theta):
            i = int(scores.argmax())
            depth = float(scores[i])
            if name not in best or depth > best[name]["signed_point_score_mm"]:
                b = source[int(ids[i])]
                best[name] = {"angle_deg": float(theta), "part_id": b["part_id"],
                              "instance": b["id"], "signed_point_score_mm": depth,
                              "point_in_cube_frame_mm": coordinates[i].tolist()}

        for theta in angles:
            xy = rotate(fixed_head, -theta, 2)
            score("supporting_arm_vs_neighbor", np.minimum(slab, r - np.maximum(abs(xy[:, 0]), abs(xy[:, 1]))),
                  fixed_ids, fixed_head, theta)
            moving_head = rotate(active, theta + roll_error, 0) + d
            score("turning_arm_vs_nonmoving_layers", plane_scores(moving_head, [-t, -r, -r], [r, r, r]),
                  active_ids, moving_head, theta)
            if material == "hard":
                own = rotate(moving_head, -theta, 0)
                score("turning_arm_rigid_vs_own_layer", plane_scores(own, [-r, -r, -r], [-t, r, r]),
                      active_ids, moving_head, theta)
        results[material] = best
    return {"dy_mm": dy, "dz_mm": dz, "roll_deg": roll_error, "provenance": "CAD_nominal" if not any((dy, dz, roll_error)) else "ASSUMED", "results": results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-dir", type=Path, default=Path(__file__).resolve().parents[1] / "one")
    p.add_argument("--step", type=float, default=1.)
    p.add_argument("--end", type=float, choices=(90., 180.), default=90.)
    a = p.parse_args()
    if not math.isfinite(a.step) or a.step <= 0:
        p.error("step must be finite and positive")
    sys.path.insert(0, str(a.model_dir))
    import stock_head as h
    angle = np.linspace(-a.end, a.end, 2 * math.ceil(a.end / a.step) + 1)
    out = {"status": "HOLD_PHYSICAL", "source": "LU arm in author stock_head module from native official LDraw",
           "coords": "RH Y-up, closed L grip, reference 56-mm ideal sharp boxes; neighboring Z layer while L stays closed, active X layer while L wrist rolls with that layer",
           "semantics": "Positive score is a sampled mesh point strictly in a layer, negative is a sampled box projection, NOT proven Euclidean or continuously bounded clearance. Strength, compliance, fit and entire robot are out of scope.",
           "angle_step_max_deg": float(np.diff(angle).max()), "angles": [float(x) for x in angle], "variants": {}}
    for tag in h.VARIANTS:
        bodies = h.parts(tag, "L", 0., 0., "viewer", False)
        data = sampled_materials(bodies)
        out["variants"][tag] = {"native_rotating_instances": len(bodies), "closed_beta_deg": h.closed_angle(tag),
                                "cases": [case(bodies, data, angle, *e) for e in DEFAULT]}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
