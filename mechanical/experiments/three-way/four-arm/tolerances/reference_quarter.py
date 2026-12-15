"""Independent fit witness: moving 56 mm square sweeps a disk over 90 degrees.

This is a check of the nominal native part mesh for one closed fixed head,
not a demonstration that a real part has the example errors, that it jams,
or that shorter moves, head-to-head collisions, and deformed parts are covered.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "mechanical"))
import candidate as cad

HALF = 28.0
SEAM = HALF / 3
RADIUS = (2 * HALF**2)**0.5


def clip(poly, z, sign):
    out = []
    for i, p in enumerate(poly):
        q = poly[i - 1]
        x, y = sign * (q[2] - z), sign * (p[2] - z)
        if (x < 0) != (y < 0):
            out.append(q + (p - q) * x / (x - y))
        if y >= 0:
            out.append(p)
    return out


def closest(poly):
    points = np.array(poly)
    v, q = points[:, :2], np.roll(points[:, :2], -1, axis=0)
    cross = v[:, 0] * q[:, 1] - v[:, 1] * q[:, 0]
    if len(v) >= 3 and (np.all(cross > 0) or np.all(cross < 0)):
        return 0.0, None
    d = q - v
    n = np.einsum("ij,ij->i", d, d)
    t = np.clip(np.divide(-np.einsum("ij,ij->i", v, d), n, out=np.zeros_like(n),
                         where=n > 1e-12), 0, 1)
    witnesses = points + t[:, None] * (np.roll(points, -1, axis=0) - points)
    radii = np.linalg.norm(witnesses[:, :2], axis=1)
    i = int(radii.argmin())
    return float(radii[i]), witnesses[i]


def case(roll_deg: float, z_mm: float, y_mm: float):
    th = np.deg2rad(roll_deg)
    co, si = np.cos(th), np.sin(th)
    rot = np.array([[1., 0, 0], [0, co, -si], [0, si, co]])
    hits = []
    for i, part in enumerate(cad.state_parts({})):
        if part.arm != "R":
            continue
        mesh = cad.world(part) @ rot.T + [0, y_mm, z_mm]
        for side in [-1, 1]:
            z = mesh[:, :, 2] * side
            # Use outward-rounded bounds and a tiny open tolerance to avoid
            # reporting exact nominal seam touching as overlapping volume.
            seam, end = SEAM + 1e-7, HALF - 1e-7
            eligible = ((z.max(1) >= seam) & (z.min(1) <= end)
                        & (mesh[:, :, 0].min(1) <= RADIUS)
                        & (mesh[:, :, 0].max(1) >= -RADIUS)
                        & (mesh[:, :, 1].min(1) <= RADIUS)
                        & (mesh[:, :, 1].max(1) >= -RADIUS))
            chosen = mesh[eligible].copy()
            chosen[:, :, 2] *= side
            best, witness = RADIUS, None
            for tri in chosen:
                polygon = clip(clip(tri, seam, 1), end, -1)
                if not polygon:
                    continue
                radial, point = closest(polygon)
                if radial < best:
                    best, witness = radial, point
            if RADIUS - best > 1e-7:
                if witness is not None:
                    witness = np.round(witness * [1, 1, side], 7).tolist()
                hits.append({"part_instance": i, "part": part.name, "note": part.note,
                             "moving_side": "+Z" if side == 1 else "-Z",
                             "radial_intrusion_into_quarter_sweep_mm": round(RADIUS - best, 6),
                             "nominal_sweep_witness_xyz_mm": witness})
    return {"head_roll_deg": roll_deg, "head_side_offset_mm": z_mm,
            "head_vertical_offset_mm_in_ldraw_y_down": y_mm, "hits": hits}


def report():
    # Sensitivities chosen to expose the CAD thresholds, not sampled real tolerances.
    cases = [case(*example) for example in [(0, 0, 0), (0, 1, 0), (0, 1.34, 0),
             (0, -1.34, 0), (1, .8, 0), (2, .8, 0), (2, .8, -.5)]]
    assert not cases[0]["hits"] and not cases[1]["hits"]
    assert all(any(h["part"] == "32449.dat" for h in c["hits"]) for c in cases[2:])
    assert any(h["part"] == "32062.dat" for h in cases[-1]["hits"])
    return {
        "status": "sensitivity_only_no_measured_tolerance_or_build_acceptance",
        "assumptions": "Closed fixed R head; neighboring +Z/-Z layers remain rigid with square 56 mm cross section and nominal ±9.333 mm seams. All error examples are assumed. Roll around R local X; axes LDraw Y down.",
        "method": "Clip every native R part triangle into each outer-layer slab; find nearest projected point to the Z axis. The union of positions visited by a square cross-section in any full 90° rotation is its circumscribed disk. Positive swept overlap means a potential geometric intrusion in at least one angle, not a contact-force or jam prediction.",
        "exclusions": "No dynamic torsion/drift during a case, measured offsets or wheel deformation. Ideal square slab omits corner rounding and neighboring faces/arm-arm collisions. Tests same union for ±90° and 180°, not the timing or first corresponding angle.",
        "outer_layer_start_mm": SEAM, "swept_radius_mm": RADIUS, "cases": cases}


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2))
