"""Rigidbody stock nose along the proposed 32-mm axial insertion; one arm only."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import numpy as np

HALF, SEAM, RETRACT = 28., 56. / 6., 32.
CENTER = np.array([RETRACT / 2., 0., 0.])
HALF_SWEPT = np.array([HALF + RETRACT / 2., HALF, HALF])
CASES = [(0.,0.,0.), (.5,0.,0.), (-.5,0.,0.), (0.,1.,2.), (0.,-1.,-2.), (.5,1.,2.), (-.5,-1.,-2.)]
EPS = 1e-7


def rotate_x(roll):
    c, s = np.cos(np.radians(roll)), np.sin(np.radians(roll))
    return np.array([[1.,0.,0.],[0.,c,s],[0.,-s,c]])


def assess(parts, dy, dz, roll, source, sat):
    hard_hits, soft_face = [], {}
    for obj in parts:
        tri = obj["triangles_mm"] @ rotate_x(roll) + [0.,dy,dz]
        if obj["material"] == "rubber":
            cut = []
            for t in tri[(tri[...,0].max(axis=1)>=-HALF) & (tri[...,0].min(axis=1)<=-SEAM)]:
                poly = list(t)
                for ax, limit, sign in ((0,-HALF,-1),(0,-SEAM,1),(2,-SEAM,-1),(2,SEAM,1)):
                    poly = source.poly_clip(poly, ax, limit, sign)
                cut.extend(poly)
            if cut:
                sign = 1 if tri[...,1].mean() > 0 else -1
                soft_face[obj["id"]] = round(min(float(sign*p[1]-HALF) for p in cut), 6)
            else:
                soft_face[obj["id"]] = None
            continue
        q = tri - CENTER
        t = q[(q.min(axis=1) <= HALF_SWEPT).all(axis=1) &
              (q.max(axis=1) >= -HALF_SWEPT).all(axis=1)]
        for face in t[sat.sat(t, HALF_SWEPT)<=EPS]:
            w = sat.interior(face, HALF_SWEPT)
            if w is not None:
                hard_hits.append({"instance": obj["id"], "part": obj["part_id"],
                                  "witness_mm": (w+CENTER).tolist()})
                break
    return {"assumed_dy_mm":dy,"assumed_dz_mm":dz,"assumed_roll_deg":roll,
            "hard_surface_union_witnesses":hard_hits,
            "final_soft_pressure_face_signed_gap_mm":soft_face}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parents[1]
    stock = base if (base/"stock_head.py").is_file() else base/"one"
    if "QC_STOCK_BASE" not in os.environ:
        for parent in base.parents:
            if (parent/"mechanical"/"candidate.py").is_file():
                os.environ["QC_STOCK_BASE"]=str(parent)
                break
    p.add_argument("--stock", type=Path, default=stock)
    p.add_argument("--b2", type=Path, default=stock/"b2")
    p.add_argument("--sweep", type=Path, default=base/"checks" if (base/"checks"/"sweep_samples.py").is_file() else base/"two")
    a = p.parse_args()
    sys.path[:0] = [str(a.stock),str(a.b2),str(a.sweep)]
    import stock_head as h
    import b2_head as b
    import sweep_samples as s
    out = {
        "status":"HOLD_PHYSICAL",
        "method":"Rigid native triangles and SAT/clipping vs exact axial slab union; signed pad/cube pressure-face gap at final stationary pose. Interior sample is evidence against separation. No elastomer resistance or loaded hold.",
        "variant_basis_sha256":{n.name:sha256(n.read_bytes()).hexdigest()
                                for n in (a.stock/"stock_head.py",a.b2/"b2_head.py")},
        "scope":"L drive axis, static zero roll nominal mount, 56-mm sharp cube. Does not check the proposed track, all four arms, torque, load, preload, or catch.",
        "variants": {n:[assess(parts,*values,h,s) for values in CASES]
                     for n,parts in (("B",h.parts("B-dogbone","L",0.,0.,"ldraw",False)),
                                     ("B2",b.parts("L",0.,0.,"ldraw",False)))}
    }
    print(json.dumps(out,indent=2))


if __name__ == "__main__":
    main()
