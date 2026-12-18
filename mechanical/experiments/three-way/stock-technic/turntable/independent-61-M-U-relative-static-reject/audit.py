#!/usr/bin/env python3
"""Isolated CAD contrast for the signed relative X motion of one M and one U component."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("c5835d", type=lambda p: Path(p).resolve())
parser.add_argument("late_native_parser", type=Path)
a = parser.parse_args()
T = a.c5835d / "mechanical/experiments/three-way/stock-technic"
source = a.c5835d / "mechanical/inputs/baseline-machine-899.mpd"
def pin(f, h):
    b = f.read_bytes()
    if hashlib.sha256(b).hexdigest() != h:
        raise ValueError(f"unexpected frozen source: {f.name}")
    return b
pins = {
    "baseline_mpd": "5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56",
    "native_parser": "b4a1b460fc81067aa1d771889edec3381f2f52b52c203c90a5384021b9f2a16c",
    "mesh_checker": "85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb",
}
raw = pin(source, pins["baseline_mpd"])
pin(a.late_native_parser, pins["native_parser"])
pin(T / "turntable/correction/native_check.py", pins["mesh_checker"])
legacy = runpy.run_path(str(a.late_native_parser))
checker = runpy.run_path(str(T/"turntable/correction/native_check.py"))["crossing"]
P = legacy["part_db"](raw)
native = legacy["raw_triangles"](P)
X,Y,Z = np.eye(3)
A = np.diag([1.,-1.,-1.])
def build(part, p, columns):
    assert np.isclose(np.linalg.det(columns), 1)
    return .4 * (native(part) @ A) @ np.asarray(columns) + p

def check(L, u):
    U = build("43857.dat", [32+u,4,16], [-X,Z,Y])
    M = build("32524.dat", [104-L,0,16], [-Z,Y,X])
    r = checker(M,U)
    return {"M_input_L_mm":L,"U_X_mm":u,"relative_delta_mm":round(u-(40-L),8),
            "strict_point_xyz_mm":list(r) if r else None}
assert legacy["recursive_authors"](P,["43857.dat","32524.dat"]) == 23
cases = {
    "M_closing_while_U_open":check(40.4,.5),
    "relative_zero_at_U_open":check(39.5,.5),
    "near_boundary_0p8000":check(40.0,.8000),
    "near_boundary_0p8001":check(40.0,.8001),
}
assert cases["M_closing_while_U_open"]["strict_point_xyz_mm"] is not None
assert np.allclose(cases["M_closing_while_U_open"]["strict_point_xyz_mm"],
                   [36.,-.5029,16.],rtol=0,atol=1e-4)
assert cases["relative_zero_at_U_open"]["strict_point_xyz_mm"] is None
assert cases["near_boundary_0p8000"]["strict_point_xyz_mm"] is None
assert cases["near_boundary_0p8001"]["strict_point_xyz_mm"] is not None
print(json.dumps({"case":"ed079b41 / 6f760120 limited two-part static X comparison",
 "atomic_poses_only":True,"original_parts":["43857.dat","32524.dat"],
 "zero_cross_machine_inheritance":True,"failed_U_ground_not_included":True,
 "curves_or_permission_claimed":False,"motion_keys":[],"commands":0,"physical_pass":False,
 "poses":cases,"source_hashes":pins}, indent=2, sort_keys=True))
