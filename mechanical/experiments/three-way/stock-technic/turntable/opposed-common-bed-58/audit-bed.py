#!/usr/bin/env python3
"""Independent OEM common bed from the 16 verified upper clamp positions."""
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

POSITION_SHA='4c2c76da8650b7b6017fe3cfa1d5ce42e3a6a0835d7dc82075d6c503e58c1813'
raw=Path(__file__).with_name('fixed-16-positions.json').read_bytes()
if hashlib.sha256(raw).hexdigest()!=POSITION_SHA:raise ValueError('incorrect 16-root fixture')
old=json.loads(raw);assert len(old)==16
X={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in old.items()}
new={}; mesh={}; receivers={}
def place(k,n,c,Q=np.eye(3),mates=()):
 new[k]={'partId':n,'xyzMm':np.asarray(c,float).tolist(),'rotationMatrix':np.asarray(Q).round(8).tolist()}
 mesh[k]=xyz_frame(n,Q,c)
 if mates:receivers[k]=mates
Y=rot('z',90)
cross=rot('y',90)
# 64179 length in native +Z maps to +Y. Its native through-face normal +Y maps to +X.
C=np.asarray([[0.,1.,0.],[0.,0.,1.],[1.,0.,0.]])
assert np.linalg.det(C)==1.
for z in (-8,8):
 place(f'bedCross:{z}','32278',[0,-64,z],cross)
for s in (-1,1):
 T=np.diag([float(s),1.,float(s)])
 K=lambda k:f'{s}:{k}'
 def p(k,n,c,M=np.eye(3),mates=()):
    place(K(k),n,T@c,T@M,mates)
 for y in (80,16,-48):
  p(f'crossTie:{y}','40490',[72 if y!=-48 else 64,y,80],cross)
 for x in (56,88):
  for y in (48,-16):p(f'post:{x}:{y}','64179',[x,y,80],C)
  p(f'topPin:{x}','6558',[x,80,80],Y,(K(f'post:{x}:48'),K('crossTie:80'),K('fixedFrame')))
  p(f'midPin:{x}','6558',[x,16,80],Y,(K(f'post:{x}:-16'),K('crossTie:16'),K(f'post:{x}:48')))
 p('footPin:88','2780',[88,-44,80],Y,(K('crossTie:-48'),K('post:88:-16')))
 p('footPin:56','6558',[56,-48,80],Y,(K('bedLong:56'),K('crossTie:-48'),K('post:56:-16')))
 p('footPin:40','2780',[40,-52,80],Y,(K('bedLong:40'),K('crossTie:-48')))
 for x in (40,56):
  p(f'bedLong:{x}','32278',[x,-56,40])
  for z in (-8,8):
   p(f'bedPin:{x}:{z}','2780',[x,-60,z],Y,(f'bedCross:{s*z}',K(f'bedLong:{x}')))
assert len(new)==42 and len(receivers)==22
allParts={**X,**mesh}; pset={**old,**new}; assert len(allParts)==58
controls={};blocked={}; strict={}; pinCaps={}; shoulders={}; rawOpening={}

def core(axle,sideA,sideB):
    B=(sideB-sideA)@axle
    return B
near=((.081,.123),(-.127,.091),(.213,.371))
rz=(.221,.81,1.65,2.27)
for k,names in receivers.items():
 v=new[k];P=np.asarray(v['rotationMatrix']);c=np.asarray(v['xyzMm'])
 A=(mesh[k]-c)@P
 localSpan=(float(A[:,:,0].min()+.05),float(A[:,:,0].max()-.05))
 for name in names:
  B=core(P,c,allParts[name])
  rx=lambda offs:[float(z) for z in along_x(B,*offs) if localSpan[0]<z<localSpan[1]]
  mid=[rx(t) for t in near]
  side=[rx((2.7*math.cos(t),2.7*math.sin(t))) for t in rz]
  record={'axisCoreInActualPinSpanMm':mid,'R2p7GenuineCircularWallCrossingsMm':side,
          'receiverID':pset[name]['partId'],'axis':'Y'}
  if any(mid) or not all(side):
   blocked[k+'/'+name]=record
  else:controls[k+'/'+name]=record
 if not any(label.startswith(k+'/') for label in blocked):
    localRadius=np.linalg.norm(A[:,:,1:],axis=2).max(1)
    extent=12. if v['partId']=='6558' else 8.
    for s in (-1.,1.):
       lip=A[(localRadius>2.42)&((s*A[:,:,0]).max(1)<=-extent+.800001)]
       by=names[0 if s==1 else -1]
       shifted=lip@P.T+c+.01*s*P[:,0]
       w=strike(shifted,allParts[by])
       pinCaps[k+':'+str(s)]={'witness':w,'candidateRimTriangles':len(lip),'axialDeltaMm':.01*s,'receiver':by}

mates={frozenset([k,n]) for k,nn in receivers.items() for n in nn}
nominal={}
for k,b in itertools.combinations(allParts,2):
 if k in old and b in old:continue
 if w:=strike(allParts[k],allParts[b]):
    (nominal if frozenset((k,b)) in mates else strict)[k+'/'+b]=w
assert not blocked and not strict
assert len(controls)==54 and len(pinCaps)==44 and all(z['witness'] for z in pinCaps.values())

# Re-establish the original 16 connections on actual receiver and actual pose;
# do not equate the left and right fixedFrame names with fixture ground.
oldJ={'jaw:16':('MHardFace','longBeam','UHardFace'),'jaw:24':('MHardFace','longBeam','UHardFace'),
      'fixed:56':('longBeam','fixedFrame'),'fixed:88':('longBeam','fixedFrame')}
adj={k:set() for k in allParts}
oldControls={}
for s in (-1,1):
 for m,r in oldJ.items():
  k=f'{s}:{m}';p=pset[k];E=np.asarray(p['rotationMatrix']);c=np.asarray(p['xyzMm'])
  for n in r:
   name=f'{s}:{n}'
   A=(allParts[name]-c)@E
   assert not any(len(along_x(A,*yz)) for yz in near)
   assert all(len(along_x(A,2.7*math.cos(t),2.7*math.sin(t))) for t in rz)
   oldControls[k+'/'+name]='same true Y bore consumed by frozen right/left jaw'
   adj[k].add(name);adj[name].add(k)
for k,links in receivers.items():
 for n in links:
  adj[k].add(n);adj[n].add(k)
assert len(oldControls)==20 and sum(len(v) for v in adj.values())==2*(20+54)
def path(src,target,without=()):
 seen=set(without)|{src};routes=[[src]]
 for steps in routes:
  if steps[-1]==target:return steps
  for v in sorted(adj[steps[-1]] - seen):
   seen.add(v);routes.append(steps+[v])
 return None
A='-1:MHardFace';B='1:MHardFace'
main=path(A,B)
two={str(z):path(A,B,(f'bedCross:{-z}',)) for z in (-8,8)}
assert main and all(two.values()) and path(A,B,('bedCross:-8','bedCross:8')) is None
assert all(f'bedCross:{z}' in two[str(z)] for z in (-8,8))
rootReach={str(s):{h:path(f'{s}:{h}',f'{s}:fixedFrame') for h in ('MHardFace','UHardFace')} for s in (-1,1)}
# analytically bounding the full yaw envelope by a circumscribed radial cylinder.
# Select all upper/bed parts whose actual Y bounds can enter the target slab.
cutLo,cutHi=44.,44.+56/3.
sweepRadius=28.*math.sqrt(2)
def radialAabbLower(v):
    l,h=np.asarray(bbox(v))[:,[0,2]]
    return float(np.linalg.norm(np.maximum(0,np.maximum(l,-h))))
D_out={}
for k,t in allParts.items():
 l,h=bbox(t)
 if l[1]>=cutHi or h[1]<=cutLo:continue
 rad=radialAabbLower(t)
 assert rad>sweepRadius
 D_out[k]={'YBoundsMm':[float(l[1]),float(h[1])],
       'AABBRadialLowerMm':round(rad,8),'gapVsIdealWholeCircleMm':round(rad-sweepRadius,8)}
strutsExactly={f'{s0}:post:{x}:48' for s0 in (-1,1) for x in (56,88)}
assert set(D_out)==strutsExactly
fullClearance=min(x['gapVsIdealWholeCircleMm'] for x in D_out.values())
# This is the distance lower bound to the cylinder (incl. Y-separated members);
# do not confuse the large outer-post radial clearance with nearest model gap.
def spatialYorRadial(v):
 l,h=bbox(v); yg=max(0.,float(l[1])-cutHi,cutLo-float(h[1]))
 rg=max(0.,radialAabbLower(v)-sweepRadius)
 return round(math.hypot(yg,rg),8)
closest=min((spatialYorRadial(v),k) for k,v in allParts.items())
assert closest[0]>5.3333333-1.e-7

# Restrict these checks to body presentation before its pins are added.
# We never exclude a pin from the generated pin contacts by labeling it as a mate.
approach={}
body={k:v for k,v in allParts.items() if k not in receivers and not any(w in k for w in ('fixed:','jaw:'))}
staticBoxes={k:bbox(v) for k,v in allParts.items()}
def shiftedStrike(moving,stationary,delta):
    la,ha=staticBoxes[moving];lb,hb=staticBoxes[stationary]
    if np.maximum(la+delta-hb,lb-ha-delta).max()>=-1.e-7:return None
    return strike(allParts[moving]+delta,allParts[stationary])
samples=49
for s in (-1,1):
 for x in (56,88):
  for y in (48,-16):
    k=f'{s}:post:{x}:{y}';first={}
    # The inner tower presents from centre, the outer tower presents from outside.
    direction=s*(1 if x==88 else -1)
    for j in range(samples):
     travel=24-.5*j
     shift=np.asarray([direction*travel,0,0])
     for name in body:
      if name==k or name in first:continue
      if w:=shiftedStrike(k,name,shift):first[name]={'remainingTravelMm':travel,'xyzMm':w}
    approach[k]={'alongWorldAxis':'X','inFromSign':direction,'samples':samples,'nonpinStrictWitnesses':first}
    assert not first,(k,first)
# Unmasked stock pin approaches: one of each representative stack on each side.
# First strict shell contacts are not waived; correctly directed snap fits still
# require elastic insertion/force/part-tolerance validation.
for s in (-1,1):
 for k0 in ('topPin:56','midPin:56','footPin:56','bedPin:56:8'):
  k=f'{s}:{k0}'
  p=np.asarray(new[k]['xyzMm'])
  hit={}
  for j in range(97):
   d=24-j*.25;shift=np.asarray([0,d,0])
   for name in allParts:
    if name==k or name in hit:continue
    if w:=shiftedStrike(k,name,shift):
        hit[name]={'remainingFromPlusYmm':d,'pointMm':w,
                  'radialDistanceFromAxisMm':round(math.hypot(w[0]-p[0],w[2]-p[2]),8),
                  'namedReceiver':name in receivers[k]}
  assert set(receivers[k])<=set(hit)
  rawOpening[k]=hit

out={'status':'HOLD_GEOMETRIC_TWO_TIER_SHARED_BED_CONNECTED_WITH_TRUE_AXES_NO_LOADED_OR_POWERED_MACHINE',
     'oldVerifiedUpper16Unmodified':True,'totalStockInstances':len(allParts),'newStockInstances':len(new),
     'newPartsById':{p:sum(x['partId']==p for x in new.values()) for p in sorted(set(v['partId'] for v in new.values()))},
     'addedGeometry':new,'nativeNearAxisAndWallTests':controls,'oldTruePortControls':oldControls,
     'rigidUnintendedOverlap':strict,'rigidNamedSpringPinSurfaceContacts_NotWaived':nominal,
     'integralRimDirectionalSensitivityNotPhysicalWithdrawalRatings':pinCaps,
     'localEachUpstreamToItsFrame':rootReach,'fullyConnectedPathFromLeftMToRightM':main,
     'mechanicalGraphUsesBothCrossBracesSeparately_TestRoutes':two,
     'noPathWhenBothCrossBracesRemoved':True,
     'normalisedGeometricLoadExample':{'assumedYTorqueNmm':[-1,1],
         'eachLocalPairTransverseDistanceMm':32.,'equalOppositeLocalZForcePer1NmmN':.03125,
         'floorTwoCrossBarsZSeparationMm':16.,'equalOppositeFloorXForcePer1NmmN':.0625,
         'strengthStiffnessDampingGroundingNotInferred':True},
     'pinApproachNominalRigidFirstContacts_NotElasticInsertionPass':rawOpening,
     'towerPresentationWithPinsNotInserted':approach,
     'noExternalPlatformReactionAssumption':True,
     'nominalIdealDAllYawEnvelope':{'slabYmm':[cutLo,cutHi],'idealD56YawCylinderRadialBoundMm':round(sweepRadius,8),
          'everyAddedPartInYSlabWithConservativeAxialCylinderClearance':D_out,
          'smallestRadialGapOfFourUprightFramesMm':fullClearance,
          'overallConservativeGapInclElsewhereMm':closest[0],'overallConservativeGapNearestPart':closest[1],
          'lowerCrossMembersCentreYmm':-64.,
          'notRealRotorOrLoadedAcceptance':'No lower drive, table, prior 67/115, ideal motor position, support floor, A linkage, or B mechanism is supplied. An ideal D-cylinder result cannot be substituted for an actual turntable/motor sweep.'},
     'noHardwareNoRemote':True}
print(json.dumps(out,indent=2))
