#!/usr/bin/env python3
"""51 low carrier. Local moving X working faces, static dual guide roots preserved."""
import argparse, collections, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","previous"):
    p.add_argument(k,type=Path)
a=p.parse_args()
mpd_hash=hashlib.sha256((a.dock/"bowl94-subassembly.mpd").read_bytes()).hexdigest()
assert mpd_hash=="779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e",mpd_hash
prev=a.previous.read_bytes()
prev_hash=hashlib.sha256(prev).hexdigest()
assert prev_hash=="b47f83372ecd7c12c10a4e4d124fda941aa5342ac641c34f66abef57e8bc6a41",prev_hash
orig=json.loads(prev)
sys.path[:0]=[str(a.dock.resolve())]
sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
d=q.d
static={k:V+[0.,-16.,0.] for k,V in q.V.items()}
newN={}
rigid_ids=set(q.F)
for k,n in orig["new_stock"].items():
    if k.split("/")[0] not in ("outer-15L","root-spacer","root-fastener"):continue
    newN[k]=n
    static[k]=q.b.mv(n,{"frame":q.N["frame"],k:n},q.j0)
    rigid_ids.add(k)
assert len(static)==67 and len(rigid_ids)==37
M0={}
mates=set()
moving={}
def put(k,stock,xyz,rot,group):
    assert k not in newN
    n=dict(id=k,parent="frame",position=list(xyz),quaternion=list(rot),partId=str(stock),
           meshId=str(stock)+".dat",color=14 if group=="lip" else 72,includeInBom=True)
    newN[k]=n
    moving[k]=group
    M0[k]=q.b.mv(n,{"frame":q.N["frame"],k:n},q.j0)
    return k
for s in (-1,1):
    jaw={y:put(f"moving-40490/{s}/{y}",40490,[s*32,y,0],d.I,"lip") for y in (-16,0)}
    for zsgn in (-1,1):
        z=16*zsgn
        # Original independent cup's 6536 already demonstrates perpendicular native round and cruciform holes.
        cup_elbow=q.N[f"DK-cup-outboard-original-6536-{s}-{zsgn}"]
        Q=(Rotation.from_euler("z",90,degrees=True)*Rotation.from_quat(cup_elbow["quaternion"])).as_quat()
        e=put(f"moving-6536/{s}/{z}",6536,[s*32,-8,z],Q,"elbow")
        pin=put(f"through-lips-6558/{s}/{z}",6558,[s*32,-8,8*zsgn],d.rot("z",90),"pin")
        axs=put(f"guide-3706/{s}/{z}",3706,[s*53.2,-8,z],d.I if s>0 else d.rot("y",180),"axis")
        for j in (jaw[-16],e,jaw[0]):mates.add(frozenset((j,pin)))
        for j in (e,f"outer-15L/{s}/{z}"):mates.add(frozenset((j,axs)))
all_static={k:bounds(T) for k,T in static.items()}
all_M0={k:bounds(T) for k,T in M0.items()}
side=lambda k:int(k.split("/")[1])
def move(k,dist):return np.array([side(k)*dist,0.,0.])
def real(A,B,al=None,bl=None):
    al=al or bounds(A);bl=bl or bounds(B)
    return crossing(A,B) if np.maximum(al[0]-bl[1],bl[0]-al[1]).max()<-1e-7 else None
self_bad={}
for k,j in itertools.combinations(M0,2):
    if (w:=real(M0[k],M0[j])) is not None and frozenset((k,j)) not in mates:self_bad[k+" + "+j]=w
print("inner poses",self_bad,file=sys.stderr)
hits,known={},{};
for i,t in enumerate(np.linspace(0.,4.,33)):
    for k,T in M0.items():
        off=move(k,t);l,h=all_M0[k]
        for j,B in static.items():
            key=k+" + "+j
            group=known if frozenset((k,j)) in mates else hits
            if key in group:continue
            if (w:=real(T+off,B,(l+off,h+off),all_static[j])) is not None:
                group[key]=dict(step=i,distance=t,XYZmm=w)
print("fixed pairs foreign:",hits,"named",known,file=sys.stderr)
mini_lip={k:min(side(k)*T[:,:,0].ravel()) for k,T in M0.items() if moving[k]=="lip"}
far={k:min(side(k)*T[:,:,0].ravel()) for k,T in M0.items() if moving[k]!="lip"}
def clip(P,i,v,sign):
    if not len(P):return []
    out=[];p=P[-1];s=(p[i]-v)*sign>=0.
    for q in P:
        t=(q[i]-v)*sign>=0.
        if t!=s:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,s=q,t
    return out
def within(T,Y,a=0.,x=0.,z=0.,dy=0.):
    e=np.array([x,dy,z]);U=Rotation.from_euler("y",a,degrees=True).as_matrix()
    W=(T-e)@U if a else T-e
    low,high=np.array([-28.,Y[0],-28.]),np.array([28.,Y[1],28.])
    cand=W[((W.max(1)>low+1.e-7)&(W.min(1)<high-1.e-7)).all(1)]
    for v in cand:
        pp=list(v)
        for i in range(3):
            pp=clip(clip(pp,i,low[i],+1),i,high[i],-1)
            if not pp:break
        if pp:
            g=np.mean(pp,axis=0)
            if ((g>low+1.e-7)&(g<high-1.e-7)).all():return (g@U.T+e).round(8).tolist()
    return None
Y=(-44.,12.)
def case(x,z,deg,samples,keys=None):
    first={}
    ar=math.radians(deg);r=28.*(abs(math.cos(ar))+abs(math.sin(ar)))
    allowed=set(keys) if keys is not None else static.keys()|M0.keys()
    for i,(dy,t) in enumerate(samples):
        u0=np.array([x-r,Y[0]+dy,z-r]);u1=np.array([x+r,Y[1]+dy,z+r])
        for k in sorted(allowed):
            if k in first:continue
            if k in static:m,n=all_static[k];T=static[k]
            else:
                off=move(k,t);m,n=(v+off for v in all_M0[k]);T=M0[k]+off
            if np.maximum(m-u1,u0-n).max()>=-1.e-7:continue
            if (w:=within(T,Y,deg,x,z,dy)) is not None:
                first[k]={"i":i,"remainingY":dy,"openTravel":t,"XYZmm":w}
    return first
movesOpen=[(y,4.) for y in np.linspace(60.,0.,241)]
movesClose=[(0.,m) for m in np.linspace(4.,0.,33)]
tests={}
for name,x,z,a0 in (("center",0.,0.,0.),("each+0.50_yaw+1",.5,.5,1.),("each-0.50_yaw-1",-.5,-.5,-1.),
                      ("x+0.50",.5,0.,0.),("x-0.50",-.5,0.,0.),("z+2.00",0.,2.,0.),("z-2.00",0.,-2.,0.)):
    tests[name]={"upper_only_open_vertical":case(x,z,a0,movesOpen,M0.keys()),
        "same_whole_cup_open_vertical":case(x,z,a0,movesOpen),
        "same_seated_then_close":case(x,z,a0,movesClose)}
print("motions",[(k,{j:list(f) for j,f in v.items()}) for k,v in tests.items()],file=sys.stderr)
# The safe normal separation from the D slab is independent of X translation when all moving stock remains above its upper plane.
offset=lambda x:round(float(x),8)
marginY=min(x[0][1] for x in all_M0.values())-(-44.+56./3.)
DM=-44.+56./3.;MU=-44.+112./3.
twist={}
for t in (-1,1):
    for name,Y0 in [("M",(DM,MU)),("U",(MU,12.))]:
        st={}
        for k,A in M0.items():
            if all_M0[k][0][1]>=Y0[1] or all_M0[k][1][1]<=Y0[0]:continue
            for a0 in np.linspace(0.,t*3.,121):
                if (w:=within(A,Y0,float(a0))) is not None:
                    st[k]={"firstDeg":float(a0),"XYZmm":w};break
        twist[str(t)+"/"+name]=st
ztravel={}
for z in (-3.,3.):
    ztravel[str(z)]={k:w for k,T in M0.items() if (w:=within(T,(DM,12.),z=z)) is not None}
print("twist first and Z",twist,ztravel,file=sys.stderr)
axial={}
for k,A in M0.items():
    if moving[k]!="axis":continue
    s=side(k);z=int(k.split("/")[2]);el=f"moving-6536/{s}/{z}";guide=f"outer-15L/{s}/{z}"
    Xmin=min(s*A[:,:,0].ravel());Xmax=max(s*A[:,:,0].ravel())
    e=min(36.,max(s*M0[el][:,:,0].ravel()))
    guidespan=sorted([s*x for x in (all_static[guide][0][0],all_static[guide][1][0])])
    pulled={}
    for i,D in enumerate(np.linspace(0.,32.,129)):
        u=move(k,D);L,h=all_M0[k]
        for j in M0.keys()|static.keys():
            if j==k or j in pulled:continue
            if (w:=real(A+u,(M0|static)[j],(L+u,h+u), (all_M0|all_static)[j])) is not None:
                pulled[j]={"i":i,"outwardMm":float(D),"XYZmm":w}
    axial[k]={"nominalShaftXSpan":[offset(Xmin),offset(Xmax)],
        "guideOuterWorldXSpan":list(map(offset,guidespan)),
        "centerGuideWholeWidthOverlapAll4mm":bool(Xmin+4.<guidespan[0] and Xmax>guidespan[1]),
        "optimisticUnloadedXTravelLosesKeyWallMm":offset(e-Xmin),
        "outwardAxleAlone":pulled}
audit={"fixedLegacy51":mpd_hash,"fixedRootFrom83Witness":prev_hash,
    "physicalAcceptance":False,"poweredRelease":False,"addedRootStays16":True,
    "movingStock":dict(sorted(collections.Counter(newN[k]["partId"] for k in M0).items())),
    "addedAll":{k:v for k,v in newN.items()},
    "staticMovingGroupForeign":self_bad,
    "translationSamples_0_4":33,
    "movingVsFixedForeign":hits,"movingVsFixedNamedPilotMates":known,
    "surfaceAbsoluteXClosedMm":{k:offset(v) for k,v in mini_lip.items()},
    "nonlipMinAbsoluteXClosedMm":{k:offset(v) for k,v in far.items()},
    "minimumYDistanceMovingAtAllOpenFramesAboveD":offset(marginY),
    "approachThenClosing":{"samples_open_lift":241,"samples_close":33,"same_frame_path_cases":tests},
    "independentUpperOnlyZSlipAtZeroAngleBy3mm":ztravel,
    "independentOutwardAxesEach129Samples":axial,
    "loadedNominalSignedFirstOpposition":twist,
    "limits":"Native nominal only: no actual A, moving-flat lock, guide/axle axial stop, no verified rigidity, Z upper layer holding, closed position tolerance, no commanding B."}
print(json.dumps(audit,sort_keys=True,indent=2))
