#!/usr/bin/env python3
"""Independently grounded second stop for the locked-snapshot left round branch; fail-first rigid CAD."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorRound"):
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
LEG="DK-independent-9L-outer-bearing-leg--1-1"
leg=stk("left-second-40490-fixed-mast",40490,[-40.,-64.,16.],Rotation.from_quat(q.N[LEG]["quaternion"]))
foot={yy:stk(f"2780/independent-old-fixed-leg/{yy}",2780,[-36.,yy,16.]) for yy in (-96.,-88.)}
cross=stk("15100/elevated-real-X-hole",15100,[-48.,-32.,16.])
# OEM layout for the outer / above rotor routing, separate from load proof.
b1=stk("32316/Z-outrigger",32316,[-48.,-24.,32.])
b2=stk("32524/X-outrigger",32524,[-24.,-16.,48.],YAW(90.))
p1s=stk("3673/fixed-elbow-Y",3673,[-48.,-28.,16.],Iy)
p2s=stk("3673/fixed-long-outrigger-Y",3673,[-48.,-20.,48.],Iy)
# Stock wheel-rim edge for geometric stop experiment. No freely drawn dowel.
end=stk("42610/secondary-positive-Z-face",42610,[0.,-32.,48.],Rotation.from_euler("x",90.,degrees=True))
el=stk("3705/end-downward-removable-from-far-side",3705,[0.,-26.,48.],Iy)
trial={k:S[k] for k in [leg,*foot.values(),cross,b1,b2,p1s,p2s,end,el]}
assert abs(np.linalg.norm(np.asarray([0.,48.])-p2)-math.hypot(35.8,9.9))<1.e-9
profiles={}
for y in (-96.,-88.):
    xyz=np.asarray([-36,y,16.])
    profiles[f"old_original_40490_{y:g}"]=rays(F[LEG],xyz,0)
    profiles[f"new_40490_adjacent_{y:g}"]=rays(S[leg],xyz,0)
assert all(all(not q0 for q0 in r0[:3]) and r0[3] for r0 in profiles.values())
assert set(foot.values())|{LEG} != set(assembly)
front={k:T for k,T in ORIG.items() if k!=L}
top=links[-1]; upper=S[top]; o2=vec(p2,-36.)
room={}
for k in (leg,cross,b1,b2,end,el):
    room[k]=dict(bounds_mm=ext(S[k]),idealSquareHome=inside(S[k],0,0),wholeIdeal56_firstSampleXYZ=None)
    for ag in np.arange(0,46.,.25):
        point=inside(S[k],0,0,float(ag))
        if point is not None:
            room[k]["wholeIdeal56_firstSampleXYZ"]={"yawDeg":rounded(ag),"pointXYZ_mm":point}
            break
vols={k:hits(T,[[0.,0.,0.]],ORIG|assembly|{label:U for label,U in trial.items() if label!=k},False) for k,T in trial.items()}
appr={
 "new_mast_side_from_minusX_prior_new_foot_pins_Original74StillAtHome":hits(S[leg],sweep(X,-24.,0.,121),ORIG|assembly,False),
 "new_mast_side_from_negativeX_original_fixed_bed_only_control":hits(S[leg],sweep(X,-24.,0.,121),F,False),
 "new_mast_down_from_above_prior_new_foot_pins":hits(S[leg],sweep(E,32.,0.,161),ORIG|assembly,False),
}
park={k:T for k,T in trial.items() if k not in (end,el)}
withdraw_end={}
for sgn in (-1.,1.):
    for k in (end,el):
        withdraw_end[f"{sgn:g}/{k}"]=hits(S[k],sweep(E,0,24.*sgn,121),ORIG|assembly|park,False)
# Side withdrawal can only be considered after completely removing the unretained
# OEM axle. The actual mast and both true left round parts remain present.
head_sides={}
for qname,Q in (("plusZ",Z),("minusZ",-Z),("plusX",X),("minusX",-X)):
    for ylift in (0.,4.):
        astatic=ORIG|assembly|park|{L:S[L]+ylift*E}
        head_sides[qname+"/lowerPlateAt"+str(ylift)]=hits(S[end],sweep(Q,0,24.,121),astatic,False)
# Whole R yaw availability with disconnected removable head. First offending
# samples are separate from stationary frame fit and may already be 0 degrees.
rot_centre=np.asarray([0.,0.,0.])
whole={}
for sgn in (-1,1):
  for j in range(73):
    angle=.25*j*sgn
    got={}
    for k,T in (R|assembly).items():
        p0x=xcross(turn(T,"y",rot_centre,angle),S[leg])
        if p0x is not None:got[k]=p0x
    if got:whole[str(sgn)]={"yawDeg":rounded(angle),"hitsMast":got};break
# Read a second control of just the original rotating 53, without proposing to
# remove the failed left side from the user's 74. This is not an alternate rig.
bare={}
for sgn in (-1,1):
  for j in range(181):
    angle=.25*j*sgn; got={}
    for k,T in R.items():
        w0=xcross(turn(T,"y",rot_centre,angle),S[leg])
        if w0 is not None:got[k]=w0
    if got:bare[str(sgn)]={"yawDeg":rounded(angle),"nativePoints":got};break
# Freeze the conditional planned stop face, its independent opposite
# direction and original-axis collision separately. Illusory candidate if
# mounting path fails; own serial-round yaw and failure remain unverified.
face={}
oldax=R[AX]
for sgn in (-1,1):
    label=str(sgn)
    for j in range(81):
        a0=sgn*j*.05
        B=turn(upper,"y",o2,a0)
        for name,M in {end:S[end],AX:oldax,"proposed-axle":S[el]}.items():
            p0x=xcross(B,M)
            if p0x is not None:
                face.setdefault(f"{label}/{name}",dict(angle_deg=rounded(a0),strictPointXYZ_mm=p0x))
lower=hits(S[L],sweep(E,0,4,81),trial,False)
assert not appr["new_mast_side_from_negativeX_original_fixed_bed_only_control"]
assert appr["new_mast_side_from_minusX_prior_new_foot_pins_Original74StillAtHome"]
assert whole and any(v["yawDeg"]==0. for v in whole.values())
assert f"-1/{end}" in face and f"1/{end}" not in face
assert "1/"+AX in face and not lower
print(json.dumps({
 "scope":"Strict copy of 74 left round snapshot plus trial second stop supported from original stationary 40490 through two true old X holes, NOT supported by the failed right rotor module. All original shafts stay. No hardware or remote.",
 "acceptance":False,"power":False,"trueFixedRootNativeRays":profiles,
 "secondStopNotBOM":{k:{**N[k],"extXYZmm":ext(T)} for k,T in trial.items()},
 "centreSpacingYawPivotToIndependentStop_mm":rounded(np.linalg.norm(np.asarray([0.,48.])-p2)),
 "initialAndSweptForeignAssembly":appr,"strictNominalEachPairIncludingPinFits":vols,
 "wholeYawAtStationWithHeadRemovedMastStillPresent":whole,
 "original53WithoutLeftRoundAssembly_CounterfactualMastYawControl181samplesEachSign":bare,"ideal56ForeignSquare":room,
 "headOriginalRoundBoreRaysY":rays(S[end],[0.,-32.,48.],1),
 "dismountBareStopTwoSigns_NoProvenRetainer":withdraw_end,
 "bareSideFastRemovalOnlyAfterAxleRemoved_noInterlock":head_sides,
 "unloadedStopFaceAngleFirstWitnessWhenHeldGeometrically":face,"notCoupledLowPickup4mmPlane":lower,
 "singleFault":"Entire old right module is absent in all trials. Proposed second stop still does not provide reserve: its mast cannot be fitted around the intact original rotor. On its own only the negative sign reaches the stop face; positive sign reaches original shaft and is not credited. Removing only the head cannot clear a blocking mast. No separate stop path if the new station or its single serial round support spins; rigid reaction chain not established.",
 "next":"Reject this specific root-side extension. For further design, freeze which original fixed holes are safely outside the rotor 74 plus left branch true envelope throughout the whole allowed phase and require no new assembly once B starts. Neither those holes nor active A release are inherited here.",
 },sort_keys=True,indent=2))
