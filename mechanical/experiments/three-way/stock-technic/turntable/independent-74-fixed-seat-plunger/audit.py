#!/usr/bin/env python3
"""One fixed-root seat reference probe only. No key, latch, B drive, or implied control."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def verify(path,sha):
    x=path.read_bytes();got=hashlib.sha256(x).hexdigest();assert got==sha,(path,got);return x
verify(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
Q57=json.loads(verify(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
Q68=json.loads(verify(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
Q74=json.loads(verify(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
d=q.d;o=q.b
def mesh(n):return o.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
V0={k:T+[0.,-16.,0.] for k,T in q.V.items()}
F={k:V0[k] for k in q.F};R={k:V0[k] for k in q.R}
for k,*_ in Q68["replacementOldNewExtentY"]:del R[k]
for k,n in (Q57["placement"]|Q68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):R[k]=mesh(n)
for k,n in Q74["Z_stockAlternatives"].items():
    if k.startswith("Z/actual4L/"):R[k]=mesh(n)
sleeves={k:mesh(n) for k,n in Q74["Z_stockAlternatives"].items() if k.startswith("Z-sleeve/")}
qy=d.rot("z",90);qx=d.rot("y",90);qc=d.rot("x",90)
for z in (-16,16):
    for s in (-1,1):
        k=f"X-sleeve/{s}/{z}"
        sleeves[k]=mesh(dict(id=k,partId="32123a",meshId="32123a.dat",color=14,
                 parent="frame",position=[s*32,-38.,z],quaternion=qc,includeInBom=True))
assert len(F)==21 and len(R)==47 and len(sleeves)==6
N={}
new={}
fit={}
def put(k,p,xyz,Q=d.I):
    n=dict(id=k,partId=str(p),meshId=f"{p}.dat",color=14,parent="frame",position=list(xyz),quaternion=Q,includeInBom=True)
    N[k]=n;new[k]=mesh(n);return k
for s in (-1,1):
    e=put(f"left-root-elbow/{s}",6536,[-24.,-88.,8*s],q.N[f"DK-cup-outboard-original-6536-1-{-s}"]["quaternion"])
    a0=put(f"left-true-X-joining-pin/{s}",2780,[-28.,-88.,16*s])
    l=put(f"left-mouth-5L/{s}",32316,[-8.,-80.,8*s],qx)
    # Radius support of this shaft is Y directed. 2L mechanically orthogonal to the original X pin.
    j=put(f"left-90-2L-axle/{s}",32062,[-24.,-84.,8*s],qy)
    k=put(f"readback-saddle-pin/{s}",2780,[-8.,-76.,8*s],qy)
    fit[a0]=[e,f"DK-independent-9L-outer-bearing-leg--1-{s}"]
    fit[j]=[e,l]
    fit[k]=[l,"readback-saddle"]
saddle=put("readback-saddle",32523,[-8.,-72.,0.])
stem=put("readback-moving-3706",3706,[-8.,-60.,0.],qy)
head=put("readback-moving-tip-32123a","32123a",[-8.,-38.,0.],qc)
fit[stem]=[saddle,head]
body={k:v for k,v in new.items() if k not in (stem,head)}
moving={k:new[k] for k in (stem,head)}
I=F|R|sleeves|new
P0=F|R|sleeves|body
B={k:bounds(T) for k,T in I.items()}
def doc(v):return round(float(v),9)
def crossingIf(A,B0,AB=None,BB=None):
    l,h=AB or bounds(A);m,n=BB or bounds(B0)
    return crossing(A,B0) if np.maximum(l-n,m-h).max()<-1e-7 else None
def rot(T,th):return T@Rotation.from_euler("y",th,degrees=True).as_matrix().T
def path(k,steps,others):
    T=I[k];b=B[k];out={}
    for j,V in others.items():
        z=B[j]
        for i,x in enumerate(steps):
            ofs=np.asarray(x)
            if (v:=crossingIf(T+ofs,V,tuple(c+ofs for c in b),z)) is not None:
                out[j]={"sample":i,"offsetMm":ofs.round(7).tolist(),"XYZmm":v,"in_nominal_mate_class":j in fit.get(k,[]) or k in fit.get(j,[])}
                break
    return out
stat={}
for k,j in itertools.combinations(I,2):
    if k not in new and j not in new:continue
    if (w:=crossingIf(I[k],I[j],B[k],B[j])) is not None:
        stat[k+"+"+j]={"nativeXYZmm":w,"namedMate":j in fit.get(k,[]) or k in fit.get(j,[])}
# Ordered empty repair stages where there is a reasonable approach; note any remaining forward collision.
live=F|R|sleeves
asm={}
for prefix,axis in (("left-root-elbow",(-1.,0.,0.)),("left-true-X-joining-pin",(-1.,0.,0.)),
                    ("left-mouth-5L",(0.,1.,0.)),("left-90-2L-axle",(0.,1.,0.)),
                    ("readback-saddle",(0.,1.,0.)),("readback-moving",(0.,1.,0.))):
    if prefix=="readback-moving":
        for k in N:
            if k.startswith("readback-saddle-pin"):
                asm[k]=path(k,np.linspace(32.,0.,129)[:,None]*[0.,1.,0.],live);live[k]=I[k]
    for k in N:
        if k in live or not k.startswith(prefix) or k.startswith("readback-saddle-pin"):continue
        asm[k]=path(k,np.linspace(32.,0.,129)[:,None]*axis,live)
        live[k]=I[k]
assert set(live)==set(I)
seat_stroke={k:path(k,np.linspace(4.,0.,81)[:,None]*[0.,1.,0.],P0) for k in moving}
settle={k:path(k,np.linspace(4.,-8.,121)[:,None]*[0.,1.,0.],P0) for k in moving}
C=S=R|sleeves
turn={}
for originY in (0.,4.):
    M={k:(T+[0.,originY,0.] if k in moving else T) for k,T in new.items()}
    IB={k:bounds(T) for k,T in M.items()}
    needs={}
    for j,T in C.items():
        for k,Q in M.items():
            l,h=IB[k];m,u=B[j]
            rr=float(np.linalg.norm(T[:,:,[0,2]],axis=2).max())
            lr=math.hypot(max(l[0],-h[0],0),max(l[2],-h[2],0))
            if max(l[1]-u[1],m[1]-h[1],lr-rr)<-1e-7:needs.setdefault(j,[]).append(k)
    ab={}
    for yaw in np.linspace(-180.,180.,721):
        for j,ks in needs.items():
            W=rot(C[j],float(yaw)); wb=bounds(W)
            for k in ks:
                tab=k+"+"+j
                if tab not in ab and (pt:=crossingIf(W,M[k],wb,IB[k])) is not None:
                    ab[tab]={"first_from_minus180_deg":doc(yaw),"XYZmm":pt}
    turn[str(originY)]=ab
# Signed seam-free read-contact cases. Exact point-on-plane deliberately counted
# as same measurement for an independently noncentered cube. No permission bits.
headbounds=B[head];FLOOR=-36.
hypothetical_bad=[]
for x,z,aa in ((.5,.5,1.),(-.5,-.5,-1.),(.15,.15,.5),(0.,0.,0.)):
    # A conservative inverse transform bound for the entire head's top rectangle.
    theta=math.radians(abs(aa));co,si=math.cos(theta),math.sin(theta)
    X=max(abs(headbounds[0][0]-x),abs(headbounds[1][0]-x))
    Z=max(abs(headbounds[0][2]-z),abs(headbounds[1][2]-z))
    m=min(28.-X*co-Z*si,28.-Z*co-X*si)
    assert m>0
    hypothetical_bad.append({"offsetXZ":[x,z],"yawDeg":aa,"measuredA_idealTopHeadYmm":FLOOR,"sameLocalRead":True,
        "headInsideActualIdealCubeFootprintSufficientGapMm":doc(m)})
def rayY(T,x,z):
    r=T[:,:,[0,2]]-[x,z]
    a=r[:,0];u=r[:,1]-a;v=r[:,2]-a
    de=u[:,0]*v[:,1]-u[:,1]*v[:,0];e=np.where(abs(de)>1e-10,de,1.)
    c=(-a[:,0]*v[:,1]+a[:,1]*v[:,0])/e
    f=(-u[:,0]*a[:,1]+u[:,1]*a[:,0])/e
    k=(abs(de)>1.e-10)&(c>1e-6)&(f>1e-6)&(c+f<1.-1e-6)
    y=T[:,0,1]+c*(T[:,1,1]-T[:,0,1])+f*(T[:,2,1]-T[:,0,1])
    return np.unique(np.round(y[k],8)).tolist()
foot=[]
for x,z in itertools.product((-13.,13.),(-18.7,18.7)):
    k=f"raised-7L/{int(math.copysign(16,z))}"
    v=rayY(R[k],x,z)
    foot.append([x,z,v])
good=all(p[2] and abs(p[2][-1]-FLOOR)<1e-8 for p in foot)
rinst=min(13.-max(abs(headbounds[0][0]),abs(headbounds[1][0])),
           18.7-max(abs(headbounds[0][2]),abs(headbounds[1][2]))) if good else None
from_home={}
for phase0 in (0.,4.):
    for sign in (-1,1):
        k0=f"stem/{phase0}/{sign}"
        U=moving[stem]+[0.,phase0,0.]
        out={}
        for yaw in np.linspace(0.,sign*180.,361):
            for j in ("DK-cup-Z-retainer-return-9L","Z-stock-11L-spine"):
                if j in out:continue
                if (v:=crossingIf(U,rot(C[j],yaw))) is not None:
                    out[j]={"first_relativeHOME_deg":doc(yaw),"XYZmm":v}
        from_home[k0]=out
report={"physicalAcceptance":False,"poweredRelease":False,"onlySeatLine_noIndexKeyOrDrive":True,"same74Unchanged":True,
        "stock":N,"originalFixedRoot":"old pair 40490 X-32/Z±16 at Y-88 real X ports",
        "home_static":stat,"stagedEmptyMounts":asm,"assigned4mmHomeSweep":seat_stroke,
        "canGravityRunToFalseSeat_noCube_nominalLineOnly":settle,"fixedVersusRotor_721each":turn,"firstDirectionsFromActualHOME_361each":from_home,
        "localReadDoesNotProveXYcenteringNorYaw":hypothetical_bad,
        "nominalFourSupportVertices":foot,
        "idealPlanarProofOnly":{"guaranteedMinHeadToSupportPolygonEdgeMm":doc(rinst) if rinst else None,
             "maxTiltDeg_exampleAssumed0.1mmReadError":doc(math.degrees(math.atan(.1/rinst))) if rinst else None,
             "condition":"Same ideal planar loaded cube blankets all four true support patches, no penetration anywhere, fixed seat plane and uncertainty known. Nonplanar cube, phase/xy/seal and center acceptance remain independently unproven."},
        "defaultReturn":"Gravity points toward the downward reading of this bare probe. No biased-up spring, positive return or acceptance flag/receiver is installed. At least one true stopped-rotor witness is independent."}
print(json.dumps(report,indent=2,sort_keys=True))
