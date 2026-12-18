#!/usr/bin/env python3
"""Same 74: side-exit bridge with original transverse keys, separate from the former vertical headed-axle attempts."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","part32062"):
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
G.ac.RAW["32062.dat"]=["0 FILE 32062.dat",*read(a.part32062,"5d5a970dccccabbd0a0e89e9519c69a51e6a8c75a35af1cfbf61f4fb46231da7").decode().splitlines()]
assert "32449.dat" in G.ac.RAW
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

def y(n0,n1,n):return np.linspace(n0,n1,n)[:,None]*E

def bnd_axis_profiles():
    offsets=[(.081,.123),(-.127,.091),(.213,.371)]; wall=[(math.cos(a)*2.85,math.sin(a)*2.85) for a in (.25,1.1,2.,3.,4.1,5.1,6.)]
    crosses=[(1.6,.3),(1.5,1.5),(2.5,.12),(.51,2.7)]
    return {k:{"nativeExtentXYZmm":ext(V),"threeCoreLinesAlongY":[ray_axis(V,(8.+a,32.+b),1) for a,b in offsets],
        "radialControlsAlongY":[ray_axis(V,(8.+a,32.+b),1) for a,b in [*wall,*crosses]]} for k,V in {
            PAD:R[PAD],TGT:moving,AX:R[AX],L:S[L],SPINE:R[SPINE]}.items()}

X=np.array([1.,0.,0.]);oldp=(40.,-56.,0.);newp=(8.,-48.,0.)
OLD_EYE='DK-cup-outboard-original-6536-1-1'; SILL='DK-rotor-true-X-axis-sill-1'; OLD_PIN='DK-rotor-true-X-3-stack-capture-1-1'; SP='Z-stock-11L-spine';
trueQ=Rotation.from_quat(q.N[OLD_EYE]['quaternion'])
cyc=Rotation.from_matrix(np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]]))
outerQ=Rotation.from_euler('x',-90.,degrees=True)
CO=put('external-6536-round-X-to-keyed-Z',6536,np.array(oldp)+outerQ.apply([0.,0.,8.]),(outerQ*trueQ).as_quat().tolist())
CI=put('inboard-6536-round-Y-to-keyed-Z',6536,np.array(newp)+cyc.apply([0.,0.,8.]),(cyc*trueQ).as_quat().tolist())
PX=put('external-6558-original-X-bridge',6558,[32.,-56.,0.],q.N[OLD_PIN]['quaternion'])
PY=put('inboard-2780-independent-Y-pin',2780,[8.,-52.,0.],D.rot('z',90.))
B4=put('short-32449-edgewise-axle-ends',32449,[28.,-48.,8.],cyc.as_quat().tolist())
ZI=put('inboard-32062-takeoff-Z',32062,[16.,-48.,3.],D.rot('y',-90.)); ZO=put('outboard-32062-takeoff-Z',32062,[40.,-48.,3.],D.rot('y',-90.))
Kset={j:S[j] for j in (CO,CI,PX,PY,B4,ZI,ZO)}; V=F|R|ROOT|{L:S[L],U:PARKED_EXTENDED_SHOE}

def lin(u,a,b,n):return np.linspace(a,b,n)[:,None]*u
def line(Y,p,i):
    jj=[j for j in range(3) if j!=i];p0=np.asarray(p)[jj]
    return {"axisXYZ_mm":p,"axisIndex":i,"core3":[ray_axis(Y,p0+[u,v],i) for u,v in ((.081,.123),(-.127,.091),(.213,.371))],
      "controlWalls":[ray_axis(Y,p0+[u,v],i) for u,v in ((2.85,.20),(2.50,.12),(1.5,1.5),(1.6,.3),(0.,2.85))]}
ports={SILL:line(R[SILL],[32.,-56.,0.],0),SP:line(R[SP],[8.,-52.,0.],1),CO+'-in':line(S[CO],[40.,-56.,0.],0),CO+'-out':line(S[CO],[40.,-48.,0.],2),CI+'-in':line(S[CI],[8.,-48.,0.],1),CI+'-out':line(S[CI],[16.,-48.,0.],2),
       B4+'-in':line(S[B4],[16.,-48.,8.],2),B4+'-out':line(S[B4],[40.,-48.,8.],2)}

static={}
for j,T in Kset.items():static[j]=hits(T,[[0.,0.,0.]],V|{k:v for k,v in Kset.items() if k!=j})
planned={frozenset((j,k)) for j,k in ((PX,SILL),(PX,CO),(PY,SP),(PY,CI))}
allForeign={k:{j:w for j,w in v.items() if frozenset((k,j)) not in planned} for k,v in static.items()}
assembly={}
for k in (ZI,ZO,B4):
    hold=V|{j:T for j,T in Kset.items() if j!=k}
    for s in (-1,1):
        assembly[f'{k}/axial{str(s)}Z_entry']=hits(S[k],lin(Z,32.*s,0.,161),hold,True)
        assembly[f'{k}/axial{str(s)}Z_exit']=hits(S[k],lin(Z,0.,32.*s,161),hold,True)

# Mark exactly which contacts are the intended elastic pin fixtures, not foreign CAD collisions.
path={
 "placeInner2780_firstFromAboveNoOtherNewPart":hits(S[PY],lin(E,24.,0.,121),V,False),
 "insertOuter6558FromPositiveX_whenGroupedConnectorsAlreadyThere":hits(S[PX],lin(X,24.,0.,121),V|{k:v for k,v in Kset.items() if k!=PX},False),
 "releaseOuter6558ToPositiveX_withGroupAtRest":hits(S[PX],lin(X,0.,24.,121),V|{k:v for k,v in Kset.items() if k!=PX},False),
}
# Preassemble exact OEM bridge with both Z keys and their end blocks off the robot. Only the side and vertical input pins then dock it.
group={k:S[k] for k in (CI,CO,B4,ZI,ZO)}
nomGroupTrace={};groupPin={}
for j,T in group.items():
    nomGroupTrace[j]=hits(T,lin(E,32.,0.,161),V,False)
    groupPin[j]=hits(T,lin(E,32.,0.,161),{PY:S[PY]},False)
wholeYretGroup={j:hits(T,lin(E,0.,32.,161),V,False) for j,T in group.items()}
# Opposite endpoint slots must not depend on the other shafts to hold themselves in Z.
sideKeyTurns={}
for k,c,p0 in ((ZI,CI,[16.,-48.,3.]),(ZO,CO,[40.,-48.,3.])):
    for s in (-1,1):
        rec=None
        for i,t in enumerate(np.linspace(0.,s*3.,13)):
            U0=(S[k]-p0)@Rotation.from_euler('z',t,degrees=True).as_matrix().T+p0
            if (pt:=xcross(U0,S[c])) is not None:rec=[i,rounded(t),pt];break
        sideKeyTurns[f'{k}/{s}']=rec
# A long, genuine straight OEM shaft is a LOCAL mouth control only; it is too long to infer or replace the same installed bridge.
plainMouthControls={}; plainLongSubstitutionControl={}
for k,c,loc in ((ZI,CI,[16.,-48.,3.]),(ZO,CO,[40.,-48.,3.])):
    n=dict(id=f'control-local-3705/{k}',partId='3705',meshId='3705.dat',color=14,parent='frame',position=loc,quaternion=D.rot('y',-90.),includeInBom=False)
    H=mesh(n)
    plainLongSubstitutionControl[k]=hits(H,[[0.,0.,0.]],V,False)
    for sign in (-1,1):
        plainMouthControls[f'{k}/{sign}/3705OnlyToSame6536']=hits(H,lin(Z,32.*sign,0.,161),{c:S[c]},True)
        plainMouthControls[f'{k}/{sign}/32062OnlyToSame6536']=hits(S[k],lin(Z,32.*sign,0.,161),{c:S[c]},True)
# Nominal group seating path around the ideal cube; actual operations are not proposed.
withCubeCase={}
for ni,d in enumerate(np.linspace(0.,32.,161)):
    for k,T in group.items():
        if k not in withCubeCase and (w:=inside(T+d*E,0.,0.,0.,0.)) is not None:withCubeCase[k]={"i":ni,"riseY_mm":rounded(d),"XYZ_mm":w}
assert all(not m for m in allForeign.values()) and all(not v for v in nomGroupTrace.values()) and all(not v for v in wholeYretGroup.values())
assert all(r is not None and abs(r[1])==.25 for r in sideKeyTurns.values())
assert all(not v for k,v in plainMouthControls.items() if '/3705' in k)
assert all(v for k,v in plainMouthControls.items() if '/32062' in k)
assert {"DK-cup-9L-bearing-bed--16","DK-cup-9L-bearing-bed-16"}.issubset(plainLongSubstitutionControl[ZI])
assert withCubeCase
rad=lambda T:rounded(np.linalg.norm(T[:,:,::2],axis=2).max())
fixedYmax=max(bounds(T)[1][1] for T in F.values());liftLoZ=bounds(S[L])[0][2]
proofGap={"yAllYawToOriginal21Fixed_mm":rounded(min(bounds(T)[0][1] for T in Kset.values())-fixedYmax),
 "zSeparationAllNewBodiesVsOriginal4mmYZLift_mm":rounded(liftLoZ-max(bounds(T)[1][2] for T in Kset.values())),
 "candidateNewPiecesMaxRadialBounds_mm":max(map(rad,Kset.values())),"originalBareRadius_mm":max(map(rad,R.values())),
 "alreadyTestedLowerPlateRadius_mm":rad(S[L])}
print(json.dumps({"scope":"Exact same 74 original and earlier lift/withdrawn shoe only as obstacles. New transverse bridge variant, not edited into older outer root or vertical capture/cam. No actual device, force, control, application, or remote.","physicalAcceptance":False,"motorOrPoweredRelease":False,
 "newOEMTrialNodes":{k:N[k] for k in Kset},"OEMBoundsXYZmm":{k:ext(t) for k,t in Kset.items()},"GeometryNativePortTraces":ports,
 "nativeRigidForeignAtFinal_NotIntendedInputPinContacts":{k:m for k,m in allForeign.items() if m},
 "namedLocalInputSocketShapeContactsAtFinal_NotElasticQualification":{k:m for k,m in static.items() if m},
 "onePieceEntryOrExit_FirstSamplePerMotion":assembly,"newTruth_NominalGroupFromAboveExceptPlannedInnerPin":nomGroupTrace,
 "groupReceptionAgainstPlannedInnerRoundPin_RigidOnly":groupPin,"wholeGroupInverseTrace":wholeYretGroup,
 "groupNotValidToLiftWithCubeSeated_ideal56FirstContacts":withCubeCase,
 "isolatedNativeMouthControl_Long3705NotAnAlternateInstalledPart":plainMouthControls,
 "long3705AsInstalledSubstituteCountercaseAgainstCurrentWholeRotor":plainLongSubstitutionControl,
 "pinAssemblyAndRemovalIndependentChecks":path,"axialKeyQuarterFlanksOnOwnSideReceiver":sideKeyTurns,"separationOnlyForTheOriginalFixedPartsAnd4mmLift":proofGap,
 "remaining":"A horizontally open or blocked route is not release. Intended soft pin fits separated. Physical pull-out shoulders, correct assembly with cube/EV3/hardware only known if explicitly checked separately, no proven drive or low sleeve lock."},sort_keys=True,indent=2))
