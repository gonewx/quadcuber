#!/usr/bin/env python3
"""Independent 51 lower-cup only: stock X-wall reaction ends, exact contacts and pick out."""
import argparse, collections, hashlib, itertools, json, math, sys
from pathlib import Path

import numpy as np

args=argparse.ArgumentParser()
args.add_argument("dock",type=Path, help="original frozen independent-dock source directory")
args.add_argument("correction",type=Path,help="pinned original native mesh helpers")
a=args.parse_args()
p=a.dock.resolve()
identity=hashlib.sha256((p/"bowl94-subassembly.mpd").read_bytes()).hexdigest()
assert identity=="779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e",identity
sys.path[:0]=[str(p)]
sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as base
from native_check import bounds,crossing

V0={k:T+[0.,-16.,0.] for k,T in base.V.items()}
F={k:V0[k] for k in base.F}
R={k:V0[k] for k in base.R}
assert len(F)==21 and len(R)==30
floor,DM,MU,top=-44.,-44.+56./3.,-44.+112./3.,12.
original_poses={k:np.asarray(base.N[k]["position"])+[0.,-16.,0.] for k in V0}
d=base.d
OR=base.b
nativeX=d.rot("z",90)
vertical=[-.5,-.5,-.5,.5]
P=base.j0
C={}
new={}
fit={}
subgroups=collections.defaultdict(list)
def place(k,stock,xyz,q,group,fill=72):
    assert k not in new and (str(stock)+".dat") in OR.ac.RAW
    new[k]=dict(id=k,parent="frame",position=list(xyz),quaternion=q,partId=str(stock),
                meshId=str(stock)+".dat",color=fill,includeInBom=True)
    C[k]=OR.mv(new[k],{"frame":base.N["frame"],**new},P)
    subgroups[group].append(k)
    return k
for s in (-1,1):
    for z in (-16,16):
        o=f"DK-independent-9L-outer-bearing-leg-{s}-{z//16}"
        assert np.array_equal(original_poses[o],[s*32,-104,z]),(o,original_poses[o])
        c=place(f"outer-15L/{s}/{z}",32278,[s*48,-56,z],vertical,"tower")
        b=place(f"root-spacer/{s}/{z}",32523,[s*40,-96,z],vertical,"root-spacer")
        g=place(f"upper-spacer/{s}/{z}",32523,[s*40,-8,z],vertical,"upper-spacer")
        for y in (-104,-88):
            k=place(f"root-fastener/{s}/{z}/{y}",6558,[s*40,y,z],
                    d.I if s>0 else d.rot("y",180),"root-pin",0)
            fit[k]=(o,b,c)
        for y in (-16,0):
            k=place(f"lip-fastener/{s}/{z}/{y}",6558,[s*40,y,z],
                    d.I if s>0 else d.rot("y",180),"lip-pin",0)
            fit[k]=(f"upper-wall/{s}/{y}",g,c)
    for y in (-16,0):
        place(f"upper-wall/{s}/{y}",32316,[s*32,y,0],nativeX,"upper-wall",14)

B={k:bounds(T) for k,T in (V0|C).items()}
def strict(A,B):
    l,h=bounds(A);m,n=bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max() < -1e-7 else None

cat=collections.Counter(x["partId"] for x in new.values())
print(f"Building {len(V0)} stock legacy + {len(C)} added = {len(V0)+len(C)}",file=sys.stderr)

def path_pairs(A, others, move_list, allowed=()):
    hits={}
    accepted={}
    for i,pos in enumerate(move_list):
        v=A+pos
        l,h=bounds(v)
        for n in others:
            m,u=B[n]
            if np.maximum(l-u,m-h).max()>=-1e-7: continue
            table=accepted if n in allowed else hits
            if n in table: continue
            w=crossing(v,(V0|C)[n])
            if w is not None:table[n]={"sample":i,"shiftMm":np.round(pos,6).tolist(),"XYZmm":w}
    return {"nominalMates_firstsample":accepted,"foreign_firstsample":hits}

def hole_rays(T,p):
    # Exact point/cylindrical shell sample; confirms an open axis, not a production bore tolerance.
    t=(T-np.asarray(p))[:,:,[0,1,2]]
    a=t[:,0,1:]; v=t[:,1,1:]-a; w=t[:,2,1:]-a
    den=v[:,0]*w[:,1]-v[:,1]*w[:,0]
    good=np.abs(den)>1.e-10
    g=np.where(good,den,1.)
    ans=[]
    for yz in [(0.081,0.123),(-.127,.091),(.213,.371)]+[(2.85*math.cos(f),2.85*math.sin(f)) for f in (.21,.87,1.64,2.37,3.2,3.93,4.66,5.51,6.17)]:
        r=yz-a
        u=(r[:,0]*w[:,1]-r[:,1]*w[:,0])/g
        n=(v[:,0]*r[:,1]-v[:,1]*r[:,0])/g
        inside=good&(u>1e-6)&(n>1e-6)&(u+n<1.-1e-6)
        vs=t[:,0,0]+u*(t[:,1,0]-t[:,0,0])+n*(t[:,2,0]-t[:,0,0])
        ans.append(np.unique(np.round(vs[inside],5)).tolist())
    return {"core3":ans[:3],"wall_r2.85_9":ans[3:]}

stat,allowed={},{};
I=C|V0
for k,j in itertools.combinations(I,2):
    if k not in C and j not in C:continue
    if (w:=strict(I[k],I[j])) is not None:
        (allowed if (j in fit.get(k,()) or k in fit.get(j,())) else stat)[k+" + "+j]=w
print("static foreign",stat,"intended",len(allowed),file=sys.stderr)
rays={}
for k,kjs in fit.items():
    # Sample actual holes in all three matched parts at their own X centres.
    for j in kjs:
        ip=(new.get(j) or base.N[j])["position"]
        p=[ip[0],*new[k]["position"][1:]]
        rays[k+" / "+j]=hole_rays(I[j],p)
assert len(rays)==48
print("core blocked",[(k,x["core3"]) for k,x in rays.items() if any(x["core3"])],file=sys.stderr)

# Ordered sequence: separate rigid bases and stock stack, no motor, no cube.
# External posts can approach horizontally from free X; root pins insert in same direction next.
# Upper beams enter downward before ideal cube; spacers approach along Z on their own station.
assembled=set(V0)
asm={}
def add(k,axis,dist):
    route=np.linspace(dist,0,int(round(dist*4))+1)[:,None]*np.asarray(axis)[None,:]
    asm[k]=path_pairs(C[k],sorted(assembled),route,fit.get(k,()))
    assembled.add(k)
for k in subgroups["root-spacer"]+subgroups["tower"]+subgroups["root-pin"]:
    s=int(k.split("/")[1]);add(k,[s,0.,0.],40.)
for k in subgroups["upper-spacer"]:
    z=int(k.split("/")[2]);add(k,[0.,0.,np.sign(z)],40.)
for k in subgroups["upper-wall"]:
    add(k,[0.,1.,0.],48.)
for k in subgroups["lip-pin"]:
    s=int(k.split("/")[1]);add(k,[s,0.,0.],40.)
print("first assembly foreign",[(k,v["foreign_firstsample"]) for k,v in asm.items() if v["foreign_firstsample"]],file=sys.stderr)

# Strict triangle penetration of each finite OEM face into a named ideal cube layer.
def clip(P,i,v,sign):
    if not len(P):return []
    out=[];p=P[-1];s=(p[i]-v)*sign>=0.
    for q in P:
        t=(q[i]-v)*sign>=0.
        if t!=s:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,s=q,t
    return out
def ry(a):
    q=np.deg2rad(a);c,s=np.cos(q),np.sin(q)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def within(T,Y,a=0.,x=0.,z=0.,dy=0.):
    e=np.array([x,dy,z]);A=ry(a)
    W=(T-e)@A if a else T-e
    l=np.array([-28.,Y[0],-28.]);h=np.array([28.,Y[1],28.])
    if not np.all(np.maximum(l-W.reshape(-1,3).max(0),W.reshape(-1,3).min(0)-h)<-1e-7):return None
    cand=W[((W.max(1)>l+1.e-7)&(W.min(1)<h-1.e-7)).all(1)]
    for v in cand:
        pp=list(v)
        for i in range(3):
            pp=clip(clip(pp,i,l[i],+1),i,h[i],-1)
            if not pp:break
        if pp:
            g=np.mean(pp,axis=0)
            if ((g>l+1.e-7)&(g<h-1.e-7)).all():return (g@A.T+e).round(8).tolist()
    return None
extra={}
# Continuous cylindrical sufficient bound for fixed stock vs rotating D with centered, untilted nominal 56.
rot_bound={}
for k in F|C:
    l,h=B[k]
    y_clear=max(l[1]-DM,floor-h[1])
    radial=math.hypot(max(l[0],-h[0],0.),max(l[2],-h[2],0.))-28.*math.sqrt(2)
    rot_bound[k]=max(y_clear,radial)
print("D lower bound",min(rot_bound.values()),file=sys.stderr)
for name,ang in [(s*180.,s) for s in (-1,1)]:
    h=[]
    for deg in np.linspace(0.,name,721):
        for k in F|C:
            if rot_bound[k]>1e-7: continue
            if (w:=within(I[k],(floor,DM),float(deg))) is not None: h.append([float(deg),k,w])
    extra[str(ang)]={"samples":721,"first":h[0] if h else None,"hit_count":len(h)}
# Any remaining Z slip cannot be hidden by two positive contact signs.
lips={}
for a0 in (-1.,1.):
    for L,Y in (("M",(DM,MU)),("U",(MU,top))):
        f={}
        for k in C:
            h=B[k]
            if h[1][1]<=Y[0] or h[0][1]>=Y[1]:continue
            for deg in np.linspace(0.,a0*3.,121):
                if (w:=within(C[k],Y,float(deg))) is not None:
                    f[k]={"deg":float(deg),"XYZmm":w};break
        lips[f"{a0:+.0f}/{L}"]=f
tr={}
# Cube seated, nominal whole vertical pick (and the reverse), one coherent pose per route.
for name,x,z,a0 in [("centered",0.,0.,0.),("x+0.50",.50,0.,0.),("x-0.50",-.50,0.,0.),
                     ("z+3.00",0.,3.,0.),("z-3.00",0.,-3.,0.),("yaw+1.0",0.,0.,1.),("yaw-1.0",0.,0.,-1.)]:
    f={}
    for j,dv in enumerate(np.linspace(60.,0.,241)):
        ar=math.radians(a0);r=28.*(abs(math.cos(ar))+abs(math.sin(ar)))
        u0=np.array([x-r,floor+dv,z-r]);u1=np.array([x+r,top+dv,z+r])
        for k in I:
            if k in f:continue
            m,n=B[k]
            if np.maximum(m-u1,u0-n).max()>=-1.e-7:continue
            if (w:=within(I[k],(floor,top),a0,x,z,float(dv))) is not None:
                f[k]={"sample_from_above":j,"Y_remainderMm":float(dv),"XYZmm":w}
    tr[name]=f
print("extraction",[ (k,len(t),max((u["Y_remainderMm"] for u in t.values()),default=None)) for k,t in tr.items() ],file=sys.stderr)
def conv(y):return round(float(y),8)
out={
 "scope":"Independent 51 only, existing 21 fixed and 30 rotor down Y16. Static crossed attempts, physical HOLD. No actuator/motor/control, no 600 body, no inferred friction or chair.",
 "physicalAcceptance":False,"poweredRelease":False,
 "sha51":identity,"parts":{"legacy":51,"fixed":21,"rotating":30,"addedStock":dict(sorted(cat.items()))},
 "coordinates":{"seatY":floor,"D_M":DM,"M_U":MU,"topY":top},
 "new_stock":new,
 "intended_static_pin_mates":allowed,"unexpected_static":stat,
 "axis_exact_with_3_center_rays_and_9_wall_rays":rays,
 "emptyAssembly":asm,
 "active_D_nominal_air_of_fixed_parts_only":{"analytic_partition_gap_minMm":conv(min(rot_bound.values())),
    "analytic_partition_gap_per_partMm":{k:conv(y) for k,y in rot_bound.items()},
    "sampled_if_no_bound":extra},
 "upper_layer_first_contact_sign_and_layer":lips,
 "centered_and_off_center_ideal_cube_split_pick_insert":{"samples":241,"stepMm":.25,
   "move":"Y+60→0; reverse for PnP at constant X/Z/yaw; this is ideal rigid 56 cube, not a real sequence or force capability",
   "first":tr}
}
print(json.dumps(out,sort_keys=True,indent=2))
