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
# Independent stock blade, no fixed roof, no claimed mount or motor connection.
assert boxjson(o('11478'))==[[-3.6,-2.,-19.6],[3.6,2.,19.6]]
C=np.array([72.,97.2,26.]);H={}
for s in sides:
   center=C@R(0 if s==1 else 180).T
   O=R(90 if s==1 else 270)
   blade=xyz_frame('11478',O,center)
   names=[k for k in keys if k.startswith(str(s)+':')]
   wire=lambda h:{k:A[k]+[0,h,0] for k in names}
   move=lambda d:{k:v+([s*d,0,s*d if k in J else 0.] if k in (J|X) and k.startswith(str(s)+':') else [0,0,0]) for k,v in A0.items()}
   signedZ=lambda z:np.array([0.,0.,-s*z])
   dims={}
   for y in (-.2,-.025,-.001,0.,.001,.025,.2):
      v=blade+[0,y,0]
      dims[str(y)]={str(h):against(v,wire(h)) for h in (8.,7.99,7.975,7.95)}
   assert not dims['0.0']['8.0'] and len(dims['0.0']['7.99'])==2
   assert not any(dims['-0.2'].values()) and len(dims['0.2']['8.0'])==2
   assert not dims['-0.025']['7.975'] and len(dims['-0.025']['7.95'])==2
   assert len(dims['0.001']['8.0'])==2
   slips={}
   for z in (0.,.025,.05,.075,.1,.125,.15,.175,.2,.225,.25,.5,1.,2.,4.,8.):
      v=blade+signedZ(z)
      slips[str(z)]={'inParked8':against(v,wire(8.)), 'afterDropTo7p95':against(v,wire(7.95))}
   assert len(slips['0.025']['afterDropTo7p95'])==2 and not slips['0.25']['afterDropTo7p95']
   assert not any(x['inParked8'] for x in slips.values())
   # Only test extra blade interference here, without claiming old mating slip forces.
   moved={}
   for d in (0.,.5,1.):
      F=move(d)|wire(8.); bb=bounds(F)
      moved[str(d)]={}
      for j in range(41):
          dx=j*.1
          if w:=against(blade+signedZ(dx),F,bb):moved[str(d)][str(dx)]=w
   assert not any(moved.values()),moved
   F=move(0.);bf=bounds(F)
   ret={}
   for i in range(161):
      h=8-i*.05;v=blade+signedZ(4.)
      if w:=against(v,F,bf)|against(v,wire(h)):ret[str(h)]=w
   assert not ret,ret
   orig={}
   for h in (8.,7.99,7.95):
      orig[str(h)]={}
      for d in (.5,1.):
         roots=move(d)
         k=f'{s}:longBeam'
         orig[str(h)][str(d)]=between(wire(h),{k:roots[k]})
   assert not any(orig['8.0'].values()) and all(len(x)==2 for x in orig['7.95'].values()),orig
   # The old geometry remains a lower bound on the parking height and rules
   # out green-lighting this independent virtual blade off its contact point.
   H[str(s)]={'nominalUnattachedRootXYZMm':center.tolist(), 'rotationMatrix':O.tolist(),
      'trueNominalNativeBladeXYZExtentMm':boxjson(blade), 'bladePlacementYAlterationAndLockPinLift':dims,
      'sampledRearwardReleaseVsOriginalPin':slips,
      'extraBladeVsWhole239For3GivenXYApproachPhasesAnd41LateralSamples':moved,
      'onlyExtraBladeAtZRetreated4VsFull239OverTrueZeroReturn161Samples':ret,
      'oldClosingBeamIndependentRejectAtH7p95':orig}
print(json.dumps({'status':'HOLD_NATIVE_VIRTUAL_LATERAL_BLADE_CANNOT_ASSUME_ROOTED_ACTUATION_OR_POSITIVE_TOLERANCE',
 'sourceFixedDatumsSHA256':POSITION_SHA,'part':'11478','heightSignConvention':'Y positive up, absolute h0 original true zero',
 'bothSides':H,'necessaryIntermediateHeight':{
 'witnessedLowerFailedH':7.95,'witnessedUpperOriginalTwoSidedSnapShoulderH':8.,'markerIsNotAnAcceptedHeightTolerance':True,
 'maximumFlatHeightBudgetMmInThisExactModel':.05,'illustrativeMountHeightDeltaMmNotActualTolerance':[-.2,.2],
 'robustSameFixedOneToOneHeightExistsUnderThatDelta':False,
 'proof':'Given the same old lower shoulder and +8 park overtravel unavailable, a rigid upright-shifted shelf at fixed lateral setting must arrest within (7.95,8]. A 0.4-mm end-to-end change in mounting height consumes >0.05 mm. The actual native positive/negative mesh cases are separate.'},
 'forcedMechanicalSequenceNotPresent':'Before side-shifting, raise and independently keep all four at their hard upper datum. Provide actual positive locking to retain the blade at no power. Verify all four remain supported and B stopped through side release and return only at true XY mechanical zero. No pin, pivot, spring, A or B software/actuation interface is claimed.'},indent=2))
