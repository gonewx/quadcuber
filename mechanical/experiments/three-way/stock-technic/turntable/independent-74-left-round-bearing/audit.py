#!/usr/bin/env python3
"""Same 74: independent left round-bore support arm and rigid unarrested pivot audit."""
import argparse, hashlib, itertools, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
p=argparse.ArgumentParser()
for k in ("dock","correction","prior57","prior68","prior74","part11478","priorLower","priorShoe"):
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

# 15100 uses its own X pin, its perpendicular Y exit and every new bridge
# bearing use original circular holes. The new upper broad face is NOT the
# prior 41677 tip. No old shaft removed; right exterior module is absent.
X=np.array([1.,0.,0.]); Iy=Rotation.from_euler("z",90.,degrees=True)
YAW=lambda a:Rotation.from_euler("y",a,degrees=True)
SILL="DK-rotor-true-X-axis-sill--1"; ORIG=F|R|ROOT|{L:S[L]}
def vec(p,y):return np.asarray([p[0],y,p[1]])
def yaw(v):return math.degrees(math.atan2(v[0],v[1]))
def sweep(unit,a,b,n):return np.linspace(a,b,n)[:,None]*unit
def turn(M,axis,centre,angle):
    return Rotation.from_euler(axis,angle,degrees=True).apply((M-centre).reshape(-1,3)).reshape(M.shape)+centre
def stk(name,part,at,Q=None):
    return put(name,part,at,(Q.as_quat().tolist() if Q is not None else D.I))
def rays(M,p,axis):
    t=np.asarray(p)[[j for j in range(3) if j!=axis]]
    return [ray_axis(M,t+off,axis) for off in ((.081,.123),(-.127,.091),(.213,.371),(.51,3.35))]
# A single outward-elbow solution, no free spacers.
p0=np.asarray([-32.,0.]);p2=np.asarray([-35.8,38.1]);dst=p2-p0
d=np.linalg.norm(dst);u=dst/d;c=(32.**2-16.**2+d**2)/(2.*d)
p1=p0+c*u+math.sqrt(32.**2-c**2)*np.asarray([-u[1],u[0]])
positions=[p0,p1,p2,p2+[48.,0.]]
assert np.allclose([np.linalg.norm(b-a) for a,b in zip(positions,positions[1:])],[32.,16.,48.])
root=stk("15100-actual-left-X-pin-to-Y-round-eye",15100,vec(p0,-56.))
links=[stk(f"{p}/link-{i}",p,vec((positions[i]+positions[i+1])/2.,yh),YAW(yaw(positions[i+1]-positions[i])))
    for i,(p,yh) in enumerate(((32316,-48.),(32523,-40.),(32524,-32.)))]
P=[stk(f"3673/round-Y-{i}",3673,vec(p,yh),Iy) for i,(p,yh) in enumerate(zip(positions,(-52.,-44.,-36.)))]
assembly={k:S[k] for k in [root,*links,*P]}
detail={SILL+"/original-X":rays(R[SILL],vec(p0,-56),0),root+"/round-Y":rays(S[root],vec(p0,-56),1)}
for j,k in enumerate(links):
    detail[k+"/first-Y"]=rays(S[k],vec(positions[j],-48.+8.*j),1)
    detail[k+"/last-Y"]=rays(S[k],vec(positions[j+1],-48.+8.*j),1)
    assert all(not r for r in detail[k+"/first-Y"][:3]+detail[k+"/last-Y"][:3])
assert all(not r for m in detail.values() for r in m[:3])
assert all(m[3] for m in detail.values())
static={k:hits(B,[[0.,0.,0.]],ORIG|{n:T for n,T in assembly.items() if n!=k},False) for k,B in assembly.items()}
tracks={}
staged=dict(ORIG)
tracks["15100_from_minus_X_original_axes_held"]=hits(S[root],sweep(X,-24.,0.,121),staged,False)
staged[root]=S[root]
for i,k in enumerate(links):
    tracks[f"beam_{i}_positive_Y_first_without_its_own_pin"]=hits(S[k],sweep(E,24.,0.,121),staged,False)
    staged[k]=S[k]
    tracks[f"pin_{i}_top_down_after_both_round_eyes_aligned"]=hits(S[P[i]],sweep(E,16.,0.,81),staged,False)
    staged[P[i]]=S[P[i]]
top=links[-1]; T0=S[top]; fixed_no_short={k:T for k,T in ORIG.items() if k!=TGT}
lowerpath=hits(S[L],sweep(E,0.,4.,81),assembly,False)
hold=hits(moving,sweep(E,0.,4.,81),{top:T0},True)
control=hits(moving,sweep(E,0.,4.,81),{k:T for k,T in assembly.items() if k!=top},False)
def minimum_z_at_x_slab(T,xl,xh):
    cand=[]
    for f in T[(T[:,:,0].min(1)<xh)&(T[:,:,0].max(1)>xl)]:
        g=clip(clip(list(f),0,xl,+1),0,xh,-1)
        if g:cand += g
    return min(float(t[2]) for t in cand) if cand else float("inf")
# Make lower two beams and the independent 15100 generously perfectly rigid
# for this counterexample. A standard round last pin is still not a yaw lock.
o2=vec(p2,-36.)
obstacles=ORIG|{k:T for k,T in assembly.items() if k!=top}
# Exclude only the functional last pin pair when finding a foreign motion
# obstruction. Any overlaps at the pin pair remain in a separate channel.
openN={}; blocker={}; pin_mating={}; nominal_min=[]
for sign in (-1,1):
    step=0.05
    for j in range(101):
        ang=sign*j*step; Ts=turn(T0,"y",o2,ang)
        b=hits(Ts,[[0.,0.,0.]],{k:T for k,T in obstacles.items() if k!=P[-1]},False)
        for k,h in b.items():
            blocker.setdefault(f"{sign}/{k}",dict(angle_deg=rounded(ang),**h))
        bp=xcross(Ts,S[P[-1]])
        if bp:pin_mating.setdefault(str(sign),dict(angle_deg=rounded(ang),strictPointXYZmm=bp))
        Sxl,Sxh=bounds(moving)
        margin=minimum_z_at_x_slab(Ts,Sxl[0]-.0000001,Sxh[0]+.0000001)-Sxh[2]
        whe=inside(Ts,0.,0.)
        if margin>0 and str(sign) not in openN:
            up=hits(moving,sweep(E,0.,4.,81),{top:Ts},False)
            openN[str(sign)]=dict(firstAngle_deg=rounded(ang),slabZStripSeparation_mm=rounded(margin),shortSleeve4mmForeignTriangles=up,
                  idealDcubeIntrusion=whe,allOldOriginalPlusIndependentForeignSimulatedBodiesUntilAngle={k:t for k,t in blocker.items() if k.startswith(str(sign)+"/")},
                  ownRoundMatingWitnessUntilAngle=pin_mating.get(str(sign)))
        if j in (0,10,20,40,100):nominal_min.append([rounded(ang),rounded(margin)])
# Rigid continua, excluding documented same-round connection. Every other
# object either ends at the exact lower laminate plane, or remains strictly
# inboard of the complete top swept Z projection.
# Insertion/withdrawal do not displace any original shaft; round-pivot escape
# doesn't imply a loaded joint can be executed on the machine.
assert not lowerpath and not control
assert top in hold and hold[top]['deltaXYZmm'][1]==.05
assert '-1' in openN and openN['-1']['slabZStripSeparation_mm']>0.
assert not openN['-1']['shortSleeve4mmForeignTriangles']
theta0=math.radians(openN['-1']['firstAngle_deg']); theta1=0.
vv=(T0-o2).reshape(-1,3)
# Global z(theta) = pz*cos(theta)-px*sin(theta). Add all interior extrema.
points=[vv[:,2]*math.cos(theta)-vv[:,0]*math.sin(theta) for theta in (theta0,theta1)]
pstat=np.arctan2(-vv[:,0],vv[:,2])
for k in (-2,-1,0,1,2):
    tt=pstat+k*math.pi
    use=(tt>theta0)&(tt<theta1)
    points.append(np.where(use,vv[:,2]*np.cos(tt)-vv[:,0]*np.sin(tt),np.inf))
zlower=o2[2]+min(float(v.min()) for v in points)
Ymin=float(bounds(T0)[0][1]); assert abs(Ymin+36.)<1.e-8
BOTH={k:T for k,T in obstacles.items() if k!=P[-1]}
only_layer_boundary={k:rounded(bounds(T)[1][1]-Ymin) for k,T in BOTH.items() if bounds(T)[1][1]<=Ymin+1.e-8}
zsplit={k:rounded(zlower-bounds(T)[1][2]) for k,T in BOTH.items() if k not in only_layer_boundary}
assert zsplit and min(zsplit.values())>.09
assert min(hold[top]['deltaXYZmm'][1:2])==.05
cube={}
for key,T in assembly.items():
    for x,z,a0 in itertools.product((-.5,0.,.5),(-.5,0.,.5),(-1.,0.,1.)):
        if (pe:=inside(T,x,z,a0)) is not None:cube.setdefault(key,dict(cX=x,cZ=z,yaw=a0,strictPointXYZ_mm=pe))
print(json.dumps(dict(scope="74 independent true left circular bearing; original rotor axes and 21 fixed unchanged. Isolated upper joint negative tests intentionally clamp the lower independent arm even in failure. No old right root is used or physically moved.",
  acceptance=False,operated=False,stockTrialsNotBOM={k:{**N[k], 'trueExtentXYZmm':ext(T)} for k,T in assembly.items()},
  nativeRoundProfiles=detail, positionsXZ_mm=[a.round(8).tolist() for a in positions],
  originalBoreAndJointApproach121or81Samples=tracks, staticNamedPairsIncludingRoundMatingProfiles=static,
  nominalOldLowFourMmTrack=lowerpath, physicallyUnprovenProposedHoldSurface=hold, noStopFaceEscapeControl=control,
  actualRoundAxisNegativeWiggle=dict(assumesLowerArmFixed=True,extentSignPairsAndStep=[-5,.05,5],wholeSampleForeignFirst=blocker,
     ownFunctionalFaceNativeIntersectionFirst=pin_mating, completeSleeveClearPoseAndHistory=openN,slabZchecks=nominal_min),
  analyticContinuousForeignSweepToFirstOutboard=dict(negAngleDeg=[openN['-1']['firstAngle_deg'],0.],foremostTopZLowerBound_mm=rounded(zlower),
       laminateTopLowerFaceY_mm=rounded(Ymin),otherPartsOnOrBelowLaminate=len(only_layer_boundary),
       boundaryNotLoadFit=True,aboveLaminateTrueSeparateZmm=zsplit,sameNamedLastRoundPinExplicitlyExcluded=P[-1]),
  nominal27Dposes=cube,
  decision="A round pin eliminates shared phase but introduces an uncontrolled independent upper yaw; there is no second form closure. Positive shoulder contact alone is not sufficient. No strength, spring/preload, axial pin retention or powered test claimed."),
  indent=2,sort_keys=True))
