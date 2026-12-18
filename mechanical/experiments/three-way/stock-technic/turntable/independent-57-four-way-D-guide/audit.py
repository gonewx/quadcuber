#!/usr/bin/env python3
"""Stock-only X/Z D stop screen. Same raised 57 cup deck; old 4519 links exchanged for 3705."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57"):
    p.add_argument(k,type=Path)
a=p.parse_args()
mpd=hashlib.sha256((a.dock/"bowl94-subassembly.mpd").read_bytes()).hexdigest()
assert mpd=="779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e",mpd
prior=a.prior57.read_bytes()
hp=hashlib.sha256(prior).hexdigest()
assert hp=="64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a",hp
F57=json.loads(prior)
sys.path.insert(0,str(a.dock.resolve()))
sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
OR=q.b
V0={k:T+[0.,-16.,0.] for k,T in q.V.items()}
q90=q.d.rot("z",90)
F={k:V0[k] for k in q.F}
R0={k:V0[k] for k in q.R}
N={}
new={}
bare57={}
fit={}
gX={}
gZ={}
FLOOR=-36.
DM=FLOOR+56./3.
TOP=FLOOR+56.
def mesh(n):
    return OR.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
for k,n in F57["placement"].items():
    bare57[k]=mesh(n)
assert len(bare57)==6
def put(k,part,xyz,Q=q.d.I):
    n=dict(id=k,parent="frame",position=list(xyz),quaternion=Q,partId=str(part),
        meshId=f"{part}.dat",color=0 if part in (2780,3705,32054) else 14,includeInBom=True)
    N[k]=n;new[k]=mesh(n)
    return k
dropped=[]
for s in (-1,1):
    for z in (-16,16):
        m=z//16
        old=f"DK-cup-vertical-positive-key-{s}-{m}"
        c=put(f"X-long-key-3705/{s}/{z}",3705,[s*32,-48.,z],q90)
        r0=bounds(R0[old]);r1=bounds(new[c])
        dropped.append([old,r0[0][1],r0[1][1],r1[0][1],r1[1][1]])
        del R0[old]
        gX[c]=new[c]
        fit[c]=(f"DK-cup-outboard-original-6536-{s}-{m}",f"DK-cup-9L-bearing-bed-{z}",
                f"DK-cup-low-x-registration-half-bush-{s}-{m}--46",f"DK-cup-low-x-registration-half-bush-{s}-{m}--26")
spine=put("Z-stock-11L-spine",32525,[8.,-56.,0.])
for sg in (-1,1):
    rot=s=sg
    ext=put(f"Z-upper-stop-pad/{sg}",32523,[8.,-48.,32.*sg])
    for zz in (24,40):
        k=put(f"Z-pad-return/{sg}/{zz}",2780,[8.,-52.,sg*zz],q90)
        fit[k]=(spine,ext)
    k=put(f"Z-native-base-pin/{sg}",2780,[8.,-52.,16.*sg],q90)
    fit[k]=(spine,f"DK-cup-9L-bearing-bed-{16*sg}")
    k=put(f"Z-upper-32054/{sg}",32054,[8.,-40.,32.*sg],q90)
    fit[k]=(ext,spine)
    gZ[k]=new[k]
R=R0|bare57|new
I=F|R
B={k:bounds(T) for k,T in I.items()}
def strict(A,B):
    l,h=bounds(A);m,n=bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1e-7 else None
static,plan={},{}
for k,j in itertools.combinations(I,2):
    if k not in new and j not in new:continue
    if (w:=strict(I[k],I[j])) is not None:
        a=plan if j in fit.get(k,()) or k in fit.get(j,()) else static
        a[k+" + "+j]=w
print("static:",static,file=sys.stderr)
def Ypath(k,others,sign):
    ray={};nom={}
    T=I[k];l,h=B[k]
    for i,y in enumerate(np.linspace(sign*40.,0.,161)):
        s=np.array([0.,y,0.])
        for j in sorted(others):
            m,n=B[j]
            dst=nom if j in fit.get(k,()) else ray
            if j in dst or np.maximum(l+s-n,m-h-s).max()>=-1e-7:continue
            if (w:=crossing(T+s,I[j])) is not None:dst[j]={"Ymm":float(y),"sample":i,"XYZmm":w}
    return {"foreign":ray,"fits":nom}
installX={}
for k in gX:
    installX[k]={str(s):Ypath(k,set(I)-{k},s) for s in (-1,1)}
# Lower spine then two true upper pads, then true old-deck and pad return pins,
# then each Z pin; this is a sampled installation attempt, not a press test.
installZ={}
live=set(I)-set(new)|set(gX)
ks=[spine]+[k for k in new if k.startswith("Z-upper-stop-pad/")]+[k for k in new if k.startswith(("Z-pad-return/","Z-native-base-pin/"))]+list(gZ)
for k in ks:
    installZ[k]={str(s):Ypath(k,live,s) for s in (-1,1)}
    live.add(k)

def linear_stock_path(k, delta, live):
    T=I[k];l,h=B[k];seen={}
    for i,f in enumerate(np.linspace(1.,0.,161)):
        v=np.asarray(delta)*f
        for j in sorted(live):
            m,n=B[j]
            if j in seen or np.maximum(l+v-n,m-h-v).max()>=-1e-7:continue
            if (w:=crossing(T+v,I[j])) is not None:
                seen[j]={"sample":i,"remainingShift":v.round(5).tolist(),"XYZmm":w}
    return seen

unmodifiedCup=set(R0)|set(gX)
bareOff=unmodifiedCup-{k for k in unmodifiedCup if "9L-bearing-bed" in k or "Z-return-peg" in k}
refit={}
refit["spine_whole_other_directions"]={name:linear_stock_path(spine,v,set(I)-set(new)) for name,v in
    (("+Z",(0.,0.,40.)),("-Z",(0.,0.,-40.)),("+X",(40.,0.,0.)),("-X",(-40.,0.,0.)))}
refit["spine_original_rotor_without_raised_deck_from_above"]=Ypath(spine,unmodifiedCup,1)
refit["spine_original_rotor_disconnected_both_9L_and_center_pins_above"]=Ypath(spine,bareOff,1)
refit["spine_original_rotor_disconnected_both_9L_and_center_pins_below"]=Ypath(spine,bareOff,-1)
refit["root_pins_probepath_before_y40_raised_pedestal_reinstalled"]={
    k:Ypath(k,unmodifiedCup|{spine},1) for k in N if k.startswith("Z-native-base-pin/")}
print("Z assembly segregated",refit,file=sys.stderr)
# Same layout, preinstall side keys and longitudinal Z ties before restoring the raised deck.
empty_live=set(I)-set(new)-set(bare57)
empty_steps={}
for k in gX:
    empty_steps[k]=Ypath(k,empty_live,1)
    empty_live.add(k)
empty_steps[spine]={"foreign":linear_stock_path(spine,[0.,0.,40.],empty_live),"fits":{}}
empty_live.add(spine)
for k in new:
    if not k.startswith(("Z-native-base-pin/","Z-upper-stop-pad/","Z-pad-return/","Z-upper-32054/")):continue
    if k.startswith(("Z-upper-stop-pad/","Z-pad-return/","Z-upper-32054/")):continue
    empty_steps[k]=Ypath(k,empty_live,1);empty_live.add(k)
for k in bare57:
    if k.startswith("stack-2780/"):
        _,x,z=k.split("/")
        fit[k]=(f"raised-7L/{z}",f"DK-cup-9L-bearing-bed-{z}")
    empty_steps[k]=Ypath(k,empty_live,1);empty_live.add(k)
for tag in ("Z-upper-stop-pad/","Z-pad-return/","Z-upper-32054/"):
    for k in new:
        if not k.startswith(tag):continue
        empty_steps[k]=Ypath(k,empty_live,1);empty_live.add(k)
assert empty_live==set(I)
print("complete empty modular order, foreign:",[(k,w["foreign"]) for k,w in empty_steps.items() if w["foreign"]],file=sys.stderr)
def clip(P,i,v,sign):
    if not len(P):return []
    out=[];p=P[-1];s=(p[i]-v)*sign>=0.
    for q in P:
        t=(q[i]-v)*sign>=0.
        if t!=s:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,s=q,t
    return out
def within(T,Y,a=0.,x=0.,z=0.,dy=0.,detail=False):
    e=np.array([x,dy,z]);U=Rotation.from_euler("y",a,degrees=True).as_matrix()
    W=(T-e)@U if a else T-e
    low,high=np.array([-28.,Y[0],-28.]),np.array([28.,Y[1],28.])
    cand=W[((W.max(1)>low+1.e-7)&(W.min(1)<high-1.e-7)).all(1)]
    for v in cand:
        pp=list(v)
        for i in range(3):
            pp=clip(clip(pp,i,low[i],+1),i,high[i],-1)
            if not pp:break
        if pp:
            g=np.mean(pp,axis=0)
            if ((g>low+1.e-7)&(g<high-1.e-7)).all():
                w=g@U.T+e
                if not detail:return w.round(8).tolist()
                near=min((abs(g[i]-edge[i]),i,float(np.sign(g[i]))) for i in (0,2) for edge in (low,high))
                _,i,j=near;ng=(-j*np.eye(3)[i])@U.T
                return {"XYZmm":w.round(8).tolist(),"nearbyInwardIdealFaceNormal_forLeverOnly":ng.round(8).tolist(),
                    "leverMm_notMaterialOrTorque":round(float(np.cross(w,ng)[1]),8)}
    return None
def case(samples,Y,parts,sk=0):
    out={}
    for i,(x,z,aa,dy) in enumerate(samples):
        h=28.*sum(abs(k) for k in (math.cos(math.radians(aa)),math.sin(math.radians(aa))))
        lo,hi=np.array([x-h,Y[0]+dy,z-h]),np.array([x+h,Y[1]+dy,z+h])
        for k in parts:
            if k in out:continue
            l,m=B[k]
            if np.maximum(l-hi,lo-m).max()>=-1e-7:continue
            if w:=within(I[k],Y,aa,x,z,dy,True):
                out[k]={"sample":i,"offsetXZmm":[float(x),float(z)],"angleDeg":float(aa),
                    "remainingY":float(dy),**w}
    return out
inlet={}
for name,x,z,aa in (("center",0.,0.,0.),("++0.50+1",.5,.5,1.),("--0.50-1",-.5,-.5,-1.),("+X0.50",.5,0.,0.),
                    ("-X0.50",-.5,0.,0.),("+Z2",0.,2.,0.),("-Z2",0.,-2.,0.)):
    inlet[name]=case([(x,z,aa,y) for y in np.linspace(24.,0.,97)],(FLOOR,TOP),I)
force={}
for s in (-1,1):
    for ax in (0,1):
        poi=[(s*t if ax==0 else 0.,s*t if ax==1 else 0.,0.,0.) for t in np.linspace(0.,3.,301)]
        force[f"linear/{ax}/{s}"]=case(poi,(FLOOR,DM),R)
    force[f"yaw/{s}"]=case([(0.,0.,s*t,0.) for t in np.linspace(0.,7.,281)],(FLOOR,DM),R)
gapY=min(DM-float(B[k][1][1]) for k in new)
def area(T,i,z):
    # Polygon clipping above the seat; min signed side in the effective D band.
    pts=[]
    for tr in T:
        pp=clip(list(tr),1,FLOOR,+1)
        pp=clip(pp,1,DM,-1)
        if len(pp):pts.extend(pp)
    A=np.asarray(pts)
    return {"minAbsoluteWorkingCoordMm":round(float(min(z*A[:,i])),8),
       "minY":round(float(min(A[:,1])),8),"maxY":round(float(max(A[:,1])),8)} if len(A) else None
sides={k:area(T,0,int(k.split("/")[1])) for k,T in gX.items()}|{k:area(T,2,int(k.split("/")[1])) for k,T in gZ.items()}
rotor_fixed={}
# Fixed Y separation where sufficient; true mesh samples for other native combinations.
for k,T in new.items():
    for j,A in F.items():
        l,h=B[k];m,n=B[j]
        if max(l[1]-n[1],m[1]-h[1])>=-1.e-7:continue
        for deg in np.arange(-180.,180.0001,.5):
            U=Rotation.from_euler("y",float(deg),degrees=True).as_matrix()
            if (w:=strict(T@U.T,A)) is not None:
                rotor_fixed[k+"+"+j]={"firstDeg_from_negative180":float(deg),"XYZmm":w};break
print("seam",gapY,"sides",sides,"native fixed collision",rotor_fixed,file=sys.stderr)
print("inlet:",[(k,v) for k,v in inlet.items() if v],file=sys.stderr)
print("stat and pack",len(R),len(F),len(plan),len(installX),len(installZ),file=sys.stderr)
evidence={
  "physicalAcceptance":False,"poweredRelease":False,"source51":mpd,"prior57":hp,
  "rotorCount":len(R),"fixedCount":len(F),"replacementOldNewExtentY":dropped,"placement":N,
  "minimumClearanceFromAnyNewStockToIdealD_M_atSameAxisMm":round(gapY,8),
  "staticUnexpected":static,"staticExpectedInterfaces":plan,
  "X_keysEachAxialAssembly161samplesBothSigns":installX,
  "Z_stackEachAxialAssembly161samplesBothSigns":installZ,
  "nativeFixedVersusNewRotorYaw721samplesWhenYNotSeparated":rotor_fixed,
  "clippedActualSides":sides,"isolatedRecoveryChecks_notWholeAssembly":refit,
  "emptyOrderStartingWithLegacyRingSeatedButRaisedDeckDetached":[[k,v] for k,v in empty_steps.items()],
  "cubeVerticalInOut97samples":inlet,"DLayerFirstDirectionalContact":force,
  "scope":"no upper clamp, motor, safe physical hold, stop-latch, actual axle/collar pull-out proof, or 600 parts"}
print(json.dumps(evidence,indent=2,sort_keys=True))
