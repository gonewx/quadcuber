#!/usr/bin/env python3
"""A-input isolation and one actual stock closed-slot lift candidate; same 74 only."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from scipy.spatial.transform import Rotation

p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","priorCam","legacy600","slot41665"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def read(path,key):
    raw=path.read_bytes();v=hashlib.sha256(raw).hexdigest();assert key==v,(path,v);return raw
read(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r57=json.loads(read(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
r68=json.loads(read(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
r74=json.loads(read(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
rC=json.loads(read(a.priorCam,"0de062d6957351a57f0a42028fae7a4db4f895978e240a351d2cbb855b19a248"))
r600=json.loads(read(a.legacy600,"0a223732ca229ee877799d157881a953d1550c3ec4ad9faeb0245a623fe0dec5"))
Zhash="9aa2c4c1f839e9b1c11181144b82e47bb51a50f25998e282cac748560f7f96ba"
read(a.slot41665,Zhash)
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
o=q.b
with ZipFile(a.slot41665) as zip0:
    for link in zip0.namelist():
        ln=link.removeprefix("p/").removeprefix("parts/").lower()
        source=zip0.read(link).decode().splitlines()
        if ln=="41665.dat":o.ac.RAW[ln]=source
        else:o.ac.RAW.setdefault(ln,source)
def mesh(n):return o.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
V={k:T+[0.,-16.,0.] for k,T in q.V.items()}
ids={k:q.N[k]["partId"] for k in V}
for k,*_ in r68["replacementOldNewExtentY"]:del V[k],ids[k]
for k,n in (r57["placement"]|r68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):V[k]=mesh(n);ids[k]=n["partId"]
for k,n in r74["Z_stockAlternatives"].items():
    if k.startswith(("Z/actual4L/","Z-sleeve/")):V[k]=mesh(n);ids[k]=n["partId"]
for z,s in itertools.product((-16,16),(-1,1)):
    k=f"X-sleeve/{s}/{z}"
    V[k]=mesh(dict(id=k,parent="frame",partId="32123a",meshId="32123a.dat",color=14,
       position=[s*32.,-38.,float(z)],quaternion=q.d.rot("x",90),includeInBom=True))
    ids[k]="32123a"
assert len(V)==len(ids)==74
assert {"95658","50450","60483"}.isdisjoint(ids.values())
BI={k:bounds(T) for k,T in V.items()}
def rnd(x):return round(float(x),9)
def hit(A,B,ab=None,bb=None):
    l,h=ab or bounds(A);m,n=bb or bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1e-7 else None
# 41665 slot 0..20 LDU is on the source axis X, centred at z=-4 after CV conversion.
slotCenterLocal=np.array([0.,0.,-4.])
N={}
S={}
Q0 = [np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]]),
      np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])]
routes={}
for mark,(ax,Q) in zip(("Xside","Zside"),((0,Q0[0]),(2,Q0[1]))):
    for Y in (-44.,-40.,-38.,-32.):
        c=np.array([32.,Y,16.] if ax==0 else [8.,Y,32.])
        k=f"{mark}/{Y}"
        p0=(c-Q@slotCenterLocal).tolist()
        n=dict(id=k,parent="frame",partId="41665",meshId="41665.dat",color=14,
          position=p0,quaternion=Rotation.from_matrix(Q).as_quat().tolist(),conceptNoMount=True)
        N[k]=n;S[k]=mesh(n)
        routes[k]={"profile_axis":ax,"ownKey":"X-long-key-3705/1/16" if ax==0 else "Z/actual4L/1",
                   "sameNativeSleeve":"X-sleeve/1/16" if ax==0 else "Z-sleeve/1",
                   "slotCentreXYZ":c.tolist(),
                   "stockBoundingBox":[z.round(8).tolist() for z in bounds(S[k])]}
def off(k,poses,parts):
    A=S[k];l,h=bounds(A);out={}
    for i,q0 in enumerate(poses):
        shift=np.asarray(q0)
        for j in parts:
            if j not in out and (w:=hit(A+shift,V[j],(l+shift,h+shift),BI[j])) is not None:
                out[j]={"sample":i,"shiftMm":shift.round(8).tolist(),"XYZmm":w}
        if out:break
    return out
# A single candidate, representative X and Z identical phase; test seating and outward paths.
scan={}
for k,d in routes.items():
    u=np.eye(3)[d["profile_axis"]]
    seq=np.linspace(0.,28.,141)
    a0=S[k]
    p0=d["ownKey"]
    fit=off(k,[u*0.],V)
    A=off(k,seq[::-1,None]*np.eye(3)[1],V)
    X=off(k,seq[::-1,None]*u,V)
    Xv=off(k,seq[::-1,None]*-u,V)
    bare=off(k,np.linspace(0.,10.,201)[:,None]*u,{p0})
    negative=off(k,np.linspace(0.,-10.,201)[:,None]*u,{p0})
    after=off(k,seq[:,None]*np.eye(3)[1],V)
    scan[k]={"static":fit,"enterFromAbove":A,"enterFromExterior":X,"enterOppositeRadialSign":Xv,
             "bareKeyOnlyFreeLashSamplePositive":bare,"bareKeyOnlyFreeLashSampleNegative":negative,
             "releaseFromStaticToPositiveY":after}
# Close class as derived from the actual part source: straight axis aperture, not stepped state memory.
def ray_Y(T,p):
    t=T[:,:,[0,2,1]].copy();t[:,:,:2]-=p
    A=t[:,0,:2];U=t[:,1,:2]-A;V=t[:,2,:2]-A
    d=U[:,0]*V[:,1]-U[:,1]*V[:,0]
    d0=np.where(abs(d)>1e-9,d,1.)
    a=(-A[:,0]*V[:,1]+A[:,1]*V[:,0])/d0
    b=(-U[:,0]*A[:,1]+U[:,1]*A[:,0])/d0
    broad=(abs(d)>1e-9)&(a>1e-6)&(b>1e-6)&(a+b<1.-1e-6)
    y=t[:,0,2]+a*(t[:,1,2]-t[:,0,2])+b*(t[:,2,2]-t[:,0,2])
    return np.unique(np.round(y[broad],8)).tolist()
slotSample={}
for mark in ("Xside","Zside"):
    k=f"{mark}/-38.0"; c=np.array(routes[k]["slotCentreXYZ"])[[0,2]]
    i=0 if mark=="Xside" else 1
    z=np.eye(2)[1-i]
    probes={}
    for d in (-2.66,-2.55,-2.50,0.,2.50,2.55,2.66):
        probes[str(d)]=ray_Y(S[k],c+.041*np.eye(2)[i]+(.007+d)*z)
    slotSample[k]={"trueAcrossStraightBodyProbe":probes,
      "slotCenterLongitudinalRayMarch":{str(a0):ray_Y(S[k],c+a0*np.eye(2)[i]+.052*z)
        for a0 in (-7.,-6.6,-6.5,-6.4,-4.,0.,4.,6.4,6.5,6.6,7.)}}
# Same 32123a profiles at facing heads in existing 74: native contact without a phantom lip.
def slice_bounds(T,y):
    pts=[]
    for t in T:
        for v,w in itertools.combinations(t,2):
            z=w[1]-v[1]
            if abs(v[1]-y)<1.e-8:pts.append(v)
            if z and 0<(y-v[1])/z<1:pts.append(v+(w-v)*(y-v[1])/z)
    if not pts:return None
    t=np.array(pts)
    return [rnd(t[:,i].max()-t[:,i].min()) for i in (0,2)]
profile={}
for j in ("X-sleeve/1/16","Z-sleeve/1","DK-cup-low-x-registration-half-bush-1-1--26"):
    l,h=BI[j]
    profile[j]={"YMinMax":[rnd(l[1]),rnd(h[1])],
        "nativeHorizontalSliceWidthsMm": {str(rnd(y)):slice_bounds(V[j],float(y)) for y in np.linspace(l[1],h[1],9)}}
# End/phase truth required even if a future slot physically fits.
laws={
 "correct": ["both_radial_ready_with_real_seat_and_B_stopped","raise_sleeves_with_positive_return","hold_or_turn_only_after_A_retires"],
 "return": ["B_stopped","sleeves_passively_or_positively_back_down","then_release_radial_guide"],
 "missing_on_this_model":"No physical A input identity, stop or selectable follow/pull piece in same74; no gate coupling an actually centered workpiece and all six raised sleeves. A clearance curve only gives possible geometry, not phase order.",
 "single_slot_counterexample":"A bare key can be within the same straight channel before and after lateral play without radial completion. The slot alone observes neither a seated cube nor whether all sleeves are at low/locked. The proposed stock piece is not allowed to tunnel through a seated collar.",
 "legacy_not_reused":{
   k:r600["installed_native_CAD_parent_geometry"][k] for k in ("motor-rocker","input-cross-shaft","A-keyed-and-offset-factory","A-transmit-offset-round","jaw-pinion","jaw-left","jaw-right")
 },
 "earlierSufficientCamOnly":rC["minimumReuseFunctions"]}
output={
  "physicalAcceptance":False,"poweredRelease":False,"source74NoLegacyMotorOrCarrier":True,
  "installedStockCountsSame74":{k:list(ids.values()).count(k) for k in sorted(set(ids.values()))},
  "same74ExistingSleeveGeometry":{"nominalSynchronousYUpAndDownDegreeOfFreedomOnlyMm":4.,
     "priorAuditNativeUnintendedPairs":r74["prescribedSixSynchronousNotActuatedFull4mmUpAndDown"]["firstNativeStrictIntersections"],"realInputOnAnySleeve":False},
  "pathConvention":"Each signed path records the earliest strict sample, including co-first pairs; no later-pair clearance is claimed.",
  "slotDefinitionSourceSHA256":Zhash,"stockSlotPositionHypotheses_onlyNotMultipleBOM":N,
  "actualSlotRealCrossingAxesAtRepresentativePosition":slotSample,
  "sideContexts":routes,"one41665CandidateForEachRealContactPair":scan,"actualBushingNativeCrossSections":profile,
  "phaseRequirements":laws,
  "disposition":"HOLD. Stock geometry use only. No fake actuator or motor, no statement that extra hardware is inherently required."}
print(json.dumps(output,sort_keys=True,indent=2))
