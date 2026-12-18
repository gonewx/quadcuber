#!/usr/bin/env python3
"""One symmetric opposition study: the actual manual 6536 pilot and OEM shaft, no imaginary carriage."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","priorManualL"):
    p.add_argument(k,type=Path)
a=p.parse_args()
def hashread(f,key):
    v=f.read_bytes();s=hashlib.sha256(v).hexdigest();assert s==key,(f,s);return v
hashread(a.dock/"bowl94-subassembly.mpd","779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e")
r57=json.loads(hashread(a.prior57,"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a"))
r68=json.loads(hashread(a.prior68,"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1"))
r74=json.loads(hashread(a.prior74,"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff"))
rL=json.loads(hashread(a.priorManualL,"fff996d2f0f28c2a250653a8bdde794a092c90531e7e2872cfcc84839a3cba1f"))
sys.path.insert(0,str(a.dock.resolve()));sys.argv[1]=str(a.correction.resolve())
import verify_bowl94 as q
from native_check import bounds,crossing
def mesh(n):return q.b.mv(n,{"frame":q.N["frame"],n["id"]:n},q.j0)
V={k:T+[0.,-16.,0.] for k,T in q.V.items()}
for k,*_ in r68["replacementOldNewExtentY"]:del V[k]
for k,n in (r57["placement"]|r68["placement"]).items():
    if not k.startswith("Z-upper-32054/"):V[k]=mesh(n)
for k,n in r74["Z_stockAlternatives"].items():
    if k.startswith(("Z/actual4L/","Z-sleeve/")):V[k]=mesh(n)
for z,s in itertools.product((-16,16),(-1,1)):
    k=f"X-sleeve/{s}/{z}"
    V[k]=mesh(dict(id=k,parent="frame",partId="32123a",meshId="32123a.dat",color=14,
       position=[s*32.,-38.,float(z)],quaternion=q.d.rot("x",90),includeInBom=True))
assert len(V)==74
sb={}
Info={}
T={}
for i in (0,2):
    for s in (-1,1):
        for z in ((-16,16) if i==0 else (8,)):
            id=f"{i}/{s}/{z}"
            if i==0:
                n0=dict(rL["placement"][f"left-X-shoe/{-s*z}"])
                n0["position"]=[s*32.,-32.,float(z)]
                own=f"X-long-key-3705/{s}/{z}"
            else:
                n0=dict(rL["placement"]["front-Z-shoe"])
                n0["position"]=[8.,-32.,s*32.]
                own=f"Z/actual4L/{s}"
            n0["id"]=id
            if s==1:n0["quaternion"]=(Rotation.from_euler("y",180.,degrees=True)*Rotation.from_quat(n0["quaternion"])).as_quat().tolist()
            Info[id]={"native":n0,"axes":i,"sign":s,"datum_key":own}
            T[id]=mesh(n0)
I=V|T
B={k:bounds(W) for k,W in I.items()}
dm=-36.+56./3.
def doc(x):return round(float(x),9)
def hit(A,B,ab=None,bb=None):
    l,h=ab or bounds(A);m,n=bb or bounds(B)
    return crossing(A,B) if np.maximum(l-n,m-h).max()<-1e-7 else None
def take(k,seq,others):
    H=T[k];origin=np.array(Info[k]["native"]["position"]);rec={};sample0={}
    for i,(dx,ay) in enumerate(seq):
        U=(H-origin)@Rotation.from_euler("y",ay,degrees=True).as_matrix().T+origin+dx if ay else H+dx
        L=bounds(U)
        for j,A in others.items():
            if j in rec:continue
            if w:=hit(U,A,L,B[j]):
                rec[j]={"sample":i,"offsetXYZmm":np.round(dx,8).tolist(),"rotationYdeg":doc(ay),"XYZmm":w,
                        "ownNamedKey":j==Info[k]["datum_key"]}
    return rec
profiles={}
static={}
park={}
radial={}
twist={}
firstAssembly={}
assembled=dict(V)
for k,W in T.items():
    r=Info[k];i,s=r["axes"],r["sign"]
    raw=float(min(s*W[:,:,i].ravel()))
    profiles[k]={"minInsideAbsoluteMm":doc(raw),"yRangeMm":[doc(a[1]) for a in B[k]]}
    yy=np.eye(3)[1]
    outward=s*np.eye(3)[i]
    static[k]=take(k,[(yy*0.,0.)],V)
    firstAssembly[k]=take(k,[(z*yy,0.) for z in np.linspace(28.,0.,113)],assembled)
    assembled[k]=W
    park[k]=take(k,[(h*yy,0.) for h in np.linspace(0.,-8.,81)],V)
    for sz in (-1,1):
        radial[f"{k}/{sz}"]=take(k,[(z*sz*outward,0.) for z in np.linspace(0.,1.6,161)],V)
        twist[f"{k}/{sz}"]=take(k,[(yy*0.,v*sz) for v in np.linspace(0.,90.,361)],V)
pairs={}
for k,j in itertools.combinations(T,2):
    if w:=hit(T[k],T[j],B[k],B[j]):pairs[k+"+"+j]=w
def clip(P,i,v,s):
    if not len(P):return []
    out=[];p=P[-1];j=(p[i]-v)*s>=0.
    for q in P:
        t=(q[i]-v)*s>=0.
        if t!=j:out.append(p+(q-p)*(v-p[i])/(q[i]-p[i]))
        if t:out.append(q)
        p,j=q,t
    return out
def within(T,x,z,a=0.,w=56.):
    U=Rotation.from_euler("y",a,degrees=True).as_matrix()
    e=np.array([x,0.,z]);W=(T-e)@U
    lo=np.array([-w/2.,-36.,-w/2.]);hi=np.array([w/2.,-36.+w,w/2.])
    cand=W[((W.max(1)>lo+1.e-7)&(W.min(1)<hi-1.e-7)).all(1)]
    for t in cand:
        pp=list(t)
        for i in range(3):
            pp=clip(clip(pp,i,lo[i],+1),i,hi[i],-1)
            if not pp:break
        if pp:
            g=np.mean(pp,0)
            if ((g>lo+1.e-7)&(g<hi-1.e-7)).all():return (g@U.T+e).round(8).tolist()
    return None
def need_outward_open(W,i,s,E=.5,Ydeg=1.):
    # Projection-based minimum sufficient spacing for this real finite profile and rectangular input.
    # Over [0,+/-Ydeg] an interior stationary point can only be a maximum here (u>0); include endpoints.
    other=2-i
    Q=s*W[:,:,i].ravel()-E
    A=(-s if i==0 else s)*W[:,:,other].ravel()
    b=math.radians(Ydeg);c0=math.cos(b);s0=math.sin(b)
    # A world normal outward offset projects cos(Ydeg) on the corresponding ideal face.
    return doc(max(28.-Q.min(), (28.-min((Q*c0+(A-E)*s0).min(),(Q*c0+(-A-E)*s0).min()))/c0))
opening={}
safepreset={}
for k,W in T.items():
    i,s=Info[k]["axes"],Info[k]["sign"]
    opening[k]={"idealClosedSectionHalfWidthMm":profiles[k]["minInsideAbsoluteMm"],
        "actualFiniteProfile_minSufficientIndependentRadialClearanceMm":need_outward_open(W,i,s),
        "requestedInput":"56 ideal, both signed offsets ±0.50 and yaw independently ±1 degree, entire endpoint box."}
# Simulate a functional absence, not a real failure injection: all shoes on a named plane omitted.
for i,s in itertools.product((0,2),(-1,1)):
    lost={k for k in T if Info[k]["axes"]==i and Info[k]["sign"]==s}
    x,z=[float(.5*s*(i==j)) for j in (0,2)]
    rem={k:w for k,U in I.items() if k not in lost and (w:=within(U,x,z)) is not None}
    safepreset[f"{i}/{s}"]={"removedLogicalSide":sorted(lost),"idealXYShiftTowardItMm":[x,z],"blockerInRest":rem,
        "underfloorSupport":"57 has separated true 32524 rails. Upright nominal support remains independent of this side, not a proof of held cube under tilt/load or a safe flip."}
seated={f"width/{f}":{k:w for k,U in T.items() if (w:=within(U,0.,0.,0.,f)) is not None} for f in (55.8,56.,56.2,56.4)}
seatY=-36.
baseGap=29.6-(.5+28.*(math.cos(math.radians(1.))+math.sin(math.radians(1.))))
def single_angle_or_shift_contact(k,r,s):
    A=T[k]; rr=Info[k]; ax=np.eye(3)[rr["axes"]]*rr["sign"]
    j=rr["datum_key"];origin=np.array(rr["native"]["position"])
    if r is None:
        U=A+ax*s
    else:U=(A-origin)@Rotation.from_euler("y",s*r,degrees=True).as_matrix().T+origin
    return hit(U,V[j])
# Resolve infinitesimal CAD-faceting critiques: retain strict points at a functional-scale displacement too.
finite={}
shaft_joint={}
for k in T:
    rr=Info[k]
    j=rr["datum_key"]
    Y0=np.array(rr["native"]["position"])
    ij=rr["axes"]
    sg=rr["sign"]
    tangent=int(rr["native"]["position"][2])
    neighbors={}
    if ij==0:
        old=f"DK-cup-outboard-original-6536-{sg}-{tangent//16}"
        neighbors[old]=V[old]
        n2=f"DK-cup-9L-bearing-bed-{tangent}";neighbors[n2]=V[n2]
    else:
        n1=f"Z-upper-stop-pad/{sg}";n2="Z-stock-11L-spine"
        neighbors={u:V[u] for u in (n1,n2)}
    finite[k]={str(s):{"offset0.25":single_angle_or_shift_contact(k,None,s*.25),
                       "offset1.00":single_angle_or_shift_contact(k,None,s*1.),
                       "angle5.00":single_angle_or_shift_contact(k,5.,s)}
               for s in (-1,1)}
    moved={}
    for s in (-1,1):
        z={}
        for i,t in enumerate(np.linspace(0.,s*15.,61)):
            U=(V[j]-Y0)@Rotation.from_euler("y",t,degrees=True).as_matrix().T+Y0
            for n,X in neighbors.items():
                if n not in z and (pt:=hit(U,X)) is not None:z[n]={"sample":i,"deg":doc(t),"XYZmm":pt}
        moved[str(s)]=z
    shaft_joint[k]={"shaftOnlyBecauseShoesShareAngle":"Moving C and its key as one instead of spinning a shoe on an immobile key.",
        "firstOriginalBearingInterference":moved}
report={"physicalAcceptance":False,"poweredRelease":False,"source74Retained":True,
        "singleCandidate_addSix6536NoHardware":Info,"profiles":profiles,"initialPanelPairs":pairs,
        "fromAboveRigidInstallationFirstSamples":firstAssembly,"homeStatic":static,
        "negativeY_prepositionToPark8mm":park,"pureLateralInOutSameRealKey":radial,
        "turnOnFixedTrueKeyNoImpliedActuator":twist,
        "finiteHardContactNotJustFirstSample":finite,"swingWithItsOwnShaftAgainstOriginalSupport":shaft_joint,
        "opposedWidthsCenteredIdeal":seated,"finiteRadialNecessaryArchitectureSizing":opening,
        "oneSideOmittedAtWorkingHeight_FaultCountercases":safepreset,
        "unchangedWideCup_minContinuousEntryGapAtRequestedPoseMm":doc(baseGap),
        "minimumUnresolvedFunctions":["Actual opposing lateral travel (independent or compliant X and Z) not possible inside this immobile true axle fork.",
         "True parked state and retained axle, avoid fallen loose working shoe. One side absent means no centering/completion permit.",
         "Separate held-at-floor/within-pose witness and zero-speed/captured-B witness.",
         "A torque and direction/time sequence through a genuine synchronizing linkage are missing; no CAD evidence that this has to be a new motor or that existing A can drive it.",
         "Six 32123a remain locally movable; not a common driven synchronization or interlock."],
        "scope":"Model and fault geometry only; existing motors not operated or declared usable, no comparison with actual user parts. Never substitute a clash with the cube for an independent physical interlock."}
print(json.dumps(report,indent=2,sort_keys=True))
