#!/usr/bin/env python3
"""Position-only stock limiter sleeves above the raised 57 cup's open lead-in."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","part18654"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def pin(path,d):
    b=path.read_bytes(); got=hashlib.sha256(b).hexdigest()
    assert got==d,(path,got)
    return b
a57=pin(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a")
a68=pin(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1")
p1=pin(a.part18654,"80a0c04eb2ac78eed9f0fa740cb332ce8d08f2c89c9839cbd9492e8b54d4474a")
pin(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
R57=json.loads(a57)
R68=json.loads(a68)
sys.path.insert(0,str(a.dock.resolve()))
sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
OR=q.b
if "18654.dat" not in OR.ac.RAW:OR.ac.RAW["18654.dat"]=["0 FILE 18654.dat",*p1.decode().splitlines()]
def mesh(n):return OR.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
FIX={k:q.V[k]+[0.,-16.,0.] for k in q.F}
S=FIX|{k:q.V[k]+[0.,-16.,0.] for k in q.R}
for k,*_ in R68["replacementOldNewExtentY"]:del S[k]
for k,n in (R57["placement"]|R68["placement"]).items():S[k]=mesh(n)
assert len(S)==68
FLOOR=-36.
DM=FLOOR+56./3.
open68={k:v for k,v in S.items() if k.startswith(("X-long-key-3705/","Z-upper-32054/"))}
nodes={}
park={}
lift={}
own={}
def put(k,stock,xyz,rot,dl,shoulder):
    n=dict(id=k,partId=str(stock),meshId=f"{stock}.dat",color=14,parent="frame",
        position=list(xyz),quaternion=rot,includeInBom=True)
    nodes[k]=n;park[k]=mesh(n);lift[k]=dl;own[k]=shoulder
for s in (-1,1):
    for z in (-16,16):
        put(f"X/{s}/{z}","32123a",(s*32,-38.,z),q.d.rot("x",90),4.,f"X-long-key-3705/{s}/{z}")
    put(f"Z/{s}",18654,(8.,-40.,s*32),q.d.I,8.,f"Z-upper-32054/{s}")
B={k:bounds(T) for k,T in (S|park).items()}
def doc(x):return round(float(x),9)
def pos(k,f):return [0.,lift[k]*f,0.]
def scan(k,seq):
    seen={}
    A=park[k];l,h=B[k]
    for i,y in enumerate(seq):
        L,h0=l+[0.,y,0.],h+[0.,y,0.]
        for j,T in S.items():
            m,n=B[j]
            if np.maximum(L-n,m-h0).max()>=-1.e-7:continue
            if (pt:=crossing(A+[0.,y,0.],T)) is not None:
                row=seen.setdefault(j,{"earliest":[i,doc(y),pt],"latest":None,"samples":0})
                row["latest"]=[i,doc(y),pt];row["samples"]+=1
    return seen
stroke={k:scan(k,np.linspace(0.,lift[k],int(lift[k]*20)+1)) for k in park}
install={k:{s:scan(k,np.linspace(s*28.,0.,113)) for s in (-1,1)} for k in park}
def clip(P,i,v,s):
    if not len(P):return []
    out=[];p=P[-1];sg=(p[i]-v)*s>=0.
    for q in P:
        t=(q[i]-v)*s>=0.
        if t!=sg:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,sg=q,t
    return out
def domain(T):
    p=[]
    for v in T:
        if v[:,1].max()<=FLOOR+1.e-7 or v[:,1].min()>=DM-1.e-7:continue
        a=clip(clip(list(v),1,FLOOR,+1),1,DM,-1)
        if len(a):p.extend(a)
    return np.unique(np.asarray(p).round(9),axis=0)
def clear(T,i,s,e,deg):
    A=domain(T)
    j=1 if i==0 else 0
    if not len(A):return None
    u=s*A[:,(0,2)[i]]-e
    t=s*A[:,(0,2)[j]]*(-1 if i==0 else 1)
    angle=math.radians(deg)
    # u>0 in these cohorts, |theta|<=7: extrema on the subinterval ends or
    # interior maximum. Symmetric pose uncertainty is already taken here.
    assert u.min()>0 and 0<=deg<=7
    v=np.min(np.r_[u,u*math.cos(angle)+(t-e)*math.sin(angle),u*math.cos(angle)+(-t-e)*math.sin(angle)])
    return doc(v-28.)
def measure(profiles):
    out={}
    for k,A in profiles.items():
        if k[0] in ("X","Z"): axis=k[0];s=int(k.split("/")[1])
        else:axis=k[0];s=int(k.split("/")[1])
        i=("X","Z").index(axis)
        out[k]={f"{e}/{b}":clear(A,i,s,e,b) for e,b in [(0.,0.),(.5,1.),(.15,.5),(.0,1.),(.0,2.),(.0,5.3)]}
    return out
station_full={k:park[k]+pos(k,1.) for k in park}
positioning={
    "open_68_exact_clipped_stops_plus_parked_sleeves":measure(open68|park),
    "closed_disregard_native_stroke_collisions_for_clearance_only":measure(open68|station_full)}
def inside(T,xyz,angle):
    m=Rotation.from_euler("y",angle,degrees=True).as_matrix(); W=(T-np.array([xyz[0],0.,xyz[1]]))@m
    lo,hi=np.array([-28.,FLOOR,-28.]),np.array([28.,DM,28.])
    good=W[((W.max(1)>lo+1.e-7)&(W.min(1)<hi-1.e-7)).all(1)]
    for t in good:
        pp=list(t)
        for i in range(3):
            pp=clip(clip(pp,i,lo[i],+1),i,hi[i],-1)
            if not pp:break
        if pp:
            w=np.mean(pp,0)
            if ((w>lo+1.e-7)&(w<hi-1.e-7)).all():
                n=np.cross(t[1]-t[0],t[2]-t[0]);n/=np.linalg.norm(n)
                return {"XYZmm":(w@m.T+[xyz[0],0.,xyz[1]]).round(8).tolist(),
                        "facetNormalEitherOrientation":(n@m.T).round(8).tolist()}
    return None
events={}
ref=[("center",0.,0.,0.),
     ("x+0.50",.5,0.,0.),("x-0.50",-.5,0.,0.),
     ("z+0.50",0.,.5,0.),("z-0.50",0.,-.5,0.),
     ("yaw+2",0.,0.,2.),("yaw-2",0.,0.,-2.),
     ("yaw+3",0.,0.,3.),("yaw-3",0.,0.,-3.)]
for e,b in ((.50,1.),(.15,.5)):
    for x,z,ya in itertools.product((-1,1),repeat=3):
        ref.append((f"{e}/{b}/{x}/{z}/{ya}",x*e,z*e,ya*b))
for name,x,z,theta in ref:
    record={}
    for k,T in park.items():
        ud=np.linspace(0.,lift[k],int(lift[k]*20)+1)
        for j,y in enumerate(ud):
            if (p0:=inside(T+[0.,y,0.],(x,z),theta)) is not None:
                record[k]={"firstSample":j,"riseMm":doc(y),**p0};break
    events[name]=record
twist={}
for s in (-1,1):
    group=station_full|open68
    found={}
    for i in np.arange(0.,7.0001,.025):
        for k,T in group.items():
            if k in found:continue
            if (m:=inside(T,(0.,0.),s*i)) is not None:
                found[k]={"deg":doc(s*i),**m}
    twist[str(s)]=found
out={"physicalAcceptance":False,"poweredRelease":False,"input68SHA":hashlib.sha256(a68).hexdigest(),
     "positionsA_openFloorB_seatedC_localRiseOnly":nodes,"plannedRiseMm":lift,
     "nativeSleeveVsRigSweepStepMm":.05,"ownOEMshaft":own,"hardStroke":stroke,
     "service_straight_park_insert_113_samples_eitherSign":install,
     "continuous_signed_nominal_clearance_mm_not_physical":positioning,
     "idealSeatedD_duringRise_first":events,"firstClosedYaw_ifNativePasses":twist,
     "postRiseMinD_MGapMm":round(min(DM-bounds(T)[1][1] for T in station_full.values()),8),
     "scope":"57 raised +68 guide only, plus six proposed sleeves in this paper study. Motion only prescribed; no actual self-centering, hardware lock, A actuation, flank preload, drive or reality inferred. A=parked sleeves, seat condition not witnessed, no B motion during rise/retract."}
print(json.dumps(out,indent=2,sort_keys=True))
