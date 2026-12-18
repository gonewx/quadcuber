#!/usr/bin/env python3
"""Same 74: two stock split outside bearing faces above the real short sleeve, same true outboard root but no fabricated connector."""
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

rroot=json.loads(read(a.priorCrossRoot,'74f2245b699998b2e86922bb8361c6ca4f518536c26c8f9349a33b9212aecc8b'))
assert all(N[k]==rroot['physicalNewStockNodesAsTrials'][k] for k in (newPort,newPin,newKey))
assert '41677.dat' in G.ac.RAW
# True 41677 raw ends at 0 and -8 mm along local Z. Its rotation puts them along X with the axial holes still Y.
M=Rotation.from_euler('y',90.,degrees=True)
H0=put('raw-orientation-41677',41677,[0.,0.,0.],M.as_quat().tolist());c0,c1=bounds(S[H0]);mid=(c0+c1)/2.
def makeHalf(k,x):return put(k,41677,np.asarray([x,-34.,37.])-mid,M.as_quat().tolist())
left=makeHalf('left-independent-outside-41677',.2);right=makeHalf('right-independent-outside-41677',15.8)
B1,B2=S[left],S[right]
V2=V|{newPort:A,newPin:P,newKey:K}
X=np.array([1.,0.,0.]);
def span(axis,first,last,n):return np.linspace(first,last,n)[:,None]*axis

static={left:hits(B1,[[0.,0.,0.]],V2|{right:B2},False),right:hits(B2,[[0.,0.,0.]],V2|{left:B1},False)}
paths={}
for half,other,s in ((left,right,-1.),(right,left,1.)):
    D0=S[half]; allElse=V2|{other:S[other]}
    paths[half]={
        'sideInWithOtherHalfAlreadyIn_AndAllOriginalAxesKept':hits(D0,span(X,s*24.,0.,121),allElse,False),
        'sideOutWithOtherHalfAlreadyIn_AndAllOriginalAxesKept':hits(D0,span(X,0.,s*24.,121),allElse,False),
        'wrongSideInAcrossOriginalAxis':hits(D0,span(X,-s*24.,0.,121),allElse,True),
        'enterFromPositiveY_evenThoughWouldNeedItsOwnAnchor':hits(D0,span(E,24.,0.,121),allElse,False),
        'freeUpWithOtherHalfStillIn_TwoPartSchemeNotCatch':hits(D0,span(E,0.,12.,241),allElse,False),
        'sideOutWhileSleeveKeptLow_andOppositeHalfRemoved':hits(D0,span(X,0.,s*24.,121),V2,False),
        'sideOut_WhileOriginalSleeveHasNotActuallyLowered_HardEvidence':hits(D0,span(X,0.,s*24.,121),{k:v for k,v in allElse.items() if k!=TGT}|{TGT:moving+4.*E},True),
    }

# At known low Y one and two actual flats: we never infer an attachment from these imposed positions.
holds={}
for key,set0 in (('bothIndependentPositionsFixedHypothetically',{left:B1,right:B2}),('onlyLeftFixedHypothetically',{left:B1}),
                 ('onlyRightFixedHypothetically',{right:B2}),('bothOutside_their24mmRetractedPositions',{left:B1-24.*X,right:B2+24.*X})):
    holds[key]=hits(moving,span(E,0.,4.,81),set0,False)

# Four-mm corridor of the existing lower pad, without confusing pad clearance with the ability to raise a clamped sleeve.
liftPadVsHalves=hits(S[L],span(E,0.,4.,81),{left:B1,right:B2},False)
seatLowWithDownwardPad=hits(S[L],span(E,0.,4.,81),{TGT:moving},True)
# Guard opening with upward fault combined: each lifted on its own, allowing the sleeve later, no keeper invented.
freeAsFault={}
for s,offset in (('eachCanRise4',4.),('positionOnlyNoRise',0.)):
    freeAsFault[s]={"sideEscapeThenSolidSleeveRise":holds['bothOutside_their24mmRetractedPositions'],
       "advanceSleeve4WhileBothHypotheticallyShiftUpSameOffset":hits(moving,span(E,0.,4.,81),{left:B1+offset*E,right:B2+offset*E},False)}

intoCube={}
for sx,sz,t in itertools.product((-.5,0.,.5),(-.5,0.,.5),(-1.,0.,1.)):
    pp={j:inside(S[j],sx,sz,t,0.) for j in (left,right)}
    intoCube[f'{sx}/{sz}/{t}']=pp
# True end axes, including a factual straight-segment reject from the existing independent side pivot at same D height.
outerPoint=np.asarray([40.,-34.,8.]); socket={}
for j in (left,right):
    node=N[j];basePt=np.asarray(node['position']);one={}
    for i,v in enumerate(((0.,0.,0.),(0.,0.,-8.))):
        Q0=basePt+M.apply(v);Dg=float(np.linalg.norm(Q0-outerPoint));delta=Q0-outerPoint
        crossFoot=None
        for b in np.linspace(0.,1.,401):
            W=outerPoint+b*delta
            if (abs(W[[0,2]])<28.-1.e-7).all() and -36.<W[1]<-36.+56./3.:crossFoot={"fraction":rounded(b),"XYZmm":[rounded(d) for d in W]};break
        one[str(i)]={'actualAxleEyeXYZ_mm':[rounded(x) for x in Q0],
            'core3':[ray_axis(S[j],(Q0[0]+x,Q0[2]+y),1) for x,y in ((.081,.123),(-.127,.091),(.213,.371))],
            'unconnectedTrueEarlierOuterEyeDistance_mm':rounded(Dg),
            'straightSameLevelConnectionWouldCutIdealD_ExampleNotAProposedPart':crossFoot}
    socket[j]=one
Yst=max(bounds(B)[1][1] for B in F.values())
Rlow=min(bounds(B)[0][2] for B in (B1,B2));boxHi=28*(math.sin(math.radians(1))+math.cos(math.radians(1)))+.5
rad=lambda t:rounded(np.linalg.norm(t[:,:,::2],axis=2).max())
# Inferred dimensions only, and checks explicitly state both parts are unmounted. Do NOT infer clamp strength.
assumedOffsets={}
# Deliberate signed perturbations are counterexamples, not manufacturing permissions or forces.
for d in (-.5,-.25,-.1,0.,.1,.25,.5,1.):
    Lx=B1+d*Z; Rx=B2+d*Z
    assumedOffsets[str(d)]={
      "olderAxis_vs_Part1":xcross(Lx,R[AX]),"olderAxis_vs_Part2":xcross(Rx,R[AX]),
      "trueSleeveFirstPlus05_WhenPartsHeld":hits(moving,span(E,0.,.05,2),{left:Lx,right:Rx},False)}
chase={str(s):xcross(B1+s*X,B2-s*X) for s in (.1,.2,.25,.5)}
assert all(not v for v in static.values()) and not liftPadVsHalves
assert set(holds['bothIndependentPositionsFixedHypothetically'])=={left,right}
assert all(v['deltaXYZmm'][1]==.05 for v in holds['bothIndependentPositionsFixedHypothetically'].values())
assert all(not paths[k]['sideInWithOtherHalfAlreadyIn_AndAllOriginalAxesKept'] and not paths[k]['sideOutWithOtherHalfAlreadyIn_AndAllOriginalAxesKept'] and not paths[k]['freeUpWithOtherHalfStillIn_TwoPartSchemeNotCatch'] for k in (left,right))
assert not freeAsFault['eachCanRise4']['advanceSleeve4WhileBothHypotheticallyShiftUpSameOffset']
assert all(not v for pp in intoCube.values() for v in pp.values())
assert chase['0.2'] is None and bool(chase['0.25'])
print(json.dumps({"scope":"Only two actual 41677 members used on the outer rim of the same +Z short sleeve, and the earlier true side carrier remains in its separate location. No connector between either member and the side carrier was modeled or agreed. Fixed contact positions are deliberately hypothetical. Not an installed lock or physical test.",
 "physicalAcceptance":False,"poweredRelease":False,"noOpticsOrEarlierOuterShoeAsRetention":True,"twoIndependentPartsNotAMachineBOM":{k:N[k] for k in (left,right)},
 "nativeBounds_mm":{k:ext(S[k]) for k in (left,right)},"nominalGapBetweenHalvesX_mm":rounded(bounds(B2)[0][0]-bounds(B1)[1][0]),
 "strictFinalPairsAtNamedOriginalAxisAndAllOthers":static,"separateNativeApproachReturnPaths":paths,
 "trueBranchUpperFaceWhileLowSleeveIsCommandedOnlyAsDigitalPerturbation":holds,"freeUpOrSideLossDoesNotMeanSleeveHeld":freeAsFault,
 "theEarlier4mmLowerPlateCanOrCannotMoveWithoutForeignMemberClash":liftPadVsHalves,
 "doNotConfuseTrayMotionWithARealClosedSleeveCommand":seatLowWithDownwardPad,
 "sameIdeal56PreferredAccessWindow27Cases":intoCube,"forOriginal21OldFixedOnlyAndExactNominalPlane":{
  "allYaw_YLowerBoundSeparation_mm":rounded(min(bounds(B)[0][1] for B in (B1,B2))-Yst),
  "idealCubeZProjectionPositiveClearance_mm":rounded(Rlow-boxHi),"onlyTwoSplitMembersAddedRadialBound_mm":max(rad(B1),rad(B2)),"alreadyOriginalLowerPadRadialBound_mm":rad(S[L])},
 "actualUnattachedOuterRootGapsAndStraightPositiveDInterference":socket,
 "assumedAnisotropicPairShiftsAlongZmm_notTolerance":assumedOffsets,
 "opposedBothTowardCentreXSameDelta_mm_onlySuchPhysicalTightenWouldCross":chase,
 "remaining":"Need two actual installed braces or independent frame shoulder/catches, their restraint against each half lifting/upward/outward, alignment/load/free play tolerances, and a mechanical sequence that retains the lower sleeve until it is actually allowed to rise. Do not infer that an outer axle supports either local member or that these two pieces alone are a split-collar assembly."},sort_keys=True,indent=2))
