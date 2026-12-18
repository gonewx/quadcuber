#!/usr/bin/env python3
"""Compare fixed stock upper noses with layer geometry; no machine motion."""
from pathlib import Path
import hashlib
left=Path(__file__).resolve().parent.parent/"independent-61-opposed-stock-base"/"left_local.py"
data=left.read_bytes()
assert hashlib.sha256(data).hexdigest()=="f42137da15028a010aaa1773119419f2f46de7f20f2404ff7e87685419340a6e"
definitions, sep, _=data.decode().partition("\nproof={")
assert sep
# Load exactly the same right/left stock geometry helper, without running its report.
original_file=__file__; __file__=str(left)
exec(compile(definitions,str(left),"exec"))
__file__=original_file
from itertools import product
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation
import numpy as np
pillars={key:g for key,g in Lall.items() if "Zrail/" in key}
assert len(pillars)==4
def xrot(g,theta,O):
    return (g-O)@Rotation.from_euler("x",theta,degrees=True).as_matrix().T+O
def yrot(g,theta,O):
    return (g-O)@Rotation.from_euler("y",theta,degrees=True).as_matrix().T+O
def zrot(g,theta,O):
    return (g-O)@Rotation.from_euler("z",theta,degrees=True).as_matrix().T+O
def cube(A,B):
    c=np.array(list(product(*zip(A,B))))
    idx=((0,1,2),(1,2,3),(4,5,6),(5,6,7),(0,1,4),(1,4,5),(0,2,4),(2,4,6),(4,6,7),(4,7,5),(1,5,3),(3,5,7))
    # 12 rectangles split into triangles, including both z faces.
    idx=((0,1,2),(1,2,3),(4,5,6),(5,6,7),(0,1,4),(1,4,5),(2,3,6),(3,6,7),(0,2,4),(2,4,6),(1,3,5),(3,5,7))
    return c[np.asarray(idx)]
spec={}; NN={}
for side,zsign,name in product((-1,1),(-1,1),("M","U")):
    ori=np.asarray(r("x",90) if side<0 else qmul(r("y",180),r("x",90)))
    if name=="U":ori=qmul(r("x",180),ori)
    key=f"{name}/{side}/{zsign}"
    spec[key]=node(key,32140,[40*side,-40 if name=="M" else 24,24*zsign],ori)
    NN[key]=mesh(spec[key])
assert len(NN)==8
bodies=list(NN.items())
for side,zsign,name in product((-1,1),(-1,1),("M","U")):
    for y in ((-24,-16) if name=="M" else (0,8)):
        key=f"pin/{name}/{side}/{zsign}/{y}"
        spec[key]=node(key,2780,[40*side,y,28*zsign],r("y",-90))
        NN[key]=mesh(spec[key])
def local_gap(th,half):
    t=np.deg2rad(th)
    return half-28.*(np.cos(t)+np.sin(t))
def rhyp(g):return np.linalg.norm(g.reshape(-1,3)[:,[0,2]],axis=1)
mp={};hit={};dlow={}
for k,m in bodies:
    s=int(k.split("/")[1]); layer=k[0]
    mp[k]=float(np.min(s*m[...,0]))-28.
    y=(-16-28./3,-16+28./3) if layer=="M" else (-16+28./3,-16+28.)
    C=cube([-28,y[0],-28],[28,y[1],28])
    cases={}
    for x,t in [(-.5,0),(0,0),(.5,0),(0,-1),(0,1)]:
        V=yrot(C,t,(0,0,0))+[x,0,0]
        cases[f"{x}/{t}"]=strict(m,V)
    hit[k]=cases
for k,m in NN.items():
    mi,mx=m.min(1),m.max(1)
    low=1.e10
    for x,y,z in product((-.5,0.,.5),repeat=3):
        # Sufficient simultaneously over each native triangle's bounding box.
        center=np.array([x,z])
        r2=np.linalg.norm(np.maximum(np.maximum(mi[:,[0,2]]-center,center-mx[:,[0,2]]),0),axis=1)
        d=np.maximum.reduce([mi[:,1]-(-16-28/3+y),(-44+y)-mx[:,1],r2-28*np.sqrt(2)])
        low=min(low,float(d.min()))
    dlow[k]=low
rpt={"scope":"Fixed hard noses only. Native static snapshots, not grip, motor, load, assembly, or hardware.","placements":spec,
     "nominalNXClearance":mp,"fewOffsetYawOpponents":hit,"minimumSignedCubeCenterYawBeforeContactDeg":brentq(local_gap,0,45,args=(28.4,)),
     "sideBySideOpeningAndContactConflict":{"minHalfForXOffset0p5":28.5,"maxHalfForNominalOpposedContact":28., "eachSideTravelWhenCubeCannotCenter":1.},
     "radialOrVerticalContinuousAxisScreenMinMm":min(dlow.values()),"perPartInterferenceScreenMm":dlow,"heightDatum":{"originalShiftedCubeCenterY":-16,"D":[-44,-16-28/3],"M":[-16-28/3,-16+28/3],"U":[-16+28/3,12]}, "physical":False}
print(json.dumps(rpt,indent=2))
