#!/usr/bin/env python3
"""Low 61 local OEM 6632 and 32062: matched versus stationary key phase."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import numpy as np

def require(condition,msg):
    if not condition:
        raise ValueError(msg)
pa = argparse.ArgumentParser(description=__doc__)
pa.add_argument("baseline", type=lambda p: Path(p).resolve())
pa.add_argument("late_native_parser", type=Path)
a = pa.parse_args()
T = a.baseline / "mechanical/experiments/three-way/stock-technic"
files = {
 "arm_mesh_source":(T / "four-arm/wing-r8/narrow-contact/R8-stock-narrow-pad-B-s16-closed.mpd","7329ce6d37e5270bcd388b8e672ba1f558ead9c68da9f3ec2aaa54f1edfc55be"),
 "key_mesh_source":(a.baseline / "mechanical/inputs/baseline-machine-899.mpd","5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56"),
 "checker":(T / "turntable/correction/native_check.py","85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb"),
 "parser":(a.late_native_parser,"b4a1b460fc81067aa1d771889edec3381f2f52b52c203c90a5384021b9f2a16c"),
}
r={}
for k,(p,h) in files.items():
    r[k]=p.read_bytes()
    require(sha256(r[k]).hexdigest()==h,f"wrong named input {k}")
N=runpy.run_path(str(a.late_native_parser))
crossing=runpy.run_path(str(files["checker"][0]))["crossing"]
D=N["part_db"](r["arm_mesh_source"])
K0=N["part_db"](r["key_mesh_source"])
arm_source=N["raw_triangles"](D)("6632.dat")
key_source=N["raw_triangles"](K0)("32062.dat")
require(N["recursive_authors"](D,["6632.dat"]) == 28 and len(arm_source)==812,
        "unexpected original arm closure")
N["recursive_authors"](K0,["32062.dat"])
A=np.diag([1.,-1.,-1.])
K=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
C=np.array([72.,32.,80.])
P=np.diag([-1.,1.,-1.])
def rounded(x,n=9):
    return [float(round(y,n)) for y in x] if x is not None and len(x)>0 else None
poses=[]
for L in (39.5,40,40.5):
    th=np.arcsin((40-L)/8.)
    c,s=np.cos(th),np.sin(th)
    Q=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    arm=.4*arm_source@A@(Q@P).T+C
    center=C+Q@[0.,4.,16.]
    paired=.4*key_source@A@(Q@K).T+center
    not_rotated=.4*key_source@A@K.T+center
    at=rounded(crossing(paired,arm))
    bad=rounded(crossing(not_rotated,arm))
    require(at is None,"matched pair found strict intersection")
    require((bad is None)==(L==40),"expected static/rotating key contrast lost")
    poses.append({"input_L_mm":L,"output_key_center_mm":rounded(center),
                  "matched_phase_witness_mm":at,"not_rotated_key_witness_mm":bad})
require([p["output_key_center_mm"][0] for p in poses]==[73.,72.,71.],"incorrect arm span")
print(json.dumps({
 "held_case":"4fc13c97805413dafc4019de1a6c83d743dba790ce8dd3e40ec37f7c8115611b",
 "parts":["6632.dat","32062.dat"],"raw_inputs_sha256":{k:v[1] for k,v in files.items()},
 "inherited_R8_pose_or_fixture":False,"cad_key_pair_three_poses_only":True,
 "sampled_nominal_output_span_x_mm":2.,"poses":poses,
 "whole_mechanism_tested":False,"hardware_commands":0,"motion_keys":[],"physical_accepted":False,
},indent=2,sort_keys=True))
