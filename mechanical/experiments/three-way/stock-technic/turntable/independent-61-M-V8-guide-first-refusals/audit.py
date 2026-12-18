#!/usr/bin/env python3
"""Replay tiny V8 numeric guide counterexamples. Not a machine or motion source."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

if not __debug__:
    sys.exit("HOLD: native verification requires assertions")
stock_source, *source_args = [Path(arg).resolve() for arg in sys.argv[1:]]
f=stock_source/"turntable"/"independent-61-M-X-slot-screen"/"slot.py"
raw=f.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="ec327a5e662312d97a0b615b47b3e2b069f6c96b549913b8041aafa4ed172864"
prefix, sep, _=raw.decode().partition("\nreport=[]")
assert sep
ns={"__file__":str(f)}
sys.argv=list(map(str,(f,*source_args)))
exec(compile(prefix,str(f),"exec"),ns)

R=ns["Rotation"]
node,mesh,strict,pressure,r,pin,I,box=map(ns.__getitem__,("node","mesh","strict","pressure","r","pin","I","bounds"))
assert "output-bearing-key" not in ns["W"]

def make(name, part, xyz, q=I):
    return mesh(node(name,part,xyz,q))

def around_x(T, angle, pivot):
    return (T-pivot)@R.from_euler("x",angle,degrees=True).as_matrix().T+pivot

P={"Z88":pin(np.array([[0,0,1],[1,0,0],[0,1,0]])),
   "Z96":pin(np.array([[0,0,-1],[1,0,0],[0,-1,0]]))}

def carriage(x,z):
    # Same V8 reconstructed native poses in each independent row, not joined routes.
    moving={"41665":make("41665-traveller",41665,[x,40,z],r("z",90))}
    for zz in (z-16,z+8):
        moving[f"6536/{zz}"]=make("6536-carriage",6536,[x,48,zz],P[f"Z{z}"])
        moving[f"32062/{zz}"]=make("32062-carriage-pin",32062,[x,44,zz],r("z",90))
    return moving

rows=ns["rows"]
X=np.array([1.,0.,0.])
pivot=np.array([68.,48.,80.])
a88={f"3707/{z}":make(f"3707/{z}",3707,[68,48,z]) for z in (64,88)}
z88=[]
for rr in rows:
    x,_=rr["outputXYPlaneHoleXZ"]
    device=carriage(x,88)["41665"]
    z88.append({"L_mm":rr["inputL"],"native":{k:strict(device,t) for k,t in a88.items()}})
assert len(z88)==21 and all(j["native"]["3707/64"] and not j["native"]["3707/88"] for j in z88)

thick={"thick-left-32316":make("thick-left",32316,[40,48,96],r("z",-90)),
       "thick-root-2780":make("thick-root",2780,[36,48,80])}
g0=carriage(72,96)["41665"]
swept={}
for k,g in thick.items():
    hit=pressure(g0,g,-.5*X)
    assert hit and abs(hit["firstInteriorAtTravelMm"]-.4000898881676772)<1e-9
    swept[f"41665 vs {k}"]={"firstStrictCarrierX_mm":72.-hit["firstInteriorAtTravelMm"],**hit}

thin={
    "left-thin-11478":make("left-thin",11478,[38,48,96],r("z",-90)),
    "left-root-32062":make("left-root",32062,[32,48,80]),
    "right-comb-32316":make("right-stock",32316,[96,48,96],r("z",-90)),
    "right-root-2780":make("right-root",2780,[92,48,80]),
    "3707/88":make("rail88",3707,[68,48,88]),
    "3707/112":make("rail112",3707,[68,48,112]),
}

def ray(T, O, D):
    # Two-sided triangles; small offsets are intentional to avoid exact seams.
    A=T[:,0]; E=T[:,1]-A; F=T[:,2]-A
    C=np.cross(D,F); det=(C*E).sum(1); have=abs(det)>1e-10
    safe=np.where(have,det,1.); V=O-A; Q=np.cross(V,E)
    u=(V*C).sum(1)/safe;v=(Q*D).sum(1)/safe;t=(Q*F).sum(1)/safe
    good=have&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-8)&(t<=4.)
    return sorted({round(float(j),8) for j in t[good]})

throat={}
for z in (88,112):
    throat[str(z)]={}
    for dy in (-.05,0.,.05):
        for label,yy,zz in [("minusZ",0.,-1.),("diagonal",2**-.5,-2**-.5)]:
            throat[str(z)][f"{dy}/{label}"]=ray(thin["left-thin-11478"],np.array([38.,48.+dy,z]),np.array([0.,yy,zz]))
assert all(throat["88"][f"{offset}/minusZ"] and not throat["112"][f"{offset}/minusZ"]
           and throat["112"][f"{offset}/diagonal"] for offset in (-.05,0.,.05))
shaftX=np.array(box(thin["3707/88"]))[:,0].tolist()
assert shaftX==[36.,100.] and np.array(box(thin["3707/112"]))[:,0].tolist()==shaftX

turn={}
for rr in rows:
    L=rr["inputL"]
    if L not in (39.5,40.,40.5):
        continue
    x,z=rr["outputXYPlaneHoleXZ"]
    # The pinned b6c narrow terminal candidate, not the legacy fixed
    # central trial key and not the 194011e broader 2780 gauge.
    terminal=make("output-32062",32062,[x,36,z],r("z",90))
    group=thin|carriage(x,96)
    tests={}
    for angle in (0.,-.25,.25,-1.,3.):
        pairs={k:q for k,t in group.items() if (q:=strict(around_x(t,angle,pivot),terminal)) is not None}
        tests[str(angle)]=pairs
    assert not tests["0.0"] and not tests["-0.25"] and not tests["0.25"]
    assert set(tests["-1.0"])=={"41665"} and set(tests["3.0"])=={"6536/80"}
    turn[str(L)]=tests

print(json.dumps({"scope":"V8-attributed pose reconstruction, native pair counterexamples only",
                  "authoritativeMovingAssemblySourceExists":False,
                  "sourceSlotSHA256":"ec327a5e662312d97a0b615b47b3e2b069f6c96b549913b8041aafa4ed172864",
                  "Z88":z88,"Z96_thick_pair_linear_interval":swept,
                  "Z96_thin":{"rollPivot_mm":pivot.tolist(),"twoRailXExtent_mm":shaftX,
                              "leftThroatRadialRayHitsWithin4mm_mm":throat,"againstHeld32062":turn},
                  "motionKey":None,"nextKey":None,"physical":False,"webgl":False},indent=2,sort_keys=True))
