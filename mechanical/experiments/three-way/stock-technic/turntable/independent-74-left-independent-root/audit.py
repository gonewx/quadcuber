#!/usr/bin/env python3
"""Same 74: alternate left stock root on original rotating 40490, an independent trial without the previously added exterior axis."""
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
ORIG='DK-cup-Z-retainer-return-9L';OLDZ='DK-cup-true-Z-stop-1';
# Actual circular hole of original 32140 at local (8,0,-24), selected other circle (0,0,-16).
rawRoot=np.array([8.,0.,-24.]);rawOut=np.array([0.,0.,-16.]);baseOld=np.array([0.,-48.,24.]);
moveOut=np.array([-4.,0.,math.sqrt(112.)]); c=(32.+8.*moveOut[2])/128.; s=(-32.+8.*moveOut[2])/128.; rot0=Rotation.from_euler('y',math.degrees(math.atan2(s,c)),degrees=True)
low=put('32140-left-low-bypass',32140,baseOld-rot0.apply(rawRoot),rot0.as_quat().tolist()); output=baseOld+moveOut
assert max(abs(np.array(N[low]['position'])+rot0.apply(rawOut)-output))<1.e-8
pin2=put('2780-new-original-40490-Y-root',2780,[0.,-52.,24.],D.rot('z',90.))
C2=Rotation.from_euler('y',-109.,degrees=True);capC=np.asarray([output[0],-34.,output[2]]);tipC=capC+C2.apply([0.,0.,-8.]);
cap=put('41677-left-alternate-top-shoulder',41677,capC,C2.as_quat().tolist())
shaftC=np.array([output[0],-43.2,output[2]]);shaftQ=C2*Rotation.from_euler('z',90.,degrees=True)
head=put('24316-top-head-on-left-cap',24316,shaftC,shaftQ.as_quat().tolist()); B0,P2,T,H=[S[k] for k in (low,pin2,cap,head)]
# Exterior assembly is only available as a control. Fail the whole prior added external root, including its vertical key.
knownOld=V; stillOuter=V|{newPin:P,newPort:A,newKey:K}

def lin(U,a,b,n):return np.linspace(a,b,n)[:,None]*U

def rayport(U,p):
    t=np.asarray(p)[[0,2]]
    return {'axisXYZ_mm':list(map(rounded,p)),"core3":[ray_axis(U,t+[a,b],1) for a,b in ((.081,.123),(-.127,.091),(.213,.371))],
       "wall4":[ray_axis(U,t+[a,b],1) for a,b in ((2.85,.2),(1.5,1.5),(2.5,.12),(.51,2.7))]}
ports={ORIG:rayport(R[ORIG],baseOld),low+"#in":rayport(B0,baseOld),low+"#out":rayport(B0,output),cap:rayport(T,capC)}
static={j:hits(S[j],[[0.,0.,0.]],knownOld|{k:S[k] for k in (low,pin2,head,cap) if k!=j},False) for j in (low,pin2,head,cap)}
seq0={
 'innerNew2780ApproachPositiveY_OnlyOriginalParts':hits(P2,lin(E,24.,0.,121),knownOld,False),
 '32140FromTopThroughActualRoot_new2780seated_FirstForeignOld':hits(B0,lin(E,24.,0.,121),knownOld,True),
 '32140FromTop_AllOldAndOriginalAxesAtRest':hits(B0,lin(E,24.,0.,121),knownOld|{pin2:P2},False),
 '32140StraightSideFromMinusX_asAlternativeOnlySamePartNotMovedAtFinal':hits(B0,lin(X,-24.,0.,121),knownOld|{pin2:P2},True),
 '32140StraightSideFromMinusX_beforeInstallingOwn2780_NoRemovingOldAxes':hits(B0,lin(X,-24.,0.,121),knownOld,True),
 '32140StraightSideFromPositiveX_beforeInstallingOwn2780_NoRemovingOldAxes':hits(B0,lin(X,24.,0.,121),knownOld,True),
 'HeadedShaftFromPositiveY_CapAnd32140AtOwnTestStations':hits(H,lin(E,24.,0.,121),knownOld|{low:B0,pin2:P2,cap:T},False),
 'CapFromSide_minusX_ifHeadAndBridgeAlreadyInstalled':hits(T,lin(X,-24.,0.,121),knownOld|{low:B0,pin2:P2,head:H},True),
 'CapOnlyRiseToTestHeadContact_OuterAssemblyRemoved':hits(T,lin(E,0.,.3,7),{head:H},True),
 'originalSleeveUp_OnlyIndependentlyHeldNewTipGeometry_NoOldExternalRoot':hits(moving,lin(E,0.,4.,81),{cap:T},True),
 'originalSleeveUp_AlsoKeepingAllThreeEarlierExteriorRootParts':hits(moving,lin(E,0.,4.,81),{cap:T,newPort:A,newPin:P,newKey:K},True),
 'HeadAndCapCommonRiseAgainstRealCornerCapLowBrace_NotACapturedJoint':{k:hits(S[k],lin(E,0.,16.,161),knownOld|{low:B0,pin2:P2},False) for k in (head,cap)},
 'newLowPartsVsOriginal11478ThroughFourMm':hits(S[L],lin(E,0.,4.,81),{k:S[k] for k in (low,pin2,head,cap)},False),
}
lineup={}
for p in (False,True):
    shapes=stillOuter if p else knownOld
    lineup['retainOldExternalRoot='+str(p)]={j:hits(S[j],lin(E,0.,16.,161),shapes,False) for j in (low,pin2,head,cap)}

ideal={}
for j,T0 in ((low,B0),(cap,T),(head,H)):
    for x,z,a0 in itertools.product((-.5,0.,.5),(-.5,0.,.5),(-1.,0.,1.)):
        if (p:=inside(T0,x,z,a0,0.)) is not None:ideal[f'{j}/{x}/{z}/{a0}']=p
expected={"trueDistinctAlternativeBaseAxisAtOriginalRotating40490":list(map(rounded,baseOld)),
          "lowBracketIndependentDistalHole":list(map(rounded,output)),"localCapTipPlaneCenter":list(map(rounded,tipC)),
          "newAndOldRotorRootDistance_XZ_mm":rounded(math.hypot(baseOld[0]-40.,baseOld[2]-8.)),
          "minNewRigidBodyYAboveHighestOriginal21FixedOnly_mm":rounded(min(bounds(t)[0][1] for t in (B0,P2,T,H))-max(bounds(t)[1][1] for t in F.values())),
          "noAssumedCrossBraceToEarlierExteriorRoot":True}
assert all(not a0 for a0 in ports[ORIG]['core3']) and all(not a0 for a0 in ports[low+"#in"]['core3'])
assert set(seq0['innerNew2780ApproachPositiveY_OnlyOriginalParts'])=={ORIG}
assert seq0['32140FromTopThroughActualRoot_new2780seated_FirstForeignOld'][OLDZ]['deltaXYZmm'][1]==15.8
assert OLDZ in static[low] and OLDZ in static[head] and ORIG in static[head]
assert all(seq0[k] for k in ('32140StraightSideFromMinusX_beforeInstallingOwn2780_NoRemovingOldAxes','32140StraightSideFromPositiveX_beforeInstallingOwn2780_NoRemovingOldAxes'))
assert lineup['retainOldExternalRoot=False']==lineup['retainOldExternalRoot=True']
assert not ideal and not seq0['newLowPartsVsOriginal11478ThroughFourMm']
assert seq0['originalSleeveUp_OnlyIndependentlyHeldNewTipGeometry_NoOldExternalRoot'][cap]['deltaXYZmm'][1]==.05
print(json.dumps({"scope":"Alternate independent root on the ORIGINAL rotating 40490 at X0/Z24. Early low-level 32140, new 2780 and 24316 with one 41677 tip; prior exterior three parts are optional numeric single-loss control only. No earlier target shaft dismantled, no hardware or motor.",
 "physicalAcceptance":False,"motorOrPoweredRelease":False,"candidateNodesNotBOM":{k:N[k] for k in (low,pin2,head,cap)},
 "coordinateCheck":expected,"trueAnchorAndOutputNativeHoleRays":ports,"nominalNativeCollisionsIncludingIntendedFits":static,
 "oneAlternateCandidateFitAndFailTracks":seq0,"commonUpwardCrawlUnderIndependentExteriorRootFailure":lineup,"idealCubeClosedPositionIntervalSamples":ideal,
 "remaining":"Independent different root does not establish a supported retaining path unless both signed assembling and restraint are possible. Never repurpose the 32054 or another collision as the intended stop. Single-side failure remains isolation evidence, not load rating or machine release."},sort_keys=True,indent=2))
