#!/usr/bin/env python3
"""Same 74: one OEM lower lift plate under a real +Z sleeve, and an independent two-pin foundation."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478"):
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
def put(k,id,xyz,Q=D.I):
    n=dict(id=k,partId=str(id),meshId=f"{id}.dat",color=14,parent="frame",
      position=list(xyz),quaternion=Q,includeInBom=True)
    N[k]=n;S[k]=mesh(n);return k
G0=put("fixed-bed-extension-40490",40490,[48.,-136.,56.],D.rot("z",90))
pins={k:put(f"fixed-bed-2780/{k}",2780,[44.,-136.,float(k)]) for k in (24,32)}
L=put("lower-plate-11478",11478,[8.,-42.,48.])
U=put("upper-plate-11478_counterfactual_return_only",11478,[8.,-34.,48.])
# Same lower shoe philosophy for X, treated as a real-gap negative control, not proposed multi-axis coupling.
badX=put("X_same_lower_plate_counterfactual",11478,[48.,-42.,16.],D.rot("y",90))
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
L_only=F|{k:v for k,v in R.items() if k!="Z-sleeve/1"}
start={}
for kk in (L,U,badX,G0,*pins.values()):
    if kk==U:orig=F|R|{L:S[L]}
    elif kk in pins.values():orig=F|R|{G0:S[G0]}
    else:orig=F|R
    start[kk]=off(kk,[[0.,0.,0.]],orig)
entry={
 "lower_with_Z_sleeve_still_installed_from_above":off(L,np.linspace(24.,0.,121)[:,None]*Y,F|R),
 "lower_before_installing_selected_new_Z_sleeve_from_above":off(L,np.linspace(24.,0.,121)[:,None]*Y,L_only),
 "Z_sleeve_restore_from_above_after_L_preassembly":off("Z-sleeve/1",np.linspace(24.,0.,121)[:,None]*Y,L_only|{L:S[L]}),
 "lower_horizontal_inZ_attempt":off(L,np.linspace(24.,0.,121)[:,None]*[0.,0.,1.],F|R),
 "add_upper_from_above":off(U,np.linspace(24.,0.,121)[:,None]*Y,F|R|{L:S[L]}),
 "floor_extension_from_exterior":off(G0,np.linspace(24.,0.,121)[:,None]*[1.,0.,0.],F|R),
 "floor_pins_from_exterior_with_extension":{k:off(k,np.linspace(24.,0.,121)[:,None]*[1.,0.,0.],F|R|{G0:S[G0]}) for k in pins.values()}}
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
ports={}
for z in (32.,64.):
    ports[f"lower_portY/Z{z}"]={"centre":[ray_axis(S[L],(8.+x,z+h),1) for x,h in ((.081,.123),(-.127,.091),(.213,.371))],
     "nearKeyProfiles":[ray_axis(S[L],(8.+x,z+h),1) for x,h in ((1.6,.3),(2.5,.12),(.51,2.7),(1.5,1.5))]}
for zz in (24,32):
    for j in ("DK-outer-floor-two-ties-1",G0):
        ports[f"{j}/XZ{zz}"]={"core":[ray_axis(V[j],(-136.+dy,zz+dz),0) for dy,dz in ((.081,.123),(-.127,.091),(.213,.371))],
         "raw_wall":[ray_axis(V[j],(-136.+2.85*math.cos(a),zz+2.85*math.sin(a)),0) for a in (.25,1.1,2.,3.,4.1,5.1,6.)]}
# Paired rise, then from lifted state take away the plate downwards without magically moving the sleeve.
tracks={}
seq=np.r_[np.linspace(0.,4.,81),np.linspace(4.,0.,81)[1:]]
stock_without=L_only
for label,also in (("only_below",{}),("with_upper_capture_test_only",{U:S[U]})):
    bad={}
    for i,d in enumerate(seq):
        w={k:T+d*Y for k,T in ({L:S[L],"Z-sleeve/1":moving}|also).items()}
        for k,T in w.items():
            l,h=bounds(T)
            for j,T0 in stock_without.items():
                key=k+"/"+j
                if key not in bad and (pt:=cross(T,T0,(l,h),B[j])) is not None:bad[key]={"i":i,"Ymm":doc(d),"point":pt}
        for k,j in itertools.combinations(w,2):
            key=k+"/"+j
            if key not in bad and (pt:=cross(w[k],w[j])) is not None:bad[key]={"i":i,"Ymm":doc(d),"point":pt}
    tracks[label]={"samples":len(seq),"allNewStrict":bad}
down={}
for k in (L,U):
    down[k]={}
    for i,d in enumerate(np.linspace(4.,0.,81)):
        if (w:=cross(V[k]+Y*d,moving+Y*4.)) is not None:
            down[k]={"sample":i,"forcedPlateY":doc(d),"stuckSleeveY":4.,"XYZmm":w};break
rise={}
for i,d in enumerate(np.linspace(0.,4.,81)):
    if (w:=cross(S[L]+Y*d,moving)) is not None:
        rise={"sample":i,"forcedPlateY":doc(d),"stuckSleeveY":0.,"XYZmm":w};break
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
case={}
for label,x,z,aa in (("center",0.,0.,0.),("jointPlus",.5,.5,1.),("jointMinus",-.5,-.5,-1.),
                     ("nearPlus",.15,.15,.5),("Z+.50",0.,.50,0.)):
    C={}
    for k in (L,U):
        for i,d in enumerate(np.linspace(24.,0.,121)):
            if w:=inside(V[k],x,z,aa,d):
                C[k]={"i":i,"cubeHeightAboveSeatMm":doc(d),"XYZmm":w};break
    case[label]=C
baseR=max(float(np.linalg.norm(T[:,:,[0,2]],axis=2).max()) for T in R.values())
floor_peer="DK-outer-floor-two-ties-1"
floorControl={}
for zz,k in pins.items():
    planned={floor_peer,G0}
    check=F|R|{G0:S[G0]}|{t:S[t] for t in pins.values() if t!=k}
    floorControl[k]={
       "forbiddenForeignOnEntireSideInstall":off(k,np.linspace(24.,0.,121)[:,None]*[1.,0.,0.],{j:T for j,T in check.items() if j not in planned}),
       "signedNaturalShearWitness_05mmDigitalPerturbationOnly":{str(s):{
           j:cross(V[k]+s*.05*Y,V[j]) for j in (floor_peer,G0)} for s in (-1,1)}}
gap_only_old=max(float(bounds(T)[1][1]) for T in F.values())
keepL=min(float(bounds(S[k])[0][1]) for k in (L,U))
collisionExclusionY={"allEarlier74FixedHighestY":doc(gap_only_old),"minY_of_localCandidateSet":doc(keepL),
   "positiveSeparationYOnlyEvenWhileLocalPlateRotates":doc(keepL-gap_only_old),
   "scope":"Only original 21 old fixed pieces, not cameras, motors, outside foundation coupling, people or later blanket coverage."}

tab={"source74Same":True,"physicalAcceptance":False,"poweredRelease":False,"separateZFootLoadDirectionNotMotorIntegrated":True,
 "retainedRealPart11478SourceSHA256":"61b24c21ff9f94a34efe16c178efc2c28b2d16b3d83c3e40c8010f1b987bd61e",
 "candidateNodes":N,"nominalYPlanesAndAxes":{
     "positiveZOriginalPadTopY":doc(B["Z-upper-stop-pad/1"][1][1]),
     "positiveZParkedSleeveBottomY":doc(B["Z-sleeve/1"][0][1]),
     "sameXOriginalLowerCollarTopY":doc(B["DK-cup-low-x-registration-half-bush-1-1--26"][1][1]),
     "sameXParkedSleeveBottomY":doc(B["X-sleeve/1/16"][0][1]),
     "lowerPlateY":list(map(doc,[B[L][0][1],B[L][1][1]])),
     "rootTwoActualPortsYZa":[[-136.,24.],[-136.,32.]],"localPointForLaterInputXYZ":[8.,-42.,64.]},
 "stockStatic":start,"nativeApproachPaths":entry,"fixedBaseForeignMatterStrictScreen":floorControl,"nativeOpenHoleProfiles":ports,
 "conditionalStatic74OnlyNoMotorSeparation":collisionExclusionY,
 "togetherPrescribedRiseThenFall_NotAnActuation":tracks,
 "positiveLowerContactIfSleeveHeld_AndReverseFunctionalCountercase":{"raise":rise,"lowerFromRaisedPinnedHalfSleeve":down},
 "cubeVerticalApproachWithTemporaryUpperAndLowerParts":case,
 "radiusChange_ifOutsidePlateStaysAttached":{k:doc(v) for k,v in [("old74",baseR),("withLower11478",max(baseR,
       float(np.linalg.norm(S[L][:,:,[0,2]],axis=2).max())))]},
 "lostBetweenFoundationAndLocalLiftingEye_xyz":list(np.array([8.,-42.,64.])-np.array([48.,-136.,64.])),
 "scope":"Native admitted orientation (not actual hardware). True fixed lower foundation and lower shoe are deliberately NOT connected. No powered A placement, no sidewalls/full upper grip, new floor anchor does not mean its loads are certified. Whole committed envelope with any proposed coupler not inferred."}
print(json.dumps(tab,sort_keys=True,indent=2))
