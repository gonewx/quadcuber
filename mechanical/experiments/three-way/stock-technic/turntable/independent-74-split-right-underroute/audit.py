#!/usr/bin/env python3
"""Same 74: first right-hand 41677 with a genuine low rotor route and independent axial escape tests."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorCrossRoot","priorPair","part24316"):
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
G.ac.RAW["24316.dat"]=["0 FILE 24316.dat",*read(a.part24316,"9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0").decode().splitlines()]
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

rroot=json.loads(read(a.priorCrossRoot,'74f2245b699998b2e86922bb8361c6ca4f518536c26c8f9349a33b9212aecc8b'))
assert all(N[k]==rroot['physicalNewStockNodesAsTrials'][k] for k in (newPort,newPin,newKey))
rPair=json.loads(read(a.priorPair,'60c23c18ce25ed04401b1863486ef6803a6d36fdb30c57500ae9bdccfbcdc367'))
# Physical 32526 round holes: from anchor (-X16) to corner, then +Z32 in the native RH frame.
# Build a proper 3D rotation taking the short leg outward first. 3-4-5 bend dimensions remain the exact native two legs.
val=math.sqrt(1280.-24.**2)
a0,b0=-32.,16.; a1,b1=-24.,val
phase=math.atan2((a1*b0-b1*a0)/1280.,(a1*a0+b1*b0)/1280.)
base=Rotation.from_matrix(np.array([[0.,0.,-1.],[0.,-1.,0.],[-1.,0.,0.]]))
Md=Rotation.from_euler('y',math.degrees(phase),degrees=True)*base
outerP=np.array([40.,-48.,8.]); nodeP=outerP-Md.apply([16.,0.,-32.]);endP=nodeP.copy()
assert abs(endP[0]-16.)<1.e-9 and abs(endP[2]-(8.+val))<1.e-9
low=put('32526-below-ideal-D-short-leg-leads-outside',32526,nodeP,Md.as_quat().tolist())
# 41677 right-side geometry: roll the inner tip towards +Z, without using the previous floating decimal pose as a mount.
Mcap=Rotation.from_euler('y',120.,degrees=True);axisCap=np.array([endP[0],-34.,endP[2]])
cap=put('41677-right-shoulder-on-real-new-round-hole-step',41677,axisCap,Mcap.as_quat().tolist())
Mbolt=Mcap*Rotation.from_euler('z',-90.,degrees=True)
Bpt=np.array([endP[0],-40.8,endP[2]])
head=put('24316-headed-below-new-low-L',24316,Bpt,Mbolt.as_quat().tolist());
tip=axisCap+Mcap.apply([0.,0.,-8.]); G0,R0,H0=(S[k] for k in (low,cap,head))
full=V|{newPort:A,newPin:P,newKey:K};

def seq(u,a,b,n):return np.linspace(a,b,n)[:,None]*u

def cport(T,p):
    d=np.asarray(p)[[0,2]]
    return {'axisXYZ_mm':[rounded(u) for u in p],"core3":[ray_axis(T,d+[a,b],1) for a,b in ((.081,.123),(-.127,.091),(.213,.371))],
       "realWallsAtOffsetControl":[ray_axis(T,d+[a,b],1) for a,b in ((2.85,.2),(1.5,1.5),(2.5,.12),(.51,2.7),(1.6,.3))]}
rootPort={"outer32526_circular":cport(G0,outerP),'inner32526_circular':cport(G0,endP),'upper41677_cross':cport(R0,axisCap)}
term={}
for k in (low,head,cap):
    t=S[k];term[k]={"nativeBoundsMm":ext(t),"staticCollision":hits(t,[[0.,0.,0.]],full|{j:S[j] for j in (low,head,cap) if k!=j},False)}
check={
 "1_BareOuterTruthKeyAlreadyCanInstall":hits(K,seq(E,32.,0.,161),V|{newPort:A,newPin:P},False),
 "2_LHeadingFromAboveOntoOuterTruthKey":hits(G0,seq(E,32.,0.,161),full,True),
 "2_LHeadingFromAboveWithoutOuterKeyForCausalOriginalClearance":hits(G0,seq(E,32.,0.,161),{k:t for k,t in full.items() if k!=newKey},True),
 "2_LHeadingFromAboveFullOriginalFirstPairAll":hits(G0,seq(E,32.,0.,161),full,False),
 "3_Headed24316FromBelowIntoRealLowerPort_WithoutTip41677":hits(H0,seq(E,-24.,0.,121),full|{low:G0},False),
 "4_RightStock41677FromAboveOnThisNewHeadedAxle":hits(R0,seq(E,24.,0.,121),full|{low:G0,head:H0},False),
 "4_RightStock41677TryPureOutXThenIn_AlreadyBothAxles":hits(R0,seq(X,24.,0.,121),full|{low:G0,head:H0},True),
 "5_LeaveTrueLowOriginalSleeveMoveFirst05IntoTip_TestOnly":hits(moving,seq(E,0.,4.,81),{cap:R0},True),
 "5_HeadUpAgainstReal32526LowPlate_NoOtherPartAsserted":hits(H0,seq(E,0.,.2,5),{low:G0},True),
 "5_Right41677Rise_aloneThroughAllHere_WithHeadHeldWhereModeled":hits(R0,seq(E,0.,16.,161),full|{low:G0,head:H0},False),
 "5_LowLUpWithOuterAxleRemainingAndHeadInPlace_FirstLeave":hits(G0,seq(E,0.,16.,161),full|{head:H0,cap:R0},True),
 "5_LowLAndUpperPartsSimultaneousUpEscape_AssumeMoveTogether":{j:hits(S[j],seq(E,0.,16.,161),full,True) for j in (low,head,cap)},
 "old_LowerLiftOnly4mmDoesItConflictWithAnyRealProposedBody":hits(S[L],seq(E,0.,4.,81),{j:S[j] for j in (low,head,cap)},False),
}

ideal={}
for x,z,t in itertools.product((-.5,0.,.5),(-.5,0.,.5),(-1.,0.,1.)):
    for j in (low,head,cap):
        if (p:=inside(S[j],x,z,t,0.)) is not None:ideal[f'{x}/{z}/{t}/{j}']=p

# Independent one-side loss: shaft can have its underside flange while unsupported upper plate still walks above its true top.
hg=bounds(H0);pg=bounds(R0);endGap=rounded(hg[1][1]-pg[0][1]);
# Diagnostic stand-up: common travel to nominal point of sleeve entrapment while only the assumed rigid cap stays.
Bby=ext(G0)[0][1]-max(bounds(A0)[1][1] for A0 in F.values())
minCapZ=bounds(R0)[0][2];cubeFront=28*(math.cos(math.radians(1.))+math.sin(math.radians(1.)))+.5
noExt={j:T for j,T in full.items() if j!=newKey}
sharedRise={j:hits(S[j],seq(E,0.,16.,161),noExt,False) for j in (low,head,cap,newKey)}
faultCube={}
for j in (low,head,cap,newKey):
    for i,d in enumerate(np.linspace(0.,16.,161)):
        if (w:=inside(S[j]+d*E,0.,0.,0.,0.)) is not None:
            faultCube[j]={'sample':i,'commonRiseY_mm':rounded(d),'XYZmm':w};break
freeEndLift=endGap+.05
capEndAtFreeHead=hits(R0+freeEndLift*E,[[0.,0.,0.]],full|{low:G0,head:H0},False)
assert not check['1_BareOuterTruthKeyAlreadyCanInstall'] and not check['2_LHeadingFromAboveWithoutOuterKeyForCausalOriginalClearance']
assert not check['old_LowerLiftOnly4mmDoesItConflictWithAnyRealProposedBody'] and not ideal
assert check['2_LHeadingFromAboveOntoOuterTruthKey'][newKey]['deltaXYZmm'][1]==23.
assert set(check['3_Headed24316FromBelowIntoRealLowerPort_WithoutTip41677'])=={low}
assert set(check['4_RightStock41677FromAboveOnThisNewHeadedAxle'])=={head}
assert check['5_LeaveTrueLowOriginalSleeveMoveFirst05IntoTip_TestOnly'][cap]['deltaXYZmm'][1]==.05
assert all(not w for w in sharedRise.values()) and not capEndAtFreeHead
out={"scope":"First right side only. Previously signed same 74 and exterior keyed shaft are unchanged. One genuine bent beam below D from the verified exterior root, one genuine headed short shaft at its distal hole, one actual right 41677 with new orientation. No software controls, no optical/return-shoe dependency, no physical action.",
 "physicalAcceptance":False,"poweredRelease":False,"noMirroringAssumed":True,"newRightCandidateParts":{k:N[k] for k in (low,head,cap)},
 "axisConnectionMm":{"outerYEye":list(outerP),"lowerInnerEyeAlongY":list(endP),"upperFarEye":list(axisCap),"upperDistalRoundedEndCenter":list(tip),"bracedAngleClockwiseFromShortLegOutBasis_deg":rounded(math.degrees(phase)),"nativeHoleTraces":rootPort},
 "staticNativePartCrosses":term,"selectedInstalledSequenceAndFaultChecks":check,
 "ideal56CoupledXandZPlusMinus05_YawPlusMinus1_NativeCubeIntrusion":ideal,
 "rightOneSideState_OnlyGeometricNoFullAntiExtraction":{
    "right41677MustMoveUpBeyondThisToClearModeledHeadedShaftTop_mm":endGap,
    "capMinimumZminusNamedIdealCubeWindow_mm":rounded(minCapZ-cubeFront),
    "lowBeamYSeparationOnlyForOldFixed21_mm":rounded(Bby),
    "onlyTheseThreeNewBodiesMaxRotorRadius_mm":rounded(max(np.linalg.norm(S[k][:,:,[0,2]],axis=2).max() for k in (low,head,cap))),
    "upperBridgeActuationNotImplemented":True},
 "singleFault_CommonRiseOfRealOuterAxisAndAllRightSideParts_161Samples":sharedRise,
 "sameCommonRiseIdealCubeCheck":faultCube,
 "singleFaultStaticOutsideOfShaftEndOnly_NotAVerifiedAssemblyPath":{"rightCapRiseMm":rounded(freeEndLift),"remainingNativeBodyHitsAtDisengagedEndState":capEndAtFreeHead},
 "outcome":"A flange is not an independent retained cap. The known outer axis cannot be said to keep the L beam from upward rocking or pulling out. A single assembled shape cannot be copied to a mirror unless this side passes native installation and dropout. Any contact with stock or cube is not a safety latch."}
print(json.dumps(out,sort_keys=True,indent=2))
