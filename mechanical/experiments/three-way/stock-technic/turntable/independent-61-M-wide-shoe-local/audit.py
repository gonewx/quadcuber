#!/usr/bin/env python3
"""Static M shoe layer check and separate fixed-column rejection."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("c5835d", type=lambda p: Path(p).resolve())
parser.add_argument("late_native_parser", type=Path)
parser.add_argument("x12_local_audit", type=Path)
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
    "clip_helper": "440c20d8c56b1cbe384856a0256601ffa01fedd67101634d858a10fd987d029e"
}
raw = pin(source, pins["baseline_mpd"])
pin(a.late_native_parser, pins["native_parser"])
pin(T / "turntable/correction/native_check.py", pins["mesh_checker"])
astsrc = ast.parse(pin(a.x12_local_audit, pins["clip_helper"]).decode())
funcs = [n for n in astsrc.body if isinstance(n, ast.FunctionDef) and n.name in ("det","area","overlap")]
assert len(funcs) == 3
ctx = {}
exec(compile(ast.Module(funcs, []), a.x12_local_audit.name, "exec"), ctx)
overlap = ctx["overlap"]

legacy = runpy.run_path(str(a.late_native_parser))
checker = runpy.run_path(str(T/"turntable/correction/native_check.py"))["crossing"]
P = legacy["part_db"](raw)
native = legacy["raw_triangles"](P)
X,Y,Z = np.eye(3)
A = np.diag([1.,-1.,-1.])
def build(part, p, columns):
    assert np.isclose(np.linalg.det(columns), 1)
    return .4 * (native(part) @ A) @ np.asarray(columns) + p

# Both examples are from c9d2d2e7, at explicitly different input positions.
M_shoe = build("43857.dat", [31.6,-12,24], [-X,Z,Y]) # L40.4
assert legacy["recursive_authors"](P,["43857.dat","6536.dat","32278.dat"]) == 44
assert abs(M_shoe[...,0].min() - 28.0) < 1e-9
foot = M_shoe[(np.abs(M_shoe[...,0]-28.) < 1e-8).all(axis=1)][:,:,1:].copy()
bands = [("D",-44,-16-28/3),("M",-16-28/3,-16+28/3),("U",-16+28/3,12)]
def clips(lo, hi):
    W = np.array([[lo,-28],[hi,-28],[hi,28],[lo,28]])
    vals = [sum(overlap(g, W[[0,i,i+1]]) for i in (1,2)) for g in foot]
    return [round(x,10) for x in vals if x > 1e-8]
positive = {layer:clips(lo,hi) for layer,lo,hi in bands}
assert positive == {"D":[],"M":[32.,32.],"U":[]}
assert np.allclose(foot.reshape(-1,2).min(0),[-16.,20.],rtol=0,atol=1e-9)
assert np.allclose(foot.reshape(-1,2).max(0),[-8.,28.],rtol=0,atol=1e-9)

adapter = build("6536.dat", [40.5,-16,32], [Y,X,-Z]) # L39.5
upright = build("32278.dat", [40,-48,32], [X,Z,-Y])
x = checker(adapter, upright)
assert x is not None and np.allclose(x,[38.2105,-17.5587,31.4441],rtol=0,atol=1e-4)
print(json.dumps({
    "source_hashes":pins,"hardware_commands":0,"physical_accepted":False,"motion_keys":[],
    "ideal_cube_center":[0,-16,0],"ideal_cube_side_mm":56,
    "c9d2d2e7_shoe_in_isolation":{"input_L_mm":40.4,"id":"43857.dat","nominal_min_x_mm":28.,
      "yz_outline_min_max_mm":[[-16.,20.],[-8.,28.]],"layer_positive_clip_areas_mm2":positive,
      "ideal_M_total_planar_clip_mm2":64.},
    "c9d2d2e7_fixed_column_rejection":{"input_L_mm":39.5,"candidate":"6536.dat",
      "old_fixed":"32278.dat","unchanged_old_instance":"RH-clean-upright-32278-1",
      "strict_crossing_point_mm":list(x)},
    "does_not_merge_with_U":True,"never_treat_two_input_positions_as_clamp_acceptance":True,
    "no_working_tolerance_or_contact_strength_claim":True,
}, indent=2,sort_keys=True))
