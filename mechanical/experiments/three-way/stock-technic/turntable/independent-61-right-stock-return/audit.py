#!/usr/bin/env python3
"""Original low 61 carrier, independent RHS12/14 return candidates. CAD HOLD."""
import argparse, ast, hashlib, json, sys
from pathlib import Path
from itertools import product
import numpy as np

parser=argparse.ArgumentParser()
parser.add_argument("dock",type=Path);parser.add_argument("correction",type=Path)
parser.add_argument("swept_audit",type=Path)
args=parser.parse_args()
def checked(p,sha):
    data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==sha,p;return data
checked(args.dock/"verify_bowl94.py","5004d9de83911d1d3cc0dab3c8800ddba4a6325384282b1f5d5ac32cd40fcf17")
checked(args.dock/"dock_geometry_v2.py","af628df3927700a65a6181f9fd44b934c0ec5710dca768c2323e2cd3ec9ff277")
sys.path.insert(0,str(args.dock.resolve())); sys.argv[1]=str(args.correction.resolve())
import verify_bowl94 as u
from native_check import bounds,crossing
code=checked(args.swept_audit,"0d6fa394e6fcdea30e3656c77c615aa3a3ed0c01c15ced5b8450644d3fe608fc")
keep={"edg","broadfaces","movingedge","swept_strict"}
mod=ast.Module(body=[st for st in ast.parse(code).body if isinstance(st,ast.FunctionDef) and st.name in keep],type_ignores=[])
assert {f.name for f in mod.body}==keep
scope={"np":np,"box":bounds}
exec(compile(mod,"pinned stock sweep definitions","exec"),scope)
sweep=scope["swept_strict"]
E=np.eye(3);X,Y,Z=E
r=u.d.rot;qmul=u.b.b.qmul
I=u.d.I
def node(k,part,xyz,q=I):
    return dict(id=k,partId=str(part),meshId=f"{part}.dat",color=72,parent="frame",position=list(xyz),quaternion=list(q),includeInBom=True)
A={key:t-16*Y for key,t in u.V.items()}
pose61={k:{**u.N[k],"position":(np.asarray(u.N[k]["position"])-16*Y).tolist()} for k in A}
for sz in [-1,1]:
    k=f'base40490/{sz}'
    pose61[k]=node(k,40490,[0,-136,32*sz],[.5,.5,.5,.5])
    for sx in [-1,1]:
        k=f'base15100/{sx}/{sz}'
        pose61[k]=node(k,15100,[32*sx,-136,24*sz],r("x",90) if sx>0 else qmul(r("z",180),r("x",90)))
        k=f'base2780/{sx}/{sz}'
        pose61[k]=node(k,2780,[32*sx,-136,28*sz],r("y",-90))
def mesh(n):return u.b0(n,{**u.N,n['id']:n},u.j0)
A.update({k:mesh(n) for k,n in pose61.items() if k not in A})
assert len(A)==61
L={s:f'DK-independent-9L-outer-bearing-leg-1-{s}' for s in [-1,1]}
Q=[-.5,-.5,-.5,.5]
def right(version):
    S={}
    def a(k,p,c,q=I):S[k]=node(k,p,c,q)
    for j,y in [("H",-80),("D",-104)]:
        a(j,64179,[32 if version==14 else 40,y,0])
        for z in [-1,1]:a(f"{j}pin/{z}",2780,[40,y,z*28],r("y",-90))
    for z in [-1,1]:a(f"Zrail/{z}",32278,[40,-48,32*z],r("x",90))
    if version==14:
        for x in (24,40):a(f"wall/{x}",64179,[x,-104,0],Q)
        for y,z in product((-80,-96),(-1,1)):a(f'wall-pin/{y}/{z}',6558,[32,y,16*z])
    else:
        a("Dbeam",32316,[40,-104,0],r("z",90))
        for z in (-1,1):a(f"Dbeam-pin/{z}",2780,[36,-104,z*16])
        a("filler",15100,[48,-104,16] if version==1 else [48,-104,0],Q if version==1 else r("y",180))
    assert len(S)==(14 if version==14 else 12)
    return S
def pitch(g,angle,origin,axis=2):
    a=np.radians(angle); c,s=np.cos(a),np.sin(a)
    m=np.eye(3);i,j=(axis+1)%3,(axis+2)%3
    m[i,i]=m[j,j]=c;m[i,j]=-s;m[j,i]=s
    return (g-origin)@m.T+origin
def strict(g,h):
    al,ah=bounds(g);bl,bh=bounds(h)
    return crossing(g,h) if np.maximum(al-bh,bl-ah).max() < -1e-7 else None
def pressure(G,H,d):
    s=sweep(G,H,d)
    return {"firstInteriorAtTravelMm":s["strictIntervalStarts"]*np.linalg.norm(d),"witness":s} if s else None
oldnew={}
for k in (0,1):
    S=right(k);V={n:mesh(x) for n,x in S.items()}
    tip=V["filler"]; body=tip[tip[...,2].max(1)<19.600001] if k else tip[tip[...,0].min(1)>44.399999]
    x=8*X
    p={
        **{f"upper/{i}":pressure(V["H"],A[l],x) for i,l in L.items()},
        "low/frame-to-filler":pressure(V["D"],body,-x),
        "low/filler-to-crossbar":pressure(body,V["Dbeam"],-x),
        **{f"low/crossbar-to-foot/{i}":pressure(V["Dbeam"],A[l],-x) for i,l in L.items()},
    }
    pitch_test={}
    if k:
        for theta in (-.25,-.05,0,.05,.25):
            O=np.array([40,-92,0])
            upper={i:strict(pitch(V["H"],theta,O),A[j]) for i,j in L.items()}
            pitch_test[theta]={"upper":upper,"lower":strict(pitch(body,theta,O),V["Dbeam"])}
    oldnew[k]={"placements":S,"separateXPressure":p,"pitchVirtualResults":pitch_test}
S=right(14);V={n:mesh(x) for n,x in S.items()};W={**A,**V}
response14={}
for a,g in (("H",V["H"]),("D",V["D"])):
    response14[a]={}
    for i in ("wall/24","wall/40"):
        response14[a][i]={}
        for j,v in enumerate((X,-X,Z,-Z)):
            response14[a][i][j]=pressure(g,V[i],4*v)
pivot=np.array([40,-104,32]);moving=V["Zrail/1"];lost=("Zrail/1","Hpin/1","Dpin/1")
swing={}
for theta in np.linspace(-1.,1.,81):
    t=pitch(moving,theta,pivot)
    swing[round(float(theta),3)]={j:w for j,g in W.items() if j not in lost and (w:=strict(t,g)) is not None}
hole=np.array([40.,8.,32.])
print(json.dumps({"engineeringHolds":{"physical":False,"powered":False,"completeClamp":False,"otherSide":False},
  "low61":pose61,"looseAndShimmedTwins":oldnew,"closed75":{"rightPlacements":S,"pairsPressure":response14,
  "upperPositiveZPinRemoved":swing,"demonstrativePortDisplacementMm":float(np.linalg.norm(pitch(hole,1,pivot)-hole))}},indent=2,default=lambda x:x.tolist()))
