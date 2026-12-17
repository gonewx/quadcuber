#!/usr/bin/env python3
"""Stock 193: original four true zero lock pins reused, one-sided 55013 rail-stop control."""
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

POSITION_SHA='84c20acb152b4fd47a334091c1fe741c756c1f092d58212c24530e08c9eec4a9'
raw=Path(__file__).with_name('locked-193-and-ground-routes.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==POSITION_SHA
p=json.loads(raw)
allStock={**p['upperAndBed58'],**p['stockVerticalRotor33'],**p['migrationAndZ'],**p['ZGuide']}
assert len(allStock)==125
P={**allStock}
m=P.pop('nativeMotor'); P['B:fixedShell']={**m,'partId':'99550c01'}; P['B:movingHub']={**m,'partId':'99617c01'}
sides=(-1,1)
R=lambda a:np.rint(rot('y',a)) if a%90==0 else rot('y',a)
Y=np.rint(rot('z',90))
names=('longBeam','MHardFace','UHardFace','jaw:16','jaw:24')
oldJaws=[f'{s}:{k}' for s in sides for k in names]
keys=[f'{s}:fixed:{a}' for s,a in itertools.product(sides,(56,88))]
F=set(P)-set(oldJaws)-set(keys)
IX=set()
J=set(oldJaws)
for s in sides:
   for k,v in p['orthRootedEachSide'][str(s)].items():
      lab=f'{s}:ORTH:{k}'; P[lab]=v
      if k.startswith(('fx:','axleX:')):F.add(lab)
      elif k=='stageZ':J.add(lab)
      else:IX.add(lab)
P.update(p['movingRiser']); J.update(p['movingRiser'])
A={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in P.items()}
assert len(P)==198 and set(P)==F|IX|J|set(keys) # 197 pieces, one split motor body.
B={k:bbox(A[k]) for k in A}
def overlap(ab,cd):
    l,h=ab;u,v=cd
    return np.maximum(l-v,u-h).max()<-1.e-7
def against(v,M,boxes=None):
    bb=bbox(v)
    return {k:p for k,h in M.items() if overlap(bb,(boxes[k] if boxes is not None else bbox(h))) and (p:=strike(v,h))}
def move_other(k,d):
    if k not in (J|IX):return A[k]
    s=int(k.split(':',1)[0])
    return A[k]+[s*d,0,s*d if k in J else 0.]
def circle(A0,center,axis):
    H=(A0-np.asarray(center))[:,:,[axis]+[j for j in range(3) if j!=axis]]
    core=[along_x(H,y,z).tolist() for y,z in ((.081,.123),(-.127,.091),(.213,.371))]
    walls=[along_x(H,2.7*math.cos(t),2.7*math.sin(t)).tolist() for t in (.221,.81,1.65,2.27)]
    assert not any(core) and all(walls),(center,axis,core,walls)
    return {'axisAir':core,'trueRadius2p7Wall':walls}

fixedRoots={}
for s in sides:
  S=A[f'{s}:fixedFrame']
  q={}
  for x,z in itertools.product(range(56,89,8),range(32,81,8)):
     C=np.array([s*x,88.,s*z])
     W=(S-C)[:,:,[1,0,2]]
     c=[along_x(W,u,v).tolist() for u,v in ((.081,.123),(-.127,.091),(.213,.371))]
     r=[along_x(W,2.7*math.cos(t),2.7*math.sin(t)).tolist() for t in (.221,.81,1.65,2.27)]
     if any(c) or not all(r):continue
     if z==32:use=f'{s}:fixed:{x}'
     elif z==80:use=f'{s}:topPin:{x}'
     else:use=f'{s}:ORTH:fx:{x}:{z}'
     assert use in P
     q[str((s*x,s*z))]=use
  assert len(q)==8
  fixedRoots[str(s)]={'everyTrueYPortOnThisUnmodifiedFrameGridNamedAtClosure':q,
                     'otherYawOffGridExternalFaceTopologyNotRuledOut':True}

fits={}; locking={}; pin_core={}; held={}; insertion={}
for k in keys:
    side=k.split(':')[0];U=np.asarray(P[k]['rotationMatrix']); C=np.asarray(P[k]['xyzMm'])
    L=f'{side}:longBeam';F0=f'{side}:fixedFrame'
    s=int(side)
    q=A[k]; root=[L,F0]
    fits[k]={c:circle(A[c],C,1) for c in root}
    W=(q-C)@U
    rr=np.linalg.norm(W[:,:,1:],axis=2).max(1)
    sh={}
    for d in (-1,1):
       shoulder=W[(rr>2.42)&((d*W[:,:,0]).max(1)<-7.199999)]
       assert len(shoulder)==104
       target=(L if d==1 else F0)
       v=strike(shoulder@U.T+C+U[:,0]*.01*d,A[target])
       assert v,(k,d,target)
       sh[str(d)]={'isolatedRimTriangles':len(shoulder),'XYZmm':v,'body':target}
    core=W[(rr<2.42)&(np.abs(W[:,:,0]).max(1)<7.19)]@U.T+C
    pin_core[k]=core
    assert len(core)==528 and not strike(core,A[L])
    sb={}
    for i,d in itertools.product((0,2),(-.025,.025)):
       z=strike(core,A[L]+np.eye(3)[i]*d)
       assert z,(k,i,d)
       sb[str((i,d))]=z
    locking[k]={'bothEndSnapShoulderGeometry':sh,'bothXZShearSignsSolidInteriorNotSnapRim':sb}
    normal={}
    for j in range(97):
       d=24.-j*.25
       V=q+[0,d,0];abc=bbox(V)
       for h,Z in A.items():
          if h==k or h in normal:continue
          if overlap(abc,B[h]) and (w:=strike(V,Z)):
             normal[h]={'remainingPlusYmm':d,'XYZmm':w}
    assert set(normal)==set(root),(k,normal)
    insertion[k]={'sampleCount':97,'definedAtClosedExactZeroOneAxisPositiveY':normal}
    held[k]={}
    for dx,dz in [(0.,0.),(.01,.01),(.025,0.),(0.,.025),(.2,.2),(1.,1.)]:
       w=strike(core,A[L]+[s*dx,0,s*dz])
       if dx or dz:assert w,(k,dx,dz)
       else:assert not w
       held[k][str((dx,dz))]={'movementCoreNotInsertionShoulderXYZmm':w,
                               'physicalAxisMisregistrationMm':math.hypot(dx,dz)}
# Retract from the supported/closed stage before any independent X and Z
# drive moves. This is a witnessed digital sequence, not an actuator plan.
parking={}
for k in keys:
  Q=A[k]
  s=int(k.split(':')[0])
  L=f'{s}:longBeam'
  wrong={}
  for h in (7.,7.9,7.95,8.,8.1):
     for d in (.25,.5,1.):
         if w:=strike(Q+[0,h,0.],move_other(L,d)):wrong[str((h,d))]=w
  assert any(key.startswith('(7.0,') for key in wrong),(k,wrong)
  assert not any(key.startswith('(8.0,') for key in wrong),(k,wrong)
  # 8 mm keeps an axial geometrical overlap with the original upper frame;
  # no separate parking keeper was added or assumed.
  park=Q+[0,8,0]
  remaining=min(bbox(park)[1][1],B[f'{s}:fixedFrame'][1][1])-max(bbox(park)[0][1],B[f'{s}:fixedFrame'][0][1])
  assert remaining==8.
  parking[k]={'withIncompleteRiseIndependentStrictContactsDuring1mmOpen':wrong,
             'riseMmSafelyClearsNamedMovingBeamByEnvelopeAt8OnlyNominal':8.,
             'geometricOverlapStillInFixedFrameMm':remaining,
             'independentRetainerAtParkNotConstructed':True}
transit={}
for j in range(41):
   d=.025*j
   for k in keys:
      q=A[k]+[0,8.,0]
      cache=bbox(q)
      for n in IX|J:
        V=move_other(n,d)
        if overlap(cache,bbox(V)) and (w:=strike(q,V)):
           transit[str((k,d,n))]=w
assert not transit,transit

# Exact nominal closed paths from the previously verified same stator/sill
# fixture. Relabel the same split case. A closed key path is parallel to
# the loose prismatic guides; one cannot borrow it after lifting the keys.
old_paths=p['verifiedOriginalLockedGroundGraph']
paths={}
for s in sides:
   q={}
   for m in ('M','U'):
       route=old_paths[str(s)][m]
       route=['B:fixedShell' if k=='fixedMotorCase' else k for k in route]
       assert all(k in A for k in route) and f'{s}:fixed:56' in route
       q[m]=list(reversed(route))
   paths[str(s)]={'bothLayersToOldFixedMotorCaseOnlyDuringActualZeroPinSeats':q,
                 'pathDisconnectedAtLiftedLock':True,
                 'workingLoadCapacityNotMeasured':True}
def box_layer(y0,y1):
  v=np.asarray([[x,y,z] for x in (-28.,28.) for y in (y0,y1) for z in (-28.,28.)])
  return np.asarray([v[i] for q in ([0,1,3,2],[0,4,5,1],[0,2,6,4],[7,5,4,6],[7,3,1,5],[7,6,2,3])
                     for i in ([q[0],q[1],q[2]],[q[0],q[2],q[3]])])
D=44.+56./3.;M0=44.+112./3.
signedContacts={}
for s in sides:
  n={}
  for tier,lo,hi in (('M',D,M0),('U',M0,100.)):
     C=box_layer(lo,hi)@R(s*.83).T
     n[tier]=against(C,{f'{j}:{tier}HardFace':A[f'{j}:{tier}HardFace'] for j in sides})
     assert len(n[tier])==2,(s,tier,n)
  signedContacts[str(s)]=n

# True existing axle bearings span 32mm, so integral 55013 length can be
# considered here. Seating an 8L moulded shoulder against the existing
# positive-end bearing has one open direction; it is not a double lock.
replacement={};controls={};datum={}
axes=[k for k in A if ':ORTH:axle' in k]
for k in axes:
   s=int(k.split(':',1)[0]); isX='axleX:' in k; coordinate=int(k.rsplit(':',1)[1])
   D0=[s,0.,0.] if isX else [0.,0.,s]
   d=np.array(D0)
   rs=R(0 if s==1 else 180)
   O=rs@(np.eye(3) if isX else R(-90))
   assert np.max(abs(O[:,0]-d))<1.e-7
   C=np.asarray([60.8,96.,coordinate] if isX else [coordinate,104.,44.8])@rs.T
   end=xyz_frame('55013',O,C)
   cage=f'{s}:ORTH:fx:88:{coordinate}' if isX else f'{s}:ORTH:fz:{coordinate}:72'
   replacement[k]=end
   datum[k]={'actualCentreXYZmm':C.tolist(),'actualGeoHardShoulderInnerXYZmm':(C+d*31.2).tolist(),
       'outermostPresentBearing':cage,'realPartID':'55013','originalPartID':'3708'}
newAxles={**A,**replacement}
for k in axes:
   s=int(k.split(':',1)[0]); isX='axleX:' in k
   d=np.asarray([s,0.,0.] if isX else [0.,0.,s])
   Q=replacement[k]; other={n:Z for n,Z in newAxles.items() if n!=k}
   assert not against(Q,other),k
   sidehit=None
   for i in range(1,41):
        dist=-i*.025
        if z:=against(Q+d*dist,other):
             sidehit={'firstSignedAxisSampleMm':dist,'closestClearSampleMm':dist+.025,'XYZmm':z}
             break
   assert sidehit and set(sidehit['XYZmm'])=={datum[k]['outermostPresentBearing']},(k,sidehit)
   acc={}
   for which,RA in (('original3708',A[k]),('integralStop55013',Q)):
     pathOther={n:V for n,V in (A if which=='original3708' else newAxles).items() if n!=k}
     pathsSample={}
     for sign in ((-1,1) if which=='original3708' else (1,)):
       b0,b1=bbox(RA); b2,b3=bbox(RA+d*124*sign)
       sw=(np.minimum(b0,b2),np.maximum(b1,b3))
       possible={n:V for n,V in pathOther.items() if overlap(sw,bbox(V))}
       possibleBounds={n:bbox(H) for n,H in possible.items()}
       obs={}
       for i in range(249):
          f=sign*.5*i
          V=RA+d*f
          if x:=against(V,possible,possibleBounds):obs[str(f)]=x
       tip=RA+d*124*sign
       assert not obs and not any(overlap(bbox(tip),bbox(V)) for V in pathOther.values()),(k,which,sign,obs)
       pathsSample[str(sign)]={'signedMMExitShaftClearOfAll193AndLockParts':124*sign,
                             'samplesEach':249,'strictCrossings':obs}
     acc[which]=pathsSample
   controls[k]={'stockSolidOneCollarStopsInwards':sidehit,'signedForcedTravelDemonstration':acc}
# If the replacement collar was copied into the frozen free-stage layout,
# it also must not collapse the existing 1mm phase. Geometry only; no lock.
def at_collar_phase(n,x):
    if n in keys:return A[n]+[0,8.,0.]
    if n in replacement:
       return replacement[n] if 'axleX:' in n else replacement[n]+[int(n.split(':',1)[0])*x,0,0]
    return move_other(n,x)
phaseBounds={}
for n in A:
    a,b=bbox(at_collar_phase(n,0.));c,d=bbox(at_collar_phase(n,1.))
    phaseBounds[n]=(np.minimum(a,c),np.maximum(b,d))
phasePairs={k:[n for n in A if n!=k and overlap(phaseBounds[k],phaseBounds[n])] for k in replacement}
collarPhase={}
for j in range(41):
    delta=j*.025
    for k in replacement:
       S=at_collar_phase(k,delta)
       nbs={n:at_collar_phase(n,delta) for n in phasePairs[k]}
       if nb:=against(S,nbs):collarPhase[str((k,delta))]=nb
assert not collarPhase,collarPhase
res={
 'status':'HOLD_TRUE_REENGAGED_ZERO_KEYS_RETURN_BOTH_UPPER_FORCE_SIGNS_TO_FRAME_BUT_55013_END_LOCK_ONLY_ONE_DIRECTION',
 'frozen193RiserWitnessSHA256':'ce8af908097a70cd3ce8b9640e7077d033cf7037abb6e4fafc6eccf899e0702c',
 'frozenGeometrySHA':POSITION_SHA,'onlyReusedZeroLockPartCounts':{'2780':4},
 'optionalTestReplacementNotAccepted':{'3708Out':8,'55013In':8},
 'originalRealClosedLockReceiverRays':fits,
 'originalRealClosedLockShouldersAndFourSignedForces':locking,
 'alreadyVerifiedOldGroundReturnRestoredAtRealZeroConfirmedKeys':paths,
 'sameFixedHardFacesSignWitnessesAtNominalClosed':signedContacts,
 'closedKeyVerticalInAndOut':insertion,'controlledRetractionAndForbiddenPartialRelease':parking,
 'stageMovesWithLiftedKeysOnlyAssemblyCheckNotAutonomous':{'nominalOutAndReverseSamplesEach':41,'strictContactsWithParkedOriginalKeys':transit},
 'nominalWrongPhaseCoreHitsDifferentThanElasticNativeRims':held,
 'allOriginalFrameYRootsEachSideAlreadyNamedUsesOnClosedVariant':fixedRoots,
 'oneSidedRailEndCapPlacement':datum,'bilateralAxialMotionControlAnd55013PartialRejection':controls,
 'noKnownHardCrossOnSampledOneMmButNoActualAxleRetention':collarPhase,
 'limits':'Neither separate parking keeper nor A actuation/synchronization is drawn. Real key snap forces and friction unknown. Closed contact ground path must not be inferred from a motor or encoder pose. 55013 stops only into one end, and both old and new axles lack a double captive fixture. No physical operation, procurement or remote.'
}
print(json.dumps(res,indent=2))
