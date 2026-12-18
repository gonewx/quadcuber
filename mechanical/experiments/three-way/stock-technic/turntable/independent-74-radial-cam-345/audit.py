#!/usr/bin/env python3
"""Native 3-4-5 slit coupon: separate actuated conversion, no actual A connection."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior74","prior80"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def qread(path,h):
    b=path.read_bytes();v=hashlib.sha256(b).hexdigest();assert v==h,(path,v);return b
qread(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r74=json.loads(qread(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
r80=json.loads(qread(a.prior80,"27d4437262341e03721414880969bf284df56d475aa0f702eeed68cbadd34f4c"))
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as base
from native_check import bounds,crossing
D=base.d;G=base.b
hstar=max(v["actualFiniteProfile_minSufficientIndependentRadialClearanceMm"] for v in r80["finiteRadialNecessaryArchitectureSizing"].values())
d=np.array([.6,.8,0.]);n=np.array([.8,-.6,0.]);qz=np.array([0.,0.,1.])
M=Rotation.from_matrix(np.column_stack([-n,qz,d]))
Y=np.array([0.,1.,0.])
N={}
V={}
pairm={}
def doc(x):return round(float(x),9)
def put(k,id,p,Q):
    a=dict(id=k,meshId=f"{id}.dat",partId=str(id),color=14,parent="frame",position=list(p),
           quaternion=(Q.as_quat().tolist() if isinstance(Q,Rotation) else Q),includeInBom=True)
    N[k]=a
    V[k]=G.mv(a,{"frame":base.N["frame"],k:a},base.j0)
    return k
p0=np.array([60.,-32.,0.]);p1=p0+40*d;C=p0+24*d
# Two real beams parallel in a standard 8mm hole grid: separation 14.4mm normal by Y-24.
ra=put("inner-9L-40490",40490,C,M)
rb=put("outer-9L-40490",40490,C+[0.,-24.,0.],M)
R0={}
for s,h in enumerate((p0,p1)):
    x,y,z=h
    b=put(f"upright-9L/{s}",40490,[x,y-8.,-8.],D.rot("x",-90))
    for i,(dy,who) in enumerate(((0.,ra),(-24.,rb))):
        k=put(f"oblique-end-pin/{s}/{i}",2780,[x,y+dy,-4.],D.rot("y",90))
        pairm[k]={b,who}
    R0[s]=b
Q=(Rotation.from_euler("x",-90,degrees=True)*Rotation.from_euler("y",90,degrees=True))
for yy in (-16.,-8.):
    b=put(f"cross-link-5L/{yy}",32316,[68.,yy,-16.],Q)
    for s,x in enumerate((60.,84.)):
        k=put(f"head-frame-pin/{yy}/{s}",2780,[x,yy,-12.],D.rot("y",90))
        pairm[k]={b,R0[s]}
# Use actual stock 32123a by the Z axis, not an ideal replacement roller.
wa=max((V[ra]@n).ravel())
wb=min((V[rb]@n).ravel())
cy=-28.
cx=((wa+wb)/2.-cy*n[1])/n[0]
roller=put("unconnected-follower-32123a","32123a",[cx,cy,0.],D.I)
B={k:bounds(T) for k,T in V.items()}
C0=np.array([cx,cy,0.])
def hit(A,B0,ab=None,bb=None):
    l,h=ab or bounds(A);m,n=bb or bounds(B0)
    return crossing(A,B0) if np.maximum(l-n,m-h).max()<-1.e-7 else None
static={}
for a,b in itertools.combinations(V,2):
    if w:=hit(V[a],V[b],B[a],B[b]):
        static[a+"+"+b]={"XYZmm":w,"plannedPinMate":b in pairm.get(a,set()) or a in pairm.get(b,set())}
norm=(V[roller]-C0)@n
nw=[float(np.min(norm)),float(np.max(norm))]
g0=[float(C0@n+nw[0]-wa),float(wb-C0@n-nw[1])]
works={}
for k,v,s in ((ra,wa,1),(rb,wb,-1)):
    TT=V[k]
    mask=(abs(TT@n-v)<1.e-7).all(1)
    m0=TT[mask]
    works[k]={"planarFacets":len(m0),"sumAreaMm2":doc(np.linalg.norm(np.cross(m0[:,1]-m0[:,0],m0[:,2]-m0[:,0]),axis=1).sum()*.5),
              "projectedAxisTangentialRangeMm":[doc((m0@d).min()),doc((m0@d).max())],
              "insideNormalAxis":[doc(z) for z in n*s]}
# Horizontal freedoms of the actual wheel in the real channel, not compression of an elastic follower.
travel=1.2
seq=np.r_[np.linspace(0.,travel,121),np.linspace(travel,0.,121)[1:]]
body={k:v for k,v in V.items() if k!=roller}
def scan(poses,keep):
    out={}
    for i,(y,x,dep) in enumerate(poses):
        aa=[x,0.,dep]
        P=V[roller]+aa;op=bounds(P)
        for j in keep:
            U=body[j]+Y*y
            if j not in out and (pt:=hit(P,U,op,tuple(z+Y*y for z in B[j]))) is not None:
                out[j]={"i":i,"camYmm":doc(y),"followerDeltaXmm":doc(x),"followerDeltaZmm":doc(dep),"XYZmm":pt}
    return out
stroke=scan([(y,-.75*y,0.) for y in seq],body)
# Removing the return-side rail must not be treated as completing return.
ret=np.linspace(travel,0.,121)
po=[(y,-.75*travel,0.) for y in ret]
keep=set(body)-{ra}
ret_one=scan(po,keep)
ret_two=scan(po,body)
mount=scan([(0.,0.,w) for w in np.linspace(20.,0.,81)],body)
# Separately place the empty stock frame in a free coupon volume. It is not
# attached to original 74 and says nothing about actuator bearings.
live={};assembly={}
for prefix,axis0 in (("upright-9L",[0.,0.,1.]),("cross-link-5L",[0.,0.,-1.]),
                     ("head-frame-pin",[0.,0.,-1.]),
                     ("inner-9L",[0.,0.,1.]),("outer-9L",[0.,0.,1.]),
                     ("oblique-end-pin",[0.,0.,1.])):
    for k in body:
        if not k.startswith(prefix):continue
        h={}
        for d0 in np.linspace(24.,0.,97):
            s=np.asarray(axis0)*d0
            for v,T in live.items():
                if v in h:continue
                if (w:=hit(body[k]+s,T)) is not None:
                    h[v]={"XYZmm":w,"remainingMm":doc(d0),"intended":v in pairm.get(k,set())}
        assembly[k]=h
        live[k]=body[k]
assert set(live)==set(body)
# Assumed tolerancing perturbation, not a measured manufacturing distribution.
tolerance={
   "twoPlanesShiftIntoSlotBy0.10mm_actualNativeContact":{
     ra:hit(V[ra]+.10*n,V[roller]),rb:hit(V[rb]-.10*n,V[roller])},
   "twoPlanesShiftIntoSlotBy0.025mm_idealAlternative":{
     ra:hit(V[ra]+.025*n,V[roller]),rb:hit(V[rb]-.025*n,V[roller])}}
approach_no_drive=scan([(y,0.,0.) for y in np.linspace(0.,travel,121)],set(body)-{rb})
outer_drive=scan([(y,0.,0.) for y in np.linspace(0.,travel,121)],body)
# Measured-in-CAD normal gaps for the nearest two 8mm-grid spacings; +/-0.10mm
# is an assumed alignment screen, not a claim about actual Technic tolerance.
span=wb-wa
diam=nw[1]-nw[0]
grid={}
for sp,shift in ((14.4,[0.,-24.,0.]),(16.0,[8.,-16.,0.])):
    B0=V[ra]+shift
    mw=float((B0@n).min())
    assert abs(mw-wa-(sp-7.2))<1.e-7,(sp,mw-wa)
    grid[str(sp)]={"actualGuidePlaneSeparationMm":doc(mw-wa),"followerHorizontalFreeTravelMm":doc((mw-wa-diam)/.8),
       "remainingIfBothFacesEachMoveIntoSlotBy0.10mmAssumed":doc(mw-wa-diam-.2),
       "sameShiftSourceStockGeometryNotAProvenMount":shift}
# Relative datum pose test from exact 74 prior evidence: Y-only entry raises a vertical ring flank,
# and an edge hitting at the first sample is NOT actuator work directed horizontally.
inputs=r74["prescribedSixSynchronousNotActuatedFull4mmUpAndDown"]["cubeCounterexamples"]
forces={
 "idealStrokeRatioRadial_mm_per_Y_mm":.75,"idealVerticalEffortPerUnitRadialReaction":.75,
 "requiredYStrokeForSelectedSufficientEnvelopeBeforeSleevesMm":doc(hstar/.75),
 "preliminarySeparateCommonMotionStrokeIfSerialBefore4mmSleevesMm":doc(hstar/.75+4.),
 "assumption":"quasistatic ideal frictionless constrained cam; vertical reaction for each contact is 0.75 times its radial component. Add active radial forces in both axes, friction/gear, windup and holding separately.",
 "not_proved":"The actual A rotor angle, linkage Jacobian, contact force/torque, drive pauses, and mechanical time-order are unavailable. The coupon stays outboard and its follower does not reach the 74 cup."}
out={"physicalAcceptance":False,"poweredRelease":False,"noMotorOrChangesTo74":True,
     "nativeStockCoupon":N,"staticNativePairClasses":static,"freeLocalStockAssembly97Each":assembly,
     "actualNativePerturbationCounterexample":tolerance,"inboundWhenDriveRailRemoved":approach_no_drive,
     "inboundTrackHeldFixedBothRails":outer_drive,"validFiniteProfileNativePlanes":works,
     "followerCenterAtY0":C0.tolist(),"bothRealNormalGapsMm":[doc(a) for a in g0],
     "nominalActualFollowerWidthAlongNormalMm":doc(diam),
     "couponPrescribedPoses":len(seq),"imposedLiftAndReturnBothRailsWithTracking":stroke,
     "alongZInsertFollowerFromOutside":mount,
     "returnFromClosed_BothRails":ret_two,"returnFromClosed_OneRailRemoved":ret_one,
     "followerNeverMovedByEitherScanTheyTestAdmissibility":True,
     "normalGridPitchMm":1.6,"evaluatedGridGapFamilies":grid,
     "comparisonAgainstExistingSixSleevesMoveYOnly":[{
          "input":k,"firstRecordedHits":v["firstCubeIntersectionPerSleeve"]} for k,v in inputs.items()
          if k.startswith("seated displaced") or k.startswith("lag")],
     "minimumReuseFunctions":forces,
     "scope":"One exterior stock coupon of 3-4-5 faces/wheel; not a full outboard carriage or rotor coupling, not an isolated A validation. No unverified alignment accepted."}
print(json.dumps(out,indent=2,sort_keys=True))
