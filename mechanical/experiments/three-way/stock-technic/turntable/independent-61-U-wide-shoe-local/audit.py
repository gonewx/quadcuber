#!/usr/bin/env python3
"""Only one OEM U shoe vs a centered ideal 56 mm cube, plus an independent frame rejection."""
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

shoe = build("43857.dat", [32,4,16], [-X,Z,Y])
assert legacy["recursive_authors"](P,["43857.dat"]) == 21
assert abs(shoe[...,0].min() - 28.4) < 1e-9
shifted = shoe - .4 * X
foot = shifted[(np.abs(shifted[...,0]-28) < 1e-8).all(axis=1)][:,:,1:].copy()
bands = [("D",-44,-16-28/3),("M",-16-28/3,-16+28/3),("U",-16+28/3,12)]
def clips(lo, hi):
    W = np.array([[lo,-28],[hi,-28],[hi,28],[lo,28]])
    vals = [sum(overlap(g, W[[0,i,i+1]]) for i in (1,2)) for g in foot]
    return [round(x,10) for x in vals if x > 1e-8]
positive = {layer:clips(lo,hi) for layer,lo,hi in bands}
assert positive == {"D":[],"M":[],"U":[32.0,32.0]}
assert np.allclose(foot.reshape(-1,2).min(0),[0.,12.],rtol=0,atol=1e-9)
assert np.allclose(foot.reshape(-1,2).max(0),[8.,20.],rtol=0,atol=1e-9)

# This is a different, explicitly separate service-fixture question.
new = build("40490.dat", [48,0,40], [X,Y,Z])
old = build("32524.dat", [56,0,40], [Y,Z,X])
x = checker(new, old)
assert x is not None and np.allclose(x,[49.3777,-3.6,36.674],rtol=0,atol=1e-4)
print(json.dumps({
    "source_hashes":pins,"hardware_commands":0,"physical_accepted":False,"motion_keys":[],
    "ideal_cube_center":[0,-16,0],"ideal_cube_side_mm":56,
    "case_0c310232_U_shoe_only":{"id":"43857.dat","nominal_min_x_mm":28.4,"static_towards_x_mm":-.4,
      "yz_outline_min_max_mm":[[0.,12.],[8.,20.]],"layer_positive_clip_areas_mm2":positive,
      "ideal_U_total_planar_clip_mm2":64.,"does_not_join_4254_or_prove_force":True},
    "case_c8cd384_U_support_static_reject_only":{
      "candidate":"40490.dat","old_fixed":"32524.dat","unchanged_old_instance":"remote-fixed-crossing-0",
      "strict_crossing_point_mm":list(x),"does_not_accept_support_assembly":True},
    "phases_not_combined":True,"no_working_tolerance_or_contact_strength_claim":True,
}, indent=2,sort_keys=True))
