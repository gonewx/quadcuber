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
    mid=a@p0; v=a@d; reach=np.abs(a)@np.broadcast_to(np.asarray(hw),(3,))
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
    expansion=np.abs(R)@np.broadcast_to(np.asarray(hw),(3,))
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


def edg(T):
    return np.concatenate([T[:,0],T[:,1],T[:,2]]),np.concatenate([T[:,1],T[:,2],T[:,0]])
def broadfaces(A,H,d):
    la,ha=box(A);lh,hh=box(H)
    low=np.minimum(la,la+d);high=np.maximum(ha,ha+d)
    mo=((A.max(1)>=np.minimum(lh,lh-d)-1e-8)&(A.min(1)<=np.maximum(hh,hh-d)+1e-8)).all(1)
    st=((H.max(1)>=low-1e-8)&(H.min(1)<=high+1e-8)).all(1)
    return A[mo],H[st]
def movingedge(T,faces,d,tol=.0002,reverse=False):
    p,q=edg(T);l,r=faces.min(1),faces.max(1)
    loedge=np.minimum(np.minimum(p,q),np.minimum(p+d,q+d))
    hiedge=np.maximum(np.maximum(p,q),np.maximum(p+d,q+d))
    candidates=[]
    for i in range(0,len(p),64):
        sel,j=np.where(((loedge[i:i+64,None]<=r[None]+1e-8)&(hiedge[i:i+64,None]>=l[None]-1e-8)).all(2))
        if not len(sel):continue
        I=i+sel
        P=p[I];V=q[I]-P; U=faces[j];a=U[:,1]-U[:,0];b=U[:,2]-U[:,0]
        h=np.cross(V,b);det=(a*h).sum(1);OK=np.abs(det)>1e-9
        inv=np.divide(1.,det,out=np.zeros_like(det),where=OK)
        w=P-U[:,0]
        c=np.cross(w,a);f=np.cross(d,a)
        u0=(w*h).sum(1)*inv;u1=(d*h).sum(1)*inv
        v0=(c*V).sum(1)*inv;v1=(f*V).sum(1)*inv
        k0=(c*b).sum(1)*inv;k1=(f*b).sum(1)*inv
        l0=np.stack([u0,v0,1-u0-v0,k0,1-k0],axis=1)
        v=np.stack([u1,v1,-u1-v1,k1,-k1],axis=1)
        P0=np.abs(v)<=1e-12
        good=OK & ((~P0)|(l0>tol)).all(1)
        t=np.divide(tol-l0,v,out=np.zeros_like(l0),where=~P0)
        tl=np.maximum(0,np.where(v>1e-12,t,-np.inf).max(1))
        tr=np.minimum(1,np.where(v<-1e-12,t,np.inf).min(1))
        idx=np.flatnonzero(good&(tl<tr-1e-10))
        if not len(idx):continue
        j0=int(idx[np.argmin(tl[idx])])
        t0=float(tl[j0]);r0=float(tr[j0]);m=t0+min(.0001,(r0-t0)*.5)
        w0=P[j0]+(np.zeros(3)if reverse else d*m)+V[j0]*(k0[j0]+k1[j0]*m)
        candidates.append(dict(strictIntervalStarts=t0,strictIntervalEnds=r0,
             exampleParameter=m,exampleXYZ_mm=w0.round(6).tolist(),direction='stationary-edge' if reverse else 'toe-edge'))
    return min(candidates,key=lambda q:q['strictIntervalStarts'])if candidates else None
def swept_strict(A,H,d):
    A,H=broadfaces(A,H,d)
    if not len(A)or not len(H):return None
    m=movingedge(A,H,d)
    n=movingedge(H,A,-d,reverse=True)
    if m and n:return min([m,n],key=lambda q:q['strictIntervalStarts'])
    return m or n

Rot=np.array([[0,0,1],[0,1,0],[-1,0,0]],float)
toe=(C.mesh('32523.dat')@Rot.T)*.4
P=np.array([[0,-115,8],[0,-16,8],[0,-8,0],[0,0,0]],float)
parts=path_obstacles(65,65,65)
def toes(c,sign):
    return toe+[0,c[1]+32,sign*15.8]
def trajectory(start,d):
    d=np.array(d,float)
    l,h=box(start);low=np.minimum(l,l+d);hi=np.maximum(h,h+d)
    checks=[]
    for a,i,n,p,s,t in parts:
        if np.any(s>hi+1e-8)or np.any(t<low-1e-8):continue
        g=p if isinstance(p,np.ndarray)else C.world(p)
        w=swept_strict(start,g,d)
        if w:checks.append((a,i,n,w))
    return sorted(checks,key=lambda q:q[-1]['strictIntervalStarts'])


inp=json.loads((here/'input.json').read_text())
assert inp['toeModel']=='32523.dat' and np.array_equal(Rot,inp['rotationLocalToWorld'])
assert np.array_equal(P,inp['cubeCenterXyz_mm'])
assert set(inp['toeCenterZ_mm'])=={-15.8,15.8}
assert np.array_equal(P[:,1]+32,inp['toeCenterY_mm'])
if len(sys.argv)==3:
    p=Path(sys.argv[2])
    assert sha256(p.read_bytes()).hexdigest()==inp['custodyProofSha256']
    v=json.loads(p.read_text())
    assert [r['toe_center_Z_mm']for r in v['actual_real_toe_geometry']]==[-15.8,15.8]
lo,hi=box(toe);extent=(hi-lo)/2.
assert np.allclose(extent,[11.6,4,3.6])
native=toe[(np.abs(toe[:,:,1]+4)<1e-8).all(1)]
area=float(np.linalg.norm(np.cross(native[:,1]-native[:,0],native[:,2]-native[:,0]),axis=1).sum()/2.)
assert len(native)==168 and np.isclose(area,46.88804456102957)
# Hull edges are only used to bound the vertical bottom pressure patches, not
# to assume measured stiffness, friction or load division.
def hull(pts):
    def sign(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    t=sorted(set(map(tuple,pts)))
    if len(t)<=2:return t
    H=[];L=[]
    for p in t:
        while len(H)>=2 and sign(H[-2],H[-1],p)<=0:H.pop()
        H.append(p)
    for p in reversed(t):
        while len(L)>=2 and sign(L[-2],L[-1],p)<=0:L.pop()
        L.append(p)
    return np.array(H[:-1]+L[:-1],float)
def inside_margin(h,p):
    q=np.roll(h,-1,axis=0);v=q-h;d=np.array(p)-h
    return float(np.min((v[:,0]*d[:,1]-v[:,1]*d[:,0])/np.linalg.norm(v,axis=1)))
Top=[native[:,:,[0,2]].reshape(-1,2)+[0.,s*15.8]for s in (-1,1)]
joint=hull(np.vstack(Top));nom=[inside_margin(joint,[0,z])for z in (0,8)]
single=[[inside_margin(hull(H),[0,z])for z in (0,8)]for H in Top]
assert np.isclose(min(nom),11.4)and max(np.array(single).flatten())<0
footClear=[]
for j in range(4):
    body=P[j]
    zz=[(s,s*15.8-3.6-(body[2]-28),(body[2]+28)-(s*15.8+3.6))for s in (-1,1)]
    footClear.append(dict(bodyCenterXYZ_mm=body.tolist(),separationZToCubeFootprint_mm=zz,
                          commonYPlane_mm=float(body[1]+28)))
assert np.isclose(min(min(a[1],a[2])for j in footClear for a in j['separationZToCubeFootprint_mm']),.6)
assert np.isclose(15.8+16-3.6-28,.2)
main=[]
for s in (-1,1):
    support,boxes,swapped=[],[],[]
    T=toe
    tails=[]
    for j in range(3):
        d=np.array([0.,P[j+1,1]-P[j,1],0.])
        w=trajectory(toes(P[j],s),d);assert not w
        a=[0,P[j,1]+32,s*15.8];b=[0,P[j+1,1]+32,s*15.8]
        tails.append((a,b))
        support.append((j+1,a,b,w))
        wrong=C.mesh('32523.dat')*.4+a
        swapped.append((j+1,trajectory(wrong,d)))
    a=[0,32,s*15.8];b=[0,32,s*31.8]
    out=trajectory(toes(P[-1],s),[0,0,s*16]);assert not out
    tails.append((a,b))
    access=trajectory(toes(P[0],s)+[0,0,s*16],[0,0,-s*16]);assert not access
    wrong=C.mesh('32523.dat')*.4+a
    misOut=trajectory(wrong,[0,0,s*16]);assert misOut
    for skin in (0,.25,.5,.6):
        H=[first(raw_sweep(parts,p,q,0,extent+skin))for p,q in tails]
        assert (skin==.6)==bool(any(H))
        boxes.append((skin,H))
    if s==-1:
        h=swapped[0][1]
        assert h[0][0:3]==('B',153,'50945_nominal.dat')
        assert next(x for x in h if x[2]!='50945_nominal.dat')[0:3]==('B',152,'42610.dat')
    else:assert not swapped[0][1]
    assert swapped[2][1][0][0:3]==('BASE',259 if s==-1 else 261,'32524.dat')
    main.append(dict(sign=s,rigidToeWorldOrientationUnchanged=True,
        threeSegmentsSupportFollowYOnly=support,toeDoesNotFollowCubeZ=True,
        afterSeatOutwardZ16Strict=out,firstWaypointNativeToeOnlySideAccessZ16Strict=access,
        conservativeMovingWholeToeBoxAdditionalSkin_mm=boxes,
        misbuiltLongAxisParallelZContinuousContacts=swapped,
        misbuiltLongAxisParallelZOutwardsContacts=misOut))
# Regression of exact affine intersection time, independent of this fixture scenario.
Rprobe=M.orient('+y','+z','+x');pr=(C.mesh('32062.dat')@Rprobe.T)*.4+[-41.6,40,-80]
host=next(x[2]for x in cage if x[0]=='outer-frame')
hit=swept_strict(pr,host,np.array([0.,-16.,0.]))
assert hit and .25<hit['strictIntervalStarts']<.251
print(json.dumps(dict(status='HOLD_BOTH_NATIVE_TOE_BODIES_CLEAR_FIXEDB65_WITHOUT_SUPPORT_SYSTEM',
    hardwareCommandsIssued=0,upstreamCustodySHA256=inp['custodyProofSha256'],
    B0_F_R_L_OpenPark65=inp['machine'],
    nominalToeBodyHalfExtentsXYZ_mm=extent.tolist(),
    nominalNativeToeTopFacets=168,nominalNativePressureAreaPerToe_mm2=area,
    idealTwoToeConvexHullMinInteriorMarginProjectedOverZ0To8_mm=min(nom),
    noActualLoadOrWeightSplitEvidence=True,
    oneToeOnlySignedMarginAtZ0OrZ8_mm=single,
    nominalWithCubeFootprintAndTopPlane=footClear,
    boundaryEarlyCADRegTest=hit,
    perSideResults=main,
    afterOutwardToeInnerEdgeBeyondNominalCube_mm=.2,
    conservativeHalfMillimetreToeInflationOnlyAgainstOldMachine=True,
    verifiedSupportHardwareInstalled=False,assumedGroundOrGuide=False,
    actualSeatingOrTransferProven=False),indent=2))
