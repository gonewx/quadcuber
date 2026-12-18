#!/usr/bin/env python3
"""Same 74: separate actual rotor keepers for outer keyed pin and inner anti-roll bridge; no equipment."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorCrossRoot","aux43093","auxConfric4","auxAxleEnd20","priorDual","part6632","part24316"):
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
for fn,f,hh in (("43093.dat",a.aux43093,"6ff7c720e1492cf27e8a10a79ffb2eda93608ffea43dc3f40670f399141311b2"),("confric4.dat",a.auxConfric4,"038addd6f853b704739ee4c9d9432a9557b02e2e6ab8ba874abb35bd9c90a56a"),("axleend20.dat",a.auxAxleEnd20,"ab1e77729fa281549ece68f4ba918b7a673ab4b4678df930969ef1cd016f86c8")):
    G.ac.RAW[fn]=["0 FILE "+fn,*read(f,hh).decode().splitlines()]
for pid,f,hh in (("6632",a.part6632,"a79de214f796e2cfcae6e2327e69ae0674f3a9727b64ab3d644203d18fde394a"),("24316",a.part24316,"9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0")):
    G.ac.RAW[pid+".dat"]=["0 FILE "+pid+".dat",*read(f,hh).decode().splitlines()]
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

priorRoot=json.loads(read(a.priorCrossRoot,'74f2245b699998b2e86922bb8361c6ca4f518536c26c8f9349a33b9212aecc8b'))
assert all(priorRoot['physicalNewStockNodesAsTrials'][m]==N[m] for m in (newPort,newPin,newKey))
BRACE=put('11478-short-tie-X8-to-X40',11478,[24.,-50.,8.],D.rot('y',90.))
SOCKET='Z-stock-11L-spine'; ROOTPIN=put('43093-second-independent-Z8-spine-pin',43093,[8.,-52.,8.],D.rot('z',90.))
T,P2=S[BRACE],S[ROOTPIN]
assert [b[1] for b in ext(P2)]==[-60.,-44.2], ext(P2)

priorDual=json.loads(read(a.priorDual,'c6c2620329ed935a925b25805a4685569f4908328f49ab7e9b1342412e56468c'))
assert all(priorDual['rawModelsNotBOM'][m]==N[m] for m in (BRACE,ROOTPIN))
T,F2=S[BRACE],S[ROOTPIN]
SLOT = put('outboard-24316-flanged-up-stop',24316,[40.,-48.8,8.],D.rot('z',-90.))
DEEP = put('inboard-24316-top-head-counterexample',24316,[8.,-55.2,-8.],D.rot('z',90.))
CAPKEY=put('inner-independent-cap-43093',43093,[8.,-52.,-8.],D.rot('z',90.))
CAPRAW=put('inner-cap-6632',6632,[0.,0.,0.]); C0=S[CAPRAW]; c0,c1=bounds(C0);delta=np.array([8.,-46.,0.])-(c0+c1)/2.
C=C0+delta;N[CAPRAW]['position']=list(delta)
Hd,Deep,J=S[SLOT],S[DEEP],S[CAPKEY]

def lin(E,a,b,n):return np.linspace(a,b,n)[:,None]*E
# Outer headed shaft replaces the straight trial shaft only; neither bridge nor cap is needed for the outer stop proof.
outerNew=V|{newPin:P,newPort:A}
outerTrack={
 "headNoBrace_leadingEndApproachFromBelow_161samples":hits(Hd,lin(E,-32.,0.,161),outerNew,False),
 "headNoBrace_wrongHeadFirstApproachFromAbove_161samples":hits(Hd,lin(E,32.,0.,161),outerNew,True),
 "headNoBrace_strictUpContactAtFixedConnectorOnly":hits(Hd,lin(E,0.,.1,3),{newPort:A},True),
 "headNoBrace_straightBackDownRemove40":hits(Hd,lin(E,0.,-40.,201),outerNew,False),
 "headWithTieAndBothInnerWorkKeys_BelowApproach161samples":hits(Hd,lin(E,-32.,0.,161),outerNew|{ROOTPIN:F2,BRACE:T},False),
 "headWithTieAndBothInnerWorkKeys_DownwardWithdraw201samples":hits(Hd,lin(E,0.,-40.,201),outerNew|{ROOTPIN:F2,BRACE:T},False),
}
# Independent inboard cap rooted in an old, different X8/Z-8 Y-hole. Do not use 24316 as proof of this cap's anchoring.
innerBase=outerNew|{SLOT:Hd,BRACE:T,ROOTPIN:F2}
innerWithoutBridge={k:v for k,v in innerBase.items() if k!=BRACE}
innerTrack={
 "inboardCapKeyAgainstGenuinePortDuringApproach_NoOtherBodies":hits(J,lin(E,24.,0.,121),{SOCKET:R[SOCKET]},False),
 "inboardCapKeyApproachesFromAbove_IgnoreOnlyNamedSocket":hits(J,lin(E,24.,0.,121),{i:v for i,v in innerBase.items() if i!=SOCKET},False),
 "capOnOwnKeyApproachesFromAbove":hits(C,lin(E,24.,0.,121),innerBase|{CAPKEY:J},False),
 "capBlocksBridgeUp_First05Samples_WithoutOuterAxisParticipation":hits(T,lin(E,0.,.1,3),{CAPRAW:C},True),
 "whileCapAndOwnKeyHeldBridgeCanRiseNoMoreThanInitialContact":hits(T,lin(E,0.,.2,5),innerWithoutBridge|{CAPKEY:J,CAPRAW:C},True),
 "capMovesAloneUp4_WithoutAnyRetainingFeatureActive":hits(C,lin(E,0.,4.,81),innerBase|{CAPKEY:J},False),
 "withCapFreeOnceUp4_insideSideMinusXWithdraw32":hits(C+4.*E,lin(X,0.,-32.,161),innerBase|{CAPKEY:J},False),
 "withCapFreeOnceUp4_outsideSidePlusXWithdraw32":hits(C+4.*E,lin(X,0.,32.,161),innerBase|{CAPKEY:J},False),
 "alternateTrueHeadOnTopAsIfFixed_ToTry_OrdinaryOldRotorStrictAtFinal":hits(Deep,[[0.,0.,0.]],V,False),
 "alternateTrueHeadOnTopAsIfFixed_ToTry_ApproachFromAbove":hits(Deep,lin(E,32.,0.,161),V,True),
}
# Capture opening of a cap is symmetric neither to the existing 4mm lift nor to actual rated manufacturing play.
OpenFailedLow={}
for i,dx in enumerate(np.linspace(0.,9.,181)):
    if (pt:=inside(T+dx*E,0.,0.,0.,0.)) is not None:OpenFailedLow['idealCubeDuringFreeBridgeRideUp']=[i,rounded(dx),pt];break
postLost=hits(T,lin(E,0.,9.,181),innerWithoutBridge|{CAPKEY:J,CAPRAW:C+4.*E},False)
# Cap may travel sideways in the sameY space after it has lost its short-Y key. Test a real ordered fault path,
# changing only the cap pose while the supported heads/keys stay otherwise where they were.
capRest=C+4.*E-32.*X
postCapEscape=hits(T,lin(E,0.,9.,181),outerNew|{SLOT:Hd,ROOTPIN:F2,CAPKEY:J,CAPRAW:capRest},False)

def portNative(T,x,z):
    return {"bounds_mm":ext(T),"threeCoreRaysY":[ray_axis(T,(x+u,z+v),1) for u,v in ((.081,.123),(-.127,.091),(.213,.371))],
        "roundVsCrossWall":[ray_axis(T,(x+u,z+v),1) for u,v in ((2.85,.2),(2.5,.1),(1.5,1.5),(1.6,.3))]}

capCollisionWithCubeIfBothLift={}
for i,dx in enumerate(np.linspace(0.,9.,181)):
    if (pt:=inside(C+dx*E,0.,0.,0.,0.)) is not None:capCollisionWithCubeIfBothLift={"sample":i,"Y_mm":rounded(dx),"XYZ_mm":pt};break
assert ext(Hd)[0][1]==-60.8 and ext(Hd)[1][1]==-37. and ext(C)[0][1]==-48. and ext(C)[1][1]==-44.
assert set(outerTrack['headNoBrace_leadingEndApproachFromBelow_161samples'])=={newPort}
assert set(outerTrack['headNoBrace_straightBackDownRemove40'])=={newPort}
assert outerTrack['headNoBrace_strictUpContactAtFixedConnectorOnly'][newPort]['deltaXYZmm'][1]==.05
assert innerTrack['capBlocksBridgeUp_First05Samples_WithoutOuterAxisParticipation'][CAPRAW]['deltaXYZmm'][1]==.05
assert not innerTrack['capMovesAloneUp4_WithoutAnyRetainingFeatureActive']
assert not innerTrack['withCapFreeOnceUp4_insideSideMinusXWithdraw32'] and innerTrack['withCapFreeOnceUp4_outsideSidePlusXWithdraw32']
assert not postCapEscape and set(postLost)=={CAPRAW}
assert 'DK-moved-18938' in innerTrack['alternateTrueHeadOnTopAsIfFixed_ToTry_ApproachFromAbove']
assert capCollisionWithCubeIfBothLift
oldFixedMax=max(bounds(v)[1][1] for v in F.values())
fullGap={"outerHeadToOriginal21FixedAllYaw_minY_mm":rounded(bounds(Hd)[0][1]-oldFixedMax),
  "capNormalBelowDSeatForIdealCube_mm":rounded(-36.-bounds(C)[1][1]),
  "capPlus4BelowDSeat_mm":rounded(-36.-bounds(C+4.*E)[1][1]),
  "capNormalYseparationFrom11478LiftMinimum_mm":rounded(bounds(S[L])[0][1]-bounds(C)[1][1]),
  "capIndependentZSeparationFromOriginal11478_LiftCorridor_mm":rounded(bounds(S[L])[0][2]-bounds(C)[1][2]),
  "innerCapKeyOverlapYAtRest_mm":rounded(max(0.,min(bounds(J)[1][1],bounds(C)[1][1])-max(bounds(J)[0][1],bounds(C)[0][1]))),
  "innerCapKeyAxiallyReleasedYPlus4_gap_mm":rounded(bounds(C+4.*E)[0][1]-bounds(J)[1][1]),
  "outerHeadBelowIdealCubeDSeatEvenItsHighestY_mm":rounded(-36.-bounds(Hd)[1][1])}
print(json.dumps({"scope":"Exact same 74 with signed side root and real anti-roll bridge. Two explicitly separate retaining experiments: outer headed key acting independently of bridge; separate inboard cap on its own old true Y seat. Local unloaded rigid mesh, not BOM/actuation/camera or physical use.",
 "physicalAcceptance":False,"motorOrPoweredRelease":False,"trialNodes":{k:N[k] for k in (SLOT,DEEP,CAPKEY,CAPRAW)},
 "nativeBoundsXYZmm":{k:ext(v) for k,v in ((SLOT,Hd),(DEEP,Deep),(CAPKEY,J),(CAPRAW,C))},
 "oldIndependentSpinePortAtX8Zminus8":portNative(R[SOCKET],8.,-8.),"realInnerCapTwoKeyPorts":{str(z):portNative(C,8.,z) for z in (-8.,8.)},
 "allYawAndIdealDShapeFilters":fullGap,"outerHeadedStopReplacement_Isolated_WithAndWithoutBridge":outerTrack,
 "innerCapAndIndependentRoot_DoesNotBorrowOuterHeadForRetention":innerTrack,
 "ifCapJustMovesUp4YetStaysAboveBridge_laterBridgeFirstHits":postLost,
 "ifCapCanAlsoEscapeMinusX32_termHeldAndBridgeRideUp9mm":postCapEscape,
 "idealCubeWhileNominalUncheckedBridgeRisesControls":OpenFailedLow,
 "idealCubeHitIfLooseCapHitchesRideUpWithBridge_NotSafetyStop":capCollisionWithCubeIfBothLift,
 "state":"Outer positive upward-stop witness, if native insertion is admitted. Negative-Y exit remains possible and is not protection. Independent bridge cap can obstruct bridge in nominal position but if own key releases it may not retain; an alternative stationary shoulder must itself be rooted and maintain the carry across phases. No drive or layer permitted."},sort_keys=True,indent=2))
