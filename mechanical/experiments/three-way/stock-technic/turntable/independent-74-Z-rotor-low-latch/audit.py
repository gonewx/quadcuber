#!/usr/bin/env python3
"""Same 74: a single co-rotating 6632 rotary stop, with actual 32523/32525 root and OEM 6558 input."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","part6632","part6558"):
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
for pid,f,hh in (("6632",a.part6632,"a79de214f796e2cfcae6e2327e69ae0674f3a9727b64ab3d644203d18fde394a"),("6558",a.part6558,"28d5dfb1009599f84edfae076be13eb648bbfae32cdba57b12b7d7829465057c")):
    G.ac.RAW[pid+".dat"]=["0 FILE "+pid+".dat",*read(f,hh).decode().splitlines()]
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

OCC='Z-pad-return/1/40'; p0=np.array([8.,-34.,40.]); pos=np.array([8.,-48.,40.])
blade0=put('new-OEM-6632-vane',6632,[0.,0.,0.]); rawBlade=S[blade0]; rawCenter=(bounds(rawBlade)[0]+bounds(rawBlade)[1])/2
# The rod replaces rather than co-occupies the original 2780, and is kept in the old two-part Z40 joint.
pin=put('trial-6558-replaces-Z40-2780',6558,pos,D.rot('z',90)); pinOther=put('trial-6558-reversed-replaces-Z40-2780',6558,pos,D.rot('z',-90))
rails=(R[PAD],R[SPINE]);

def vane(theta):
    M=Rotation.from_euler('y',theta,degrees=True).as_matrix()
    return (rawBlade-rawCenter)@M.T+p0

def named(A,others):
    out={}
    for k,B in others.items():
        if (w:=xcross(A,B)) is not None:out[k]=w
    return out

def nativePort(A,x,z):
    return {"centre":[ray_axis(A,(x+dx,z+dz),1) for dx,dz in ((.081,.123),(-.127,.091),(.213,.371))],
           "radialWalls":[ray_axis(A,(x+math.cos(v)*2.85,z+math.sin(v)*2.85),1) for v in (.25,1.1,2.,3.,4.1,5.1,6.)]}

# Upper reach is baselined to the exact top of both original pin-end captures. No original body is moved.
loPin,hiPin=(ext(S[pin])[0][1],ext(S[pin])[1][1]); rev=ext(S[pinOther]); old=ext(R[OCC]);
lowB=ext(vane(90.))[0][1]; highB=ext(vane(90.))[1][1]
upperGap=lowB-hiPin
assembly={}
for P in (pin,pinOther):
    for side in (-1,1):
        assembly[f'{P}/from{side}Y']={
            'alreadyPresentOld2780_firstStrict':hits(S[P],y(side*24.,0.,121),{OCC:R[OCC]},True),
            'old2780Removed_otherOriginalBodies_firstStrict':hits(S[P],y(side*24.,0.,121),{k:T for k,T in BASE.items() if k not in (OCC,PAD,SPINE)}|{L:S[L]},True),
            'namedReceiverBodies_firstStrict':hits(S[P],y(side*24.,0.,121),{PAD:R[PAD],SPINE:R[SPINE]},True),
            'currentVanePortalDiagnosticOnly':nativePort(vane(90.),8.,40.)}

# Check the blade, without asserting a pivot: centre fixed mathematically at the same real hole.
old_local=BASE|{L:S[L],TGT:moving}
checks={}
for t in np.linspace(35.,90.,221):
    A=vane(t)
    ff=named(A,old_local)
    pp=named(A,{TGT:moving+.05*E})
    lo,hi=bounds(A)
    checks[str(round(float(t),2))]={"strictForeignNominal":ff,"upperStopWhenSleeveMovesPlus05":pp, "minZ":rounded(lo[2])}

circleRoot=[k for k,x in checks.items() if not x['strictForeignNominal'] and TGT in x['upperStopWhenSleeveMovesPlus05']]
screened=[t for t in circleRoot if checks[t]['minZ']>28*(math.cos(math.radians(1.))+math.sin(math.radians(1.)))+.5]
# Select middle of the numerically usable nominal screen, or show the first closest strict failure.
show=float(screened[len(screened)//2]) if screened else 55.
A0=vane(show); A1=vane(90.)
closedTipControl={str(mm):named(A0+mm*Z,{TGT:moving+.05*E,AX:R[AX]}) for mm in (-.2,-.1,0.,.1,.2)}
openUp=hits(moving,y(0.,4.,81),{blade0:A1},True)
wrongWhileRaised={}
for i,t in enumerate(np.linspace(90.,show,161)):
    if (w:=xcross(vane(float(t)),moving+4.*E)) is not None:
        wrongWhileRaised={"sample":i,"angleDeg":rounded(t),"XYZmm":w};break

# Force-direction counterexample: test a pin displaced upward only enough to touch blade (if any) separately.
possibleShift=max(0.,upperGap+.05)
shiftEvidence=hits(S[pin],y(0.,possibleShift,max(2,int(round(possibleShift/.05))+1)),{blade0:A0},True)
rootPorts={k:nativePort(V,8.,40.) for k,V in {PAD:R[PAD],SPINE:R[SPINE],blade0:A0}.items()}
lowerSlideAgainstTrialPin=hits(S[L],y(0.,4.,81),{pin:S[pin]},True)
# Isolate the faux fixed-frame choice: same real blade left at the station while the ideal cube moves.
# Any reported Y within [seat, seat+56/3] is independently a D-slice witness if the same ideal slice moves.
fixedVaneYaw={}
for label,A in (("close55.25",A0),("open90",A1)):
    for sg in (-1,1):
        case=None
        for i,angle in enumerate(np.linspace(0.,180.,1801)):
            if (p:=inside(A,0.,0.,sg*angle,0.)) is not None:
                case={'i':i,'yawDeg':rounded(sg*angle),'idealCubeXYZmm':p,'inIdealDLayerY':-36.<p[1]<(-36.+56./3.)};break
        fixedVaneYaw[f'{label}/{sg}']=case
closeLowForeign={}; allWayMinZ=1e6
for t in np.linspace(90.,show,161):
    A=vane(float(t));allWayMinZ=min(allWayMinZ,bounds(A)[0][2])
    for k,w in named(A,old_local).items():
        if k not in closeLowForeign:closeLowForeign[k]=[rounded(t),w]
assert show==55.25 and len(screened)==72 and screened[0]=='46.25' and screened[-1]=='64.0'
assert not openUp and not closeLowForeign and wrongWhileRaised and lowerSlideAgainstTrialPin
assert abs(upperGap)<1e-8 and lowB==hiPin and rev[1][1]==lowB
assert all(v is not None and v['inIdealDLayerY'] for v in fixedVaneYaw.values())
# Full-turn separation for the disconnected body and pin vs old 21 fixed objects solely by world Y plane.
fixedYmax=max(bounds(v)[1][1] for v in F.values())
out={"verdict":"Isolated nominal geometry of a rotor-carried 6632 vane (if pivot is held) can be screened, but no confirmed rigid root, work latch, actuation, loss-of-power retention or hardware. The 6558 is a trial substitution, not installed or added to BOM.",
     "sourceCounts":[len(R),len(F)],"candidateRawStock":N,"rawBladeLocalCenter_mm":list(rawCenter),"hasHardwareOrPoweredRelease":False,
     "nativeRootVanePortLines":rootPorts,"fixedRelativeRotorRootXYZ_Ydivision":{"trueAxisXZ":[8.,40.],"original2780Y": [old[0][1],old[1][1]],
       "padAndSpineExtents":[ext(x) for x in rails],"pinNominalCentre_mm":list(pos),"pinTrial_InstalledAxisY_mm":[loPin,hiPin],"pinReversedAxisY_mm":[rev[0][1],rev[1][1]],"workingVaneEyeY_mm":[lowB,highB],"gapFromFirstPinTopToVaneUnderside":rounded(upperGap),"trueAxialOverlapEITHERTrialOrientation_mm":rounded(max(0.,min(hiPin,highB)-max(loPin,lowB))),
       "minCoverFromOriginalRootLowerFaceThroughTopOfWholeVaneMm_NotFitCriterion":rounded(highB-old[0][1])},
     "stockPinInstallAndExistingPinCountercase":assembly,
     "lowerExistingPickupSlide0to4againstTrialPin_nativeRigidIntersection":lowerSlideAgainstTrialPin,
     "rejectedLeaveVaneFixedToStaticFrameDuringWholeYaw_idealDLayerWitnesses":fixedVaneYaw,
     "isolatedUnanchoredAngularScreenOnly":{"testLimitsDeg":[35.,90.],"samples":221,"nominalContactAnglesWithAxisForeignClear":circleRoot,
      "alsoOutsideIdealCubeZmaxOfCombinedPose":screened,"unanchoredNominalCloseExampleAngle":show,
      "samplesByDegrees":checks, "open90_NoTrueVaneObstructionWhileSleeveLiftsUp4":openUp,
      "close90ToCandidateWithSleeveStillHeldRaised":[161,wrongWhileRaised],
      "candidateClosed_depthVariation_mm":closedTipControl,"nominalCloseOrOpenWhileSleeveAlreadyLow_161SamplesForeign":closeLowForeign,
      "nominalCloseOrOpenWhileSleeveAlreadyLow_161SampleMinimumZ":rounded(allWayMinZ),"pinVaneContactIfTrialPinLifted_NotAssembly":shiftEvidence},
     "nominalOriginal21FixedFrameContinuousYSeparationIfVaneFollowedRotor":rounded(lowB-fixedYmax),
     "nominalOriginal21FixedFrameContinuousYSeparationOfPinIfItFollowedRotor":rounded(loPin-fixedYmax),
     "remaining":"Do not assume the old 2780 stays with a replacement pin, an empty trace is hardware passage, friction holds the cam in angle, vanes at mirrored sites or actual lock/retreat travel. Any torque or retention to the real rotor must use a physically engaged joint. No wider fixture or external A added."}
print(json.dumps(out,sort_keys=True,indent=2))
