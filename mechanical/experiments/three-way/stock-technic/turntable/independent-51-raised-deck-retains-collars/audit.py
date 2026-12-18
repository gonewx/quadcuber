#!/usr/bin/env python3
"""Independent 51: lift the load plane by one true stock beam; retain former collar and bearing geometry."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
p.add_argument("dock",type=Path);p.add_argument("correction",type=Path)
a=p.parse_args()
stamp=hashlib.sha256((a.dock/"bowl94-subassembly.mpd").read_bytes()).hexdigest()
assert stamp=="779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e",stamp
sys.path.insert(0,str(a.dock.resolve()))
sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
I={k:T+[0.,-16.,0.] for k,T in q.V.items()}
F={k:I[k] for k in q.F};R={k:I[k] for k in q.R};assert len(I)==51
N={}
V={}
M={}
def put(k,num,xyz,rot):
    n=dict(id=k,parent="frame",position=list(xyz),quaternion=rot,partId=str(num),meshId=str(num)+".dat",
           color=14 if num==32524 else 0,includeInBom=True)
    N[k]=n
    V[k]=q.b.mv(n,{"frame":q.N["frame"],k:n},q.j0)
    return k
for z in (-16,16):
    rail=put(f"raised-7L/{z}",32524,[0.,-40.,z],q.d.rot("y",90))
    for x in (-16,16):
        k=put(f"stack-2780/{x}/{z}",2780,[x,-44.,z],q.d.rot("z",90))
        M[k]=(rail,f"DK-cup-9L-bearing-bed-{z}")
I2=I|V
B={k:bounds(T) for k,T in I2.items()}
def strict(A,B):
    l,h=bounds(A);m,n=bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1e-7 else None
static={}
plan={}
for k,j in itertools.combinations(I2,2):
    if k not in V and j not in V:continue
    if (w:=strict(I2[k],I2[j])) is not None:
        a=plan if j in M.get(k,()) or k in M.get(j,()) else static
        a[k+" + "+j]=w
oldends={k:float(B[k][1][1]) for k in R if "registration-half-bush" in k or "true-Z-stop" in k}
rotors_max_y={k:float(B[k][1][1]) for k in R|V}
upper_min_y=min(B[k][0][1] for k in V)
floor=-36.
def ray(T,x,z):
    r=T[:,:,[0,2]]-[x,z]
    a=r[:,0];u=r[:,1]-a;v=r[:,2]-a
    d=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    k=abs(d)>1e-10;e=np.where(k,d,1.)
    p=(-a[:,0]*v[:,1]+a[:,1]*v[:,0])/e
    s=(-u[:,0]*a[:,1]+u[:,1]*a[:,0])/e
    k=k&(p>1e-6)&(s>1e-6)&(p+s<1.-1e-6)
    y=T[:,0,1]+p*(T[:,1,1]-T[:,0,1])+s*(T[:,2,1]-T[:,0,1])
    return np.unique(np.round(y[k],8)).tolist()
bore={};surface={}
for z in (-16,16):
    k=f"raised-7L/{z}";old=f"DK-cup-9L-bearing-bed-{z}"
    for x in (-16,16):
        for j in (k,old):
            bore[f"{j}/{x}"]={"core":[ray(I2[j],x+u,z+t) for u,t in ((.081,.123),(-.127,.091),(.213,.371))],
                                "radialR2.9":[ray(I2[j],x+2.9*math.sin(i),z+2.9*math.cos(i)) for i in (.23,1.01,2.04,2.62,3.36,4.24,5.29,6.06)]}
    for x in (-13.,13.):
        for dz in (-2.7,2.7):
            surface[f"{x}/{z+dz}"]=ray(V[k],x,z+dz)
# Some geometrically local lower rail features might challenge the quarter-turn; no motor or gear exists.
Fley=max(float(B[k][1][1]) for k in F)
rot_new_min=upper_min_y
fixed_clear_GUARANTEE=rot_new_min-Fley
def clip(P,i,v,sign):
    if not len(P):return []
    out=[];p=P[-1];s=(p[i]-v)*sign>=0.
    for q in P:
        t=(q[i]-v)*sign>=0.
        if t!=s:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,s=q,t
    return out
def within(T,Y,a=0.,x=0.,z=0.,dy=0.):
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
            if ((g>low+1.e-7)&(g<high-1.e-7)).all():return (g@U.T+e).round(8).tolist()
    return None
def case(seq, f, x,z,aa):
    h=28.*sum(abs(i) for i in (math.cos(math.radians(aa)),math.sin(math.radians(aa))))
    out={}
    for i,u in enumerate(seq):
        low=np.array([x-h,f+u,z-h]);hi=np.array([x+h,f+56.+u,z+h])
        for k,T in I2.items():
            if k in out:continue
            l,B0=B[k]
            if np.maximum(l-hi,low-B0).max()>=-1e-7:continue
            if (w:=within(T,(f,f+56.),aa,x,z,float(u))) is not None:
                out[k]={"step":i,"remainingY":float(u),"XYZmm":w}
    return out
fdrop={}
for profile,x,z,aa in (("center",0.,0.,0.),("two+.50_yaw+1",.5,.5,1.),("two-.50_yaw-1",-.5,-.5,-1.),
                         ("z+2",0.,2.,0.),("z-2",0.,-2.,0.)):
    fdrop[profile]=case(np.linspace(24.,0.,97),floor,x,z,aa)
slide={}
for ax in (0,1):
    for s in (-1,1):
        verdict={}
        for i,t in enumerate(np.linspace(0.,16.,65)):
            x,z=[float(t*s*int(j==ax)) for j in (0,1)]
            h=case([0.],floor,x,z,0.)
            if h:verdict[i]={"offset":float(t*s),"parts":h}
        slide[str(ax)+"/"+str(s)]=verdict
# Add only the pedestal to the stationary rotor, without moving original fitted collars or bearing.
def assemble():
    live=I.copy();out={}
    for k,T in V.items():
        history={"mating":{},"foreign":{}}
        l,h=B[k]
        for i,y in enumerate(np.linspace(24.,0.,97)):
            shift=[0.,y,0.]
            n0,n1=l+shift,h+shift
            for j,U in live.items():
                m0,m1=B[j]
                if np.maximum(m0-n1,n0-m1).max()>=-1e-7:continue
                fit=j in M.get(k,())
                s="mating" if fit else "foreign"
                if j in history[s]:continue
                if w:=crossing(T+shift,U):history[s][j]={"remainingY":float(y),"sample":i,"XYZmm":w}
        out[k]=history
        live[k]=T
    return out
assembly=assemble()
summary={"physicalAcceptance":False,"poweredRelease":False,"source51":stamp,"all51Retained":True,
         "ringAxisAndModelsUnchanged":["18938","18939"],"retainedAllPositiveAndNegativeBounds":oldends,
         "stockAdded":{"32524":2,"2780":4},"placement":N,"currentNewNominalFloorY":floor,
         "priorCubeBottomY":-44.,"currentIdealD_M":floor+56./3.,"currentIdealM_U":floor+112./3.,
         "maxYOfEveryRotatingPart":rotors_max_y,"staticForeign":static,"staticIntended":plan,
         "deckAndBaseTrueHoleRays":bore,"verticalSupportRays":surface,"emptyAssembly_97poses":assembly,
         "rotatingAdditionsMinFixedClearanceAllAnglesYOnly":round(fixed_clear_GUARANTEE,8),
         "openTopRigidPath97samples":fdrop,"pureHorizontalEscape65samples":slide,
         "scope":"Seat only. No upper clamp, control, physical retention, torque or real operating test. No borrowing other variants."}
print(json.dumps(summary,indent=2,sort_keys=True))
