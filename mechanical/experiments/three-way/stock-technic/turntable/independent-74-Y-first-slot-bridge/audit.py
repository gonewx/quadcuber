#!/usr/bin/env python3
"""Same 74: install the true outboard vertical axle first, then try one OEM slotted bridge in a separate 74 derivative."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe","priorCrossRoot","slot41665"):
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
read(a.slot41665,"9aa2c4c1f839e9b1c11181144b82e47bb51a50f25998e282cac748560f7f96ba")
with ZipFile(a.slot41665) as dz:
    for f in dz.namelist():
        n=f.removeprefix("p/").removeprefix("parts/").lower()
        src=dz.read(f).decode().splitlines()
        if n=="41665.dat":G.ac.RAW[n]=src
        else:G.ac.RAW.setdefault(n,src)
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
# Exact one part/orientation. Local slot center X0/Y0/Z-4 maps to world X40/Y-44/Z8.
M=np.asarray([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
p1=np.array([40.,-44.,8.]); entryNode=put('stock-41665-along-X-Y-first-bridge',41665,p1-M@np.array([0.,0.,-4.]),Rotation.from_matrix(M).as_quat().tolist())
B0=S[entryNode];

def lin(a,s,t,n):return np.linspace(s,t,n)[:,None]*a
stockNoKey=V|{newPin:P,newPort:A}; stockWithKey=stockNoKey|{newKey:K}
step={
 "firstTrue3705_YInsert_IsolatedFromBridge":hits(K,lin(E,32.,0.,161),stockNoKey,False),
 "second41665_YInsertOnBareTrue3705":hits(B0,lin(E,32.,0.,161),stockWithKey,False),
 "bareBridgeYInsert_thenAxisAssembledFromAbove":hits(K,lin(E,32.,0.,161),stockNoKey|{entryNode:B0},False),
 "YUpBridgeReverse_KeepAxis":hits(B0,lin(E,0.,32.,161),stockWithKey,False),
 "YDownBridgeFirstContact_KeepAxis":hits(B0,lin(E,0.,-32.,161),stockWithKey,True),
 "keyFromLowerYWithBridgeInstalled":hits(K,lin(E,-32.,0.,161),stockNoKey|{entryNode:B0},False),
 "YUpKeyAboveBridgeRelease_KeepBeamFixed":hits(K,lin(E,0.,40.,201),stockNoKey|{entryNode:B0},False),
 "YDownKeyBelowBridgeRelease_KeepBeamFixed":hits(K,lin(E,0.,-40.,201),stockNoKey|{entryNode:B0},False),
}
side={}
for label,vec in (('X',X),('Z',Z)):
    for sg in (-1,1):
        k=f'{label}{sg}'
        side[k]={"inbound32mmAlongThisSide_FirstNativeStrictSample":hits(B0,lin(vec,32.*sg,0.,161),stockWithKey,True),
                 "allBodiesIncludingShaftOnStraightOut":hits(B0,lin(vec,0.,32.*sg,161),stockWithKey,True),
                 "bodyOnlyStraightOut_KeyOmittedAsNegativeControl":hits(B0,lin(vec,0.,32.*sg,161),stockNoKey,True),
                 "onlyTheActualShaft_FirstStopRelativeSlideAtStep05":hits(B0,lin(vec,0.,8.*sg,161),{newKey:K},True)}
roll={}
for sg in (-1,1):
    rec={}
    for i,theta in enumerate(np.linspace(0.,sg*6.,121)):
        Rot=Rotation.from_euler('x',theta,degrees=True).as_matrix().T
        for label,T in ((newPort,A),(newKey,K)):
            if label in rec:continue
            if (pt:=xcross((T-pinAxis)@Rot+pinAxis,B0)) is not None:rec[label]={"i":i,"angleDeg":rounded(theta),"XYZmm":pt}
    roll[str(sg)]=rec

# If the same one slot/beam is left static instead of being actually co-carried, find the old rotor's first touch.
# Only sample those pairs turning within real old Y levels. The new base should not be offered as proof of moving actuation.
slotExt=ext(B0); idealXYZ={}
for sg in (-1,1):
    for i,t in enumerate(np.linspace(0.,180.,1801)):
        if (w:=inside(B0,0.,0.,sg*t,0.)) is not None:idealXYZ[str(sg)]={'i':i,'angleDeg':rounded(sg*t),'XYZmm':w};break
    else:idealXYZ[str(sg)]=None

def rmax(t):return float(np.linalg.norm(t[:,:,::2],axis=2).max())
maxFixedY=max(bounds(W)[1][1] for W in F.values()); oldMax=max(rmax(T) for T in R.values());
# Independent original lower pickup checks in 4-mm pure Y travel; no read-through with outer shoe or cage.
lift=hits(S[L],lin(E,0.,4.,81),{entryNode:B0},False)
foreignStatic=hits(B0,[[0.,0.,0.]],stockWithKey,False)
yBeforeBloom=bounds(B0)[0][1]-maxFixedY
assert not step["firstTrue3705_YInsert_IsolatedFromBridge"] and not step["YUpKeyAboveBridgeRelease_KeepBeamFixed"] and not step["YDownKeyBelowBridgeRelease_KeepBeamFixed"]
assert step["second41665_YInsertOnBareTrue3705"]["X-long-key-3705/1/16"]["deltaXYZmm"][1]==15.8
assert all(r["inbound32mmAlongThisSide_FirstNativeStrictSample"] and r["bodyOnlyStraightOut_KeyOmittedAsNegativeControl"] for r in side.values())
assert not lift and set(idealXYZ.values())=={None} and abs(slotExt[1][1]+36.)<1.e-8
assert roll["-1"][newKey]["angleDeg"]==-.55 and roll["1"][newKey]["angleDeg"]==.55
assert rmax(B0)>rmax(S[L]);
out={"scope":"One stock 41665 channel on a bare 3705 in exact side-root candidate; no adapter to the working short sleeve, no actual support beyond that axle or low-position protection. 41665 at this X40/Z8 region is separate from earlier rejected near-sleeve experiment. CAD alone, no equipment.",
  "physicalAcceptance":False,"motorOrPoweredRelease":False,"stockSlotNode":N[entryNode],"sameSideAxisSignedRef":"74f2245b699998b2e86922bb8361c6ca4f518536c26c8f9349a33b9212aecc8b",
  "nativeBeamXYZBound_mm":slotExt,"nominalUnexpectedBodiesAtFinal":foreignStatic,"YFirstAndReverseExactSamplePaths":step,
  "sidewayLatchAndEscapeTracks":side,"slotMayOfferAntirollIfIndependentlyHeldButNotMounted":roll,
  "rectilinearLift4_vsSlotNoUnverifiedActuation":lift,
  "ownRotorClearanceOnly":{"oldBareRotorHorizontalRadBoundMm":rounded(oldMax),"actualOldLowerShoeRadBoundMm":rounded(rmax(S[L])),"candidateRadBoundMm":rounded(rmax(B0)),
      "separationFromOriginal21FixedAllYawByYOnly_mm":rounded(yBeforeBloom),"isolatedIdealCubeIfLoosePartSatStaticFirstAngleEachDir":idealXYZ},
  "review":"This channel's lateral stops are not an axial capture of the shaft or beam; arbitrary close/open movement and original four-millimetre pickup cannot be assumed compatible. No second keeper or commanded path assumed."}
print(json.dumps(out,sort_keys=True,indent=2))
