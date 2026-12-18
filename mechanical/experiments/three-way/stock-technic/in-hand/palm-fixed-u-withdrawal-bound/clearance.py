#!/usr/bin/env python3
"""Separate the fixed-U local seat from the original center-palm downward motion."""
from pathlib import Path
from hashlib import sha256
import json, io
from contextlib import redirect_stdout
source=Path(__file__).resolve().parent.parent/"palm-fixed-u-x40-local-return"/"x40-direct.py"
data=source.read_bytes();assert sha256(data).hexdigest()=="28e0aa96f41b0f132c5859cf1c0829e82915af62c0eac279082ef536be969319"
preamble,cut,_=data.decode().partition("\nst=[]\n")
assert cut
with redirect_stdout(io.StringIO()):
    exec(compile(preamble,str(source),"exec"))
stock=raw("32278.dat")*.4@A@np.array([-E[2],E[1],E[0]])
low={"bottom-seat":stock+[8,-128,0],"second-crossbeam":stock+[8,-128,8]}
central={k:t for k,t in q.items() if k.startswith("center-")}
assert len(central)==13
assert all(abs(bb(t)[0,1]+124)<1e-6 for k,t in central.items() if k.startswith("center-axle-"))
def at(stroke,zshift):
    offsets=np.arange(0,24.0001,stroke)
    result={}
    for key,w in low.items():
        w=w+[0,0,zshift]
        for n,t in central.items():
            for y in offsets:
                if point:=cross(t-y*E[1],w):
                    result[key+" vs "+n]=[round(float(y),4),point]
                    break
    return result
r={str(z):at(.125,z) for z in (0.,16.,32.)}
individual_shaft_first={k:cross(t-.025*E[1],low["bottom-seat"]) for k,t in central.items() if k.startswith("center-axle-")}
bounds_center_member=next(bb(t).tolist() for k,t in central.items() if k=="center-crossmember")
r["minimum_vertical_support_probe_at_.025"]=individual_shaft_first
r["original_center_crossmember_bounds"]=bounds_center_member
r["positive_z_required_more_than"]=float(bounds_center_member[1][2]-bb(low["bottom-seat"])[0,2])
r["negative_z_required_more_than"]=float(bb(low["second-crossbeam"])[1,2]-bounds_center_member[0][2])
assert all(individual_shaft_first.values())
assert all("crossmember" in k for k in r["16.0"]) and r["16.0"]
assert not r["32.0"]
r["scope"]={"only_floating_beams":True,"stationary_frame_tested":False,"two_sided_cube_handoff":False,"actuation":False,"physical":False}
print(json.dumps(r,indent=2))
