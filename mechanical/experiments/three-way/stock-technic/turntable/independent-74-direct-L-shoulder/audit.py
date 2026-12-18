#!/usr/bin/env python3
"""Same 74: one OEM bent shoulder from a true co-rotating outer root around the cube corner; no hardware."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorCrossRoot"):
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
G.ac.RAW["11478.dat"]=["0 FILE 11478.dat",*part.decode().splitlines()]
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

def y(n0,n1,n):return np.linspace(n0,n1,n)[:,None]*E

def bnd_axis_profiles():
    offsets=[(.081,.123),(-.127,.091),(.213,.371)]; wall=[(math.cos(a)*2.85,math.sin(a)*2.85) for a in (.25,1.1,2.,3.,4.1,5.1,6.)]
    crosses=[(1.6,.3),(1.5,1.5),(2.5,.12),(.51,2.7)]
    return {k:{"nativeExtentXYZmm":ext(V),"threeCoreLinesAlongY":[ray_axis(V,(8.+a,32.+b),1) for a,b in offsets],
        "radialControlsAlongY":[ray_axis(V,(8.+a,32.+b),1) for a,b in [*wall,*crosses]]} for k,V in {
            PAD:R[PAD],TGT:moving,AX:R[AX],L:S[L],SPINE:R[SPINE]}.items()}

OLD_EYE='DK-cup-outboard-original-6536-1-1'; SILL='DK-rotor-true-X-axis-sill-1'; OLD_PIN='DK-rotor-true-X-3-stack-capture-1-1'
X=np.array([1.,0.,0.]); pinAxis=np.array([32.,-56.,0.]); newEye=np.array([40.,-56.,8.]); newShaft=np.array([40.,-44.,8.]);
newPort=put('new-6536-true-X-in-Y-out',6536,newEye,q.N[OLD_EYE]['quaternion'])
newPin=put('new-6558-transverse-bridge',6558,pinAxis,q.N[OLD_PIN]['quaternion'])
newKey=put('new-3705-Y-key-unretained',3705,newShaft,r74['Z_stockAlternatives'][AX]['quaternion'])
A,P,K=(S[k] for k in (newPort,newPin,newKey))
assert np.max(abs(K-(R[AX]+newShaft-np.array(r74["Z_stockAlternatives"][AX]["position"]))))<1e-8
V=F|R|ROOT|{L:S[L],U:PARKED_EXTENDED_SHOE}

prior=json.loads(read(a.priorCrossRoot,'74f2245b699998b2e86922bb8361c6ca4f518536c26c8f9349a33b9212aecc8b'))
assert all(N[k]==prior['physicalNewStockNodesAsTrials'][k] for k in (newPort,newPin,newKey))
# Only one layout. (Local raw 0,0,80 and 40,0,80 LDU are the corner and distal hole.)
# Upright world coords use 0.4 mm/LDU and CV (x,-y,-z). Rotate the original around-corner basis 20 deg to skirt the ideal box.
loc=np.array([40.,-32.,8.]);Q=Rotation.from_euler('y',160.,degrees=True)
arm=put('32526-one-piece-bent-stop-trial',32526,loc,Q.as_quat().tolist());H=S[arm]
ports={name:(loc+Q.apply(v)).tolist() for name,v in [('outerSourcePivot_circular',[0.,0.,0.]),('elbow_circular',[0.,0.,-32.]),('tip_circular',[16.,0.,-32.])]}

def line(T,p):
    Y=np.asarray(p)[[0,2]]
    return {"center3":[ray_axis(T,Y+[a,b],1) for a,b in ((.081,.123),(-.127,.091),(.213,.371))],
     "nearWall4":[ray_axis(T,Y+[a,b],1) for a,b in ((2.85,.20),(2.5,.1),(1.5,1.5),(1.6,.30))]}

def lin(u,x0,x1,n):return np.linspace(x0,x1,n)[:,None]*u
actual=V|{newPort:A,newPin:P,newKey:K}
check={
 "truthFirstAxisUpwardsAssemblyNoShoulder":hits(K,lin(E,32.,0.,161),V|{newPort:A,newPin:P},False),
 "LShoulderStatic_realRotorAllParts":hits(H,[[0.,0.,0.]],actual,False),
 "LShoulderApproachFromAbove161samples":hits(H,lin(E,32.,0.,161),actual,True),
 "noOuterAxle_rejectStrictlyAtAnOriginalAxisRegardlessOfOuterFit":hits(H,lin(E,32.,0.,161),{k:T for k,T in actual.items() if k!=newKey},True),
 "LShoulderBackUp32_ReverseAccess":hits(H,lin(E,0.,32.,161),actual,True),
 "LShoulderDownHold_ifKeepsOnlyOriginalRoot":hits(H,lin(E,0.,-4.,81),actual,True),
 "onlySelected+ZLowSleeveMovedUpTowardFixedArm":hits(moving,lin(E,0.,4.,81),{arm:H},True),
 "shaftUpWhileArmHeldFixedNoPositiveEnd":hits(K,lin(E,0.,40.,201),{k:T for k,T in actual.items() if k!=newKey}|{arm:H},True),
 "shaftDownWhileArmHeldFixedNoPositiveEnd":hits(K,lin(E,0.,-40.,201),{k:T for k,T in actual.items() if k!=newKey}|{arm:H},True),
 "bothShoulderAndVerticalAxleHaveCommonUpEscape_checkShoulderVsStationaryOldParts":hits(H,lin(E,0.,24.,121),{k:T for k,T in actual.items() if k!=newKey},True),
 "bothShoulderAndVerticalAxleHaveCommonUpEscape_checkShaftVsStationaryOldParts":hits(K,lin(E,0.,24.,121),{k:T for k,T in actual.items() if k!=newKey},True),
 "old4mmLiftPlateOnlyMovedVsNewShoulder":hits(S[L],lin(E,0.,4.,81),{arm:H},False),
}
# Only one closed layout: examine small angular loss of phase of the held circular interface, not redesigns.
rotFault={}
for sg in (-1,1):
    table={}
    for i,t in enumerate(np.linspace(0.,sg*8.,161)):
        M=Rotation.from_euler('y',t,degrees=True).as_matrix().T;HT=(H-loc)@M+loc
        for k,TT in actual.items():
            if k not in table and (p:=xcross(HT,TT)) is not None:table[k]={'i':i,'deg':rounded(t),'XYZ_mm':p}
    rotFault[str(sg)]=table
case={}
for x,z,b in itertools.product((-.5,0.,.5),(-.5,0.,.5),(-1.,0.,1.)):
    k=','.join(str(t) for t in (x,z,b));case[k]=inside(H,x,z,b,0.)
vertFilled={}
for j,y in enumerate(np.linspace(0.,32.,161)):
    w=inside(H+y*E,0.,0.,0.,0.)
    if w is not None:vertFilled={'sample':j,'armYoffset_mm':rounded(y),'XYZ_mm':w};break

rmax=lambda T:float(np.linalg.norm(T[:,:,[0,2]],axis=2).max())
expected={
 "fullYawSeparationYFromOriginalOnly21Fixed_mm":rounded(bounds(H)[0][1]-max(bounds(T)[1][1] for T in F.values())),
 "nativeArmHorizontalRadius_mm":rounded(rmax(H)),"priorLowerPadSweepingRadius_mm":rounded(rmax(S[L])),
 "nearYBraceMinMax_mm":[b[1] for b in ext(H)],
 "longAxleIsNotPositivelyCaptured":True,
 "oldKeysOutsideCubeAndArmHaveSeparateTruth":[k for k in R if k.startswith('X-long-key-3705') or k.startswith('Z/actual4L/')],
}
assert not check['truthFirstAxisUpwardsAssemblyNoShoulder'] and not check['old4mmLiftPlateOnlyMovedVsNewShoulder']
assert check['onlySelected+ZLowSleeveMovedUpTowardFixedArm'][arm]['deltaXYZmm'][1]==.05
assert check['LShoulderApproachFromAbove161samples'][newKey]['deltaXYZmm'][1]==7.
assert 'X-long-key-3705/1/16' in check['noOuterAxle_rejectStrictlyAtAnOriginalAxisRegardlessOfOuterFit']
assert case['0.5,0.5,1.0'] is not None and case['0.0,0.0,0.0'] is None
assert 'Z/actual4L/1' in rotFault['-1']
print(json.dumps({"scope":"Single OEM 32526 mounted only as geometric candidate upon the previously checked ordinary exterior Y key. No cut or new motor. No command, controller, posed forces, test hardware, or inference that a circular port locks the arm.","physicalAcceptance":False,"motorOrPoweredRelease":False,
  "trialNode":N[arm],"trialPartBoundsMm":ext(H),"realCircularPortAxesAndNativeRays":{k:{"XYZ_mm":p,**line(H,p)} for k,p in ports.items()},
  "onePieceAndTrueOriginalShaftStageVsStock":check,"clockwiseAndCounterclockwiseLooseRoundPortPerturbations":rotFault,
  "ideal56DBoxRelativeStaticPositions_CheckedWithoutUsingTheCubeAsAStop":case,"ideal56WithArmLiftingOffKey_EarlierContact":vertFilled,
  "continuousBoundsOnlyForOriginalFixed21_andConditionalUnactuatedRotor":expected,
  "minimumSafeReleaseGate_NotAFinishedDesign":["A rotor-carried separate hard attachment must hold the arm against upward escape independently of the old vertical guide/actuation.","A captive shaft or a separately locked actuator is not a sleeve-low witness. The affected sleeve must physically stay in the low envelope even if both actuators disengage.","For the load/unload and whole-cube phases that require this sleeve held low, B must stay inhibited through absent or unretained guard. Layer turning is a distinct custody phase requiring its own positive guards. Release needs independent cube support, true confirmed stationary rotor and a real exit track. Collision with the cube is not a stop.","No inference from matching software phase, camera pattern, keys rubbing, or unknown material tolerances."],
  "disposition":"One around-corner placement only; do not call it working hardware. If this same part cannot close the clearances or itself rises, move the architecture to actual independent stops rather than adding copies."},sort_keys=True,indent=2))
