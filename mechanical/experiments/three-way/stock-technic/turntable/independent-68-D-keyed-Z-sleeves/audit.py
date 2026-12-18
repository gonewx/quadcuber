#!/usr/bin/env python3
"""Separate Z key sleeve candidate: match verified X OEM parts, prove angles/retention limits."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","priorSleeves"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def pin(path,sha):
    u=path.read_bytes();d=hashlib.sha256(u).hexdigest();assert d==sha,(path,d);return u
pin(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r57=json.loads(pin(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
r68=json.loads(pin(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
r74=json.loads(pin(a.priorSleeves,"05690c0f7d688ec17eb492e6f1648ec0464493359308252925f5ab657df370b3"))
sys.path.insert(0,str(a.dock.resolve()))
sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as b
from native_check import bounds,crossing
G=b.b
q90=b.d.rot("z",90)
qC=b.d.rot("x",90)
def mesh(n):return G.mv(n,{"frame":b.N["frame"],n["id"]:n},b.j0)
newstock={}
def put(k,stock,p,Q):
    n=dict(id=k,partId=str(stock),meshId=f"{stock}.dat",color=14,
           position=list(p),quaternion=Q,parent="frame",includeInBom=True)
    newstock[k]=n
    return mesh(n)
V={k:T+[0.,-16.,0.] for k,T in b.V.items()}
for k,*_ in r68["replacementOldNewExtentY"]:del V[k]
for k,n in (r57["placement"]|r68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):V[k]=mesh(n)
assert len(V)==66
X={k:mesh(n) for k,n in r74["positionsA_openFloorB_seatedC_localRiseOnly"].items() if k[0]=="X"}
YTOP=-36.
DM=YTOP+56./3.
OLD={k:bounds(T) for k,T in (V|X).items()}
def doc(x):return round(float(x),9)
def pair(A,B):
    l,h=bounds(A);m,n=bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1.e-7 else None
def scan(T,route,others):
    out={}; l,h=bounds(T)
    r={k:bounds(U) for k,U in others.items()}
    for i,pos in enumerate(route):
        for k,T0 in others.items():
            m,n=r[k]
            if np.maximum(l+pos-n,m-h-pos).max()>=-1.e-7:continue
            if (u:=crossing(T+pos,T0)) is not None:
                w=out.setdefault(k,{"first":[i,pos.tolist(),u],"last":None,"seen":0})
                w["last"]=[i,pos.tolist(),u];w["seen"]+=1
    return out
Z={}
kZ={}
meshCases={}
for tag,stock,y in (("actual4L",3705,-48.),("shorter3L",4519,-44.)):
    keys={};sleeves={}
    for s in (-1,1):
        k=f"Z/{tag}/{s}"
        keys[k]=put(k,stock,[8.,y,32.*s],q90)
        j=f"Z-sleeve/{s}"
        if j not in Z:Z[j]=put(j,"32123a",[8.,-38.,32.*s],qC)
        sleeves[j]=Z[j]
    audit={}
    for s in (-1,1):
        k=f"Z/{tag}/{s}";j=f"Z-sleeve/{s}"; tv=keys[k]
        pad=f"Z-upper-stop-pad/{s}"
        fit=(pad,"Z-stock-11L-spine")
        W=V|X|keys|sleeves
        del W[k]
        zero={h:w for h,T in W.items() if (w:=pair(tv,T)) is not None}
        alignment=[{q:[doc(max(B[0][1],min(tv[:,:,1].ravel()))),
                       doc(min(B[1][1],max(tv[:,:,1].ravel())))]} for q in fit if (B:=bounds(V[q])) is not None]
        top=scan(tv,np.linspace(40.,0.,161)[:,None]*[0.,1.,0.],W)
        below=scan(tv,np.linspace(-40.,0.,161)[:,None]*[0.,1.,0.],W)
        noZ=V|X|keys|sleeves;del noZ[j]
        sleeve=scan(sleeves[j],np.linspace(0.,4.,81)[:,None]*[0.,1.,0.],noZ)
        carry=[h for h,T in V.items() if h in fit and abs(np.array(bounds(T))[1,1]-np.array(bounds(T))[0,1])>0]
        audit[str(s)]={"keyMinMaxY":[doc(min(tv[:,:,1].ravel())),doc(max(tv[:,:,1].ravel()))],
            "axialEnvelopeOverlapOnlyY_intervals":alignment,
            "feasibleNamedShearSupports":carry,
            "staticStrict":zero,
            "fromTopAndReverse161Samples":top,
            "fromBelowAndReverse161Samples":below,
            "workingSleeveRaise81Samples":sleeve}
    meshCases[tag]=audit
    kZ[tag]=keys
# Geometric phi gate for the actual X and a hypothetical physically-latched Z key pair.
# Signed margin at same-frame measured centre offsets, no invented actuation.
def clip(P,i,z,s):
    if not len(P):return []
    out=[];p=P[-1];t=(p[i]-z)*s>=0.
    for q in P:
        u=(q[i]-z)*s>=0.
        if t!=u:out.append(p+(q-p)*(z-p[i])/(q[i]-p[i]))
        if u:out.append(q)
        p,t=q,u
    return out
def inside(T,x,z,yaw,cubeAbove=0.):
    U=Rotation.from_euler("y",yaw,degrees=True).as_matrix()
    e=np.array([x,cubeAbove,z]);W=(T-e)@U
    lo=np.array([-28.,YTOP,-28.]); hi=np.array([28.,DM,28.])
    for t in W[((W.max(1)>lo+1.e-7)&(W.min(1)<hi-1.e-7)).all(1)]:
        vv=list(t)
        for i in range(3):
            vv=clip(clip(vv,i,lo[i],+1),i,hi[i],-1)
            if not vv:break
        if vv:
            g=np.mean(vv,axis=0)
            if ((g>lo+1.e-7)&(g<hi-1.e-7)).all():
                v=g@U.T+e
                face=min((abs(g[i]-c[i]),i,np.sign(g[i])) for i in (0,2) for c in (lo,hi))
                n=-np.eye(3)[face[1]]*face[2]@U.T
                return {"surfaceWitnessXYZmm":v.round(8).tolist(),
                        "nearbyIdealFaceProjectionOnlyYMomentArmMm":doc(np.cross(v-e,n)[1])}
    return None
workX={k:T+[0.,4.,0.] for k,T in X.items()}
workZ={k:T+[0.,4.,0.] for k,T in Z.items()}
ranges={}
travel={}
for x,z in itertools.product((-.15,0.,.15),repeat=2):
    R={}
    for subset,label in ((workX,"onlyX"),(workZ,"onlyZ"),(workX|workZ,"togetherGeomOnly")):
        W=[]
        for s in (-1,1):
            hit=None
            for g in np.arange(0.,4.0001,.025):
                f=s*g
                for k,T in subset.items():
                    if (m:=inside(T,x,z,f)) is not None:
                        hit={"deg":doc(f),"stock":k,**m};break
                if hit:break
            W.append(hit)
        R[label]={"negativePositive":W,"fullReverseDeadSpaceDeg":doc(W[1]["deg"]-W[0]["deg"]) if all(W) else None}
    travel[f"{x}/{z}"]=R
for group in ("onlyX","onlyZ","togetherGeomOnly"):
    val=[v[group] for v in travel.values()]
    a0=[abs(z["deg"]) for v in val for z in v["negativePositive"] if z]
    ds=[v["fullReverseDeadSpaceDeg"] for v in val if v["fullReverseDeadSpaceDeg"] is not None]
    ranges[group]={"firstAbsRangeDeg":[min(a0),max(a0)] if a0 else None,
        "fullReverseDegRange":[min(ds),max(ds)] if ds else None}
def rayY(T,x,z):
    r=T[:,:,[0,2]]-[x,z]
    a=r[:,0];u=r[:,1]-a;v=r[:,2]-a
    d=u[:,0]*v[:,1]-u[:,1]*v[:,0];e=np.where(abs(d)>1.e-10,d,1.)
    c=(-a[:,0]*v[:,1]+a[:,1]*v[:,0])/e
    f=(-u[:,0]*a[:,1]+u[:,1]*a[:,0])/e
    k=(abs(d)>1.e-10)&(c>1.e-6)&(f>1.e-6)&(c+f<1.-1.e-6)
    y=T[:,0,1]+c*(T[:,1,1]-T[:,0,1])+f*(T[:,2,1]-T[:,0,1])
    return np.unique(np.round(y[k],8)).tolist()

contact_reaction={}
axial_bypass_closed={}
all_axes={**{k:v for k,v in V.items() if k.startswith("X-long-key-3705/")},**kZ["actual4L"]}
all_sl=workX|workZ
for k,A in all_axes.items():
    h=k.split("/")
    isX=k.startswith("X-")
    if isX:
        s,z=int(h[1]),int(h[2]);x=32*s
        l=f"DK-cup-outboard-original-6536-{s}-{z//16}"
        u=f"DK-cup-9L-bearing-bed-{z}"
        own=f"X/{s}/{z}";axis=[1.,0.,0.]
    else:
        s=int(h[2]);x,z=8.,32*s
        l="Z-stock-11L-spine";u=f"Z-upper-stop-pad/{s}"
        own=f"Z-sleeve/{s}";axis=[0.,0.,1.]
    crowd=(V|all_axes|all_sl).copy()
    del crowd[k]
    keys={}
    for j in (u,l):
        t=V[j]
        keys[j]={"center":[rayY(t,x+dx,z+dz) for dx,dz in ((.08,.12),(-.13,.09),(.21,.37))],
                 "shell_r2.9":[rayY(t,x+2.9*math.sin(a),z+2.9*math.cos(a)) for a in (.23,1.01,2.04,2.62,3.36,4.24,5.29,6.06)]}
    witness={}
    for sign in (-1,1):
        row={}
        for j,T in ((u,V[u]),(l,V[l])):
            for i,d in enumerate(np.linspace(0.,.8,81)):
                sh=np.asarray(axis)*sign*d
                if (v:=pair(A+sh,T)) is not None:
                    row[j]={"step":i,"mm":doc(sign*d),"XYZmm":v};break
        witness[str(sign)]=row
    contact_reaction[k]={"supportRays":keys,"bilateralLateralKeyToHoleContacts":witness,
        "nominalPushYBand":[-36.,-32.],"idealUpperLowerReactionsPerSignedUnitLateralForce":{"upper":[-3.,-2.5],"lower":[1.5,2.0]}}
    axial_bypass_closed[k]={str(sign):scan(A,np.linspace(0.,40.*sign,161)[:,None]*[0.,1.,0.],crowd) for sign in (-1,1)}
simultaneous={}
moving=X|Z
stationary=V|kZ["actual4L"]
fixedBb={k:bounds(V) for k,V in stationary.items()}
seq=np.r_[np.linspace(0.,4.,81),np.linspace(4.,0.,81)[1:]]
inner={}
for i,y in enumerate(seq):
    v=np.array([0.,y,0.])
    M={k:T+v for k,T in moving.items()}
    for k,T in M.items():
        l,h=bounds(T)
        for j,A in stationary.items():
            idx=k+"/"+j
            if idx in inner:continue
            u,z=fixedBb[j]
            if np.maximum(l-z,u-h).max()>=-1.e-7:continue
            if (w:=crossing(T,A)) is not None:inner[idx]=[i,doc(y),w]
    for k,j in itertools.combinations(M,2):
        idx=k+"/"+j
        if idx in inner:continue
        if (w:=pair(M[k],M[j])) is not None:inner[idx]=[i,doc(y),w]
for name,x,z,angle,y_lift in (("seated nominal",0.,0.,0.,0.),("seated near",.15,-.15,.5,0.),
    ("not seated +8 and nominal horizontal",0.,0.,0.,8.),
    ("not seated +1 and displaced X+.5",.5,0.,0.,1.),
    ("seated displaced +.5",.5,.5,1.,0.),
    ("seated displaced -.5",-.5,-.5,-1.,0.),
    ("lag +2deg",0.,0.,2.,0.),("lag -2deg",0.,0.,-2.,0.)):
    obs={}
    for i,y in enumerate(seq):
        for k,T in moving.items():
            if k in obs:continue
            if pt:=inside(T+[0.,y,0.],x,z,angle,y_lift):
                obs[k]={"sample":i,"riseMm":doc(y),**pt}
    simultaneous[name]={"conditionsAndKnownUnknown":[x,z,angle,y_lift],"firstCubeIntersectionPerSleeve":obs}
angle=math.radians(2.85)
result={"physicalAcceptance":False,"poweredRelease":False,"Z_stockAlternatives":newstock,
        "twoActualZLengthTopologies":meshCases,
        "prescribedSixSynchronousNotActuatedFull4mmUpAndDown":
            {"samples":len(seq),"stepMm":.05,"firstNativeStrictIntersections":inner,"cubeCounterexamples":simultaneous},
        "centeredReverse2.85degMarkerModelOnly":
            {"atRadius28ChordMm":doc(56.*math.sin(angle/2.)),
             "atRadius28ArcMm":doc(28.*angle),
             "normalAtZ16LeverChordMm":doc(32.*math.sin(angle/2.))},
        "confirmedMeshSidewaysReaction_StaysUnloaded":contact_reaction,
        "independentAxleEscapeWithSleevesInWorkPose":axial_bypass_closed,
        "postLiftCounterfactualD_MLowBoundMm":
            doc(DM-max(bounds(T)[1][1] for T in (workX|workZ).values())),
        "9SignedOffsets_ranges_first_contact_nominal_only":ranges,
        "9SignedOffsets_first_contact_yaw_sampleDeg":.025,
        "9SignedOffsets_first_contact":travel,
        "limits":"No actuator, retention under gravity or vibration, gear pitch, or measured installation. Form fit only; signed ideal face lever not actual torque or force. No B while sleeves moving; old 32054 retain as part of unchanged 51 only."}
print(json.dumps(result,indent=2,sort_keys=True))
