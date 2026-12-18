#!/usr/bin/env python3
"""Moving-cage stock alternative; one CAD parent, separate from stationary G2."""
from pathlib import Path
from itertools import product
import hashlib
source=Path(__file__).resolve().parent.parent/"palm-g2-dual-stock-seats"/"g2.py"
data=source.read_bytes()
assert hashlib.sha256(data).hexdigest()=="8a1db7623af47aa870b28e70b1c617f9c4c49e1a010619de11c62964b8bfc987"
definitions, separator, _=data.decode().partition("\ndef ceiling(")
assert separator
exec(compile(definitions,str(source),"exec"))
U0=q["center-crossmember"]; U=U0+[0,4,0]; Lo=U0+[0,-20,0]
G={"moved-original-upper-64179":U,"lower-64179":Lo}
for axis,s in product([(X,20.,24.),(Z,28.,32.)],(-1,1)):
    e,rr,cs=axis; u=s*e; tag=('X'if e[0] else 'Z')+str(s)
    O=np.array([Z,X,Y]) if e[0] else np.array([-X,Z,Y])
    G["column/"+tag]=k("32316")@A@O+cs*u-120*Y
    for yy in (-112,-136):
        G[f"pin/{tag}/{yy}"]=k("2780")@A@np.array([u,Y,np.cross(u,Y)])+rr*u+yy*Y
for s in (-1,1):
    G[f"seat/{s}"]=k("32524")@A@T+[0,-128,8*s]
    for x in (-16,16):G[f"seat-pin/{s}/{x}"]=k("2780")@A@J+[x,-132,8*s]
assert len(G)==20
moving={**{k:t for k,t in center.items() if k!="center-crossmember"},**G}
assert len(moving)==32
def away_clip(t):
    m,x=bb(t);return m-24*Y,x
proximity={};hits={}
count=0
for i,t in moving.items():
    lo,hi=away_clip(t)
    for j,h in B.items():
        m,n=bb(h)
        if np.maximum(lo-n,m-hi).max()>=-1e-8:continue
        count+=1
        for y in np.arange(0,24.0001,.125):
            if (v:=cross(t-y*Y,h)) is not None:
                hits[f"{i} vs {j}"]=[float(y),v]
                break
# This is only the native support face/axle end, not clamping or constrained translation.
for i,t in moving.items():
    if i.startswith("center-axle-"):
        for j,h in G.items():
            if not j.startswith("seat/"):continue
            if (w:=cross(t-.025*Y,h)) is not None:proximity[f"{i} vs {j}"]=w
capture={}
# Do not lift or move the modeled column bundle in use: these are virtual fault offsets only.
bundle={k:t for k,t in center.items() if k!="center-crossmember"}
for dz in (-2.125,2.125):
    moved={k:t+dz*Z for k,t in bundle.items()}
    overlap={f"{n} vs {c}":w for n,t in moved.items() for c,g in G.items() if (w:=cross(t,g)) is not None}
    old_lost={}
    for k,t in moved.items():
        if not k.startswith("center-axle-"):continue
        expected=G["seat/-1"] if bb(bundle[k])[0][2]<-4 else G["seat/1"]
        la,ha=bb(t);lb,hb=bb(expected)
        zclear=max(float(la[2]-hb[2]),float(lb[2]-ha[2]))
        if zclear>0:old_lost[k]=zclear
    capture[dz]={"strictBodyCrossingAgainstCage":overlap,"lostOriginalFootprintsWithZGapMm":old_lost}
answer={
 "staticG2Variant":False,"relocations":{"center-crossmember":"world +Y4, nominal center Y-112 instead of -116"},
 "additions":{"64179":1,"32316":4,"32524":2,"2780":12},
 "sameMovingParent":"candidate center-palm",
 "movingPartCountIncluding12OriginalColumnsAndTwoRings":len(moving),
 "numberOfSamples":193,"partPairsReachingSweptAABB":count,
 "firstNativeStrictHitsAgainstOnlyTheFrozenG2Shoes":hits,
 "axleEndAgainstSeatProbeAtDownward0p025mm":proximity,
 "entireExistingWristIncludedInScan":False,"realKinematicTransfer":False,
 "lateralAxleCapture":False,"workingServoMount":False,"physicalAcceptance":False,"independent_bundle_support_loss_virtual":capture,
}
print(json.dumps(answer,indent=2))
