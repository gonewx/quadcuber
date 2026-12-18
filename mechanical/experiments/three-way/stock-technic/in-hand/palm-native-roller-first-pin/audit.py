#!/usr/bin/env python3
"""Passive CAD comparison: three native pieces, four independent static offsets."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import numpy as np

pa = argparse.ArgumentParser(description=__doc__)
pa.add_argument("baseline", type=Path)
pa.add_argument("late_native_parser", type=Path)
a = pa.parse_args()
base = a.baseline.resolve()
T = base / "mechanical/experiments/three-way/stock-technic"
mpd = base / "mechanical/inputs/baseline-machine-899.mpd"
check = T / "turntable/correction/native_check.py"
inputs = {
    "mpd": (mpd,"5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56"),
    "parser": (a.late_native_parser,"b4a1b460fc81067aa1d771889edec3381f2f52b52c203c90a5384021b9f2a16c"),
    "crossing": (check,"85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb"),
}
for k,(p,h) in inputs.items():
    if hashlib.sha256(p.read_bytes()).hexdigest() != h:
        raise ValueError("unexpected baseline input " + k)
N = runpy.run_path(str(a.late_native_parser))
D = N["part_db"](mpd.read_bytes())
nat = N["raw_triangles"](D)
crossing = runpy.run_path(str(check))["crossing"]
X,Y,Z = np.eye(3)
A = np.diag([1.,-1.,-1.])
def stock(k,c,M):
    mat=np.asarray(M)
    assert np.isclose(np.linalg.det(mat),1)
    return .4 * (nat(k) @ A) @ mat + c
parts = ["32123a.dat","6536.dat","32062.dat"]
assert N["recursive_authors"](D,parts) == 42
r=stock(parts[0],[-16,-48,16],[Z,Y,-X])
e=stock(parts[1],[-8,-40,16],[-Z,X,-Y])
pin=stock(parts[2],[-16,-36,16],[Y,-X,Z])
p=np.array([-32.,-48.,32.])
v=np.deg2rad(1.4365968480706215); c,s=np.cos(v),np.sin(v)
r=(r-p)@np.array([[1,0,0],[0,c,s],[0,-s,c]])+p
rows=[]
for d in (0., .001, .5, 1.):
    pts = {key: crossing(r+d*Y, g) for key,g in (("pin",pin),("elbow",e))}
    rows.append({"diagnostic_static_y_translation_mm":d, "strict_points_mm":{k:list(v) if v else None for k,v in pts.items()}})
assert [[k for k,v in l["strict_points_mm"].items() if v is not None] for l in rows] == [[],["pin"],["pin"],["pin","elbow"]]
assert rows[1]["strict_points_mm"]["pin"] == [-17.0,-44.0,16.0895]
print(json.dumps({
    "case":"palm left capture miniature static high roller and elbow",
    "inputs_sha256":{k:v[1] for k,v in inputs.items()},"attributed_part_blocks":42,
    "oem_roots":parts,"unconnected_three_piece_comparison_only":True,
    "no_load_strength_or_tolerance_claim":True,"physical_pass":False,
    "motion_keys":[],"hardware_commands":0,"static_witnesses":rows,
},indent=2,sort_keys=True))
