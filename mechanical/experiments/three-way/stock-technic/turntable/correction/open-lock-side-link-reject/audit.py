#!/usr/bin/env python3
"""Stock 239, one physical side-lock holding attempt: interference and false phase, not an actuator."""
import argparse
from functools import lru_cache
import hashlib,itertools,json,math,subprocess
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
COMMIT='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
# Each tuple gives a committed path, Git object ID, plain-file SHA256, and merge policy.
# The second source deliberately takes priority for overlapping primitive names.
SOURCES=(
 ('mechanical/experiments/three-way/stock-technic/four-arm/compact/models/S1-4F-foundation-bare-review.mpd',
   'a0c0853d13b5787b9e970ba62ab22cdac508f050',
   'c78871ae77b758b19118ebc41e3e7884ef6d3cdfd19dea3cca7df534fc8be73a',True),
 ('generated/mechanical/models/support-raised.mpd',
   '2df8a60383ab355d5f1e6cfbd3e36cb1dc670424',
   '4b33aedabad790a9c929600d30ef1b74761721d0c1d8d6568db6ca5c8f94b8c1',True),
)

def key(v):
    return v.lower().replace(chr(92),'/')

def source_parts(repo):
    allp={}
    for path,git_blob,sha,overwrite in SOURCES:
        ref=f'{COMMIT}:{path}'
        raw=subprocess.run(['git','-C',str(repo),'show',ref],check=True,capture_output=True).stdout
        tagged=('blob '+str(len(raw))+chr(0)).encode()+raw
        if hashlib.sha1(tagged).hexdigest()!=git_blob or hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError(f'Wrong committed model: {ref}')
        p=None
        parts={}
        for line in raw.decode('utf-8-sig').splitlines():
            s=line.strip()
            if s.upper().startswith('0 FILE '):
                p=key(s[7:])
                if p in parts:raise ValueError('Ambiguous MPD name: '+p)
                parts[p]=[]
            elif s.upper()=='0 NOFILE':p=None
            elif p is not None:parts[p].append(s)
        for k,lines in parts.items():
            if overwrite or k not in allp:allp[k]=lines
    return allp

P=argparse.ArgumentParser()
P.add_argument('--repo',type=Path,default=Path.cwd())
a=P.parse_args()
parts=source_parts(a.repo)

@lru_cache(None)
def native(name):
    out=[]
    for line in parts[key(name)]:
        q=line.split()
        if not q:continue
        if q[0]=='1':
            p=np.asarray(q[2:5],float);Q=np.asarray(q[5:14],float).reshape(3,3)
            out.extend(native(' '.join(q[14:]))@Q.T+p)
        elif q[0] in ('3','4'):
            x=np.asarray(q[2:],float).reshape(-1,3)
            out.append(x[:3])
            if len(x)==4:out.append(x[[0,2,3]])
    return np.asarray(out).reshape(-1,3,3)

def o(part):return .4*native(part+'.dat')
def along_x(A,y,z):
 v=A[:,:,1:]-[y,z];a=v[:,1]-v[:,0];b=v[:,2]-v[:,0];d=a[:,0]*b[:,1]-a[:,1]*b[:,0]
 den=np.where(abs(d)<1.e-10,1.,d)
 u=(-v[:,0,0]*b[:,1]+v[:,0,1]*b[:,0])/den;w=(-a[:,0]*v[:,0,1]+a[:,1]*v[:,0,0])/den
 keep=(abs(d)>1.e-10)&(u>1.e-6)&(w>1.e-6)&(u+w<1-1.e-6)
 return np.unique(np.round(A[keep,0,0]+u[keep]*(A[keep,1,0]-A[keep,0,0])+w[keep]*(A[keep,2,0]-A[keep,0,0]),7))
def rot(a,t):return Rotation.from_euler(a,t,degrees=True).as_matrix()
def xyz_frame(n,M,C):return o(n)@M.T+np.asarray(C)
def bbox(v):return v.min((0,1)),v.max((0,1))
def boxjson(v):return np.asarray(bbox(v)).round(8).tolist()
def edges(A,B):
    ap=A.mean(1);bp=B.mean(1)
    ar=np.linalg.norm(A-ap[:,None,:],axis=2).max(1);br=np.linalg.norm(B-bp[:,None,:],axis=2).max(1)
    amin=A.min(1);amax=A.max(1);bmin=B.min(1);bmax=B.max(1)
    for r0,r1 in zip([0,1,2,4,8,16,32,64,128],[1,2,4,8,16,32,64,128,1e20]):
        ids=np.flatnonzero((br>=r0)&(br<r1))
        if not len(ids):continue
        pair=cKDTree(bp[ids]).query_ball_point(ap,ar+br[ids].max()+1.e-7)
        lens=np.asarray([len(row) for row in pair])
        if not lens.sum():continue
        i=np.repeat(np.arange(len(A)),lens);j=ids[np.asarray([k for row in pair for k in row],int)]
        keep=((amin[i]<=bmax[j]+1.e-7)&(bmin[j]<=amax[i]+1.e-7)).all(1);i=i[keep];j=j[keep]
        for k in range(3):
          p,q=A[i,k],A[i,(k+1)%3]; f=B[j];d=q-p;v=f[:,1]-f[:,0];w=f[:,2]-f[:,0];m=np.cross(d,w)
          denom=(v*m).sum(1);good=abs(denom)>1.e-9
          inv=np.divide(1.,denom,out=np.zeros_like(denom),where=good);t=p-f[:,0]
          u=(t*m).sum(1)*inv;t2=np.cross(t,v);r=(d*t2).sum(1)*inv;s=(w*t2).sum(1)*inv
          ok=good&(u>2.e-4)&(r>2.e-4)&(u+r<1-2.e-4)&(s>2.e-4)&(s<1-2.e-4)
          if ok.any():
            kk=np.flatnonzero(ok)[0]
            return (p[kk]+d[kk]*s[kk]).round(4).tolist()
    return None
def strike(A,B):
    al,ah=bbox(A);bl,bh=bbox(B)
    if np.maximum(al-bh,bl-ah).max()>=-1.e-7:return None
    l=np.maximum(al,bl);h=np.minimum(ah,bh)
    A=A[((A.max(1)>=l-1.e-8)&(A.min(1)<=h+1.e-8)).all(1)]
    B=B[((B.max(1)>=l-1.e-8)&(B.min(1)<=h+1.e-8)).all(1)]
    if not len(A) or not len(B):return None
    return edges(A,B) or edges(B,A)

POSITION_SHA='fa675d90ec9bdb77ee0d8a8dd9484d9bcef579a269d51e032513b512af3568c6'
raw=Path(__file__).with_name('fixed-239-zero-datums.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==POSITION_SHA
p=json.loads(raw)
P={**p['upperAndBed58'],**p['stockVerticalRotor33'],**p['migrationAndZ'],**p['ZGuide']}
R=lambda a:np.rint(rot('y',a))
Y=np.rint(rot('z',90));QX=R(-90)@np.array([[0.,0.,-1.],[-1.,0.,0.],[0.,1.,0.]])
W=np.array([[0.,1.,0.],[0.,0.,1.],[1.,0.,0.]])
I=np.eye(3)
sides=(-1,1)
keys=[f'{s}:fixed:{x}' for s,x in itertools.product(sides,(56,88))]
J={f'{s}:{v}' for s in sides for v in ('longBeam','MHardFace','UHardFace','jaw:16','jaw:24')}
J|=set(p['movingRiser'])
X=set(p['movingZCap'])
D={**p['movingRiser'],**p['existingXCap'],**p['movingZCap']}
for s in sides:
  Q=R(0 if s==1 else 180)
  for n,q in p['orthRootedEachSide'][str(s)].items():
     k=f'{s}:ORTH:{n}';D[k]=q
     if n=='stageZ':J.add(k)
     elif not n.startswith(('fx:','axleX:')):X.add(k)
     if n.startswith(('axleX:','axleZ:')):
         u=p['previousReal55013TrialPoses'][k]['actualCentreXYZmm']
         D[k]={'partId':'55013','xyzMm':u,'rotationMatrix':(Q@(I if n.startswith('axleX') else R(-90))).tolist()}
assert len(P)==125
P.update(D)
oldmotor=P.pop('nativeMotor')
P['B:fixedShell']={**oldmotor,'partId':'99550c01'};P['B:movingHub']={**oldmotor,'partId':'99617c01'}
A={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in P.items()}
assert len(A)==240
A0={k:v for k,v in A.items() if k not in keys}
def bounds(v):return {k:bbox(V) for k,V in v.items()}
def overlap(ab,cd):
    a,b=ab;c,d=cd
    return np.maximum(a-d,c-b).max()<-1.e-7
def against(v,H,Hb=None):
    b=bbox(v)
    return {k:w for k,d in H.items() if overlap(b,Hb[k] if Hb is not None else bbox(d)) and (w:=strike(v,d))}
def between(U,V,vb=None):
    cache=bounds(V) if vb is None else vb
    return {k+'/'+n:w for k,t in U.items() for n,w in against(t,V,cache).items()}
def own(U):
    return {a+'/'+b:w for a,b in itertools.combinations(U,2) if (w:=strike(U[a],U[b]))}
def rays(T,C,ax):
    M=(T-np.asarray(C))[:,:,[ax]+[i for i in (0,1,2) if i!=ax]]
    r=lambda a:[along_x(M,*x).tolist() for x in a]
    return {'axisCore':r(((.081,.123),(-.127,.091),(.213,.371))),
      'nativeRadialWall':r([(2.7*math.cos(t),2.7*math.sin(t)) for t in (.221,.81,1.65,2.27)])}
G={};geom={};known=set()
for s in sides:
    Q=R(0 if s>0 else 180)
    def add(k,n,c,U=I):
        C=np.asarray(c)@Q.T; O=Q@U;k=f'{s}:trial:{k}'
        G[k]=xyz_frame(n,O,C)
        geom[k]={'partId':n,'xyzMm':C.tolist(),'rotationMatrix':O.tolist()}
    def link(a,*parts):
        for b in parts:
            if b.startswith('/'):b=f'{s}:'+b[1:]
            else:b=f'{s}:trial:'+b
            known.add(frozenset((f'{s}:trial:{a}',b)))
    add('carrier','14720',[72,96,32],R(90))
    for x in (56,88):
        add(f'lock6558:{x}','6558',[x,88,32],Y)
        link(f'lock6558:{x}','carrier','/fixedFrame','/longBeam')
    for z in (24,40):
        add(f'spacer:{z}','18654',[88,104,z])
        add(f'upperPin:{z}','6558',[88,104,z],Y)
        link(f'upperPin:{z}','carrier',f'spacer:{z}','shelf32526')
    add('shelf32526','32526',[88,112,24])
    add('eye15100','15100',[104,104,56],QX)
    add('pivot2780','2780',[100,104,56])
    add('upright32316','32316',[96,96,56],W)
    link('eye15100','shelf32526')
    link('pivot2780','eye15100','upright32316')
def world(k,dx,dz):
    if k not in (J|X):return A[k]
    s=int(k.split(':',1)[0])
    return A[k]+[s*dx,0.,s*dz if k in J else 0.]
def cand(h):return {k:v+[0,h,0] for k,v in G.items()}
bounds_closed=bounds(A0)
def unexpected(h,dx=0.,dz=0.):
    M=cand(h)
    if not dx and not dz:P0,bb=A0,bounds_closed
    else:P0,bb={k:world(k,dx,dz) for k in A0},None
    return {k:v for k,v in between(M,P0,bb).items() if frozenset(k.split('/')) not in known}
# Separate real contacts belonging to the failing candidate from legitimate
# existing forcing fits at nominal axial assembly.
own_nonmating={k:v for k,v in own(G).items() if frozenset(k.split('/')) not in known}
assert len(own_nonmating)==2 and all('shelf32526' in k and 'upright32316' in k for k in own_nonmating)
timing={}
for i in range(161):
    d=i*.05
    h=unexpected(d)
    for k,v in h.items():
        if k not in timing:timing[k]={'firstStrictLiftMmSampled':d,'XYZmm':v}
for s in sides:
    assert timing[f'{s}:trial:eye15100/{s}:cap14720']['firstStrictLiftMmSampled']==0.
    assert all(timing[f'{s}:trial:carrier/{s}:ORTH:axleZ:{x}']['firstStrictLiftMmSampled']>0. for x in (64,80))
locations={str(h):unexpected(h) for h in (0.,4.,7.95,8.)}
opened={}
for i in range(41):
    d=i*.025
    q=unexpected(8.,d,d)
    for k,w in q.items():
        if k not in opened:opened[k]={'firstStrictXZEachMm':d,'XYZmm':w}
assert all(opened[f'{s}:trial:upright32316/{s}:ORTH:stageZ']['firstStrictXZEachMm']>0. for s in sides)

# Positive physical transverse root in isolation and control distinguishing
# air through the previous outboard plate from air with a structural wall.
park={}
for s in sides:
    Q=R(0 if s==1 else 180)
    C=np.array([92.,88.,56.])@Q.T
    tag=f'{s}:trial:upright32316'
    Apark=xyz_frame('2780',Q,C)
    Fm=f'{s}:fixedFrame';cap=f'{s}:cap14720'
    root=rays(A[Fm],C,0); clearance=rays(A[cap],C,0)
    assert not any(root['axisCore']) and all(root['nativeRadialWall'])
    assert not any(clearance['axisCore']) and not any(clearance['nativeRadialWall'])
    arm={}
    for d in (0.,8.):
        W0=G[tag]+[0,d,0]
        data=rays(W0,C,0)
        assert not any(data['axisCore']) and all(data['nativeRadialWall'])
        endpoints={name:A[name] for name in A0}
        endpoints[tag]=W0
        bb=bounds(endpoints)
        p0={}
        for j in range(97):
            rem=24.-.25*j
            for n,t in against(Apark+[s*rem,0.,0.],endpoints,bb).items():
                if n not in p0:p0[n]={'remainingSideXmm':rem,'originalTrianglesXYZmm':t}
        assert set(p0)=={Fm,tag},(s,d,p0)
        # Explicit radial part of pin excludes split retaining sections.
        loc=(Apark-C)@Q
        rad=np.linalg.norm(loc[:,:,1:],axis=2).max(1)
        K=loc[(rad<2.42)&(np.abs(loc[:,:,0]).max(1)<7.19)]@Q.T+C
        assert not strike(K,W0)
        shear={str(z):strike(K,W0+[0,z,0]) for z in (-.025,.025)}
        assert all(shear.values()),(s,d,shear)
        stops={}
        for sig in sides:
            Pk=loc[(rad>2.42)&((sig*loc[:,:,0]).max(1)<-7.199999)]
            hh=Pk@Q.T+C+Q[:,0]*.01*sig
            contacts=against(hh,{Fm:A[Fm],tag:W0})
            assert len(Pk)==104 and len(contacts)==1,(s,d,sig,contacts)
            stops[str(sig)]={'expectedSideStrokeMM':sig*.01,'witnessXYZmm':contacts}
        arm[str(d)]={'actualUprightPort':data,'sideInsertionOrReverseSamples':97,'nominalTrueMatches':p0,
                     'closedAndOpenBothTakeThisSamePin':True,'isolatedBlockOfVerticalCarrierBothSigns':shear,
                     'positiveSnapRimsLocalGeometricNotFatigue':stops}
    park[str(s)]={'trueFrameXPortNotOldYGrid':root,'rightCapPlaneAxialAccessIsVoidNotASecondRoot':clearance,
        'candidateSameMarkerCanLockAtFalseZeroAndAt8':arm}
# Wrong return at dX=dZ=1 mm; material of the core, not the snap lip.
# Confirm closed zero fits, and compare prior stock 2780 at the same tip.
wrong={}
for s,x in itertools.product(sides,(56,88)):
   nb=f'{s}:trial:lock6558:{x}'; stock=f'{s}:fixed:{x}'; beam=f'{s}:longBeam'
   rec={}
   for k,V,Qp in ((nb,G[nb],geom[nb]),(stock,A[stock],P[stock])):
      P0=np.asarray(Qp['xyzMm']);Q=np.asarray(Qp['rotationMatrix'])
      L0=(V-P0)@Q;r=np.linalg.norm(L0[:,:,1:],axis=2).max(1)
      keep=(r<2.42)&((V[:,:,1].max(1))<83.99)
      B=V[keep]
      assert len(B)>0 and not strike(B,A[beam]),(k,len(B))
      z0=strike(B,world(beam,1.,1.))
      assert z0,(k,len(B))
      first={}
      for i in range(321):
          h=8.-i*.025
          if w:=strike(B+[0,h,0],world(beam,1.,1.)):
              first={'remainingLiftFirstStrictSampleMm':h,'firstSolidCoreXYZmm':w};break
      assert first
      rec[k]={'trueZeroNoCoreStrict':True,'wrongXYAxisOffsetHypotenuseMm':math.sqrt(2.),'wrongClosedCoreXYZmm':z0,
              'firstWrongLowerAt1Each':first}
   wrong[str((s,x))]=rec
out={'status':'HOLD_SIDE_PARKING_PIN_ISOLATED_TWO_SIGN_STOP_BUT_FALSE_CLOSED_PHASE_AND_COMPLETE_239_ROUTE_COLLIDES',
  'original239ZcapWitnessSHA256':'609a6efafe3304d408ceb023472bb9ec0fd9d45319229b4a6e61ef030f182b5d',
  'original193and239NotModified':True,'onlyCandidateBodyPositionsAtClosedNotABOMOrOperational':geom,
  'sourceExact239NumericalPositionsSHA256':POSITION_SHA,
  'differentThirdNativeBodyOverlapAtEveryLift':own_nonmating,
  'firstExactStockObstructionsVerticalLiftWithAll239BodiesNominalRails':timing,
  'specificClosedHalfAndParkedZeroAlignedOverlays':locations,
  'firstHardContactsInParkedLift8DuringOneMmOpenOn239':opened,
  'retainedOnlyIndependentlyProvedRealSideRootsAndWrongPhaseCounterexample':park,
  'oldOrTrialZeroAndOneMmMisalignedPhysicalCoreControls':wrong,
  'disassemblyClaimScope':'Isolated horizontal parking pin real axis in and out; not a maintenance path for the colliding assembled carrier or a real action.',
  'consequence':'Cannot claim independent power-off parking in the 239 overlay. Static base collision, intermediate rail penetration and parity-alias both remain, before designing any A drive.',
  'noPoweredHardwareNoAddedMotorNoRemote':True}
print(json.dumps(out,indent=2))
