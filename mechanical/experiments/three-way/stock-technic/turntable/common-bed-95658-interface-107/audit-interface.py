#!/usr/bin/env python3
"""Stock 95658 direct sill bridge into the 58-bed, two frozen candidates."""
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

POSITION_SHA='119da4580f0cc620678709d2c5e01c85f7d55ec1a6760fc1a9f90a2434ea08b7'
raw=Path(__file__).with_name('fixed-58-and-33.json').read_bytes()
if hashlib.sha256(raw).hexdigest()!=POSITION_SHA:raise ValueError('incorrect 58/33 frozen positions')
dat=json.loads(raw)
B0=dat['upperAndBed58']; M0=dat['stockVerticalRotor33']
assert len(B0)==58 and len(M0)==33
M={**M0};m=M.pop('nativeMotor')
M['fixedMotorCase']={**m,'partId':'99550c01'}
M['movingMotorHub']={**m,'partId':'99617c01'}
bg={**B0,**M}
X={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in bg.items()}
Rg=lambda a:rot('y',a)
Y=rot('z',90); Z=rot('x',-90)
allFixed=[k for k in M if k=='fixedMotorCase' or k=='statorSill' or k.startswith('ear:')]
actualRotor=[k for k in M if k not in allFixed]
def spec(case):
 new={}; mesh={}; receivers={}
 def put(k,n,p,Q=np.eye(3),at=()):
    new[k]={'partId':n,'xyzMm':np.asarray(p,float).tolist(),'rotationMatrix':np.asarray(Q).round(8).tolist()}
    mesh[k]=xyz_frame(n,Q,p)
    if at:receivers[k]=at
 if case=='direct':
    zz=(-8,8); colX=-24
    put('sillNeck','32523',[-24,0,0])
 else:
    zz=(-24,-16); colX=-16
 for z in zz:
    neck='sillNeck'
    if case=='rear':
       neck=f'rearSillNeck:{z}'
       put(neck,'32523',[-24,0,z],Rg(90))
    put(f'bridgeColumn:{z}','64179',[colX,-32,z],Z)
    if case=='direct':
       put(f'upperPin:{z}','6558',[-24,0,z],Y,(f'bridgeColumn:{z}',neck,'statorSill'))
    else:
       put(f'columnHeadPin:{z}','2780',[colX,-4,z],Y,(f'bridgeColumn:{z}',neck))
       put(f'upperPin:{z}','2780',[-24,4,z],Y,(neck,'statorSill'))
    target=f'bedCross:{z}'
    if case=='rear':
       target=f'addBedCross:{z}'
       put(target,'40490',[-40,-64,z],Rg(90))
       for i in (40,56):
          put(f'sideBedPin:{i}:{z}','2780',[-i,-60,z],Y,(target,f'-1:bedLong:{i}'))
    put(f'lowerPin:{z}','2780',[colX,-60,z],Y,(target,f'bridgeColumn:{z}'))
 return new,mesh,receivers

frozenStaticCrossings={}
for k in X:
 if k not in B0:continue
 for j in M:
    if w:=strike(X[k],X[j]):frozenStaticCrossings[k+'/'+j]=w
assert not frozenStaticCrossings
cc={}
for c in ('direct','rear'):
 Xc,Wx,Nc=spec(c)
 mates={frozenset((k,j)) for k,ff in Nc.items() for j in ff}
 intentional={}; foreign={}
 for k,j in itertools.combinations({**X,**Wx},2):
    if k not in Xc and j not in Xc:continue
    if w:=strike(({**X,**Wx})[k],({**X,**Wx})[j]):
       (intentional if frozenset((k,j)) in mates else foreign)[k+'/'+j]=w
 cc[c]={'numNewRoots':len(Xc),'standingBodies':Xc,'namedNominalSnapHits':intentional,'forbiddenRigidPairs':foreign}
assert len(B0)==58 and len(M0)==33
assert cc['direct']['forbiddenRigidPairs']['fixedMotorCase/bridgeColumn:-8'] and cc['direct']['forbiddenRigidPairs']['movingMotorHub/bridgeColumn:-8']
assert not cc['rear']['forbiddenRigidPairs']
B,nb,joins=spec('rear')
full={**X,**nb}; ps={**bg,**B}
assert len(B)==16
# Splitting nativeMotor into its official shell and output hub is a test
# expansion only, not an extra physical motor or a change of the 33 roots.
assert len(B0)+len(M0)+len(B)==107 and len(full)==108

air={}; rims={}; bearing={}
testGraph={**joins,'ear:16.0':('fixedMotorCase','statorSill'),'ear:32.0':('fixedMotorCase','statorSill')}
near=((.081,.123),(-.127,.091),(.213,.371)); radial=(.221,.81,1.65,2.27)
for k,names in testGraph.items():
 q=ps[k]; C=np.asarray(q['xyzMm']);Q=np.asarray(q['rotationMatrix'])
 A=(full[k]-C)@Q;r=np.linalg.norm(A[:,:,1:],axis=2).max(1)
 a0=A[:,:,0].min()+.05;a1=A[:,:,0].max()-.05
 for name in names:
    H=(full[name]-C)@Q
    def ray(y,z):return [float(w) for w in along_x(H,y,z) if a0<w<a1]
    core=[ray(*t) for t in near];wall=[ray(2.7*math.cos(t),2.7*math.sin(t)) for t in radial]
    assert not any(core) and all(wall),(k,name)
    air[k+'/'+name]={'stockBoreYDirectionCore':core,'radialWallR2p7':wall}
    bearing[k+'/'+name]={f'{ax}:{delta}':strike(full[k]+np.eye(3)[ax]*delta,full[name])
                             for ax in (0,2) for delta in (-.05,.05)}
    assert all(bearing[k+'/'+name].values()),(k,name)
 for sign in (-1,1):
   w=A[(r>2.42)&((sign*A[:,:,0]).max(1)<-7.199999)]
   # Assign receivers in male-local X order. All these pins have actual axis +Y.
   name=names[0 if sign==1 else -1]
   hit=strike(w@Q.T+C+np.array([0,sign*.01,0]),full[name])
   assert len(w)==104 and hit,(k,name)
   rims[k+':'+str(sign)]={'part':name,'signedTranslationMm':sign*.01,'nativeShoulderTriangles':len(w),'xyzMm':hit}
assert len(air)==24 and len(rims)==24

# Combined graph: never introduce artificial ground. The two new stock bridge
# pin rows reach the original left long rails through actual bottom cross-members.
# Bring in only the already verified 58-bed connections, not any old rejected
# fixed dock. Check the exact local source coordinate matches on all links used.
oldEdges={}
for s in (-1,1):
  K=lambda a:f'{s}:{a}'
  for j in (56,88):
    oldEdges[K(f'topPin:{j}')]=(K(f'post:{j}:48'),K('crossTie:80'),K('fixedFrame'))
    oldEdges[K(f'midPin:{j}')]=(K(f'post:{j}:-16'),K('crossTie:16'),K(f'post:{j}:48'))
  oldEdges[K('footPin:56')]=(K('bedLong:56'),K('crossTie:-48'),K('post:56:-16'))
  oldEdges[K('footPin:88')]=(K('crossTie:-48'),K('post:88:-16'))
  oldEdges[K('footPin:40')]=(K('bedLong:40'),K('crossTie:-48'))
  for x in (40,56):
   for z in (-8,8):oldEdges[K(f'bedPin:{x}:{z}')]=(f'bedCross:{s*z}',K(f'bedLong:{x}'))
  oldEdges[K('fixed:56')]=(K('longBeam'),K('fixedFrame'))
  oldEdges[K('fixed:88')]=(K('longBeam'),K('fixedFrame'))
  for i in (16,24):oldEdges[K(f'jaw:{i}')]=(K('MHardFace'),K('longBeam'),K('UHardFace'))
graph={k:set() for k in full}
for k,ns in {**oldEdges,**testGraph}.items():
 for n in ns:
   graph[k].add(n);graph[n].add(k)
def route(a,b,remove=()):
 reached={a,*remove};todo=[[a]]
 for h in todo:
    if h[-1]==b:return h
    for x in sorted(graph[h[-1]]-reached):reached.add(x);todo.append(h+[x])
 return None
physicalGraph={str(s):{tier:route('fixedMotorCase',f'{s}:{tier}HardFace') for tier in ('M','U')} for s in (-1,1)}
assert all(all(j.values()) for j in physicalGraph.values())
withoutRearPins={str(z):{
    'eachUpperFixtureStillHasGraphPathNotLoadQualification':{
       str(s):route('fixedMotorCase',f'{s}:MHardFace',(f'upperPin:{z}',)) for s in (-1,1)}}
             for z in (-24,-16)}
assert all(all(v['eachUpperFixtureStillHasGraphPathNotLoadQualification'].values()) for v in withoutRearPins.values())
assert route('fixedMotorCase','1:MHardFace',('upperPin:-24','upperPin:-16')) is None

def minR(A):
 lo,hi=np.asarray(bbox(A))[:,[0,2]]
 return float(np.linalg.norm(np.maximum(0,np.maximum(lo,-hi))))
def maxR(A):return float(np.linalg.norm(A[:,:,[0,2]],axis=2).max())
def maxY(A):return float(A[:,:,1].max())
def minY(A):return float(A[:,:,1].min())
# Analytic stationary annulus separation through all B yaw angles. We exclude
# the unchanged original motor/sill/hub bearings from the new-clearance claim.
fixedAdditional={**{k:X[k] for k in B0},**nb}
def rotor_clear(additional):
 mm=[]
 for k in actualRotor:
    v=X[k];r=maxR(v);l,h=minY(v),maxY(v)
    for name,B0 in additional.items():
       R=minR(B0);z=max(minY(B0)-h,l-maxY(B0))
       sep=z>=-1.e-7 or R>r
       if not sep:raise RuntimeError('unproved all-angle separation: '+k+'/'+name)
       g=math.hypot(max(0,z),max(0,R-r))
       mm.append((g,k,name,z,R-r))
 w=min(mm)
 return {'pairCount':len(mm),'minConservativeGapMm':round(w[0],8),'nearestNamedPair':list(w[1:3]),
     'nearestYAndRadialSeparationsMm':list(w[3:]),'anglesCoveredByInvarianceDeg':[-180.,180.]}
rotor=rotor_clear(fixedAdditional)
# Bound ideal D cylinder against all upper-frame and added interface (no tray
# collisions counted by design, as the nominal bottom layer is seated on it).
D0,D1,R6=44.,44.+56/3.,28*math.sqrt(2)
dProof={}
for k,A in fixedAdditional.items():
 if maxY(A)<=D0 or minY(A)>=D1:continue
 assert minR(A)>R6
 dProof[k]={'radialGapMm':round(minR(A)-R6,8),'YminMaxMm':[minY(A),maxY(A)]}
assert len(dProof)==4

# First test relative case-model discrepancy only, not actual fastener play.
case=X['fixedMotorCase']; tolerance={}
for ax,values in ((2,(-1.,-.5,-.41,-.4,-.399,-.39,-.2,0.,.2,.4,.5,1.)),(0,(-.5,-.2,.2,.5)),(1,(-.5,-.2,.2,.5))):
 for v in values:
    A=case+np.eye(3)[ax]*v
    tolerance['xyz'[ax]+':'+str(v)]={k:w for k,N in nb.items() if (w:=strike(A,N))}
assert tolerance['z:-0.4'] and not tolerance['z:-0.399'] and not tolerance['z:0.0']
# Side presentation of the entire empty 33 group from +Z. The two new upper
# fasteners are not installed at this stage; the original 33 snap elements
# stay exactly in their original installed assembly coordinates.
static={k:v for k,v in fixedAdditional.items() if k not in ('upperPin:-24','upperPin:-16')}
fixBox={k:bbox(v) for k,v in static.items()}
movingBox={k:bbox(X[k]) for k in M}
side={}
for i in range(193):
    d=96-i*.5
    shift=np.asarray([0,0,d])
    for k in M:
        p0,p1=movingBox[k]
        for n,B0 in static.items():
           lab=k+'/'+n
           if lab in side:continue
           h0,h1=fixBox[n]
           if np.maximum(p0+shift-h1,h0-p1-shift).max()>=-1.e-7:continue
           if w:=strike(X[k]+shift,B0):side[lab]={'remainingPlusZMm':d,'pointMm':w}
assert not side
# Post-presentation two stock clips are tested from +Y without declaring
# their solid entry into chosen receivers free. Show the first shell encounters.
realInsertion={}
for k in ('upperPin:-24','upperPin:-16'):
 body=nb[k];hits={}
 for i in range(97):
    dy=24-i*.25
    A=body+[0,dy,0]
    for j,B0 in full.items():
      if j==k or j in hits:continue
      if w:=strike(A,B0):hits[j]={'remainingPlusYMm':dy,'xyzMm':w,'receiver':j in joins[k]}
 assert set(hits)==set(joins[k]),(k,hits)
 realInsertion[k]=hits

output={'status':'HOLD_GEOMETRIC_REAR_TRUE_HOLE_INTERFACE_CONNECTS_95658_STATOR_WITH_SMALL_CLEARANCE',
 'frozenReferencesUnmoved':{'commonBedRoots':58,'emptyStockRotorRoots':33,'rearOEMParts':16,'verifiableRootCount':107,
    'nominalCubeSeatYmm':44.,'sourcePositionDigest':POSITION_SHA},
 'firstDirectInterfaceSpecificCaseAndHubRejection':cc['direct'],
 'rearTrueHoleCandidate':cc['rear'],
 'sameCoordinateStaticBeforeAddedInterface':frozenStaticCrossings,
 'oldCaseEarsAndNewInterlockPorts_AirAndRealRing':air,'signedPortShearGeometryNotForce':bearing,
 'actualAxialBothEndsRimCheckNotRemovalOrStrength':rims,
 'actualGeometryGraphFromOriginal95658CaseToUpperMAndU':physicalGraph,
 'graphIfOnlyOneRearPinUnlinked':withoutRearPins,'bothRearPinsUnlinkedBreakCasePath':True,
 'signedUnitStaticExampleNotRating':{'forEachIdealYTorqueOfMagnitudeNmm':1.,
      'oldCaseEarSeparationMm':16.,'oldCoupleMemberForceN':.0625,
      'alternateSillPairSeparationMm':8.,'rearCoupleMemberForceN':.125,
      'symmetricPureEqualOppositeXWithoutExteriorPlatform':True},
 'actualStockEmpty33RotorVsAddedFixedBedAndInterface':rotor,
 'idealD56AllYaw':{'DTopYmm':D1,'radiusMm':round(R6,8),'upperGripperActiveDMBoundaryClearanceYmm':round(68.-D1,8),
       'alternativeRearAdapterMaxYmm':max(maxY(g) for g in nb.values()),
       'crossingOnlyFourFixedFieldUprights':dProof},
 'caseSignedLocalDiscrepancyNotManufacturingTolerance':{'projectionToRearColumnGapZMm':round(bbox(case)[0][2]-bbox(nb['bridgeColumn:-16'])[1][2],8),
       'realRigidCaseVsRearStructure':tolerance},
 'empty33PresentationFromPlusZBeforeTheTwoNewSillPins':{'sampleCount':193,'rangeMm':[96,0],'rigidStrictIntersections':side,
     'closedEndSupportsNeedASeparateVerifiedOrderAndBLock':True},
 'newSillPinsLocalInsertionPathNotASnapFitVerification':realInsertion,
 'limits':'33 retains X walls with Z free; no loaded cube custody, calibrated tolerance or both sides clamp preload. Geometric path returns signed loads to one frame but does not verify stiffness, cracked pins, assembly loads, external fixture placement, A, duty cycle, power-off or live operation. Motor shell offsets are sensitivity examples only. No real power or instruction to try the robot.',
 'noRealHardwareOrRemote':True}
print(json.dumps(output,indent=2))
