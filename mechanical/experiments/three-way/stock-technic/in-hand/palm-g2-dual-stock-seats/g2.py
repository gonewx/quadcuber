#!/usr/bin/env python3
"""G2 independent two-side bottom seats on one named local D plate, CAD only."""
from pathlib import Path
from hashlib import sha256
import functools, json, runpy, subprocess, sys
import numpy as np
from scipy.spatial import ConvexHull
repo=Path(sys.argv[1]);extractor=Path(sys.argv[2])
prefix=repo/'mechanical/experiments/three-way'
assert sha256(extractor.read_bytes()).hexdigest()=='6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510'
mpd=(repo/'mechanical/inputs/baseline-machine-899.mpd').read_bytes()
assert sha256(mpd).hexdigest()=='5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56'
D=runpy.run_path(str(prefix/'stock-technic/turntable/correction/native_check.py'))
native=mpd.decode().replace(chr(92),'/')
blocks={k.lower():s for k,s in (p.split(chr(10),1) for p in native.split('0 FILE ')[1:])}
@functools.lru_cache(None)
def raw(name):
    v=[]
    for s in blocks[name+'.dat' if not name.endswith('.dat') else name].splitlines():
        r=s.split()
        if not r:continue
        if r[0]=='1':v.extend(raw(' '.join(r[14:]).lower())@np.array(r[5:14],float).reshape(3,3).T+np.array(r[2:5],float))
        if r[0] in ('3','4'):
            x=np.array(r[2:],float).reshape(-1,3)
            v.append(x[[0,1,2]])
            if r[0]=='4':v.append(x[[0,2,3]])
    return np.asarray(v).reshape(-1,3,3)
E=np.eye(3);X,Y,Z=E
A=np.diag([1.,-1.,-1.]);T=np.array([-Z,Y,X]);J=np.array([Y,-X,Z])
def bb(T):return T.min((0,1)),T.max((0,1))
def cross(t,w):
    l,h=bb(t);m,n=bb(w)
    return D["crossing"](t,w) if np.maximum(l-n,m-h).max()<-1e-8 else None
def k(name):return raw(name)*.4
B={}
P={"D":("39790",[8,-56,0],False,T)}
for s,root in [(-1,-48),(1,64)]:
    P[f"root/{s}"]=("32523",[root,-48,16*s],True,E)
    for z in (8*s,24*s):
        P[f"shoe/{s}/{z}"]=("32316",[32*s,-32,z],True,T)
        P[f"mid/{s}/{z}"]=("32316" if s<0 else "32524",[32*s if s<0 else 40,-40,z],True,T)
        for x in (32*s,40*s):P[f"upper/{x}/{z}"]=("2780",[x,-36,z],True,J)
        P[f"lower/{s}/{z}"]=("6558",[root,-48,z],True,J)
for cid,(part,c,r,M) in P.items():B[cid]=k(part)@(A if r else E)@M+c
assert len(P)==23
W=json.loads(subprocess.check_output(['node',str(extractor),str(repo),'48']))
q={n['id']:np.asarray(n['positions']).reshape(-1,3,3) for n in W['inherited']}
center={k:g for k,g in q.items() if k.startswith("center-")}
stationary={k:v for k,v in q.items() if k not in center}
def ceiling(row,Y0):
    p=row[(np.abs(row[:,:,1]-Y0)<1e-8).all(1)][:,:,[0,2]]
    u=p[:,1]-p[:,0];v=p[:,2]-p[:,0]
    return p[np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])>1e-9]
def clip(poly,axis,d,bound):
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        ia=d*(a[axis]-bound)>=0;ib=d*(b[axis]-bound)>=0
        if ia:out.append(a)
        if ia!=ib:out.append(a+(b-a)*(bound-a[axis])/(b[axis]-a[axis]))
    return np.array(out)
def workpiece(p):
    p=p.copy()
    for axis in (0,1):
        for d,bound in ((1,-28),(-1,28)):
            if len(p):p=clip(p,axis,d,bound)
    return p
def polyarea(P):
    if len(P)<3:return 0.
    return abs(float(np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1))))/2
shoes={i:t for i,t in B.items() if i.startswith("shoe/")}
flat={i:[p for tr in ceiling(g,-28) if len(p:=workpiece(tr))>=3] for i,g in shoes.items()}
points={s:np.concatenate([p for i,P in flat.items() if int(i.split("/")[1])==s for p in P]) for s in (-1,1)}
def face_clearance(pts):
    hull=ConvexHull(pts)
    if np.max(hull.equations[:,-1])<=0:
        return float(-np.max(hull.equations[:,-1]))
    p=pts[hull.vertices];q=np.roll(p,-1,axis=0);v=q-p
    t=np.clip(-np.einsum('ij,ij->i',p,v)/np.einsum('ij,ij->i',v,v),0,1)
    return float(-np.linalg.norm(p+t[:,None]*v,axis=1).min())
r={
 "samePlaneOnly":True,"completePalmRelease":False,
 "stockPoses":{i:dict(part=part,world_center=c,original_RH_conversion=r,local_transform=M.tolist()) for i,(part,c,r,M) in P.items()},
 "supportFaceAreaMm2":{i:sum(polyarea(g) for g in x) for i,x in flat.items()},
 "supportHullSignedDistanceOriginMm":{"two_sides":face_clearance(np.concatenate(list(points.values()))),
          "negative_side_only":face_clearance(points[-1]),"positive_side_only":face_clearance(points[1])},
 "allFourOriginalCapsStillPresent":True,
}
parked_cups={k:t for k,t in q.items() if k.startswith(('x-p-','x-n-','z-p-','z-n-'))}
def gap(g,h):
    l,u=bb(g);m,v=bb(h);return float(np.maximum(l-v,m-u).max())
r["minimumFixtureVSParkedCups"] = min((gap(g,h),k,i) for k,g in B.items() for i,h in parked_cups.items())
retract={}
for k,t in center.items():
    for j,ob in B.items():
        t0,t1=bb(t);a,b=bb(ob)
        if np.maximum(t0-24*Y-b,a-t1).max()>=-1e-8:
            continue
        for step in np.arange(0.,24.0001,.125):
            g=t-step*Y
            if hit:=cross(g,ob):
                retract[f"{k}/{j}"]=[float(step),hit]
                break
r["original_center_group_v_fixture_down24_samples"]=retract
r["physical"]=False;r["bothNewSidesCarryKnownLoad"]=False;r["plateAnchoredToWholePalm"]=False
print(json.dumps(r,indent=2))
