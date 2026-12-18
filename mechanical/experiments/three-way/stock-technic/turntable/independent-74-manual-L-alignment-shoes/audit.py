#!/usr/bin/env python3
"""Three removable OEM datum shoes on the same 74 cup; no automatic seating or run gate."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def read(path,sha):
    x=path.read_bytes();got=hashlib.sha256(x).hexdigest();assert got==sha,(path,got);return x
read(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r57=json.loads(read(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
r68=json.loads(read(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
r74=json.loads(read(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
d=q.d; g=q.b
def mesh(n):return g.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
V={k:T+[0.,-16.,0.] for k,T in q.V.items()}
for k,*_ in r68["replacementOldNewExtentY"]:del V[k]
for k,n in (r57["placement"]|r68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):V[k]=mesh(n)
for k,n in r74["Z_stockAlternatives"].items():
    if k.startswith(("Z/actual4L/","Z-sleeve/")):V[k]=mesh(n)
for z,s in itertools.product((-16,16),(-1,1)):
    k=f"X-sleeve/{s}/{z}"
    V[k]=mesh(dict(id=k,parent="frame",partId="32123a",meshId="32123a.dat",color=14,
                  position=[s*32,-38.,z],quaternion=d.rot("x",90),includeInBom=True))
assert len(V)==74
new={}
N={}
target={}
axis={}
for z in (-16,16):
    k=f"left-X-shoe/{z}"
    n=dict(id=k,partId="6536",meshId="6536.dat",color=14,parent="frame",
      position=[-32.,-32.,z],quaternion=q.N[f"DK-cup-outboard-original-6536--1-{z//16}"]["quaternion"],includeInBom=True)
    N[k]=n;new[k]=mesh(n);target[k]=f"X-long-key-3705/-1/{z}";axis[k]=0
zref="front-Z-shoe"
q0=q.N["DK-cup-outboard-original-6536--1--1"]["quaternion"]
Q=(Rotation.from_euler("y",90.,degrees=True)*Rotation.from_quat(q0)).as_quat().tolist()
N[zref]=dict(id=zref,partId="6536",meshId="6536.dat",color=14,parent="frame",
    position=[8.,-32.,-32.],quaternion=Q,includeInBom=True)
new[zref]=mesh(N[zref]);target[zref]="Z/actual4L/-1";axis[zref]=2
I=V|new
B={k:bounds(T) for k,T in I.items()}
def doc(v):return round(float(v),9)
def pair(A,B0,AB=None,BB=None):
    l,h=AB or bounds(A);m,n=BB or bounds(B0)
    return crossing(A,B0) if np.maximum(l-n,m-h).max()<-1.e-7 else None
stat={}
for k,j in itertools.combinations(I,2):
    if k not in new and j not in new:continue
    if w:=pair(I[k],I[j],B[k],B[j]):stat[k+"+"+j]={"XYZmm":w,"intended_cross_fit":target.get(k)==j or target.get(j)==k}
faces={}
for k,T in new.items():
    i=axis[k];face=float(T[:,:,i].max());FY=T[(abs(T[:,:,i]-face)<1.e-7).all(1)]
    arm=2 if i==0 else 0
    Xrange=np.r_[T[:,:,arm].min(),T[:,:,arm].max()]
    faces[k]={"insidePlaneMm":doc(face),"raw_axis":i,"totalPartY":[doc(T[:,:,1].min()),doc(T[:,:,1].max())],
        "trueCoplanarTriangles":len(FY),"triangularSurfaceAreaOnlyMm2":doc(np.linalg.norm(np.cross(FY[:,1]-FY[:,0],FY[:,2]-FY[:,0]),axis=1).sum()*.5),
        "planarFaceSpanOtherAxisMm":[doc(FY[:,:,arm].min()),doc(FY[:,:,arm].max())] if len(FY) else None,
        "wholePartSpanOtherAxisMm":[doc(t) for t in Xrange],
        "nominalNewAxleOverlapOnlyMm":doc(max(0.,min(B[k][1][1],B[target[k]][1][1])-max(B[k][0][1],B[target[k]][0][1])))}
def swept(k,seq,U):
    T=I[k];l,h=B[k];out={}
    for j,T0 in U.items():
        for i,y in enumerate(seq):
            s=np.array([0.,y,0.])
            if w:=pair(T+s,T0,(l+s,h+s),B[j]):
                out[j]={"yMm":doc(y),"sample":i,"XYZmm":w,"intended":target.get(k)==j}
                break
    return out
install={}
live=dict(V)
for k in new:
    install[k]=swept(k,np.linspace(20.,0.,201),live)
    live[k]=new[k]
def clip(P,i,v,s):
    if not len(P):return []
    out=[];p=P[-1];j=(p[i]-v)*s>=0.
    for q in P:
        t=(q[i]-v)*s>=0.
        if t!=j:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,j=q,t
    return out
def within(T,x,z,a=0.,h=0.,width=56.):
    U=Rotation.from_euler("y",a,degrees=True).as_matrix()
    e=np.array([x,h,z]);W=(T-e)@U
    lo=np.array([-width/2.,-36.,-width/2.]);hi=np.array([width/2.,-36.+width,width/2.])
    y=W[((W.max(1)>lo+1.e-7)&(W.min(1)<hi-1.e-7)).all(1)]
    for t in y:
        pp=list(t)
        for i in range(3):
            pp=clip(clip(pp,i,lo[i],+1),i,hi[i],-1)
            if not pp:break
        if pp:
            w=np.mean(pp,0)
            if ((w>lo+1.e-7)&(w<hi-1.e-7)).all():return (w@U.T+e).round(8).tolist()
    return None
def objstep(case,parts,shoes_move=False):
    w={}
    for i,(y,x,z,t,width) in enumerate(case):
        rr=width*.5*(abs(math.cos(math.radians(t)))+abs(math.sin(math.radians(t))))
        sky=0. if shoes_move else y
        L=np.array([x-rr,-36.+sky,z-rr]);H=np.array([x+rr,-36.+width+sky,z+rr])
        for k,T in parts.items():
            off=np.array([0.,y,0.]) if shoes_move else np.zeros(3)
            l,h=B[k]
            if k in w or np.maximum(l+off-H,L-h-off).max()>=-1.e-7:continue
            if (pt:=within(T+off,x,z,t,sky,width)) is not None:
                w[k]={"i":i,"riseOrApproachYmm":doc(y),"XYZmm":pt}
    return w
poses=[("center56",0.,0.,0.,56.),
       ("center56.2",0.,0.,0.,56.2),
       ("trusted_corner56.2",.1,.1,0.,56.2),
       ("trusted_corner56.4",.2,.2,0.,56.4),
       ("pull_small_east_north",.08,.08,0.,56.)]
poses+= [(f"wide-{x}-{z}-{s}",.5*x,.5*z,1.*s,56.) for x,z,s in itertools.product((-1,1),repeat=3)]
phase={}
for name,x,z,t,width in poses:
    seq=[(h,x,z,t,width) for h in np.linspace(64.,0.,257)]
    r0=objstep(seq,V)
    r1=objstep(seq,I)
    pull=objstep([(j,x,z,t,width) for j in np.linspace(0.,20.,201)],new,True)
    cut=objstep([(0.,x,z,t,width)],new)
    phase[name]={"openWithoutShoes_drop257":r0,"withThreeShoes_drop257":r1,
         "afterSeatingShallowShoeRemove201":pull,"staticShoes":cut,"sameFrame":[x,z,t,width]}
# Two unilateral faces cannot prove operator contact, nor act on a clear descending trajectory.
# Explicit small translations with exact nominal yaw and several cross-widths; sample contact range, no full fixture.
signed={}
for s in (-1,1):
    for ag in (0,2):
        w={}
        for j,v in enumerate(np.linspace(0.,s*.7,71)):
            px=v if ag==0 else 0.;pz=v if ag==2 else 0.
            for k,T in new.items():
                if k in w:continue
                if pt:=within(T,px,pz):
                    w[k]={"sample":j,"offsetMm":doc(v),"XYZmm":pt}
        signed[f"{s}/{ag}"]=w
# Numerical coordinate tolerance budget, not a claim that the shoes or manual procedure meet it.
t0=faces["left-X-shoe/-16"]["planarFaceSpanOtherAxisMm"];t1=faces["left-X-shoe/16"]["planarFaceSpanOtherAxisMm"]
effective_sep=[t1[0]-t0[1],t1[1]-t0[0]]
nom_contact_delta=((t1[0]+t1[1])-(t0[0]+t0[1]))*.5
active={}
max_other=-1.e9
for k,T in V.items():
    if not k.startswith(("X-long-key-3705/","Z/actual4L/")):
        max_other=max(max_other,float(T[:,:,1].max()))
        continue
    ax=0 if k.startswith("X-") else 2
    sgn=int(k.split("/")[1 if ax==0 else 2])
    pts=[]
    for f in T:
        if f[:,1].max()<=-36.+1e-7:continue
        o=clip(list(f),1,-36.,+1)
        if len(o):pts.extend(o)
    assert pts
    active[k]=doc(min(sgn*a[ax] for a in pts))
widest=.5+28.*(math.cos(math.radians(1.))+math.sin(math.radians(1.)))
free={"maxYOfEveryOtherNativePieceMm":doc(max_other),"sixExposedAxesMinAbsSideByClipMm":active,
      "closedIdealHalfWidthWithOffcenterAndYawMm":doc(widest),
      "clearContinuousSideGapEachSignMm":doc(min(active.values())-widest),
      "meaning":"For the independent 74, in the nominal parked state the six tips are the only geometry strictly above the seat. This sufficient plane clearance holds continuously along a pure Y approach/withdrawal with bottom not below Y=-36; a resting vertical normal cannot deliberately drive the necessary off-axis correction."}
assert max_other<=-36.000000+1e-7
tol={"twoXPadAxisSpanMm_noForce":32.,
      "twoWorkingXPatchSeparationMm":list(map(doc,effective_sep)),
      "twoWorkingXPatchNominalSpanMidpointsMm":doc(nom_contact_delta),
      "maxDifferentialAt0.5degUsingWorst8.8mmMm":doc(effective_sep[0]*math.tan(math.radians(.5))),
      "differentialAt0.5degUsingPatchMidpointsMm":doc(nom_contact_delta*math.tan(math.radians(.5))),
      "closedGateExampleAllowedXYmm":.15,"singleDatumModel":"center along a touched axis = datum offset + width/2. Gap/uncertainty at the datum and width error add with their signs.",
      "noGeometricCorrectionProof":"If a given off-center box has positive section clearance and every downward sample remains clear on the unchanged 74, reversing the identical Y path has the same constraints. There is no face to create lateral centering force on that path. Purely vertical displacement cannot identify a missing datum touch."}
print(json.dumps(dict(
    physicalAcceptance=False,poweredRelease=False,manualDemonstrationOnly_notAutomatic=True,
    independentlyFrozen74=True,addedPortableOEMPartCount=3,placement=N,actualFaces=faces,
    nativeStaticPairs=stat,removeOrFitEmptyStockSameLine=install,diagonalBiasCases=phase,sideFirstSamples_inIdealRig=signed,
    datumConditionalTolerance=tol,continuousUninstrumentedOpenPath=free),sort_keys=True,indent=2))
