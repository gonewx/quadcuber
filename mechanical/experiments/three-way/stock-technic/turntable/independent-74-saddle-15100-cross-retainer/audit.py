#!/usr/bin/env python3
"""Z48 short old-leg stop: a stock C-hook/pad retainer around both 15100 D sockets (rigid only)."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorRound","priorPortal","priorSeparate","priorSaddle","priorLong","priorShort"):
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
rsep=json.loads(read(a.priorSeparate,"8595ee01765c82d1774873b74f5f611eaf35b73a8a393432d57c46810edf5a16"))
assert set(new)==set(rsep['frame14OEMTrialNotBOM'])
assert all({**N[k],"realExtentXYZmm":ext(T)}==rsep['frame14OEMTrialNotBOM'][k] for k,T in new.items())
qW=Rotation.from_euler("x",90.,degrees=True)
qL=Rotation.from_matrix(np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]]))
C={x:stk(f"32524/pressure-cheek/{x}",32524,[float(x),-120.,28.],qW) for x in (-56,-32)}
high={y:stk(f"32524/upper-cross-redundant/{y}",32524,[-40.,float(y),36.],qL) for y in (-120,-112)}
under=stk("32524/independently-removable-lower-keeper",32524,[-40.,-144.,20.],qL)
pin_Z=Rotation.from_euler("y",-90.,degrees=True)
couple={(x,y):stk(f"2780/upper-two-point-each/{x}/{y}",2780,[float(x),float(y),32.],pin_Z) for x in C for y in high}
down={x:stk(f"2780/lower-keeper-Z-axis/{x}",2780,[float(x),-144.,24.],pin_Z) for x in C}
saddle={k:S[k] for k in (*C.values(),*high.values(),under,*couple.values(),*down.values())}
assert len(saddle)==11
portal=F|R|assembly|ROOT|{L:S[L],L+"+4":S[L]+4.*E}|new
mates={k:{C[x],high[y]} for (x,y),k in couple.items()}|{k:{C[x],under} for x,k in down.items()}
pro={}
for x,k in C.items():
    for y in (-120.,-112.,-144.):
        zs=36. if y>-144. else 20.
        pro[k+str(y)]=rays(S[k],[float(x),y,28.],2)
        other=high[int(y)] if y>-144. else under
        pro[other+str(x)]=rays(S[other],[float(x),y,zs],2)
assert len(pro)==12 and all(all(not cc for cc in aa[:3]) and aa[3] for aa in pro.values())
def batch(moving0,old0,deltas):
    return {k:h for k,T in moving0.items() if (h:=hits(T,deltas,old0,False))}
def stat(M,Obs):return batch(M,Obs,[[0.,0.,0.]])
old_sad=json.loads(read(a.priorSaddle,"b3e12b4703a24d3df20e40334dd08d69b682110b1d14a24f288150456cfbdfd0"))
assert set(saddle)==set(old_sad["stockSaddleNotBOM"])
assert all({**N[k],"physicalExtentXYZmm":ext(T)}==old_sad["stockSaddleNotBOM"][k] for k,T in saddle.items())
OLD="DK-independent-9L-outer-bearing-leg--1-1"
control=json.loads(read(a.priorLong,"4b96bef2c598200ee5f856a8831c0789809d65c0d1f285693173eed746ba76a5"))
assert "32524/pressure-cheek/-56" in control["foreignNominalNotIntendedConnections"]
# Two REAL vacant Z holes on the upper original saddle rail (not its
# x=-56/-32 feet). Each original adapter offsets its perpendicular Y
# output stage to Z28 and does not touch the original fixed leg at home.
bes={x:stk(f"15100/antiwalk-two-real-Z-root-eyes/{x}",15100,[float(x),-112.,28.],YAW(-90.)) for x in (-48,-40)}
tier=stk("32140/short-L-offset-two-root-eyes",32140,[-40.,-104.,4.],YAW(180.))
tip=stk("32140/true-fixed-leg-touch-halfspace",32140,[-40.,-96.,28.])
pinlo={x:stk(f"2780/staggered-Y-root/{x}",2780,[float(x),-108.,28.],Iy) for x in bes}
pinhi={z:stk(f"2780/two-tip-root-Y/{z}",2780,[-40.,-100.,float(z)],Iy) for z in (12,20)}
keep={k:S[k] for k in (*bes.values(),tier,tip,*pinlo.values(),*pinhi.values())}
assert len(keep)==8
rshort=json.loads(read(a.priorShort,"aadbc8838ac296f4ffed8f42d9d8033d6c7ec23a86f2db58897b1a6f2a2c7b75"))
assert set(keep)==set(rshort["keeperPartsTrialNotBOM"])
assert all({**N[k],"nativeAABBmm":ext(T)}==rshort["keeperPartsTrialNotBOM"][k] for k,T in keep.items())
# There is ONE new C-shaped path: outer true 32140 hooks behind the back
# face of the original saddle cross-rail, 14720 spans x, second true 32140
# hits the two noses from the front. No shaft tension taken on trust.
QX=Rotation.from_euler("x",180.,degrees=True)
hook=stk("32140/outer-compression-hook",32140,[-72.,-112.,20.],QX)
traverse=stk("14720/rigid-native-transverse-H",14720,[-56.,-120.,20.],YAW(90.))
pad=stk("32140/opposed-two-nose-compression-pad",32140,[-40.,-112.,-4.],YAW(180.))
crossKey=stk("32062/actual-short-joint-key-not-retained",32062,[-72.,-116.,20.],Iy)
hookPin=stk("2780/second-independent-Y-hole-outerHook",2780,[-72.,-116.,28.],Iy)
padP={z:stk(f"2780/two-Y-supports-pad/{z}",2780,[-40.,-116.,float(z)],Iy) for z in (12,20)}
group={k:S[k] for k in (hook,traverse,pad,crossKey,hookPin,*padP.values())}
assembly19=saddle|keep
base=portal|assembly19
origStop=high[-112]; rootNoses={k:S[k] for k in bes.values()}
contacts={
 "outerRootKey_32140":(S[hook],[-72.,-112.,20.]),
 "outerRootKey_14720":(S[traverse],[-72.,-120.,20.]),
 "outerSecondKey_32140":(S[hook],[-72.,-112.,28.]),
 "outerSecondKey_14720":(S[traverse],[-72.,-120.,28.]),
 "innerFirstHole_32140":(S[pad],[-40.,-112.,12.]),
 "innerFirstHole_14720":(S[traverse],[-40.,-120.,12.]),
 "innerSecondHole_32140":(S[pad],[-40.,-112.,20.]),
 "innerSecondHole_14720":(S[traverse],[-40.,-120.,20.]),
}
rays3={k:rays(T,p,1) for k,(T,p) in contacts.items()}
sideT,sideP=contacts['outerRootKey_32140']
actualKeyedWall=ray_axis(sideT,(sideP[0]+3.,sideP[2]+.11),1)
assert actualKeyedWall==[-116.,-108.]
assert len(group)==7 and all(all(not t for t in v[:3]) and (v[3] or n=='outerRootKey_32140') for n,v in rays3.items())
mate={crossKey:{hook,traverse},hookPin:{hook,traverse},**{k:{pad,traverse} for k in padP.values()}}
def batch(moving,others,deltas):return {k:h for k,T in moving.items() if (h:=hits(T,deltas,others,False))}
def stat(a,b):return batch(a,b,[[0.,0.,0.]])
nominal={k:hits(T,[[0.,0.,0.]],base|{n:M for n,M in group.items() if n!=k},False) for k,T in group.items()}
def other(k,h):return {n:v for n,v in h.items() if k not in mate.get(n,set()) and n not in mate.get(k,set())}
foreign0={k:q for k,h in nominal.items() if (q:=other(k,h))}
step={
 "seven_piece_preassembly_eight_mm_from_below":batch(group,base,sweep(E,-8.,0.,81)),
 "same_preassembly_return_eight_mm_that_signed_maintenance_path":batch(group,base,sweep(E,0.,-8.,81)),
 "whole_saddle_U_from_above_WITH_loose_harness_conditionally_preassembled":batch(
     {k:T for k,T in (assembly19|group).items() if k not in set(down.values())|{under}},portal,sweep(E,24.,0.,121)),
}
noseHits={k:hits(T,sweep(Z,0.,-2.,81),{pad:S[pad]},True) for k,T in rootNoses.items()}
hookHit=hits(S[hook],sweep(Z,0.,-2.,81),{origStop:S[origStop]},True)
# The retainer may itself move in the negative Z direction until its
# hook engages. Compare a single common pull with each individual eye.
cut=[]
for displacement in np.linspace(0.,2.4,97):
    movement=.4/(.8+.4)*displacement
    H=S[hook]-movement*Z; P=S[pad]-movement*Z
    h=xcross(H,S[origStop])
    ps={k:z for k,T in rootNoses.items() if (z:=xcross(T-displacement*Z,P)) is not None}
    if h or ps:cut.append(dict(noseWithdrawalZ_mm=rounded(displacement),newCageTravelZ_mm=rounded(movement),padFaces=ps,compressionBehindOldSaddleTransverseRail=h))
# Starting in the geometrically stopped +Z station the fixed OLD leg
# reacts -Z on the authentic 32140. Both adapters would see extraction
# if their shared tip force were distributed at all. This is force
# direction, not assumed equality, material strength or validation.
zlimit=4.85
oldPoint=np.asarray(rshort["actualHardFirstBySign"]["1.0"][tip]["strictPointXYZmm"])
# Directional station comparison: keep the saddle coordinate and remove
# the new retainer as a digital fault, not a physical instruction.
caseRemove={}
for k,T in rootNoses.items():
  targetR=N[k]['position']
  # In this projection model, the 15100 male extends Z+4 -> +12
  # into the Z32..40 beam, so nominal gross overlap is exactly 8.
  assert abs(targetR[2]-28.)<1.e-8
  caseRemove[k]=dict(originalEntryDirection="+Z",oldLegReactionDirection="-Z",
                     originalRoundBoreGrossNominalAxialOverlap_mm=8.,
                     zeroOverlapAtWithdraw_mm=8.,fixedEndpointFromShortCase_mm=oldPoint.tolist())
# Evidence for weak opposite DOF. Move 7-piece retainer down or up; is
# either path absolutely constrained by an actual part other than fit?
vertical={}
for sgn in (-1,1):
   vertical[str(sgn)]=batch(group,base,sweep(E,0.,12.*sgn,121))
# At exact -8.05Y the pad AND rear hook are below the named inputs. The
# new group did not need to penetrate the floor (which first meets at 8.5).
# This is single-DOF geometry, not a predicted event frequency or force.
drop=8.05
dropped={k:T-drop*E for k,T in group.items()}
escapeY={
  "withdrawalY_mm":drop,
  "translatingNativeAssembly161plusEndpointForeignPairs":batch(group,base,sweep(E,0.,-drop,162)),
  "positiveYSignedGapToBothAdapterNosesAfterDrop_mm":{k:rounded(bounds(T)[0][1]-bounds(dropped[pad])[1][1]) for k,T in rootNoses.items()},
  "positiveYSignedGapBetweenDroppedRearHookAndSaddleRail_mm":rounded(bounds(S[origStop])[0][1]-bounds(dropped[hook])[1][1]),
  "stopNeverRetestedAsReleasedHardware":True,
}
assert not escapeY["translatingNativeAssembly161plusEndpointForeignPairs"]
assert min(escapeY["positiveYSignedGapToBothAdapterNosesAfterDrop_mm"].values())==.05
assert escapeY["positiveYSignedGapBetweenDroppedRearHookAndSaddleRail_mm"]==.45
# Other direction, adapters (whole short bracket) push further into their
# circular mounting bores. Compare true named body contact and explicitly
# distinguish any unrelated old leg wall. Does NOT infer axial removal.
incoming=batch(keep,saddle|group|portal,sweep(Z,0.,2.,81))
minY=min(bounds(T)[0][1] for T in (R|assembly|{L:S[L],L+"+4":S[L]+4.*E}).values())
Yall={k:rounded(minY-bounds(T)[1][1]) for k,T in group.items()}
assert min(Yall.values())==40.
assert not foreign0 and not any(step.values())
assert all(h[pad]["deltaXYZmm"][2]==-.825 for h in noseHits.values())
assert hookHit[origStop]["deltaXYZmm"][2]==-.425
assert cut[0]["noseWithdrawalZ_mm"]==1.225 and len(cut[0]["padFaces"])==2 and cut[0]["compressionBehindOldSaddleTransverseRail"]
print(json.dumps({
 "scope":"Z48 + same short-32140 + original leg, OEM passive retaining C path (one topology). Not a stop nose or qualified device. No power, no actual use.",
 "fixedLegNormalizedPositiveZReactionActingOnAdapterPair":"-Z, same axis as pullout; no load division assumed",
 "oldLegProven4p85mmGeometryAndAdapterLoadAxis":caseRemove,
 "newStockRetainerNotBOM":{k:{**N[k],"nativeExtentXYZmm":ext(T)} for k,T in group.items()},
 "originalRetainerEightVerifiedJointProfiles":rays3,"keyedHalfOfOuterFirstHeldJointAlternateWallRayY_mm":actualKeyedWall,
 "foreignNominalMeshesNotOrdinaryMating":foreign0,"inclSameMatingAllNominal":nominal,
 "replayInstallAndSignedRemovalPath":step,"heldPadBothNosesFromSameLegForceDirection":noseHits,
 "heldHookCompressedOntoRealOriginalSaddleBeam":hookHit,"coupledTripletExactSmallStepFirstEvents":cut[:5],
 "retainerCanLeaveDownOrUp_native121Samples":vertical,"actualWeakYUnlockBeforeLowerFloorStopsIt":escapeY,
 "oppositeSignedAdapterPushIntoItsOwnHolesAndForeignComparison":incoming,
 "entireOldRoundAndPickup4ClearAllYawViaYGap_mm":Yall,
 "old4mmPickupForeign":hits(S[L],sweep(E,0.,4.,81),group,False),
 "physicalAcceptance":False,"activated":False,
},sort_keys=True,indent=2))
