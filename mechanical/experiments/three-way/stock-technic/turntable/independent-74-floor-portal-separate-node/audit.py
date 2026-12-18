#!/usr/bin/env python3
"""Same outboard 74 portal, move genuine triangle from shared Z32 to separate Z48 and rear column; real load gaps."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorRound","priorPortal"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def read(path,sha):
    x=path.read_bytes();h=hashlib.sha256(x).hexdigest();assert h==sha,(path,h);return x
read(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r57=json.loads(read(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
r68=json.loads(read(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
r74=json.loads(read(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
part=read(a.part11478,"61b24c21ff9f94a34efe16c178efc2c28b2d16b3d83c3e40c8010f1b987bd61e")
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
G=q.b; D=q.d
assert all(k in G.ac.RAW for k in ("32526.dat","41677.dat"))
G.ac.RAW["11478.dat"]= ["0 FILE 11478.dat",*part.decode().splitlines()]
def mesh(n):return G.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
R={k:q.V[k]+[0.,-16.,0.] for k in q.R}
F={k:q.V[k]+[0.,-16.,0.] for k in q.F}
for k,*_ in r68["replacementOldNewExtentY"]:del R[k]
for k,n in (r57["placement"]|r68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):R[k]=mesh(n)
for k,n in r74["Z_stockAlternatives"].items():
    if k.startswith(("Z/actual4L/","Z-sleeve/")):R[k]=mesh(n)
for z,s in itertools.product((-16,16),(-1,1)):
    k=f"X-sleeve/{s}/{z}"
    n=dict(id=k,parent="frame",partId="32123a",meshId="32123a.dat",color=14,
       position=[s*32.,-38.,float(z)],quaternion=D.rot("x",90),includeInBom=True)
    R[k]=mesh(n)
assert len(R)==53 and len(F)==21
N={}
S={}
ShoeSrc=json.loads(read(a.priorShoe,"1c9870be9ea64b8a24bd938d02118cec9396b1cdc6c3e93fde8c2d59a0935c54"))
Lsrc=json.loads(read(a.priorLower,"a8e54c0906ba81f0fa9453bc2c9198a5c31b5d9b2ae9a1740edd929ed0864152"))
def put(k,id,xyz,Q=D.I):
    n=dict(id=k,partId=str(id),meshId=f"{id}.dat",color=14,parent="frame",
      position=list(xyz),quaternion=Q,includeInBom=True)
    N[k]=n;S[k]=mesh(n);return k
G0=put("fixed-bed-extension-40490",40490,[48.,-136.,56.],D.rot("z",90))
pins={k:put(f"fixed-bed-2780/{k}",2780,[44.,-136.,float(k)]) for k in (24,32)}
L=put("lower-plate-11478",11478,[8.,-42.,48.])
U=put("outboard-11478-upper-shoe",11478,[8.,-34.,54.])
moving=R["Z-sleeve/1"]
assert all(N[k]==node for k,node in ShoeSrc['candidateNodesNotAConnectedAssembly'].items())
assert Lsrc['candidateNodes'][L]==N[L]
def ray_axis(T,r,axis):
    ii=[j for j in (0,1,2) if j!=axis]
    t=T[:,:,[*ii,axis]].copy();t[:,:,:2]-=np.asarray(r)
    H=t[:,0,:2];U=t[:,1,:2]-H;V=t[:,2,:2]-H
    d=U[:,0]*V[:,1]-U[:,1]*V[:,0]
    e=np.where(abs(d)>1e-10,d,1.)
    a=(-H[:,0]*V[:,1]+H[:,1]*V[:,0])/e
    b=(-U[:,0]*H[:,1]+U[:,1]*H[:,0])/e
    p=(abs(d)>1e-10)&(a>1e-6)&(b>1e-6)&(a+b<1.-1e-6)
    z=t[:,0,2]+a*(t[:,1,2]-t[:,0,2])+b*(t[:,2,2]-t[:,0,2])
    return np.unique(np.round(z[p],8)).tolist()
def clip(P,i,v,sg):
    if not len(P):return []
    out=[];p=P[-1];s=(p[i]-v)*sg>=0.
    for q in P:
        t=(q[i]-v)*sg>=0.
        if t!=s:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,s=q,t
    return out
def inside(T,x,z,ang=0.,y=0.):
    E=np.array([x,y,z]);W=(T-E)@Rotation.from_euler("y",ang,degrees=True).as_matrix()
    lo=np.array([-28.,-36.,-28.]);hi=np.array([28.,20.,28.])
    for t in W[((W.max(1)>lo+1.e-7)&(W.min(1)<hi-1.e-7)).all(1)]:
        v=list(t)
        for j in range(3):
            v=clip(clip(v,j,lo[j],+1),j,hi[j],-1)
            if not v:break
        if v:
            p=np.mean(v,0)
            if ((p>lo+1.e-7)&(p<hi-1.e-7)).all():
                return (p@Rotation.from_euler("y",ang,degrees=True).as_matrix().T+E).round(8).tolist()
    return None
TGT="Z-sleeve/1"; PAD="Z-upper-stop-pad/1"; SPINE="Z-stock-11L-spine"; AX="Z/actual4L/1"; E=np.array([0.,1.,0.]); Z=np.array([0.,0.,1.]);
ROOT={k:T for k,T in S.items() if k not in (L,U)}
BASE=F|{k:T for k,T in R.items() if k!=TGT}
PARKED_EXTENDED_SHOE=S[U]+40.*Z+4.*E
FASTENERS={k:R[k] for k in ("Z-pad-return/1/24","Z-pad-return/1/40")}

def rounded(v):return round(float(v),8)
def ext(T):return [list(map(rounded,x)) for x in bounds(T)]
def xcross(A,B,AB=None,BB=None):
    l,h=AB or bounds(A);m,n=BB or bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1e-7 else None

def hits(A,delta,objects,collect_first_only=False):
    out={}; names=sorted(objects)
    if not names:return out
    BA=bounds(A); lo,hi=map(np.asarray,zip(*(bounds(objects[k]) for k in names)))
    for j,off in enumerate(delta):
        d=np.asarray(off);l,h=tuple(x+d for x in BA)
        active=np.flatnonzero(np.all(np.maximum(l-hi,lo-h)<-1.e-7,axis=1))
        for z in active:
            k=names[z]
            if k not in out and (pt:=xcross(A+d,objects[k],(l,h),(lo[z],hi[z]))) is not None:
                out[k]={'i':j,'deltaXYZmm':list(map(rounded,d)),'strictPointXYZmm':pt}
        if out and collect_first_only:break
    return out

# 15100 uses its own X pin, its perpendicular Y exit and every new bridge
# bearing use original circular holes. The new upper broad face is NOT the
# prior 41677 tip. No old shaft removed; right exterior module is absent.
X=np.array([1.,0.,0.]); Iy=Rotation.from_euler("z",90.,degrees=True)
YAW=lambda a:Rotation.from_euler("y",a,degrees=True)
SILL="DK-rotor-true-X-axis-sill--1"; ORIG=F|R|ROOT|{L:S[L]}
def vec(p,y):return np.asarray([p[0],y,p[1]])
def yaw(v):return math.degrees(math.atan2(v[0],v[1]))
def sweep(unit,a,b,n):return np.linspace(a,b,n)[:,None]*unit
def turn(M,axis,centre,angle):
    return Rotation.from_euler(axis,angle,degrees=True).apply((M-centre).reshape(-1,3)).reshape(M.shape)+centre
def stk(name,part,at,Q=None):
    return put(name,part,at,(Q.as_quat().tolist() if Q is not None else D.I))
def rays(M,p,axis):
    t=np.asarray(p)[[j for j in range(3) if j!=axis]]
    return [ray_axis(M,t+off,axis) for off in ((.081,.123),(-.127,.091),(.213,.371),(.51,3.35))]
# A single outward-elbow solution, no free spacers.
p0=np.asarray([-32.,0.]);p2=np.asarray([-35.8,38.1]);dst=p2-p0
d=np.linalg.norm(dst);u=dst/d;c=(32.**2-16.**2+d**2)/(2.*d)
p1=p0+c*u+math.sqrt(32.**2-c**2)*np.asarray([-u[1],u[0]])
positions=[p0,p1,p2,p2+[48.,0.]]
assert np.allclose([np.linalg.norm(b-a) for a,b in zip(positions,positions[1:])],[32.,16.,48.])
root=stk("15100-actual-left-X-pin-to-Y-round-eye",15100,vec(p0,-56.))
links=[stk(f"{p}/link-{i}",p,vec((positions[i]+positions[i+1])/2.,yh),YAW(yaw(positions[i+1]-positions[i])))
    for i,(p,yh) in enumerate(((32316,-48.),(32523,-40.),(32524,-32.)))]
P=[stk(f"3673/round-Y-{i}",3673,vec(p,yh),Iy) for i,(p,yh) in enumerate(zip(positions,(-52.,-44.,-36.)))]
assembly={k:S[k] for k in [root,*links,*P]}
old_round=json.loads(read(a.priorRound,"1bda7f8bc9b04adf573a8b1915f0b00eb11ca160a7eea6048c20b124f1e5913e"))
assert set(assembly)==set(old_round["stockTrialsNotBOM"])
assert all({**N[k],"trueExtentXYZmm":ext(T)}==old_round["stockTrialsNotBOM"][k] for k,T in assembly.items())
# Different PLACE and load topology than the rejected mast on the bearing leg.
# Foot goes to the original negative-X 40490 FLOOR tie, not the old left leg.
FLOOR="DK-outer-floor-two-ties--1"; OLDLEG="DK-independent-9L-outer-bearing-leg--1-1"
B=stk("40490/left-original-floor-adjacent-extension",40490,[-48.,-136.,56.],
      Rotation.from_quat(N[G0]['quaternion']))
fPins={z:stk(f"2780/base-to-original-floor/{z}",2780,[-44.,-136.,float(z)]) for z in (24,32)}
columns={z:stk(f"32278/remote-column/{z}",32278,[-56.,-80.,float(z)],Rotation.from_quat(q.N[OLDLEG]["quaternion"])) for z in (56,72)}
colsLower={z:stk(f"2780/foundation-to-column/{z}",2780,[-52.,-136.,float(z)]) for z in (56,72)}
back=stk("40490/upper-outboard-Z-tie",40490,[-64.,-24.,64.],Rotation.from_quat(N[G0]["quaternion"]))
colsUpper={z:stk(f"2780/ceiling-to-column/{z}",2780,[-60.,-24.,float(z)]) for z in (56,72)}
# True circular-pitch 3–4–5 triangle. p0->p1 is +32Y,+24Z, true distance40.
p0=np.asarray([-64.,-136.,48.]);p1=np.asarray([-64.,-104.,72.]);v=(p1-p0)/40.;xp=np.array([1.,0.,0.])
rot=Rotation.from_matrix(np.column_stack((np.cross(xp,v),xp,v)))
diag=stk("32524/true40mm-OEM-triangulating-brace",32524,p0+24.*v,rot)
sp=stk("18654/real-transverse-spacer",18654,[-56.,-136.,48.],Iy)
lb=stk("6558/through-lower-three-real-bodies",6558,[-56.,-136.,48.])
ub=stk("2780/diagonal-to-rear-column",2780,[-60.,-104.,72.])
new={k:S[k] for k in (B,*fPins.values(),*columns.values(),*colsLower.values(),back,*colsUpper.values(),diag,sp,lb,ub)}
old_portal=json.loads(read(a.priorPortal,"c35223b06543a3e6677ac3e7329593e5d8ef220bff2783a66e47e24b88d8ac1e"))
immutableNodes=set(new)-{diag,sp,lb,ub}
assert all({**N[k],"realExtentXYZmm":ext(S[k])}==old_portal['frame14OEMTrialNotBOM'][k] for k in immutableNodes)
assert len(immutableNodes)==10 and p0[2]-32==16.
targetHoles={
 "originalFloorZ24":(F[FLOOR],[-44.,-136.,24.]),
 "originalFloorZ32":(F[FLOOR],[-44.,-136.,32.]),
 "outerExtensionZ24":(S[B],[-44.,-136.,24.]),
 "outerExtensionZ32":(S[B],[-44.,-136.,32.]),
 "outerExtensionZ56":(S[B],[-52.,-136.,56.]),
 "outerExtensionZ72":(S[B],[-52.,-136.,72.]),
 "frontColumnFoot":(S[columns[56]],[-52.,-136.,56.]),
 "backColumnFoot":(S[columns[72]],[-52.,-136.,72.]),
 "frontColumnTop":(S[columns[56]],[-60.,-24.,56.]),
 "backColumnTop":(S[columns[72]],[-60.,-24.,72.]),
 "outboardTieFront":(S[back],[-60.,-24.,56.]),
 "outboardTieBack":(S[back],[-60.,-24.,72.]),
 "triangleLowBeam":(S[diag],p0),
 "triangleLowSpacer":(S[sp],[-56.,-136.,48.]),
 "triangleLowExtension":(S[B],[-48.,-136.,48.]),
 "triangleHighBeam":(S[diag],p1),
 "triangleHighColumn":(S[columns[72]],[-56.,-104.,72.]),
}
profiles={key:rays(T,p,0) for key,(T,p) in targetHoles.items()}
assert all(all(not q0 for q0 in r0[:3]) and r0[3] for r0 in profiles.values())
# Very conservative radius: triangle interiors are bounded above by true
# vertex radii. A lower radius for a rotated assembly is bounded by the
# smallest radius in each fixed object's enclosing XZ rectangle.
def far(T):return np.linalg.norm(T.reshape(-1,3)[:,[0,2]],axis=1).max().item()
def near(T):
    lo,hi=bounds(T); q0=np.maximum(lo[[0,2]],0.)+np.minimum(hi[[0,2]],0.)
    return np.linalg.norm(q0).item()
# Both lower paths end <=y -36. Include *entire* 4mm displacement of lower
# 11478 continuously by taking union of the endpoint hulls for Y.
MOV=R|assembly|{L:S[L],L+"+4":S[L]+4.*E}
movR=max(map(far,MOV.values())); minsY=min(bounds(T)[0][1] for T in MOV.values())
env={};fixed_left=F|ROOT
for k,T in new.items():
    dm=minsY-bounds(T)[1][1]; dr=near(T)-movR
    env[k]=dict(radiusLowerBound_mm=rounded(near(T)),YplaneBelowOldAllRotors_mm=rounded(dm),RadialAllYawsAfterFullLowPickup_mm=rounded(dr),
                provedWholeYawGeometrySeparates=bool(dm>0 or dr>0))
# Pairwise actual Y bands avoid conflating the lower blade max radius and
# the top tie min radius. Only Y of the lower blade changes over 0..4.
mb={k:bounds(T) for k,T in (R|assembly).items()}
mb[L]=(bounds(S[L])[0],bounds(S[L])[1]+4.*E)
rz={k:far(T) for k,T in (R|assembly|{L:S[L]}).items()}
tight={}
for k,A0 in new.items():
    (a1,a2)=bounds(A0); tests={}
    for name,(b1,b2) in mb.items():
        gapY=max(a1[1]-b2[1],b1[1]-a2[1])
        gapR=near(A0)-rz[name]
        tests[name]=(max(gapY,gapR),gapY,gapR)
    mk=min(tests,key=lambda n:tests[n][0])
    tight[k]=dict(minPartwiseSeparation_mm=rounded(tests[mk][0]),inY_mm=rounded(tests[mk][1]),onRadius_mm=rounded(tests[mk][2]),limitingComparedPart=mk)
# Prove a maintenance interval for all 14 at once with pins withheld and
# before a head is added. Fixed old prior G0/R bed extension remains.
leavePins={k:T for k,T in new.items() if k not in set(fPins.values())}
def disallowed(N0,objects,dx):
    results={}
    for name,T in N0.items():
       h=hits(T,dx,objects,False)
       if h:results[name]=h
    return results
stat={}
for name,T in new.items():
    h=hits(T,[[0.,0.,0.]],ORIG|assembly|{k:V for k,V in new.items() if k!=name},False)
    if h:stat[name]=h
all_orig=F|ROOT|MOV
mate={
  **{k:{FLOOR,B} for k in fPins.values()},
  **{colsLower[z]:{B,columns[z]} for z in columns},
  **{colsUpper[z]:{back,columns[z]} for z in columns},
  lb:{B,sp,diag}, ub:{diag,columns[72]}}
def only_named(k,h):
    return all(n in mate.get(k,set()) or k in mate.get(n,set()) for n in h)
foreign_stat={k:{n:v for n,v in H.items() if not only_named(k,[n])} for k,H in stat.items() if not only_named(k,H)}
oldFocus={
 "holeSrcActual":q.N[FLOOR],
 "wholePortal_negativeX_app_Without_itsTwoFixedRootPins":disallowed(leavePins,all_orig,sweep(X,-32.,0.,161)),
 "wholePortal_negativeX_reverse_Without_itsTwoFixedRootPins":disallowed(leavePins,all_orig,sweep(X,0.,-32.,161)),
 "attach_two_original_root_pins_from_service_side_negativeX":{
   k:hits(S[k],sweep(X,-16.,0.,81),all_orig|leavePins,False) for k in fPins.values()},
 "withdraw_two_original_root_pins_along_service_side_negativeX":{
   k:hits(S[k],sweep(X,0.,-16.,81),all_orig|leavePins,False) for k in fPins.values()},
}
# The outboard portal has two legs and a true geometric triangle, but one open
# old-root plane. Do not infer rigidity in all directions or prove no pin loss.
tri_area=.5*32.*24.
newNoLoad=hits(S[L],sweep(E,0.,4.,81),new,False)
cont=[]
for name,A0 in leavePins.items():
    a1,a2=bounds(A0)
    for n,B0 in all_orig.items():
        b1,b2=bounds(B0)
        max0=max(b1[0]-a2[0],a1[0]-32.-b2[0],
                 a1[1]-b2[1],b1[1]-a2[1],a1[2]-b2[2],b1[2]-a2[2])
        if max0<=1.e-7:cont.append({"portal":name,"old":n,"bestSignedSlabGap_mm":rounded(max0)})

# All these trajectories keep the original feet and rotor, but idealize each
# intentional snap fit and cannot prove its insertion strain or force.
service={}
service["lowerTriPinInsertFromOutboard"]={k:hits(S[k],sweep(X,-24.,0.,121),all_orig|{n:T for n,T in new.items() if n!=k},False) for k in (lb,ub)}
service["lowerTriPinWithdrawOutboard"]={k:hits(S[k],sweep(X,0.,-24.,121),all_orig|{n:T for n,T in new.items() if n!=k},False) for k in (lb,ub)}
root_foreign={track:{k:{n:v for n,v in ps.items() if n not in mate[k]} for k,ps in oldFocus[track].items()}
              for track in oldFocus if track.startswith(("attach_two","withdraw_two"))}
tri_foreign={track:{k:{n:v for n,v in ps.items() if n not in mate[k]} for k,ps in values.items()}
             for track,values in service.items()}
# Load cut about midpoint of the two original X pins. +Z is an illustrative
# unit force at the top external true hole; no stop is modeled here.
forceOrigin=np.array([-44.,-136.,28.]); topTrue=np.array([-64.,-24.,56.])
moment=np.cross(topTrue-forceOrigin,[0.,0.,1.])
fx=np.array([2.5,-2.5]); fy=np.array([-14.,14.]); fz=np.array([-.5,-.5])
lever=np.array([[0.,0.,-4.],[0.,0.,4.]])
sumMoment=np.cross(lever,np.column_stack((fx,fy,fz))).sum(axis=0)
assert np.allclose(sumMoment+moment,[0.,0.,0.])
singleFault={str(z):np.cross(topTrue-np.asarray([-44.,-136.,float(z)]),[0.,0.,1.]).tolist() for z in (24,32)}
assert all(np.linalg.norm(m)>100. for m in singleFault.values())
# An earlier stationary contact from the floor link is one zero-gap plane.
# Direct body geometry of this plane resists closing +X but not opening -X.
testShift=sweep(X,-8.,0.,41)
freeBodyNegativeX=hits(S[B],testShift,{FLOOR:F[FLOOR]},False)
assert not freeBodyNegativeX
# Independent motion comparisons; no same-pair intersections claimed as spring.
foreignLoad={}
for isign in (-1,1):
    for axis,vect in (("Y",E),("Z",Z)):
        foreignLoad[f"{isign}/{axis}"]={str(z):hits(S[B],sweep(vect,0.,isign*.4,9),{fPins[z]:S[fPins[z]]},True) for z in fPins}
worst={k:xx for k,xx in env.items() if not xx["provedWholeYawGeometrySeparates"]}
# A negative result remains a valid envelope/sequence decision. Do not use
# assertions to hide either an actual unexpected contact or a provisional one.
assert len(F)==21 and len(R)==53 and len(new)==14 and tri_area==384.
assert not foreign_stat and not newNoLoad
assert min(f["minPartwiseSeparation_mm"] for f in tight.values())>5.75
assert len(cont)==1 and cont[0]["bestSignedSlabGap_mm"]==0.0
assert len(root_foreign)==2 and len(tri_foreign)==2
assert all(not hits0 for a0 in (root_foreign,tri_foreign) for b0 in a0.values() for hits0 in b0.values())
assert not any(oldFocus[k] for k in oldFocus if k.startswith("wholePortal_"))
print(json.dumps({
  "scope":"Alternate fixed OLD floor tie, paired holes plus indexed triangle. All original 74 and fixed branch preserved; NO second stop, NO capture/load acceptance and NO hardware.",
  "frame14OEMTrialNotBOM":{k:{**N[k],"realExtentXYZmm":ext(T)} for k,T in new.items()},
  "OEMCompleteCircleAndWalls_17Locations":profiles,"newStandTriangleYZ":[[-136.,48.],[-136.,72.],[-104.,72.]],
  "nondegenerateTriangleArea_mm2":tri_area,
  "holdPlaneOEMOldRootAndServiceTracks":oldFocus,"combinedNativeStaticPairsIncludingFunctionalPinFits":stat,
  "foreignNominalPairsNotFunctionalPinFits":foreign_stat,
  "actualFullRotatingEnvelope":{
    "maxVertexRadiusWithLeftRoundAndFullOriginalPickup4mm_mm":rounded(movR),"oldRotorsMinimumY_mm":rounded(minsY),
    "perPartAllAnglesByYOrRadial":env, "unprovenOnlyWhenClubbingAllYLevelsInOneGlobalBound":worst,
    "tighterActualPairwiseYWithZRadiusEarlyOut":tight},
 "continuousMaintenanceLeftwardEnclosingPrismUnresolvedPairs":cont,
  "oldOriginalPickup4mmAcyclicNoNewDrive":newNoLoad,
  "distanceUpperPortalFrontActualBoreToOldRejectedIsolatedFaceAxis_mm":rounded(np.linalg.norm(np.array([-64.,-24.,56.])-np.array([0.,-32.,48.]))),
  "physicalReleaseNotQualified":True,"licensedToUseHardware":False,
  "reversibleMaintenanceWithOwnPressInterfacesUncertified":service,
  "unrelatedPairsFromOriginalRootPinAndDiagonalPinService":{"rootPins":root_foreign,"triangle":tri_foreign},
  "forceCutUnitAppliedPositiveZ":{
     "referenceOriginalTwoPinMidpointXYZ_mm":forceOrigin.tolist(),"sampleAppliedAtTrueOuterTopHoleXYZ_mm":topTrue.tolist(),
     "aggregateFirmTopWrenchMoment_NmmPerN":moment.tolist(),"oneEquilibriumWithPointRootsAt24And32_NPerN":np.column_stack((fx,fy,fz)).tolist(),
     "tensionNecessaryInEitherSignWhenOnlyTwoRootsAtThoseCentres":True,"loadSignInversionSwitchesTensionRoot":True,
     "remainingMomentNmmPerNAtEitherSoleIdealPinAfterOtherRemoved":singleFault,
     "doesNotProveSingleFaultPhysicalMotionOrCapacity":True,
     "competingRealBodiesForCap":{"onlyFacePlaneMovesOutboardFreelyWithItsPinsUnclaimed":freeBodyNegativeX},
     "nativeRoundRootWallSignSamples_NotPressforce":foreignLoad,
     "nominalDiagonalBranchForcePerUnitAtItsOwnUpperZNode_notFullUpperRimLoad":rounded(1./.6)},
  "priorSameAxisControl":{"immutableOEMNodes":len(immutableNodes),"notSharedByAnyRootPins_Zmm":48.,
      "closestOriginalPinLineZDifference_mm":16.,"oldSharedZmm":32.},
  "decision":"Different genuine triangle lower node removes direct shared-pin overlap. Assemble service order only at modeled sample points; report any foreign hits explicitly. Capture plane, actual axial retention, force and one-root failure not established; no stop attached.",
},sort_keys=True,indent=2))
