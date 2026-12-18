#!/usr/bin/env python3
"""Z48 split saddle with real rear-low leg stop: test both saddled ±Z windows and service first."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorRound","priorPortal","priorSeparate","priorSaddle","priorLong"):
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
cp={}
for x,k in bes.items():
    cp[f"saddle-old-upper-rail-true-Z/{x}"]=rays(S[high[-112]],[float(x),-112.,36.],2)
    cp[f"new-15100-perpendicular-Y/{x}"]=rays(S[k],[float(x),-112.,28.],1)
    cp[f"new-L-corner-mount-Y/{x}"]=rays(S[tier],[float(x),-104.,28.],1)
for z in (12,20):
    cp[f"lower-carrier-Y/{z}"]=rays(S[tier],[-40.,-104.,float(z)],1)
    cp[f"stop-L-two-Y/{z}"]=rays(S[tip],[-40.,-96.,float(z)],1)
assert len(cp)==10 and all(all(not a for a in r[:3]) and r[3] for r in cp.values())
# Keep part-face move and interface included, even if the nominal result
# includes press-fit overlap at the matched circular pin (explicit).
same_mates={**mates,**{k:{high[-112]} for k in bes.values()},
     **{pinlo[x]:{bes[x],tier} for x in bes},**{pinhi[z]:{tier,tip} for z in pinhi}}
def batch(moving0,old0,deltas):return {k:h for k,T in moving0.items() if (h:=hits(T,deltas,old0,False))}
def stat(M,Obs):return batch(M,Obs,[[0.,0.,0.]])
def outside_only(k,h):return {n:a for n,a in h.items() if n not in same_mates.get(k,set()) and k not in same_mates.get(n,set())}
BASE=portal; combo=saddle|keep
statAll={k:hits(T,[[0.,0.,0.]],BASE|{n:TT for n,TT in combo.items() if n!=k},False) for k,T in combo.items()}
foreign0={k:hh for k,h in statAll.items() if (hh:=outside_only(k,h))}
# U plus the fully built extension can be separately introduced. During
# keeper maintenance only its own two Z pins are out, original remains.
obs0=BASE; U0={k:T for k,T in combo.items() if k not in {*down.values(),under}}
part_seq={}
for x,k in bes.items():
    part_seq[k]=hits(S[k],sweep(Z,-24.,0.,121),BASE|saddle,False)
part_seq[tier]=hits(S[tier],sweep(E,16.,0.,81),BASE|saddle|{k:S[k] for k in bes.values()},False)
part_seq[tip]=hits(S[tip],sweep(E,16.,0.,81),BASE|saddle|{k:S[k] for k in (*bes.values(),tier,*pinlo.values())},False)
for x,k in pinlo.items():
    part_seq[k]=hits(S[k],sweep(E,16.,0.,81),BASE|saddle|{j:S[j] for j in (*bes.values(),tier)},False)
for z,k in pinhi.items():
    part_seq[k]=hits(S[k],sweep(E,16.,0.,81),BASE|saddle|{j:S[j] for j in (*bes.values(),tier,tip,*pinlo.values())},False)
assemble={
 "prebuilt_upper_and_new_keeper_from_above":batch(U0,obs0,sweep(E,24.,0.,121)),
 "prebuilt_upper_and_new_keeper_reverse_up":batch(U0,obs0,sweep(E,0.,24.,121)),
 "lower_keeper_from_below_after_upper_side_seated":hits(S[under],sweep(E,-24.,0.,121),BASE|U0,False),
 "lower_keeper_down_after_own_two_pins_removed":hits(S[under],sweep(E,0.,-24.,121),BASE|U0,False),
 "insert_lower_keeper_original_pins":{k:hits(S[k],sweep(Z,-24.,0.,121),BASE|U0|{under:S[under]},False) for k in down.values()},
 "withdraw_lower_keeper_original_pins":{k:hits(S[k],sweep(Z,0.,-24.,121),BASE|U0|{under:S[under]},False) for k in down.values()},
}
# Test the new true face individually and then full group for both signs.
direct=hits(S[tip],sweep(Z,0.,11.6,233),{OLD:F[OLD]},True)
both={}
nearest={}
for sgn in (-1.,1.):
    rr=batch(combo,BASE,sweep(Z,0.,12.*sgn,241))
    both[str(sgn)]=rr
    flat=[(abs(m0["deltaXYZmm"][2]),k,n,m0) for k,p0x in rr.items() for n,m0 in p0x.items()]
    if flat:
        g=min(a[0] for a in flat)
        nearest[str(sgn)]={k:dict(old=n,**h) for v,k,n,h in flat if abs(v-g)<1.e-9}
# At either extreme give raw X wall overlap with REAL old and extension
# z-range, only a geometric bearing strip; no CMM/pressure rating or
# critical one-pin-held operation assumed.
def zzOverlap(A,B,d):
   a,b=bounds(A);q0,q1=bounds(B)
   return min(b[2]+d,q1[2])-max(a[2]+d,q0[2])
limits={}
for label,nn in nearest.items():
    d=next(iter(nn.values()))["deltaXYZmm"][2]
    face=abs(d)
    prev=d-math.copysign(.05,d)
    limits[label]={
        "priorNonStrictSampleAngleIndependent_mm":rounded(prev),
        "firstStrictFullSetTravelZ_mm":rounded(d),
        "remainingOldBodyZoverlapAtConservativeFirstStrict_mm":rounded(zzOverlap(S[C[-32]],F[FLOOR],d)),
        "remainingExtensionZoverlapAtConservativeFirstStrict_mm":rounded(zzOverlap(S[C[-56]],S[B],d)),
        "noNewHardRootWasAsserted":True,
    }
Llo, Lhi=bounds(S[L]); yl=min(bounds(T)[0][1] for T in (R|assembly|{L:S[L],L+"+4":S[L]+4.*E}).values())
gaps={k:rounded(yl-bounds(T)[1][1]) for k,T in keep.items()}
assert min(gaps.values())>0.
noLower=hits(S[L],sweep(E,0.,4.,81),keep,False)
assert not foreign0 and not noLower and min(gaps.values())==24.0
assert direct[OLD]["deltaXYZmm"][2]==4.85
assert limits["1.0"]["firstStrictFullSetTravelZ_mm"]==4.85 and limits["-1.0"]["firstStrictFullSetTravelZ_mm"]==-4.45
assert limits["1.0"]["remainingOldBodyZoverlapAtConservativeFirstStrict_mm"]==6.75
assert limits["-1.0"]["remainingExtensionZoverlapAtConservativeFirstStrict_mm"]==7.15
assert all(not assemble[k] for k in (
 "prebuilt_upper_and_new_keeper_from_above","prebuilt_upper_and_new_keeper_reverse_up",
 "lower_keeper_from_below_after_upper_side_seated","lower_keeper_down_after_own_two_pins_removed"))
assert all(not outside_only(k,h) for k,h in part_seq.items())
assert all(not outside_only(k,h) for mode in ("insert_lower_keeper_original_pins","withdraw_lower_keeper_original_pins")
           for k,h in assemble[mode].items())
print(json.dumps({
   "scope":"One new OEM leg-return stop independent of outer frame for +Z. No clamp nose, no drive, no changed Z48 base nor original 74. Static movement on frozen split saddle, not a successful fit assertion.",
   "leftOldLegNativeSource":q.N[OLD],"seedPreservedSaddle_and_Z48_TRIANGLE":True,
   "longLKnownCheekCollisionSeparatelySigned":control["foreignNominalNotIntendedConnections"],
   "noFirstLongBracketOrBlockedPartRemains":True,
   "keeperPartsTrialNotBOM":{k:{**N[k],"nativeAABBmm":ext(T)} for k,T in keep.items()},
   "actualTenBoresMatching":cp,"foreignNominalNotIntendedConnections":foreign0,
   "nominalPressFitsAndOther":statAll,"physicalPartwiseInsertSamples":part_seq,
   "assembledServiceCheckBothDirections":assemble,
   "firstIsolatedPlusZHardFaceIntoFixedLeg":direct,"actualHardFirstBySign":nearest,
   "fullPlusMinusZShiftForeignWitness":both,"conservativeOverlapRemainingBeforeEitherOpen":limits,
   "keepUpperSaddlePartsOld4mmLowerPickup":noLower,"newKeeperContinuousRigidYawYBound_mm":gaps,
   "physicalAcceptance":False,"operated":False,
},sort_keys=True,indent=2))
