"""Fixed B0 side-entry candidate: continuous moving-box SAT and separate robot pose/handoff admission."""
from functools import cache
from hashlib import sha256
from pathlib import Path
from itertools import product
import importlib.util
import sys,json,numpy as np

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
    h,rel=row.split('  ',1)
    assert sha256((root/rel).read_bytes()).hexdigest()==h,rel
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
base=root/'mechanical/experiments/three-way'
sc=importlib.util.spec_from_file_location('frozen_B',base/'four-arm/build.py')
B=importlib.util.module_from_spec(sc);sc.loader.exec_module(B)
C,M=B.C,B.M
nk=base/'stock-technic/turntable/correction/native_check.py'
kern={};exec(compile(nk.read_text(),'native_check.py','exec'),kern)
box,strict=kern['bounds'],kern['crossing']
prev=json.loads((base/'stock-technic/four-arm/fixed-B-cheek-stop/report.json').read_text())['new']
cage=[(row['id'],row['part'],(C.mesh(row['part'])@np.asarray(row['rotation']).T)*.4+row['xyz']) for row in prev]
seat=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(seat)==311 and len(cage)==14
def original(q,phi,ff=50):
    pp=C.state_parts({a:(q if a=='B' else M.OPEN_S,phi if a=='B' else ff if a=='F' else 50)for a in M.ARMS},True)
    return pp

from functools import cache
from itertools import product
E=np.eye(3)
@cache
def corners(n):
    l,h=box(C.mesh(n));return np.array(list(product(*zip(l,h))))
@cache
def path_obstacles(R,F,L,lock=True):
    out=[];seq=C.state_parts(dict(B=(M.OPEN_S,0),R=(M.OPEN_S,R),F=(M.OPEN_S,F),L=(M.OPEN_S,L)),True)
    idxs={}
    for j,p in enumerate(seat+seq):
        k=idxs.get(p.arm,0);idxs[p.arm]=k+1
        lo,hi=box((corners(p.name)@p.rot.T+p.pos)*.4)
        g='BASE' if not p.arm else p.arm
        out.append((g,k,p.name,p,lo,hi))
    if lock:
        for j,(i,n,g) in enumerate(cage):
            l,h=box(g);out.append(('B_LOCK',i,n,g,l,h))
    return out
def sweep_sat(tri,p0,p1,hw):
    d=p1-p0
    e=np.roll(tri,-1,axis=1)-tri
    N=np.cross(e[:,0],e[:,1])
    cross=np.cross(e[:,:,None,:],E[None,None,:,:]).reshape(-1,9,3)
    a=np.concatenate([np.broadcast_to(E,(len(tri),3,3)),N[:,None,:],cross],axis=1)
    ll=np.linalg.norm(a,axis=2); useful=ll>1e-10
    a=np.divide(a,ll[:,:,None],out=np.zeros_like(a),where=useful[:,:,None])
    z=np.einsum('npi,nai->nap',tri,a)
    mid=a@p0; v=a@d; reach=np.abs(a).sum(2)*hw
    low=z.min(2)-reach-mid; high=z.max(2)+reach-mid
    moving=np.abs(v)>1e-10
    OK=np.all((~useful)|moving|((low<=1e-8)&(high>=-1e-8)),axis=1)
    u=np.divide(low,v,out=np.zeros_like(low),where=moving); w=np.divide(high,v,out=np.zeros_like(high),where=moving)
    start=np.max(np.where(moving,np.minimum(u,w),-np.inf),axis=1)
    end=np.min(np.where(moving,np.maximum(u,w),np.inf),axis=1)
    p=np.maximum(start,0);q=np.minimum(end,1)
    ix=np.flatnonzero(OK&(p<=q+1e-10))
    if not len(ix):return None
    k=ix[np.argmin(p[ix])]
    return float(p[k]),float(q[k]),int(k)
def raw_sweep(parts,P,Q,ang,hw=28.-1e-5):
    R=M.rot_x(ang)
    a=np.array(P,float);b=np.array(Q,float)
    expansion=np.abs(R).sum(1)*hw
    lo=np.minimum(a,b)-expansion;hi=np.maximum(a,b)+expansion
    c0,c1=a@R,b@R; hits=[]
    for arm,id,n,p,ll,hh in parts:
        if np.any(ll>hi+1e-8)or np.any(hh<lo-1e-8):continue
        g=p if isinstance(p,np.ndarray)else C.world(p)
        good=((g.max(1)>=lo-1e-8)&(g.min(1)<=hi+1e-8)).all(1)
        if not good.any():continue
        tri=g[good]
        f=sweep_sat(tri@R,c0,c1,hw)
        if f is None:continue
        l,h,k=f
        hits.append((arm,id,n,round(l,9),round(h,9),(a+(b-a)*l).round(6).tolist(),tri[k].round(6).tolist()))
    return sorted(hits,key=lambda row:row[3])
def first(hits):
    buckets={}
    for x in hits:buckets.setdefault(x[0],x[1:6])
    return buckets

@__import__('functools').lru_cache(maxsize=2)
def prepare(R,F,L):
    ps=path_obstacles(R,F,L); out=[]
    for arm,k,n,p,low,hi in ps:
        g=p if isinstance(p,np.ndarray)else C.world(p)
        out.append((arm,k,n,p,g,*box(g)))
    return out
def meshcoll(params, moving):
    pp=prepare(*params); risks=[]
    for arm,id,n,p,g,ll,hh in pp:
       if arm not in moving or isinstance(p,np.ndarray)or not p.head:continue
       for j,k,m,b,h,l,r in pp:
           if j==arm or ((j in moving and not isinstance(b,np.ndarray)and b.head)and j<arm):continue
           if np.all(l<=hh+1e-8)and np.all(r>=ll-1e-8)and(w:=strict(g,h)) is not None:
               risks.append((arm,id,n,j,k,m,w))
    return risks

def oldclosestate(q):

    seq=C.state_parts(dict(B=(q,0),F=(q,0),R=(M.OPEN_S,65),L=(M.OPEN_S,65)),True)
    out=[];seen={}
    for p in seat+seq:
        a=p.arm if p.arm else 'BASE';i=seen.get(a,0);seen[a]=i+1
        g=C.world(p);l,r=box(g);out.append((a,i,p.name,p,g,l,r))
    for i,n,g in cage:
        l,r=box(g);out.append(('B_LOCK',i,n,g,g,l,r))
    return out
def Qcheck(rows, movers):
    out=[]
    for a,i,n,p,g,ll,hh in rows:
        if a not in movers or not p.head:continue
        for j,k,m,z,x,l,r in rows:
            if j==a or (j in movers and z.head and j<a):continue
            if np.all(l<=hh+1e-8)and np.all(r>=ll-1e-8)and(w:=strict(g,x))is not None:
                out.append((a,i,n,j,k,m,w))
    return out
def clip(T,z,sign):
 out=[]
 for a,b in zip(T,np.roll(T,-1,axis=0)):
  e=sign*(a[2]-z);f=sign*(b[2]-z)
  if e>=0:out.append(a)
  if (e<0<f)or(f<0<e):out.append((f*a-e*b)/(f-e))
 return np.array(out,float).reshape(-1,3)
def minr(T):
 p=T[:,:2]
 if len(p)<2:return np.linalg.norm(p[0])if len(p)else np.inf
 q=np.roll(p,-1,axis=0)
 cross=p[:,0]*q[:,1]-p[:,1]*q[:,0]
 if len(p)>=3 and (np.all(cross>=1e-9)or np.all(cross<=-1e-9)):return 0.
 v=q-p;ll=np.sum(v*v,axis=1)
 k=np.divide(-np.sum(v*p,axis=1),ll,out=np.zeros_like(ll),where=ll>1e-12)
 return float(np.linalg.norm(p+v*np.minimum(1,np.maximum(0,k))[:,None],axis=1).min())

def path3(a,z=8,hw=28.-1e-5,dy=-16):
    P=path_obstacles(a,a,a)
    S=[[0,-115,z],[0,dy,z],[0,-8,0],[0,0,0]]
    return S,[raw_sweep(P,l,u,0,hw)for l,u in zip(S,S[1:])]
mainRoute, mainHit=path3(65)
assert not any(mainHit)
openRejections={}
for k,a,z in [('lessThanOffset',65,7),('plusOneOffset',65,9),('rotateLess',60,8)]:
    S,h=path3(a,z)
    assert any(h)
    openRejections[k]=dict(park_deg=a,frontOffsetZ_mm=z,route=S,hits=[first(x)for x in h])
stress=[]
for delta in (.25,.5):
    P=path_obstacles(65,65,65); half=28+delta-1e-5
    h=[raw_sweep(P,l,u,0,half)for l,u in zip(mainRoute[:2],mainRoute[1:3])]
    assert (delta>.25)==bool(any(h))
    stress.append(dict(extraPerHalf_mm=delta,firstTwoSweepsOnly=[first(x)for x in h]))
tilt=raw_sweep(path_obstacles(50,50,50),[0,-110,120],[0,-8,0],12)
assert {'F','R','L'}.issubset({x[0]for x in tilt}) and not any(x[0]=='B'for x in tilt)
shortcut=raw_sweep(path_obstacles(65,65,65),[0,-16,8],[0,0,0],0)
assert shortcut and shortcut[0][:3]==('BASE',268,'32526.dat')
assert not meshcoll((50,50,50),'FRL') and not meshcoll((65,65,65),'FRL')
wide=meshcoll((75,75,75),'FRL'); assert len(wide)==8
wrong=[]
for R,F,L in product((90,-90),repeat=3):
    ps=(R,F,L)
    w=meshcoll(ps,'FRL')
    assert len(w)==32 and any(x[0]=='F' and x[3] in ('L','R') and x[2]=='32524.dat' and x[5]=='32524.dat'for x in w)
    wrong.append((ps,len(w),w[:3]))
empty=[]
P={'F':50,'R':50,'L':50}
for which in ('F','R','L'):
    for a in np.linspace(50,65,9):
        P[which]=float(a)
        st=(P['R'],P['F'],P['L'])
        w=meshcoll(st,which)
        assert not w
        empty.append((which,st,w))
# Continuous radial analytic bound for the open physical F against a centered
# 56mm cube. Rotation about world Z preserves these radii and axial slices.
RR=[]
for a,i,name,p,l,h in path_obstacles(65,0,65):
    if a!='F'or not p.head:continue
    for tri in C.world(p):
        if tri[:,2].min()>28 or tri[:,2].max()<-28:continue
        X=clip(clip(tri,-28,1),28,-1)
        if len(X):RR.append((minr(X),i,name))
keep=min(RR)
fmargin=keep[0]-28*np.sqrt(2)
assert np.isclose(fmargin,2.313501336859389)
transfer=[]
for ang in range(65,-1,-5):
    w=meshcoll((65,ang,65),'F');assert not w
    transfer.append((ang,w))
fb=[]
for q in np.linspace(M.OPEN_S,0,9):
    rows=oldclosestate(float(q))
    W=Qcheck(rows,'BF');assert not W
    pp=[(arm,k,part,g,l,r)for arm,k,part,p,g,l,r in rows]
    h=raw_sweep(pp,[0,0,0],[0,0,0],0)
    if q:
        assert not h
    else:
        assert h and {x[0]for x in h}=={'B','F'} and all(x[2]=='50945_nominal.dat'for x in h)
    fb.append(dict(q_LDU=float(q),armAndStructureStrict=W,intendedTireHitsVsCube=h))
print(json.dumps(dict(status='HOLD_NOMINAL_FIXED_B0_INFEED_CORRIDOR_SUPPORT_NOT_REALIZED',
    threeDriveWorkOnlyBRotationCanBeZeroPreviouslyQualifiedMathematics=True,
    actualBAllocatedRoll_deg=0,rigidBExternalFixtureKept=True,hardwareCommandsIssued=0,
    oldHighTrayUnchanged=True,anglesNamedActuatorPosesNotCalibrated=True,
    allJawsInitiallyOpen=True,
    fixedPose65BothOldArmAndCubeSweepsClear=dict(armStateRFL_deg=[65,65,65],
       XYZRoute_mm=mainRoute,meshATriangleSweepExactForLinearFixedOrientation=True,
       nominal56BoxApartFromTinyNumericalShrink_mm=.00002,phaseBoxVsHardware=mainHit),
    windowProbes=openRejections,upperTwoSegmentInflationStress=stress,
    atOldPark50FrontTiltReject=dict(XPitch_deg=12,nativeHitsByFamily=first(tilt)),
    directSlopingToSeatReject=first(shortcut),
    heldAt75HardwareConflicts=len(wide),signed90PoseHardwareRejections=wrong,
    emptyPositioningSamples_F_then_R_then_L=empty,
    FReturnAtNominalCenter=dict(cubeVsFContinuousAllAngleMargin_mm=float(fmargin),limitingOriginalNativePart=keep,otherHardwareSamples=transfer),
    aboveTrayFAndBClosureGeometrySamplesOnly=fb,
    passiveGuideIndependentSupportAndReleaseDesignedOrDemonstrated=False,
    actualF_BHoldTorsionAndB0AntiEscapeTested=False,
    trayMayNotDropFromAnyOfTheseResults=True),indent=2))
