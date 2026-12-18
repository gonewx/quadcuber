#!/usr/bin/env python3
"""Rebuild only the passive Low61 64179/15100 X12 interface."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source_mpd", type=Path)
parser.add_argument("fixed_legacy_parser", type=Path)
args = parser.parse_args()
MPD = "5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56"
PARSER = "b4a1b460fc81067aa1d771889edec3381f2f52b52c203c90a5384021b9f2a16c"
raw = args.source_mpd.read_bytes()
assert sha256(raw).hexdigest() == MPD
assert sha256(args.fixed_legacy_parser.read_bytes()).hexdigest() == PARSER
legacy = runpy.run_path(str(args.fixed_legacy_parser))
db = legacy["part_db"](raw)
native = legacy["raw_triangles"](db)
X, Y, Z = np.eye(3)
A = np.diag([1., -1., -1.])
parts = [
    ("existing_west_wall", "64179.dat", [16, 24, 112], [-Y, X, Z]),
    ("new_crossmember", "32524.dat", [32, 0, 112], [-Z, Y, X]),
    ("new_reaction_angle", "15100.dat", [8, 8, 112], [-Y, X, Z]),
    ("new_root_left", "2780.dat", [32, 4, 112], [Y, -X, Z]),
    ("new_root_right", "2780.dat", [48, 4, 112], [Y, -X, Z]),
]
mesh = {}
for key, part, c, columns in parts:
    assert np.isclose(np.linalg.det(columns), 1)
    mesh[key] = .4 * (native(part) @ A) @ np.asarray(columns) + c
n = legacy["recursive_authors"](db, [p[1] for p in parts])
assert n == 65
wall = mesh["existing_west_wall"]
reaction = mesh["new_reaction_angle"]
assert np.isclose(wall[:,:,0].min(), 12.) and np.isclose(reaction[:,:,0].max(), 12.)
def patch(geo):
    return geo[(abs(geo[:,:,0]-12.)<1e-8).all(axis=1)][:,:,1:].copy()

def det(u, v):
    return u[0]*v[1]-u[1]*v[0]

def area(s):
    return sum(det(x, s[(i+1) % len(s)]) for i, x in enumerate(s))/2 if len(s)>2 else 0.

def overlap(poly, cutter):
    out = list(poly if area(poly)>=0 else list(poly)[::-1])
    cutter = cutter if area(cutter)>=0 else cutter[::-1]
    if abs(area(cutter))<1e-12:
        return 0.
    for i in range(3):
        p,q = cutter[i],cutter[(i+1)%3]
        edge=q-p
        inside=out
        out=[]
        for k,cur in enumerate(inside):
            prev=inside[k-1]
            du,dv=det(edge,prev-p),det(edge,cur-p)
            if (du>=0.) != (dv>=0.):
                out.append(prev+(cur-prev)*(du/(du-dv)))
            if dv>=0.:
                out.append(cur)
        if not out:
            return 0.
    return abs(area(out))

w, f = patch(wall), patch(reaction)
positives = []
for u in w:
    for v in f:
        if np.any(np.maximum(u.min(0),v.min(0)) > np.minimum(u.max(0),v.max(0))):
            continue
        s = overlap(u,v)
        if s>1e-8:
            positives.append(s)
assert (len(w),len(f),len(positives)) == (788,32,29)
assert np.isclose(sum(positives),3.6442989390607465,rtol=0,atol=1e-9)
assert np.isclose(max(positives),.275543999999968,rtol=0,atol=1e-9)
print(json.dumps({
    "coordinate_frame": "low61 right handed Y-up, millimetres",
    "native_hash": MPD, "reused_parser_hash": PARSER, "attributed_local_part_blocks":n,
    "instances":[{"id":i,"stock":s,"center_mm":c,"rotation_columns":np.array(m).tolist()} for i,s,c,m in parts],
    "interface":{"wall_outward_normal":[-1,0,0],"reaction_body_outward_normal":[1,0,0],
                 "plane_x_mm":12.,"native_wall_triangles_in_plane":len(w),
                 "native_reaction_triangles_in_plane":len(f),"positive_projected_clips":len(positives),
                 "summed_clip_area_mm2":round(sum(positives),10),"largest_clip_mm2":round(max(positives),10)},
    "restricted_scope":"coplanar static contact candidate only; no collision sweep, holding force, or complete path acceptance",
    "physical_accepted":False,"working_tolerance_claim":False,"hardware_commands":0,"motion_keys":[],
}, indent=2, sort_keys=True))
