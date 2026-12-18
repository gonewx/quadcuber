#!/usr/bin/env python3
"""Reproduce the two geometrically constrained stock rocker candidates; no real lock."""
from pathlib import Path
import hashlib,sys
base=Path(__file__).resolve().parent.parent/"independent-61-right-split-drive-seat"/"split.py"
src=base.read_bytes(); assert hashlib.sha256(src).hexdigest()=="893ebaf7e0bb4cfac5d6cde3044edc16c3a3c3a2c8def2a0235261d009c8eb2e"
prefix, sep, _=src.decode().partition("\nsc={}\n")
assert sep
old=__file__;__file__=str(base)
exec(compile(prefix,str(base),"exec"))
__file__=old
def point(theta,P):
    a=np.radians(theta)
    C=np.array([60-8*np.cos(a),-20-8*np.sin(a)])
    V=C-P;n=np.linalg.norm(V)
    L=(P+C)/2 - np.sqrt(16**2-n**2/4)*np.array([-V[1],V[0]])/n
    return C,L,(P+L)/2
def pose(t,P):
    C,L,Q=point(t,P); dest={}
    for k,s,g in [("rock",P,L),("transfer",C,L)]:
        vz=np.r_[(g-s)/16,0.]
        vy=np.array([0.,0.,1.]);vx=np.cross(vy,vz)
        quat=Rotation.from_matrix(np.column_stack([vx,vy,vz])).as_quat()
        dest[k]=node(k,32316 if k=="rock" else 32523,
               list(np.r_[P if k=="rock" else (C+L)/2,24. if k=="rock" else 32.]),quat)
    for k,c,z in [("rock-end",L,28),("crank-end",C,36)]:
        dest[k]=node(k,2780,list(np.r_[c,z]),r("y",-90))
    return {k:mesh(h) for k,h in dest.items()},Q
record={}
for x in (40,72):
    P=np.array([x,0.]); world={k:m for k,m in {**Lall,**V}.items() if k!=f"pin/{x}/0"}
    world["replacement-rocker-pivot"]=mesh(node("replacement-rocker-pivot",6558,[x,0,32],r("y",-90)))
    scan={}; states=[]
    for t in np.linspace(-37.1713282,45,45):
        moving,Q=pose(t,P);states.append(Q)
        scan[round(float(t),7)]={k:{j:w for j,h in world.items() if (w:=strict(g,h)) is not None}
                                  for k,g in moving.items()}
    pts=np.asarray(states)
    lo=point(-37.1713282,P)[2];hi=point(45,P)[2]
    eps=.001; slope=(point(-37.1713282+eps,P)[2]-point(-37.1713282-eps,P)[2])/(2*eps)
    record[x]={"lowAndHighQ":np.stack([lo,hi]).tolist(),"slopeAtLowMmPerDeg":slope.tolist(),
        "sampleEndpointsDifferenceX":float(hi[0]-lo[0]),"yEnvelopeOverSamples":float(np.ptp(pts[:,1])),
        "rawWorldCrossingsByRole":scan}
print(json.dumps({"record":record,"reportCountsAreRawWithoutNamedFitExclusion":True,
      "physicalRelease":False,"positiveHardLock":False,"activeDriverAttached":False},indent=2))
