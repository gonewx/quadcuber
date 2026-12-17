#!/usr/bin/env python3
"""Stock 125 upper jaws: actual fixed joints, one-pin turn refusal, and constrained-interface target."""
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

POSITION_SHA='d33417c53a940bc4522a9ff842bf6c23410ebdba67f52a8607ce14ce16b61a5f'
raw=Path(__file__).with_name('locked-base-125.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==POSITION_SHA
p=json.loads(raw)
B0=p['upperAndBed58']; M0=p['stockVerticalRotor33']; old=p['migrationAndZ']; Z6=p['ZGuide']
allStock={**B0,**M0,**old,**Z6}
assert (len(B0),len(M0),len(old),len(Z6))==(58,33,28,6)
M={**allStock}
motor=M.pop('nativeMotor')
M['B:fixedShell']={**motor,'partId':'99550c01'}
M['B:movingHub']={**motor,'partId':'99617c01'}
assert len(M)==126 and len(allStock)==125
X={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in M.items()}
R=lambda a:rot('y',a)
Y=np.rint(rot('z',90))
moveKinds=('longBeam','MHardFace','UHardFace','jaw:16','jaw:24')
sides=(-1,1)
jaw=[f'{s}:{v}' for s in sides for v in moveKinds]
pins=[f'{s}:fixed:{a}' for s,a in itertools.product(sides,(56,88))]
still=[k for k in X if k not in jaw and k not in pins]
assert len(jaw)==10 and len(pins)==4
def bxs(source):return {k:bbox(v) for k,v in source.items()}
outer=bxs(X)
def overlap(ab,cd):
    l,h=ab;u,v=cd
    return np.maximum(l-v,u-h).max()<-1.e-7
def strict(fixed,movingNow):
    BX=bxs(movingNow); result={}
    for a,b in itertools.product(movingNow,fixed):
       if overlap(BX[a],outer[b]) and (q:=strike(movingNow[a],X[b])):
            result[a+'/'+b]=q
    for a,b in itertools.combinations(movingNow,2):
        # Same-side fine internal clips are preserved as one fixed subunit.
        if a.split(':',1)[0]==b.split(':',1)[0]:continue
        if overlap(BX[a],BX[b]) and (q:=strike(movingNow[a],movingNow[b])):result[a+'/'+b]=q
    return result
def in_path(A,meshes):
    b0=bbox(A)
    return {k:q for k,G in meshes.items() if overlap(b0,bbox(G)) and (q:=strike(A,G))}
def box(w=56.,y0=44.,y1=100.):
    v=np.array([[x,y,z] for x in (-w/2.,w/2.) for y in (y0,y1) for z in (-w/2.,w/2.)])
    return np.asarray([v[i] for p in [[0,1,3,2],[0,4,5,1],[0,2,6,4],[7,5,4,6],[7,3,1,5],[7,6,2,3]] for i in [[p[0],p[1],p[2]],[p[0],p[2],p[3]]]])

closedJoint={}
seats={}
for s,a0 in itertools.product(sides,(56,88)):
   k=f'{s}:fixed:{a0}'; C=np.asarray(M[k]['xyzMm']); A=X[k]; J=(A-C)@Y
   names=[f'{s}:longBeam',f'{s}:fixedFrame']
   rr=J[:,:,0];r=np.linalg.norm(J[:,:,1:],axis=2).max(1)
   for n in names:
      V=(X[n]-C)@Y
      core=[along_x(V,u,v).tolist() for u,v in ((.081,.123),(-.127,.091),(.213,.371))]
      rad=[along_x(V,2.7*math.cos(t),2.7*math.sin(t)).tolist() for t in (.221,.81,1.65,2.27)]
      def crop(f):return [[v for v in ls if -7.95<v<7.95] for ls in f]
      assert not any(crop(core)) and all(crop(rad)),(k,n,crop(core),crop(rad))
      probes={str((ax,d)):strike(A+np.eye(3)[ax]*d,X[n]) for ax,d in itertools.product((0,2),(-.05,.05))}
      assert all(probes.values()),(k,n,probes)
      closedJoint[k+'/'+n]={'nearAxisAirY':crop(core),'trueRadius2p7YWall':crop(rad),'fourSignedSideBindsMm':probes}
   shoulders={}
   for sgn in (-1,1):
      l=J[(r>2.42)&((sgn*rr).max(1)<-7.199999)]
      against=names[0 if sgn==1 else -1]
      v=strike(l@Y.T+C+[0,sgn*.01,0],X[against])
      assert len(l)==104 and v
      shoulders[str(sgn)]={'relativeYmm':sgn*.01,'mate':against,'XYZmm':v}
   rebuild={}
   for i in range(97):
      d=24.-i*.25
      q=A+[0,d,0]; bb=bbox(q)
      for n,D in X.items():
         if k==n or n in rebuild:continue
         if overlap(bb,outer[n]) and (r1:=strike(q,D)):
            rebuild[n]={'remainingPlusYMm':d,'XYZmm':r1}
   assert set(rebuild)==set(names),(k,rebuild)
   seats[k]={'nominalX_Y_Zmm':C.tolist(),'trueIsolatedShoulders':shoulders,
             'uncoupledPlusYInOutSamples':97,'actualSnapRimIntersections':rebuild,
             'axialTravelToEntirelyClearNominalNamedStackMm':max(outer[n][1][1] for n in names)-outer[k][0][1]}

# Two distinct Y axes are on the same rigid pair, not two coaxial bearings.
# A trial rotation preserving one bore must shift the other receiver center by
# 2*32*sin(|angle|/2); data for both retained choices, independent of torque.
lockedTwoPins={}
for s,p0 in itertools.product(sides,(56,88)):
    p1=88 if p0==56 else 56
    kp=f'{s}:fixed:{p0}'; kr=f'{s}:fixed:{p1}'
    C0=np.asarray(M[kp]['xyzMm'])
    C1=np.asarray(M[kr]['xyzMm']);span=float(np.linalg.norm(C1-C0))
    assert span==32.
    H={}
    for a in (-1.,-.5,-.25,.25,.5,1.):
        moved=(C1-C0)@R(a).T+C0
        gap=float(np.linalg.norm(moved-C1))
        assert abs(gap-2*span*math.sin(abs(math.radians(a))*.5))<1.e-10
        H[str(a)]={'remainingTruePinVsReceiverCenterEccentricityMm':gap,
                   'movedSecondCenter XYZmm':moved.round(7).tolist()}
    lockedTwoPins[kp]={'mateOtherRoot':kr,'spanMm':span,'angularMovementIsNotAActuator':H}

def move_around(s,a0,t):
    C=np.asarray(M[f'{s}:fixed:{a0}']['xyzMm'])
    return {f'{s}:{k}':(X[f'{s}:{k}']-C)@R(t).T+C for k in moveKinds}
Q0=box()
first={}
for a0,s,d in itertools.product((56,88),sides,(-1,1)):
    k=str((a0,s,d)); nm=f'{s}:fixed:{88 if a0==56 else 56}'
    for i in range(1,201):
       t=d*.01*i
       hit=in_path(Q0,move_around(s,a0,t))
       if hit:
           first[k]={'hypotheticalHeldYawPivot':f'{s}:fixed:{a0}',
                     'removedRealRootOnly':nm,'lastSampleDeg':d*.01*(i-1),
                     'firstStrictAngleDeg':round(t,5),'strictTriangleXYZmm':hit}
           break
    else: raise AssertionError(k)
    expected=({56:-.32,88:-.23}[a0] if d<0 else .73)
    assert abs(first[k]['firstStrictAngleDeg']-expected)<1.e-6,(k,first[k])
# With ideal seated cube, both +/- single-pivot paths fail before changing
# the station; demonstrate the even-freer symmetric 5deg pose is not a real
# replacement for sweeping the path with load.
emptySymmetric={}
for a0,a in itertools.product((56,88),(-5.,5.)):
    G={k:m for s in sides for k,m in move_around(s,a0,a).items()}
    bad=strict(still,G)
    assert not bad,(a0,a,bad)
    remainingPivot={f'{s}:fixed:{a0}':X[f'{s}:fixed:{a0}'] for s in sides}
    mates={}
    for k,v in G.items():
       for m,w in in_path(v,remainingPivot).items():
          assert k in (f'-1:longBeam',f'1:longBeam') and k.split(':')[0]==m.split(':')[0]
          mates[k+'/'+m]=w
    emptySymmetric[str((a0,a))]={'noOtherHardIntersectionAtThisSample':True,'pivotContact':mates}

# Geometry-only target if replacing both fixed Y connections / side by
# positively guided synchronized diagonal slides. The old four roots are
# explicitly removed in this diagnostic, NOT made transparent in hardware.
def jog(d):
    return {k:X[k]+int(k.split(':',1)[0])*np.array([d,0.,d]) for k in jaw}

moves={}
for i in range(41):
    d=.025*i; G=jog(d)
    bad=strict(still,G); block=in_path(Q0,G)
    if bad or block:moves[str(d)]={'fixedOrOppositeInterference':bad,'seatedIdeal56Interference':block}
assert not moves,moves
openMesh=jog(1.)
half=28*(math.cos(math.radians(1.))+math.sin(math.radians(1.)))+.5
def clip_min(A,s,h):
    P=A[:,:, [0,2]]*s
    C=P[np.abs(P[:,:,1])<=h]
    vals=list(C[:,0])
    for z in (-h,h):
       for j in range(3):
         a=P[:,j];b=P[:,(j+1)%3]; F=(a[:,1]-z)*(b[:,1]-z)<0
         a=a[F];b=b[F]
         vals.extend(a[:,0]+(z-a[:,1])*(b[:,0]-a[:,0])/(b[:,1]-a[:,1]))
    return (min(vals) if vals else None)
forbidden={}
for d in (0.,.25,.5,.6,1.):
    g=jog(d); r={}
    for s in sides:
       values={k:w for k,v in g.items() if k.startswith(f'{s}:') and (w:=clip_min(v,s,half)) is not None}
       n=min(values,key=values.get)
       r[str(s)]={'XZSquareHalfWidthMm':half,'signedSmallestXInZStripMm':values[n],
                 'marginMm':values[n]-half,'part':n}
    forbidden[str(d)]=r
assert all(v['marginMm']>.4 for v in forbidden['1.0'].values())
assert all(v['marginMm']<0. for v in forbidden['0.5'].values())
# Add closure controls with four native pins vs the two-part-only geometry.
# Static known positions from 125 remain the only geometry qualifying as lock.
lockoff={}
for k0 in pins:
   s=int(k0.split(':',1)[0]); q=X[k0]
   lockoff[k0]={str(d):strike(q,jog(d)[f'{s}:longBeam']) for d in (0.,.25,1.)}
   assert lockoff[k0]['1.0'] is not None
# True two-level contacts, reusing closed actual positions with all locks
# present. Do not infer clamping preload or whether a real offset cube can shut.
closedForces={}
lowerSeam=44.+56./3.; upperSeam=44.+112./3.
for sgn in (-1,1):
  ghi={}
  for level,y0,y1 in [('M',lowerSeam,upperSeam),('U',upperSeam,100.)]:
    H={k:X[k] for k in (f'-1:{level}HardFace',f'1:{level}HardFace')}
    q=box(y0=y0,y1=y1)@R(sgn*.83).T
    ghi[level]=in_path(q,H)
    assert len(ghi[level])==2,(sgn,level,ghi)
  closedForces[str(sgn)]={'idealSignedYawDeg':sgn*.83,'twoOpposedContactWitnessesPerLevel':ghi}
# Confirm whether the known below-level 125 jam persists without ghost jaws.
# Apply the 1mm hypothetical (non-actuated) rigid diagonal layout, and scan
# the complete model's vertically sampled placement, omitting exactly 4 clips.
def head_first(w,x,z,a,models):
    C=box(w=w)@R(a).T+[x,0,z]; keys=list(models)
    BB=np.asarray([bbox(models[k]) for k in keys])
    for i in range(641,-1,-1):
       h=.1*i
       A=C+[0,h,0];lo,hi=bbox(A)
       mask=np.maximum(lo-BB[:,1,:],BB[:,0,:]-hi).max(1)<-1.e-7
       q={k:v for k,b in zip(keys,mask) if b and (v:=strike(A,models[k]))}
       if q:return {'firstStrictYBottomMm':round(44+h,4),'XYZmm':q}
    return None
Mopen={**{k:X[k] for k in still},**openMesh}
cross_sign={}
for s1,s2,s3 in itertools.product(sides,repeat=3):
   test=(56.,s1*.5,s2*.5,s3*1.)
   h=head_first(*test,Mopen)
   assert h and h['firstStrictYBottomMm']==59.9 and all(k.startswith('Zarm:') for k in h['XYZmm'])
   cross_sign[str(test)]=h

synchronous=[]
# One proposed corresponding inboard pin center on each moving head.
# A direct simple rod across these two points cannot enforce equal yaw:
# total center spacing varies. This is not a search of all four-bars/racks.
for k,p0 in ((16,56),(24,88)):
   base=[]
   for angle in (-5.,-.73,0.,.73,5.):
      Qs=[]
      for s in sides:
         C=np.asarray(M[f'{s}:fixed:{p0}']['xyzMm'])
         V=np.asarray(M[f'{s}:jaw:{k}']['xyzMm'])
         Qs.append((V-C)@R(angle).T+C)
      base.append([angle,float(np.linalg.norm(Qs[0]-Qs[1]))])
   synchronous.append({'oneNotSelectedCorrespondingRodPinPair':k,'outerPivotChoice':p0,'sameAngleDistancesMm':base})
out={'status':'HOLD_125_NO_UPPER_A_DOF_SINGLE_RETAINED_Y_PIVOTS_INTRUDE_SEATED_CUBE_DIAGONAL_ONLY_FUTURE_TARGET',
 'frozen125ProofSHA256':'57f22a8a2063dadec227380a77c8c2e8b06b86440921c161aafda277255963f2',
 'originalFrozen125RootsUnchanged':len(allStock),'frozenPositionDigest':POSITION_SHA,
 'BMotorOnlyActualGeometry':'95658 native case/output split in parser; A physical motor allocation or motion absent',
 'trueFixedTwoYRootsEachSide':closedJoint,'realAxialShouldersAndInOutSamples':seats,
 'exactRotationConstraintTwoDistinctYPins':lockedTwoPins,
 'removeOnePerSideStillNotAnAdmissibleOpenCloseDirectionWithSeatedCube':first,
 'emptyCounterfactualFiveDegNoOtherHardTouchOnly':emptySymmetric,
 'diagonalAlternativeIsNotAProvenMechanicalAssembly':{
    'temporarilyExcludedFourExistingClips':pins,'movedTenActualStockRoots':jaw,
    'axesOfTwoHypotheticalOrthogonalComponentsMm':[1.,1.],'signedEachSideDiagonalTravelMm':math.sqrt(2),
    'sameYAndLayerAvoidanceYmin':min(X[k][:,:,1].min() for k in jaw),
    'upperNearestDNominalVerticalMm':68.-lowerSeam,
    'checkedOutAndReturnIdealSeatedDisplacementSamplesEachWay':41,
    'unloadedAndBodyTriangleInterferenceAlongSampledPath':moves,
    'rigidVerticalEntrySquareGuideAreaCADMarginGrid':forbidden,
    'otherEightSignedWholeMachineFirstCollisionNowUnchangedLowerCup':cross_sign,
    'noPhysicalGuideOrAActuationConnected':True},
 'oldClipsAtOneMmOpenCannotCoincideWithBothRealBores':lockoff,
 'literalOpenOriginalPinToMovingBoreCenterOffsetMm':math.sqrt(2),
 'returnedClosedRequiresAllFourExistingPinsBeforeWorking':closedForces,
 'twoCorrespondingDirectRodGeometricRejectionsNotAnExhaustiveActuatorSearch':synchronous,
 'safetyBoundary':'All geometry only; no existing drive for pin extraction, seated holding or synchrony, no pressure/control/real use. Locked torque witnesses are conditional on full true re-engagement, and the frozen assembly cannot change state by A. No hardware, motor count increase, purchasing or remote writes.'}
print(json.dumps(out,indent=2))
