#!/usr/bin/env python3
"""Same 74: one OEM transverse root away from original +Z lift path; no complete lock or drive."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe"):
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

def axis(a,s,t,n):return np.linspace(s,t,n)[:,None]*a
# Construct genuine hole profiles with native open-bore/core rays, not visual AABB inference.
def port(T,loc,i):
    ii=[j for j in (0,1,2) if j!=i];Q=np.asarray(loc)[ii]
    return {"axisXYZ_mm":list(loc),"axisIndex_xyz":i,
     "core3":[ray_axis(T,Q+[u,v],i) for u,v in ((.081,.123),(-.127,.091),(.213,.371))],
     "nearRim7":[ray_axis(T,Q+np.array([math.cos(t),math.sin(t)])*2.85,i) for t in (.25,1.1,2.,3.,4.1,5.1,6.)],
     "nearSquareTraces":[ray_axis(T,Q+[u,v],i) for u,v in ((1.6,.3),(1.5,1.5),(2.5,.12),(.51,2.7))]}
ports={SILL:port(R[SILL],pinAxis,0),newPort:port(A,pinAxis,0),newPort+'#output':port(A,newShaft,1)}
rootOccupants=hits(P,[[0,0,0]],R,False)
planObjects={SILL:R[SILL],newPort:A}
staticAssemble={
 '1_newConnectorApproachFromPositiveX':hits(A,axis(X,24.,0.,121),V,False),
 '2_6558_positiveX_through_coaxial_nominal_wallsNotCountedForeign':hits(P,axis(X,24.,0.,121),{k:T for k,T in V.items() if k!=SILL},False),
 '2_6558_intended_socket_rigid_profileContacts_NotAssemblyByForce':hits(P,axis(X,24.,0.,121),planObjects,False),
 '3_Y_key_from_positiveY_through_planned_port':hits(K,axis(E,32.,0.,161),V|{newPin:P},False),
 '3_Y_key_from_positiveY_own_cross_port_control':hits(K,axis(E,32.,0.,161),{newPort:A},False),
 '4_Y_key_exit_plus40_allBodiesAndOwnCross':hits(K,axis(E,0.,40.,201),V|{newPin:P,newPort:A},False),
 '4_Y_key_exit_minus40_allBodiesAndOwnCross':hits(K,axis(E,0.,-40.,201),V|{newPin:P,newPort:A},False),
 '5_6558_return_X_order_reverse_first_after_key_comes_out':hits(P,axis(X,0.,24.,121),{k:T for k,T in V.items() if k!=SILL},False),
}
# Off-axis vertical transfer at Z8 has an 8mm equivalent moment arm about the single round X input.
# Explicit numerical shake-out displacements: do not treat compliances or AABB as hard anti-rotation.
shield={}
for name,tseq in (('negative',np.linspace(0.,-10.,41)),('positive',np.linspace(0.,10.,41))):
    c={}
    for i,deg in enumerate(tseq):
        M=Rotation.from_euler('x',deg,degrees=True).as_matrix().T
        for key,W in ((newPort,A),(newKey,K)):
            Wt=(W-pinAxis)@M+pinAxis
            for tgt,T in V.items():
                pair=(key,tgt)
                if pair not in c and (p:=xcross(Wt,T)) is not None:c[pair]=[i,rounded(deg),p]
    shield[name]={'samples':len(tseq),'firstForeignRotatingAssemblyPairs':{k+' + '+l:v for (k,l),v in c.items()}}

keyFlanks={}
for released in (False,True):
    Kt=K+(32.*E if released else 0.*E)
    for side in (-1,1):
        entry=None
        for j,deg in enumerate(np.linspace(0.,side*4.,17)):
            M=Rotation.from_euler('y',deg,degrees=True).as_matrix().T
            if (w:=xcross((Kt-newShaft)@M+newShaft,A)) is not None:
                entry={'sample':j,'signedAngle_deg':rounded(deg),'nativeXYZ_mm':w};break
        keyFlanks[f'{"shaftOut32" if released else "shaftIn"}/{side}']=entry
assert all(keyFlanks[f'shaftIn/{i}'] and keyFlanks[f'shaftOut32/{i}'] is None for i in (-1,1))
def axialOverlap(T,T2,ii):
    l,h=bounds(T);l2,h2=bounds(T2)
    return rounded(max(0.,min(h[ii],h2[ii])-max(l[ii],l2[ii])))
def radius(T):return float(np.linalg.norm(T[:,:,[0,2]],axis=2).max())
YmaxFixed=max(bounds(T)[1][1] for T in F.values())
radOld=max(radius(a) for a in R.values());radWithL=max(radOld,radius(S[L])); addedRadius=max(map(radius,(A,P,K)))
spaceX=min(bounds(T)[0][0] for T in (A,P,K))-bounds(S[L])[1][0]
spaceY=min(bounds(T)[0][1] for T in (A,P,K))-YmaxFixed
nominalCubeXHigh=28*(math.cos(math.radians(1.))+math.sin(math.radians(1.)))+.5
outputAxisTopClearX=bounds(K)[0][0]-nominalCubeXHigh
assert abs(spaceY-2.)<1e-7 and abs(spaceX-8.4)<1e-7 and addedRadius<radWithL
assert axialOverlap(P,R[SILL],0)==axialOverlap(P,A,0)==axialOverlap(K,A,1)==8.
assert all(len(e)==0 for j in ports.values() for e in j['core3'])
assert not staticAssemble['1_newConnectorApproachFromPositiveX'] and not staticAssemble['2_6558_positiveX_through_coaxial_nominal_wallsNotCountedForeign'] and not staticAssemble['3_Y_key_from_positiveY_through_planned_port']
assert not staticAssemble['4_Y_key_exit_plus40_allBodiesAndOwnCross']
assert all(not e['firstForeignRotatingAssemblyPairs'] for e in shield.values())
report={"scope":"Exact same 74 original, plus temporarily drawn outboard 6558/6536/3705 for inspection. Only the earlier 11478 lift/parked retracted shoe are included as obstacles. No new clamp, stiffness proof, elastic seating forces, motor, electrical controls, or remote operation.",
  "poweredRelease":False,"physicalAcceptance":False,"movingPartCountOld":len(R),"fixedPartCountOld":len(F),"physicalNewStockNodesAsTrials":{k:N[k] for k in (newPort,newPin,newKey)},
  "basis": {"noReplacedOrRemovedOldRotorPart":True,"allOriginalMeshesThat6558TouchesAtNominalThroughPath":rootOccupants,
   "originalTrueXEye":SILL,"part6536OrientationSource":OLD_EYE,"part6558OrientationSource":OLD_PIN,
   "theseAreGrossSolidGeometryAxialIntervalsNotCapture":{"sillX":list(map(rounded,[bounds(R[SILL])[i][0] for i in (0,1)])),"new6558X":[ext(P)[i][0] for i in (0,1)],"new6536X":[ext(A)[i][0] for i in (0,1)],
     "pinSillOverlapXmm":axialOverlap(P,R[SILL],0),"pinConnectorOverlapXmm":axialOverlap(P,A,0),
     "freeBridgeBetweenSocketsXmm":rounded(bounds(A)[0][0]-bounds(R[SILL])[1][0]),"keyConnectorOverlapYmm":axialOverlap(K,A,1),
     "boundOfVerticalOutputAboveConnectorMm":rounded(bounds(K)[1][1]-bounds(A)[1][1]),"newLongOutputY":[ext(K)[i][1] for i in (0,1)]}},
  "trueXandYProfilesNotFalseHole":ports,"nominalAssemblyAndAxialWithdrawalTracks":staticAssemble,
  "YKeySocketAngularFlankWitness_NotActualTorqueRating":keyFlanks,
  "onlyOriginalKnownBodiesWholeYawAnd4mmPath":{
    "newRootAndYKey_old21Fixed_allYaw_Ysep_mm":rounded(spaceY),"xSepToOriginalLiftPlateForEntire4mmStroke_mm":rounded(spaceX),
    "verticalOutputXsepToIdealCubeNominalZAxisMaxOffsetAngularCombo_mm":rounded(outputAxisTopClearX),
    "rotorNominalRadiusOldWithoutLiftPlate_mm":rounded(radOld),"onlyThreeNewBodiesNominalRadius_mm":rounded(addedRadius),
    "original74PlusAlreadyAdmittedLower11478Radius_mm":rounded(radWithL),"axisCadiiDoesNotIncludeAnyCouplerVaneOrMotor":True},
  "failureOfSingleRoundRootToRestrainTorqueAboutX_withoutNewAntiRoll":shield,
  "equivalentXMomentLeverArmForVerticalOutputLine_mm":rounded(newEye[2]-pinAxis[2]),
  "conclusion":"A true outboard orthogonal interface with real gross overlap and no detected foreign installation collision exists in this one nominal study. It does not make a rigid root: both signs have unrestrained roll around the single X pin, and the Y output can come out at least upwards. No far pad lock / A / no held cube. Do not merge as a working latch."}
print(json.dumps(report,sort_keys=True,indent=2))
