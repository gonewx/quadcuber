#!/usr/bin/env python3
"""Same 74: independent outboard upper return path for one +Z sleeve; nominal geometry, no A integration."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower"):
    p.add_argument(k,type=Path)
p.add_argument("--shoe-z",type=float,default=54.,choices=(52.,54.))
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
Lsrc=json.loads(read(a.priorLower,"a8e54c0906ba81f0fa9453bc2c9198a5c31b5d9b2ae9a1740edd929ed0864152"))
def put(k,id,xyz,Q=D.I):
    n=dict(id=k,partId=str(id),meshId=f"{id}.dat",color=14,parent="frame",
      position=list(xyz),quaternion=Q,includeInBom=True)
    N[k]=n;S[k]=mesh(n);return k
G0=put("fixed-bed-extension-40490",40490,[48.,-136.,56.],D.rot("z",90))
pins={k:put(f"fixed-bed-2780/{k}",2780,[44.,-136.,float(k)]) for k in (24,32)}
L=put("lower-plate-11478",11478,[8.,-42.,48.])
U=put("outboard-11478-upper-shoe",11478,[8.,-34.,a.shoe_z])
moving=R["Z-sleeve/1"]
zshaft=R["Z/actual4L/1"]
V=F|R|S
B={k:bounds(v) for k,v in V.items()}
Y=np.array([0.,1.,0.])
def doc(v):return round(float(v),9)
def cross(A,B,AB=None,BB=None):
    l,h=AB or bounds(A);m,n=BB or bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1e-7 else None
def off(k,delta,others):
    A=V[k];l,h=B[k]
    rows={}
    for i,d in enumerate(delta):
        d=np.asarray(d)
        for j,T in sorted(others.items()):
            if (w:=cross(A+d,T,(l+d,h+d))) is not None:
                rows[j]={"i":i,"shift":d.round(8).tolist(),"XYZmm":w}
        if rows:break
    return rows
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
Y=np.array([0.,1.,0.]); Z=np.array([0.,0.,1.]); oR={k:v for k,v in R.items() if k!="Z-sleeve/1"}; root={k:S[k] for k in (G0,*pins.values())}
base=F|oR|root
# Holding all marks/angles is a premise of this mesh-only replay, not established A or B control.
M=np.array([0.,4.,0.]); dz=np.linspace(40.,0.,201); dy=np.linspace(4.,0.,81)
upperIn=off(U,(y*Z+M for y in dz),base|{L:S[L]+M,"Z-sleeve/1":moving+M})
upperInTooLow=off(U,(y*Z for y in dz),base|{L:S[L]+M,"Z-sleeve/1":moving+M})
plateCanLeaveFirst=off(L,(y*Y for y in dy),base|{"Z-sleeve/1":moving+M,U:S[U]+M})
upperDown_emptyLower=off(U,(y*Y for y in dy),base|{L:S[L]})
upperOut=off(U,(y*Z for y in dz[::-1]),base|{L:S[L],"Z-sleeve/1":moving})
upperOutAtRaised=off(U,(y*Z+M for y in dz[::-1]),base|{L:S[L]+M,"Z-sleeve/1":moving+M})
returnHighSleeveUnmoved=off(U,(y*Y for y in dy),{"Z-sleeve/1":moving+M})
forcedSleeveAgainstLowerStillHigh=off("Z-sleeve/1",(y*Y for y in dy),{L:S[L]+M})
returnTogether={}
for i,y in enumerate(dy):
    A=S[U]+y*Y; C=moving+y*Y
    for k,T in base.items():
        for side,Q in (("shoe",A),("sleeve",C)):
            key=f"{side} + {k}"
            if key not in returnTogether and (w:=cross(Q,T)) is not None:returnTogether[key]=[i,doc(y),w]
    for k,Q,T in (("sleeve + shoe",C,A),("lower + sleeve",S[L],C),("lower + shoe",S[L],A)):
        if k not in returnTogether and (w:=cross(Q,T)) is not None:returnTogether[k]=[i,doc(y),w]
# Whole-cube tests use an ideal 56 mm sharp cube and the same coordinates. Side shoe is static to the frame.
box=[]
for x,y,t in itertools.product((-.50,0.,.50),(-.50,0.,.50),(-1.,0.,1.)):
    row={"Xmm":x,"Zmm":y,"yawDeg":t,"strictAtParkedAcrossVerticalHeights":None}
    for i,d in enumerate(np.linspace(0.,24.,121)):
        if w:=inside(S[U],x,y,t,d):row["strictAtParkedAcrossVerticalHeights"]=[i,doc(d),w];break
    box.append(row)
turn={}
for state,add in (("engaged_waiting_above_raised_sleeve",M),("pressed_down_but_never_yielded_Z",0.*Y),
                  ("returned_and_retracted_40",Z*40.)):
    A=S[U]+add
    pol={}
    for sign in (-1,1):
        for i,d in enumerate(np.linspace(0.,180.,1801)):
            if (w:=inside(A,0.,0.,float(sign)*d)) is not None:
                pol[str(sign)]={"i":i,"angleDeg":doc(sign*d),"XYZmm":w};break
        else:pol[str(sign)]=None
    turn[state]=pol
rad=lambda T:float(np.linalg.norm(T[:,:,[0,2]],axis=2).max())
rotRadius=max(map(rad,[*R.values(),S[L]]))
minSleeveZ=doc(bounds(moving)[0][2]); maxSleeveZ=doc(bounds(moving)[1][2]); shoeMinZ=doc(bounds(S[U])[0][2]);maxCubeZ=28*(math.cos(math.radians(1))+math.sin(math.radians(1)))+.50
fullRetractSafety=shoeMinZ+40.-rotRadius
shaftMaxZ=doc(bounds(zshaft)[1][2])
depthChecks={}
for ez in (-.25,-.2,-.1,0.,.1,.5,1.19,1.2,1.25):
    dd={"tipMinZmm":doc(shoeMinZ+ez),"shaftSeparationByZmm":doc(shoeMinZ+ez-shaftMaxZ),
      "outermostRadialOverlapWithSleeveAlongZmm":doc(maxSleeveZ-shoeMinZ-ez),
      "downAgainstTrueShaft_firstSample":None,"downAgainstSleeveHeldUp_firstSample":None}
    for yy in dy:
        A=S[U]+yy*Y+ez*Z
        for name,T in (("downAgainstTrueShaft_firstSample",zshaft),("downAgainstSleeveHeldUp_firstSample",moving+M)):
            if dd[name] is None and (pt:=cross(A,T)) is not None:dd[name]=[doc(yy),pt]
    depthChecks[str(ez)]=dd
pressWitness=returnHighSleeveUnmoved["Z-sleeve/1"]["XYZmm"]
pressLever=math.hypot(pressWitness[0]-8.,pressWitness[2]-32.)
# Forward before vertical, return positive contact before treating sleeve as down, then horizontal retreat before B.
# Pair controls are strict mesh witnesses at withheld position, not coercive physical trajectories.
assert all(not x["strictAtParkedAcrossVerticalHeights"] for x in box)
assert all(w for state in list(turn.values())[:2] for w in state.values()) and all(w is None for w in turn["returned_and_retracted_40"].values())
assert fullRetractSafety>4. and shoeMinZ-maxCubeZ>3.
assert not upperIn and not upperOutAtRaised and not plateCanLeaveFirst
assert upperInTooLow and forcedSleeveAgainstLowerStillHigh and returnHighSleeveUnmoved
if a.shoe_z==54.:
    assert not upperDown_emptyLower and not returnTogether and not upperOut
    assert depthChecks['-0.25']['downAgainstTrueShaft_firstSample']
    assert depthChecks['1.25']['downAgainstSleeveHeldUp_firstSample'] is None
else:
    assert 'Z/actual4L/1' in upperDown_emptyLower and returnTogether and upperOut
assert Lsrc['candidateNodes'][L]==N[L] and Lsrc['candidateNodes'][G0]==N[G0]
output={"scope":"One outer stationary-planned shoe, not connected to A or any static anchor. Geometry prescribes relative displacement only. No axis/lock/command, no claimed release, no hardware. Do not merge 600,61 or prior upper interference variant.",
 "source74":[len(F),len(R)],"assumptions":{"cubeIdeal56MatchedCaseOnly":True,"BRemainsAtDesignZeroDuringShoePhases_RequiredNotProven":True,"shoeStaysStationaryWhileYawCasesArePerturbed":True,"twoOrthogonalShoeMotionsArePrescribedNotActuated":True,"poweredRelease":False,"physicalAcceptance":False},
 "candidateNodesNotAConnectedAssembly":N,"shoeCentreZ_mm":a.shoe_z,"externalShoeYHoleCentres":[[8.,-34.,a.shoe_z-16.],[8.,-34.,a.shoe_z+16.]],"shoeNormXYZparkedBounds":[list(map(doc,w)) for w in bounds(S[U])],
 "sourceShoe11478SHA256":"61b24c21ff9f94a34efe16c178efc2c28b2d16b3d83c3e40c8010f1b987bd61e",
 "horizontalMinZProof":{"stockShoeMinimumZmm":shoeMinZ,"workingSleeveZinterval":[minSleeveZ,maxSleeveZ],"idealCube_ZpositiveExtremeMmInJointWindow":doc(maxCubeZ),
     "idealVerticalApproach_ZgapLowerBoundMm":doc(shoeMinZ-maxCubeZ),"allYawMaxRadius74PlusLowerL_WithoutNewOuterShoe":doc(rotRadius),
     "baselineAxisAlignedProofOfShoeRetreat40mmEntireRotorYawGapLowerBoundMm":doc(fullRetractSafety),
     "minRetreatForThisSufficientSeparationCriterionMm":doc(rotRadius-shoeMinZ)},
 "independentShoeDepthErrors_mm_notAnOEMTolerance":depthChecks,
 "idealZNecessaryStripOnThisXAndYProfileOnly":{"shaftMaxZmm":shaftMaxZ,"sleeveMaxZmm":maxSleeveZ,
    "strictZSeparatedFromShaftYetAnyGeometricOverlapWithSleeve_tipZRangeOpen":[shaftMaxZ,maxSleeveZ],
    "bestBalancedHalfOfThatConservativeZOnlyStripNotAcceptance_mm":doc((maxSleeveZ-shaftMaxZ)/2.),
    "modelPressTriangleLeverFromTrueSleeveAxis_mm":doc(pressLever),"allActualForcesAndBindUnknown":True},
 "widePort27StaticFootprintControls":box,"nativeHandOffTracks":{"eachZApproachOrRetreatSamples":len(dz),"eachYSampleCount":len(dy),
     "01_InZAtYhigh_SleeveHeldUp_AndLowerPlateHigh":upperIn,"02_LowerPlateCanLeaveBeforeShoeDescends_AssumeSLeeveStillUp":plateCanLeaveFirst,
     "03_ShoeDown_EmptyPathIgnoringOnlySLeeve":upperDown_emptyLower,"03_AlignedShoeAndSleeve_MoveTogetherNotCommand":returnTogether,
     "04_OutZ_OnlyAfterSLeeveParked":upperOut,"negative_ZApproachAtWrongHeight_SLeeveHeldUp":upperInTooLow,
     "negative_ShoePushLeavesItsFirstHardContact_WhenSLeeveIsKeptStuckRaised":returnHighSleeveUnmoved,
     "negative_DownPressureWithLowerPlateStillHigh":forcedSleeveAgainstLowerStillHigh,
     "blindEscape_UpperCanRetractWhenSleeveStuckHigh_AtShoeHigh":upperOutAtRaised},
 "cubeWholeYawWithShoeStationary_firstSampleDegrees":turn,
 "remaining":"No hard interlock against wrong-Z/wrong-Y or dropout, no release confirmation, no connection to upper shoe at X8 and its real far endpoint or earlier X48 Y-136 roots, no shared positive return to the other 5 sleeves, B input/output still absent, material forces/play and several stock fastener removals manual/not modelled."}
print(json.dumps(output,sort_keys=True,indent=2))
