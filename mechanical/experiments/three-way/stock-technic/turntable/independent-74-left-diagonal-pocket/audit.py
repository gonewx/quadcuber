#!/usr/bin/env python3
"""True 74 stock rotor: two-level left diagonal via keyed plates, not the failed 32054-adjacent low bridge."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorPair"):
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
    out={}; AB=bounds(A);B={k:bounds(v) for k,v in objects.items()}
    for j,off in enumerate(delta):
        d=np.asarray(off);box=tuple(x+d for x in AB)
        for k,T in sorted(objects.items()):
            if k not in out and (pt:=xcross(A+d,T,box,B[k])) is not None:
                out[k]={'i':j,'deltaXYZmm':list(map(rounded,d)),'strictPointXYZmm':pt}
        if out and collect_first_only:break
    return out

# An OEM cross-ended 4x.5 low link and a 2x.5 offset tip, not a rounded-pin
# chain. Four nodes from the previously refused right/central pathway are absent.
SILL="DK-rotor-true-X-axis-sill--1"; OLD_PORT="DK-cup-outboard-original-6536--1-1"
OLD_PIN="DK-rotor-true-X-3-stack-capture--1-1"
pair=json.loads(read(a.priorPair,"60c23c18ce25ed04401b1863486ef6803a6d36fdb30c57500ae9bdccfbcdc367"))
X=np.array([1.,0.,0.]); QY=Rotation.from_euler("z",90,degrees=True)
YAW=lambda y:Rotation.from_euler("y",y,degrees=True)
def v3(p,y):return np.asarray((p[0],y,p[1]))
def yaw(vec):return math.degrees(math.atan2(vec[0],vec[1]))
def keyed_mod(x):return (x+45.)%90.-45.
def lin(u,a,b,n):return np.linspace(a,b,n)[:,None]*u
def one(id,part,where,Q=None):
    return put(id,part,where,Q.as_quat().tolist() if Q is not None else D.I)
def rays(B,p,axis):
    return [ray_axis(B,np.asarray(p)[[j for j in range(3) if j!=axis]]+f,axis)
            for f in ((.081,.123),(-.127,.091),(.213,.371),(.51,2.7))]
def first(A,deltas,B):return hits(A,deltas,B,True)
orig=F|R|ROOT|{L:S[L]}
# New mounting geometry is at a genuine previously empty X hole on the left.
outerX0=np.asarray([-32.,-56.,0.]); p0=np.asarray([-40.,8.])
flange=put("left-6536-from-true-negative-X-face",6536,v3(p0,-56),q.N[OLD_PORT]['quaternion'])
bpin=put("left-6558-through-existing-X-bore",6558,outerX0,q.N[OLD_PIN]['quaternion'])
rootshaft=one("left-Y-3705-outside-old-rotor",3705,v3(p0,-44),QY)
rBore=rays(R[SILL],outerX0,0);nBore=rays(S[flange],outerX0,0);YBore=rays(S[flange],v3(p0,-56),1)
assert all(not h for h in rBore[:3]+nBore[:3]+YBore[:3])
# Reuse local tip pose EXACTLY, but treat this as held only in the isolated test.
k,n=next((k,n) for k,n in pair["twoIndependentPartsNotAMachineBOM"].items() if "left" in k.lower())
tip=put("same-frozen-left-side-41677-tip",41677,n['position'],n['quaternion'])
p3=np.array([-3.8,37.])
p2=p3-[32.,0.]
# Two OEM links 24+8 mm with outward elbow. Both ends OEM keyed, not round.
dist=np.linalg.norm(p2-p0);u=(p2-p0)/dist
along=(24.**2-8.**2+dist**2)/(2.*dist)
dev=math.sqrt(24.**2-along**2)
p1=p0+along*u+dev*np.array([-u[1],u[0]])
th1=yaw(p1-p0)
th2=yaw(p2-p1) # 41677 reaches along local NEGATIVE Z
th3=90.
assert abs(np.linalg.norm(p1-p0)-24.)+abs(np.linalg.norm(p2-p1)-8.)<1.e-8
assert np.linalg.norm(v3(p2,-46.)+YAW(th2).apply([0.,0.,-8.])-v3(p1,-46.))<1.e-8
assert np.linalg.norm(v3((p0+p1)/2,-50.)+YAW(th1).apply([0.,0.,12.])-v3(p1,-50.))<1.e-8
C=one("low-diagonal-32449",32449,v3((p0+p1)/2,-50.),YAW(th1))
K=one("higher-diagonal-41677",41677,v3(p2,-46.),YAW(th2))
Vb=one("top-separate-11478-not-old-lift",11478,v3((p3+p2)/2,-38.),YAW(th3))
# Independently establish phase on common cross ends with signed actual meshes.
# A frame for two neighboring ports at different heights; axial engagement lends
# the cross its shape, not its strength. Same phase co-rotation control required.
def mesh_ax(pos,ang):
    rot=YAW(ang)*QY
    n=dict(id='testKey',partId='3705',meshId='3705.dat',position=pos.tolist(),quaternion=rot.as_quat().tolist(),
        parent="frame",includeInBom=False,color=14)
    return mesh(n)
stations=[
 ("root-key-low-diagonal", p0,-50., [(flange,0.),(C,th1)]),
 ("elbow-between-diagonals",p1,-48.,[(C,th1),(K,th2)]),
 ("outer-rise-to-working-bridge",p2,-42.,[(K,th2),(Vb,th3)]),
 ("working-tip-to-bridge",p3,-36.,[(Vb,th3),(tip,0.)])]
# Analytic necessary exclusion, for the whole shaft phase circle, supplemental
# to the stricter native triangle point witnesses. At mid-thickness the actual
# opening wall (axlehol4 type-4 quadrants) is an extrusion. Its diagonal
# (2.5,2.5 LDU) apex is (1,1 mm); the side wall retreats to z=.8 at x=1.6.
# Therefore it contains NO point with abs(x)>1 AND abs(z)>1 at that radius.
# Native 3705 body contains both (2.25, +/-0.7) at the aligned interior section.
# For |d| from 10 to 45 degrees mod 90 choose the signed probe so both
# |x'| and |z'| are > 1. The points stay inside native outer radius 3.6.
primitive='axlehol4.dat'
assert '4 16 4 1 2 4 0 2 2.5 0 2.5 2.5 1 2.5' in G.ac.RAW[primitive]
assert '4 16 2.5 1 2.5 2.5 0 2.5 2 0 4 2 1 4' in G.ac.RAW[primitive]
for part in ('32449.dat','41677.dat','11478.dat'):
    assert sum(l.endswith(' axlehol4.dat') for l in G.ac.RAW[part])>=2
v0=mesh_ax(np.zeros(3),0.)
probe=(2.25,.7)
rays_shaft=[ray_axis(v0,(probe[0],s*probe[1]),1) for s in (-1,1)]
assert rays_shaft==[[-16.,16.],[-16.,16.]]
excluded=10.
w0,w1=map(math.radians,(excluded,45.))
lower_xy=((probe[0]-probe[1])*math.cos(w1),probe[0]*math.sin(w0)+probe[1]*math.cos(w0))
assert min(lower_xy)>1. and math.hypot(*probe)<3.6
phase={}
for label,pt,yh,shapes in stations:
    angles=np.linspace(-45.,45.,361)
    controls={};passes=[];first_bad={};by_shape={}
    pos=v3(pt,yh)
    for name,ang in shapes:
        controls[name]=dict(nominalKeyPhaseDeg=keyed_mod(ang),rigidSameAnglesContact=xcross(mesh_ax(pos,ang),S[name]))
        by_shape[name]=[]
    for ang in angles:
        key=mesh_ax(pos,ang)
        bad=[]
        for name,_ in shapes:
            point=xcross(key,S[name])
            if point is None:
                by_shape[name].append(rounded(ang))
            else:
                bad.append(name)
                first_bad.setdefault(name,dict(phaseDeg=rounded(ang),nativePointXYZ_mm=point))
        if not bad:passes.append(rounded(ang))
    phases=[ang for _name,ang in shapes]
    controlled_crosses={str(rounded(ang)):{name:xcross(mesh_ax(pos,ang),S[name]) for name,_ in shapes} for ang in phases}
    phase[label]=dict(centresXYZ_mm=pos.tolist(),referencePhaseDeg=controls,phaseDifferencePeriod90Deg=rounded(keyed_mod(phases[1]-phases[0])),
         nominalCommonRigidNoStrictCrossingPhasesDeg=passes,nominalIndividualNoStrictCrossingPhasesDeg=by_shape,
         nativeRejectExamples=first_bad,exactTwoAlignedControlPhases=controlled_crosses,sampled=361,angularStep_deg=.25)
# Assembly tracks and force-contact examination. Never move/remove an original axis.
without_tip={k:t for k,t in orig.items() if k!=TGT}
left_mount={flange:S[flange],bpin:S[bpin],rootshaft:S[rootshaft]}
proposal={k:S[k] for k in (C,K,Vb,tip)}
local={
    "6558_negative_X_before_own_connector_fk":hits(S[bpin],lin(X,-24,0,121),orig,False),
    "6536_slide_negative_X_prior_pin_staged_but_not_rootAxle":hits(S[flange],lin(X,-24,0,121),orig|{bpin:S[bpin]},False),
    "3705_down_positiveY_on_left_stock_root":hits(S[rootshaft],lin(E,24,0,121),orig|{bpin:S[bpin],flange:S[flange]},False),
    "32449_from_positiveY_old_parts_and_left_mount":hits(S[C],lin(E,24,0,121),orig|left_mount,False),
    "41677_second_link_from_positiveY":hits(S[K],lin(E,24,0,121),orig|left_mount|{C:S[C]},False),
    "11478_top_only_from_negativeX_left_mount_already_in":hits(S[Vb],lin(X,-24,0,121),orig|left_mount|{C:S[C],K:S[K]},False),
    "shallow_41677_tip_from_negativeX_independent_left_and_right_root_removed":hits(S[tip],lin(X,-24,0,121),without_tip|{TGT:R[TGT]},False),
    "11478_top_reverse_negativeX_no_tip_or_upperAxle_Trial":hits(S[Vb],lin(X,0,-24,121),orig|left_mount|{C:S[C],K:S[K]},False),
    "shallow_41677_tip_reverse_negativeX_TargetLow_NoAttachedAxle":hits(S[tip],lin(X,0.,-24.,121),orig,False),
    "old_lift_4mm_nominal_geometry_vs_only_new_proposal":hits(S[L],lin(E,0,4,81),proposal|left_mount,False),
    "upward_sleeve_first_held_tip_only_all_old_external_root_optional":first(moving,lin(E,0.,4.,81),{tip:S[tip]}),
}
hardNoFit={}
for k,M in proposal.items():
    hardNoFit[k]=hits(M,[[0.,0.,0.]],orig|left_mount|{n:T for n,T in proposal.items() if n!=k},False)
cube={}
for x,z,ang in itertools.product((-.5,0.,.5),(-.5,0.,.5),(-1.,0.,1.)):
    for name,T in proposal.items():
        if (p:=inside(T,x,z,ang)) is not None:cube.setdefault(name,dict(x=x,z=z,yawDeg=ang,firstNativePointXYZ_mm=p))
assert phase["elbow-between-diagonals"]["nominalCommonRigidNoStrictCrossingPhasesDeg"]==[]
assert abs(phase["elbow-between-diagonals"]["phaseDifferencePeriod90Deg"])>2*excluded
exact=phase["elbow-between-diagonals"]["exactTwoAlignedControlPhases"]
assert len(exact)==2 and all(sum(qq is not None for qq in q0.values())==1 for q0 in exact.values())
assert not cube and not local["old_lift_4mm_nominal_geometry_vs_only_new_proposal"]
assert not local["11478_top_reverse_negativeX_no_tip_or_upperAxle_Trial"] and not local["shallow_41677_tip_reverse_negativeX_TargetLow_NoAttachedAxle"]
assert flange not in local["3705_down_positiveY_on_left_stock_root"]
cubegap=min(bounds(T)[0][2] for T in (S[Vb],S[tip]))-(.5+28.*(math.cos(math.radians(1))+math.sin(math.radians(1))))
assert cubegap>0.
assert tip in local["upward_sleeve_first_held_tip_only_all_old_external_root_optional"]
print(json.dumps({
    "scope":"Original 74 with all axes left intact; new left X-outboard OEM true root, staggered thin-stock crossed chain, frozen local tip carried as a geometric control, no complete build.",
    "allowedSteelOrReplacementParts":False,"physicalAcceptance":False,"power":False,"allOriginalAxlesStillPresent":True,
    "inputHypothesisTrialNotBOM":{k:{**N[k],"nativeExtentXYZ_mm":ext(S[k])} for k in left_mount|proposal},
    "analyticContinuousRejectionElbow":{
      "withinAlignedPhaseRequiredByEachHole_deg_strict":excluded,
      "minAbsXZ_forEitherOutOfWindowProbe_mm":list(map(rounded,lower_xy)),
      "maxDiagonalBoreInBothCoords_mm":1.,"outerRingRadius_mm":3.6,
      "nativeShaftFaceRays_mm":rays_shaft,"shaftLocalProbeSigned_mm":[[2.25,-.7],[2.25,.7]],
      "phaseMismatchPer90_deg":abs(phase["elbow-between-diagonals"]["phaseDifferencePeriod90Deg"]),
      "minimumNecessaryGapBetween10DegreeWindows_deg":rounded(abs(phase["elbow-between-diagonals"]["phaseDifferencePeriod90Deg"])-2*excluded),
      "samePrismMaskReferenceNormalizedRawSha256":hashlib.sha256("\n".join(G.ac.RAW[primitive]).encode()).hexdigest()},
    "DclosedUpperTwoShapesPositiveZBoundingPlaneSeparation_mm":rounded(cubegap),
    "oldSideBoreNativeAxisRays":{SILL:rBore,flange:nBore,flange+"#Y":YBore},
    "lowerPlan2dXZ":{"root":p0.tolist(),"outerElbow":p1.round(8).tolist(),"outerRise":p2.round(8).tolist(),"tipOuterBore":p3.tolist(),
        "nativeSpans_mm":[24.,8.,32.],"rootFirstLinkYaw_deg":rounded(th1),"secondLinkYaw_deg":rounded(th2)},
    "nativeKeyPhaseTests_notPoweredRotation":phase,"straightSampledAssemblyAndFaultTracks":local,"staticHardPairSamples":hardNoFit,
    "nominalClosedDcube27Samples":cube,
    "decision":"Reject physical keyed elbow on nominal rigid OEM stock; changing phase cannot turn the exact chosen two plan segments into a keyed physical joint. Using round freely pivoting replacements would require new independent pose restraint and is not this topology. Bare working tip can still block local sleeve when externally held, not proof of independent fail-safe hold or reversible assembly. No whole rotation or operating release claimed.",
},sort_keys=True,indent=2))
