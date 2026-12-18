#!/usr/bin/env python3
"""One noncontact exterior reference on the exact 74 cup; sight-lines are not sensed seating."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def raw(path,sha):
    x=path.read_bytes();v=hashlib.sha256(x).hexdigest();assert v==sha,(path,v);return x
raw(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r57=json.loads(raw(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
r68=json.loads(raw(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
r74=json.loads(raw(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
d=q.d;g=q.b
def mesh(n):return g.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
V={k:T+[0.,-16.,0.] for k,T in q.V.items()}
FIX={k:V[k] for k in q.F};R={k:V[k] for k in q.R}
for k,*_ in r68["replacementOldNewExtentY"]:del R[k]
for k,n in (r57["placement"]|r68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):R[k]=mesh(n)
for k,n in r74["Z_stockAlternatives"].items():
    if k.startswith("Z/actual4L/"):R[k]=mesh(n)
S={k:mesh(n) for k,n in r74["Z_stockAlternatives"].items() if k.startswith("Z-sleeve/")}
for z,s in itertools.product((-16,16),(-1,1)):
    k=f"X-sleeve/{s}/{z}"
    S[k]=mesh(dict(id=k,parent="frame",partId="32123a",meshId="32123a.dat",color=14,
             position=[s*32,-38.,z],quaternion=d.rot("x",90),includeInBom=True))
assert len(R)==47 and len(S)==6 and len(FIX)==21
N={}
EXT={}
M={}
qy=[-.5,-.5,-.5,.5]
def put(k,id,xyz,Q=d.I):
    n=dict(id=k,partId=str(id),meshId=f"{id}.dat",color=14,parent="frame",position=list(xyz),quaternion=Q,
           includeInBom=True)
    N[k]=n;EXT[k]=mesh(n);return k
for z in (-16,16):
    p0=put(f"outboard-post/{z}",32278,[48.,-56.,z],qy)
    b=put(f"native-leg-spacer/{z}",32523,[40.,-96.,z],qy)
    c=put(f"visual-grid-marker/{z}",32523,[56.,-40.,z],qy)
    for yy in (-104,-88):
        k=put(f"station-fixed-root/{z}/{yy}",6558,[40.,yy,z])
        M[k]=[b,p0,f"DK-independent-9L-outer-bearing-leg-1-{z//16}"]
    for yy in (-40,-32):
        k=put(f"visual-reference-axial-root/{z}/{yy}",2780,[52.,yy,z])
        M[k]=[c,p0]
LEG=FIX|R|S
ALL=LEG|EXT
B={k:bounds(T) for k,T in ALL.items()}
doc=lambda v:round(float(v),9)
def touch(A,B0,ab=None,bb=None):
    l,h=ab or bounds(A);m,n=bb or bounds(B0)
    return crossing(A,B0) if np.maximum(l-n,m-h).max()<-1e-7 else None
static={}
for k,j in itertools.combinations(ALL,2):
    if k not in EXT and j not in EXT:continue
    if (w:=touch(ALL[k],ALL[j],B[k],B[j])) is not None:
        static[k+"+"+j]={"point":w,"intended":j in M.get(k,[]) or k in M.get(j,[])}
asm={};live=dict(LEG)
for tag in ("native-leg-spacer","outboard-post","station-fixed-root","visual-grid-marker","visual-reference-axial-root"):
    for k in N:
        if not k.startswith(tag):continue
        l,h=B[k];W=EXT[k];out={}
        for j,T in live.items():
            for i,x in enumerate(np.linspace(32.,0.,129)):
                delta=np.array([x,0.,0.])
                if (pt:=touch(W+delta,T,(l+delta,h+delta),B[j])) is not None:
                    out[j]={"fromOutsideRemainingX":doc(x),"point":pt,"expected":j in M.get(k,[])}
                    break
        asm[k]=out;live[k]=W
assert set(live)==set(ALL)
# Actual native radial sweep independent of angle for every vertex; use conservative Y/radial alternatives.
RAD={}
for k,T in (R|S).items():
    RAD[k]=float(np.linalg.norm(T[:,:,[0,2]],axis=2).max())
md={}
for k,T in EXT.items():
    l,h=B[k];rq=math.hypot(max(l[0],-h[0],0.),max(l[2],-h[2],0.))
    for j in RAD:
        m,n=B[j];m=m.copy();n=n.copy()
        if j in S:n[1]+=4.
        md[k+"+"+j]=doc(max(rq-RAD[j],l[1]-n[1],m[1]-h[1]))
# Relative optical ray checks (same-frame, calibrated optics not included).
def cube(x=0.,z=0.,yaw=0.,height=0.):
    P=np.array([(a,b,c) for a in (-28.,28.) for b in (0.,56.) for c in (-28.,28.)])
    U=Rotation.from_euler("y",yaw,degrees=True).as_matrix()
    P=P@U.T+[x,-36.+height,z]
    K=np.array([[0,1,3],[0,3,2],[4,5,7],[4,7,6],[0,1,5],[0,5,4],[2,3,7],[2,7,6],
                [0,2,6],[0,6,4],[1,3,7],[1,7,5]])
    return P[K]
def precalc(VV):
    return {k:(T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0],*bounds(T)) for k,T in VV.items()}
def closest(A,B,pre):
    A=np.asarray(A);B=np.asarray(B)
    out=None;T1=B-A;lo=np.minimum(A,B);hi=np.maximum(A,B)
    for k,(T,U,V,l,h) in pre.items():
        if np.maximum(l-hi,lo-h).max()>1e-8:continue
        h0=np.cross(T1,V);a=(U*h0).sum(1)
        good=abs(a)>1e-9;b=np.where(good,a,1.)
        t=A-T;s=(t*h0).sum(1)/b
        g=np.cross(t,U);u=(T1*g).sum(1)/b;l0=(V*g).sum(1)/b
        ok=good&(s>=-1e-8)&(u>=-1e-8)&(s+u<=1.+1.e-8)&(l0>1.e-7)&(l0<1.-1.e-7)
        if ok.any():
            f=np.min(l0[ok])
            if out is None or f<out[0]:out=(float(f),k)
    return {"part":out[1],"alongRay":doc(out[0]),"XYZmm":np.round(A+out[0]*T1,8).tolist()} if out else None
rays={}
eye=[(x,y,z) for x in (58.,72.,88.) for y in (-56.,-44.,-38.,-33.,-24.) for z in (-48.,-32.,-24.,16.,24.,32.,48.)]
seats={f"physical-seat/{x}/{z}":[x,-36.,z] for x,z in itertools.product((-13.,13.),(-18.7,18.7))}
edges={f"ideal-visible-edge/{z}":[28.,-36.,z] for z in (-16.,16.)}
def evaltargets(VV,pts):
    pp=precalc(VV);res={}
    for k,v in pts.items():
        blockers={};ok=[];challenge=[]
        for A in eye:
            b=closest(A,v,pp)
            if b is None:ok.append(A)
            else:
                part=b["part"]
                if part not in blockers:blockers[part]={"count":0,"examplePose":A,"witness":b}
                blockers[part]["count"]+=1
        res[k]={"target":v,"countSamples":len(eye),"visibleSamples":len(ok),"firstVisible":ok[0] if ok else None,"allVisible":ok,"blocks":blockers}
    return res
raw_rays=evaltargets(ALL|{"IDEAL_OPAQUE_SEATED_56":cube()},seats|edges)
staged_open=evaltargets(ALL,seats)
rotating_markers={}
for z in (-16,16):
    # Centre of actual round face pins at two levels; y -36 is only a calibrated midpoint.
    for yy in (-40,-32):
        rotating_markers[f"visual-scale/{z}/{yy}"]=[60.,yy,z]
# Use the same fixed world camera stations to observe only side-edge Y, not the full scene.
wrong=[]
for e in (-.5,0.,.5):
    theta=e*2.; c=math.cos(math.radians(theta));s=math.sin(math.radians(theta))
    # True +X cube side plane (inverse X coordinate equals 28) at selected world Z levels.
    P={f"edge/{z}":[e+(28.+s*(z-e))/c,-36.,z] for z in (-16.,16.)}
    q0=evaltargets(ALL|{"IDEAL_OPAQUE_SEATED_56":cube(e,e,theta)},P)
    wrong.append({"actualSameFrameExEzMm":[e,e],"actualYawDeg":theta,"edge_only_height":q0})
same_eye={}
vis_markers=evaltargets(ALL|{"IDEAL_OPAQUE_SEATED_56":cube()},rotating_markers)
for z in (-16,16):
    rows=[raw_rays[f"ideal-visible-edge/{float(z)}"],vis_markers[f"visual-scale/{z}/-40"],
          vis_markers[f"visual-scale/{z}/-32"]]
    allow=set(map(tuple,rows[0]["allVisible"]))
    for r in rows[1:]:allow&=set(map(tuple,r["allVisible"]))
    same_eye[str(z)]=sorted(q for q in allow if q[0]>60.)
out={"physicalAcceptance":False,"poweredRelease":False,"same74Retained_no61":True,
     "newOEMStationVisualReferenceOnly":N,"sampledEmptyPlacement":asm,"nativeStaticPairs":static,
     "maxActualRotatingRadiusMm":doc(max(RAD.values())),"nominalContinuousRotorRelativeExteriorPartsLowerBounds_mm":md,
     "sideReferenceGrid_centers":rotating_markers,
     "edgeAndBothMarks_sameExteriorEye_nominalSeated":same_eye,"relativeSeatPlaneAtY_minus36_isMidpointNotSensor":True,
     "seatedOpaqueEyeGrid":raw_rays,"emptyEyeGrid":staged_open,"projectedHeightAirAndWrongPose":wrong,
     "scope":"Noncontact geometric rays + native parts. No camera, active sensor, measured load, measured fixture seating, actual stopped rotor, simultaneous readout or running readiness. Surfaces that physically touch inside a closed opaque cube cannot be qualified using a single exterior edge projection."}
print(json.dumps(out,sort_keys=True,indent=2))
