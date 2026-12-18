#!/usr/bin/env python3
"""Same 74: audit the one true 32523 unilateral support and whether both released links leave a keyed sleeve captive."""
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

bare74Up=hits(moving,y(0.,12.,241),BASE)
rightWithShoes=hits(moving,y(0.,12.,241),BASE|ROOT|{U:PARKED_EXTENDED_SHOE,L:S[L]})
bareDown=hits(moving,y(0.,-6.,121),BASE,True)
noPadDown=hits(moving,y(0.,-6.,121),{k:T for k,T in BASE.items() if k!=PAD},True)
withLowPlateDown=hits(moving,y(0.,-6.,121),BASE|ROOT|{U:PARKED_EXTENDED_SHOE,L:S[L]},True)
# Direct compressive reaction of the actual support pad into its mating spine, not pull-out or capacity.
padBottomSpine=hits(R[PAD],y(0.,-.1,3),{SPINE:R[SPINE]},True)
plateFallIntoPad=hits(S[L],y(0.,-.1,3),{PAD:R[PAD]},True)

# Ideal wide-entry adversarial case isolated to one +Z sleeve, not another 74 release gate or drive.
baseWith=BASE|ROOT|{U:PARKED_EXTENDED_SHOE,L:S[L],TGT:moving}
x0,z0,yaw0=0.,.50,0.
case={}
for h in np.linspace(24.,0.,121):
    for k,T in baseWith.items():
        lo,hi=bounds(T)
        if hi[1]<=-36.+h+1.e-7 or lo[1]>=20.+h-1.e-7:continue
        if (pt:=inside(T,x0,z0,yaw0,h)) is not None:
            case[k]={'cubeHeightMm':rounded(h),'XYZmm':pt}
    if case:break
faultRaise={}
for zz in (-.5,0.,.5):
    key=str(zz);faultRaise[key]=None
    for i,h in enumerate(np.linspace(0.,4.,81)):
        if (point:=inside(moving+h*E,x0,zz,yaw0,0.)) is not None:
            faultRaise[key]={"sample":i,"liftMm":rounded(h),"XYZmm":point};break

preStuckLoaded={}
for i,h in enumerate(np.linspace(24.,0.,121)):
    if (p:=inside(moving+4.*E,x0,z0,yaw0,h)) is not None:
        preStuckLoaded={"sample":i,"cubeHeightAboveNormalSeatMm":rounded(h),"XYZmm":p};break
assert preStuckLoaded and preStuckLoaded['cubeHeightAboveNormalSeatMm']==3.8
assert not bare74Up and not rightWithShoes
assert not case and set(bareDown)=={PAD} and set(withLowPlateDown)=={L} and set(padBottomSpine)=={SPINE} and set(plateFallIntoPad)=={PAD}
assert noPadDown=={} and faultRaise['-0.5'] is None and faultRaise['0.0'] is None and faultRaise['0.5']['liftMm']==.05
pdat=bnd_axis_profiles()
y_top_shaft=pdat[AX]['nativeExtentXYZmm'][1][1]
y_bot_sleeve=pdat[TGT]['nativeExtentXYZmm'][0][1]
sole={
 "binding":"Same bare 74 and one otherwise unmodified +Z sleeve. Second state includes true previously frozen lower plate at low and return shoe withdrawn 40 mm at its high Y, not driven/releasable hardware. No positive upper guard was inserted or simulated.",
 "fixedPieces":len(F),"rotatingPieces":len(R),"physicalAcceptance":False,"poweredRelease":False,"realFixturePiecesAddedInThisStudy":0,
 "allNativeProfiles_mm":pdat,"theseTwoKnownPinsOnly_geometryNotStrength":[r68['placement'][k] for k in FASTENERS],
 "positiveNominalCompressionLocalChainNoUpperStopInferred":{"firstStrictPadContactAfterNominal4mmTravel":bareDown,
     "removeOnlyThat32523_noContactEvenThrough6mm":noPadDown,"parked11478L_fills4mmWithNoHook":withLowPlateDown,
     "lower11478_virtualDownwardMovesInto32523":plateFallIntoPad,"32523_virtualDownwardMovesIntoTrue32525Spine":padBottomSpine},
 "upperCaptureCountercase":{"original74StrictIntersectionToPlus12":{"samples":241,"pairs":bare74Up},
     "shoeBack40andLparked_StrictIntersectionToPlus12":{"samples":241,"pairs":rightWithShoes},
     "heightAtWhichSleeveBottomMatchesNativeShaftTop_mm":rounded(y_top_shaft-y_bot_sleeve),
     "axialDisengagementGapAtPlus12_mm":rounded(y_bot_sleeve+12.-y_top_shaft),
     "positiveReturnStillMissingNotATestInstruction":True},
 "oneSleeveRaisedWithBothMotionPiecesOutOfItsWay":{
     "pureZPlusHalfIdeal56VerticalInsertionForeignStrict_First121Samples":case,
     "sameRigidCubeWithOnlySelectedSleeveRaisedStep0p05":faultRaise,
     "identicalCubeDescendingWhileOnlyTargetSleeveAlreadyStuckAtPlus4mm":preStuckLoaded,
     "scope":"The 4mm sleeve excursion is geometrically permitted without cube. Once the permitted +Z0.50mm seated ideal cube is present, a late/upward stuck-sleeve case can block D envelope from the first sampled 0.05mm. This is not a drive, fault rate, actual force, or proof the sleeve raises of itself."}}
print(json.dumps(sole,sort_keys=True,indent=2))
