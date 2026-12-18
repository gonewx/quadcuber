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
Q0=np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,-1.]])
sideOrientation=np.rint(rot('x',180))@Q0
K=np.array([[0,0,1],[0,-1,0],[1,0,0]])
O=np.rint(rot('x',90))@R(90)
base0={'sideRoot':xyz_frame('32526',Q0,[48,88,72]), 'extension':xyz_frame('32526',sideOrientation,[40,104,8])}
for z in (40,56):base0[f'rootPin{z}']=xyz_frame('2780',I,[52,88,z])
for y in (96,104):base0[f'extensionPin{y}']=xyz_frame('2780',I,[44,y,40])
H={f'rail{x}:{z}':xyz_frame('6536',K,[x,112,z]) for x in (32,48) for z in (8,32)}
H|={f'triPin{z}':xyz_frame('6558',I,[40,104,z]) for z in (8,32)}
S={f'shaft{x}':xyz_frame('3705',R(90),[x,112,20]) for x in (32,48)}
formed=base0|H|S
assert len(formed)==14
lowK=np.array([[0,0,-1],[0,1,0],[1,0,0]])
low={f'rail32:{z}':xyz_frame('6536',lowK,[32,96,z]) for z in (8,32)}|{'shaft32':xyz_frame('3705',R(90),[32,96,20])}
def slide(z,y=112.):return xyz_frame('11478',O,np.array([32.,y,z])-O@[0,0,-8.])
def cube_layer(y0,y1):
    pts=np.asarray([[x,y,z] for x in (-28.,28.) for y in (y0,y1) for z in (-28.,28.)])
    return np.asarray([pts[i] for q in [[0,1,3,2],[0,4,5,1],[0,2,6,4],[7,5,4,6],[7,3,1,5],[7,6,2,3]]
                       for i in [[q[0],q[1],q[2]],[q[0],q[2],q[3]]]])
C=cube_layer(44,100); axisCentre=np.array([0.,72.,0.])
# For all yaw of an upright ideal cube, pieces entirely above Y100 are
# certified by Y. For a descending support, clip against Y100 and bound its
# horizontal distance from the axis. No pitch/y offsets under this proof.
def clip100(M):
   v=M.reshape(-1,3); under=v[v[:,1]<=100.]
   got=[under]
   for i,j in ((0,1),(1,2),(2,0)):
       p,q=M[:,i],M[:,j]; crossed=(p[:,1]-100.)*(q[:,1]-100.)<0
       p,q=p[crossed],q[crossed]
       got.append(p+(q-p)*((100-p[:,1])/(q[:,1]-p[:,1]))[:,None])
   return np.concatenate(got)
def cert(T):
   P1=clip100(T)
   if not len(P1):return {'method':'height','mm':float(T[:,:,1].min()-100.)}
   p=P1[:,[0,2]]; d=np.maximum(np.maximum(p.min(0),-p.max(0)),0.)
   return {'method':'horizontal clipped AABB radial lower bound','mm':float(np.linalg.norm(d)-math.sqrt(2)*28.)}
def native_old(d):
   g={}
   for k,v in A.items():
      if k in keys:g[k]=v+[0,8,0]
      elif k in J|X:
        s=int(k.split(':',1)[0]);g[k]=v+[s*d,0,s*d if k in J else 0.]
      else:g[k]=v
   return g
nominal={}; known={}
for s in sides:
   Q=R(0 if s==1 else 180)
   h0={k:v@Q.T for k,v in formed.items()}
   allowed={(f'rootPin{z}',f'{s}:fixedFrame') for z in (40,56)}
   spec={f'rootPin{z}':['sideRoot'] for z in (40,56)}|{f'extensionPin{y}':['extension','sideRoot'] for y in (96,104)}|{f'triPin{z}':['extension',f'rail32:{z}',f'rail48:{z}'] for z in (8,32)}
   orig0=native_old(0.)
   actual=between(h0,orig0)
   assert {tuple(k.split('/')) for k in actual}==allowed
   known[str(s)]=actual
   expected={frozenset((a,b)) for a,bb in spec.items() for b in bb}
   assert {frozenset(k.split('/')) for k in own(h0)}==expected
   ports={}
   for z in (8,32):
      for k in ('extension',f'rail32:{z}',f'rail48:{z}'):
         c=np.array([40.,104.,z])@Q.T
         q=rays(h0[k],c,0); assert not any(q['axisCore']) and all(q['nativeRadialWall'])
         ports[f'triPin{z}/{k}']=q
      P0=np.array([40.,104.,z]); T=formed[f'triPin{z}']-P0
      r=np.linalg.norm(T[:,:,1:],axis=2).max(1)
      for sign in sides:
         L=T[(r>2.42)&((sign*T[:,:,0]).max(1)<-11.199999)]+P0
         assert len(L)==104
         wait=against((L+[sign*.01,0,0])@Q.T,{k:v for k,v in h0.items() if k!=f'triPin{z}'})
         assert set(wait)=={f'rail{32 if sign>0 else 48}:{z}'},wait
         ports[f'triPin{z}/lip{sign}']=wait
   stage={}
   for j in range(41):
      phase=.025*j; target=native_old(phase)
      bad={k:v for k,v in between(h0,target).items() if tuple(k.split('/')) not in allowed}
      if bad:stage[str(phase)]=bad
   assert not stage,stage
   h1=h0|{'slider':slide(26.)@Q.T}
   hold={k:cert(v) for k,v in h1.items()};assert abs(min(v['mm'] for v in hold.values())-.4)<1e-9,hold
   stroke={}; roll={}; bias={}
   for d in (0.,.5,1.):
      F=h0|native_old(d);bf=bounds(F);bad={}
      for i in range(91):
          z=21.5+.05*i;T=slide(z)@Q.T
          if w:=against(T,F,bf):bad[str(z)]=w
      assert not bad,(s,d,bad)
      stroke[str(d)]=bad
   for z in (21.5,26.):
      T=slide(z);P0=np.array([32.,112.,z]);n={}
      for x in (32,48):
          q=rays(T,[x,112.,z],2);assert not any(q['axisCore']) and all(q['nativeRadialWall']);n[str(x)]=q
      tests={}
      for sg in (-.025,+.025):
          U=((T-P0)@rot('z',sg).T+P0)@Q.T
          tests[str(sg)]=against(U,{k:h0[k] for k in S})
          assert 'shaft48' in tests[str(sg)]
      roll[str(z)]={'nativeRoundPorts':n,'strictWitnessAgainstSecondShaft':tests}
      legs=h0|{'slider':T@Q.T}
      seed={} # apply right-side test in each mirrored native coordinate frame
      for ang,rx,rz,h in ((0,0,0,0),(5,0,0,0),(45,0,0,0),(5,0,.5,0),(5,0,1,0),(5,-3,0,0),(0,0,0,8.4),(0,0,0,8.45)):
          D=((C-axisCentre)@rot('y',ang).T@rot('x',rx).T@rot('z',rz).T+axisCentre+[0,h,0])@Q.T
          seed[f'{ang}/{rx}/{rz}/{h}']=against(D,legs)
      assert not any(seed[q] for q in ('0/0/0/0','5/0/0/0','45/0/0/0','5/0/0.5/0','0/0/0/8.4'))
      assert set(seed['5/0/1/0'])==set(seed['5/-3/0/0'])=={'rail32:8'} and set(seed['0/0/0/8.45'])=={'slider'},seed
      bias[str(z)]=seed
   vf=slide(22.)@Q.T
   prior=native_old(0.)
   front={k:v for k,v in h0.items() if k not in ('rail32:8','rail48:8','triPin8','shaft32','shaft48')}|prior
   withfront=h0|prior
   def sampled(stage):
      return {str(d):w for d in stage if (w:=stage[d]())}
   aa={};bb={};cc={};dd={}
   for i in range(129):
      d=.25*i
      if w:=against(vf+[0,0,-s*d],front):aa[str(d)]=w
      S0={k:h0[k]+np.array([0,0,-s*d]) for k in S}
      if w:=between(S0,{k:v for k,v in withfront.items() if k not in S}|{'slider':vf}):cc[str(d)]=w
   for x,sx in ((32,-1),(48,1)):
      for i in range(97):
         d=.25*i; k=f'rail{x}:8'
         if w:=against(h0[k]+[s*sx*d,0,0],front|{'slider':vf}):bb[k+'@'+str(d)]=w
   for i in range(129):
      d=.25*i;k='triPin8';Z={n:v for n,v in withfront.items() if n not in S and n!=k}|{'slider':vf}
      if w:=against(h0[k]+[-s*d,0,0],Z):dd[str(d)]=w
   assert not aa and not bb and not cc,(aa,bb,cc)
   assert set().union(*(set(t) for t in dd.values()))=={'extension','rail32:8','rail48:8'},dd
   noTop={str(y):against(vf+[0,y,0],{k:v for k,v in withfront.items() if k not in S}) for y in (0.,.1,.5,2.,8.,20.)}
   assert f'{s}:upperL32526' in noTop['0.5']
   rocker={}
   for g in (-30.,-15.,0.):
      L=rot('x',g)@Q0;P0=np.array([40.,104.,40.]);E=P0+L@[0,0,16];
      V={'oldOptionalLever':xyz_frame('32523',Q@L,(P0+L@[0,0,8])@Q.T),'oldOptionalEye':xyz_frame('15100',Q@R(180),(E+[8,0,0])@Q.T)}
      rocker[str(g)]=between(V,h0)
      assert 'oldOptionalLever/extension'in rocker[str(g)]
   Z0={k:v@Q.T for k,v in (low|{'slider':slide(26.,96.)}).items()}
   rejected={str(ang):against((C@rot('y',ang).T)@Q.T,Z0) for ang in (0.,5.)}
   assert set(rejected['0.0'])=={'slider'} and {'rail32:8','shaft32'}<=set(rejected['5.0'])
   nominal[str(s)]={'fourOriginalPinsFixedAt8Throughout':True,'sideBodyCount':len(h1),
    'whole239FixedExit41Samples':stage,'nominalStraightRailExtraSlider91SamplesAtEachOfThreeOldStages':stroke,
    'continuousUprightWholeCubeYawLowerBoundPerAddedPieceMm':hold,'signedTiltAndVerticalCubeLoadingNegativesAtTwoStops':bias,
    'actualDoublePortAndRollProbes':roll,'closedNativeThreeWidePinPortsAndEndLips':ports,
    'frontAssemblyControlDoesNotDropOriginalLockPins':{'firstSliderInZ32WithFrontSeatsAndTheirPinRemoved129Samples':aa,
      'thenFacingSeatsX24StrokesEach97Samples':bb,'thenNative6558InwardsX32OnlyIntendedPressSamples':dd,
      'shaftEntryAndSameWayCanEscape32mm129SamplesWithNoPositiveEndLock':cc,
      'directOptionalTopCarrierAssemblyRejected':noTop},
    'alternativeEarlierRockerExcludedItWouldHitThisBracket':rocker,'separateLowerFirstTrialRejectedByWholeCube':rejected}
print(json.dumps({'status':'HOLD_DOUBLE_FORWARD_Z_GUIDE_LOCAL_MATES_UPRIGHT_YAW_ONLY_NO_VERTICAL_LOAD_TILT_TORQUE_OR_A',
 'fixedDatumsSHA256':POSITION_SHA,'nativeStockHighAddedBothSidesCount':30,
 'containsNoRealHarnessModelOrRotorActuatorAdded':True,'noInferences':'CAD witnesses retain the original zero and +8 pin positions without relying on A. Nominal 0.4 mm observation is not a hardware tolerance. The guide is not the actual parking shoulder and has no connected actuator, shaft stop, or independent fail-open retention. 0.025-degree probes do not rate torque. Maintenance can remove both shafts from the front; it is not an operating cycle.',
 'bothSides':nominal},indent=2))
