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
# Independent outside cap geometry; no added link reaches the four stop pins.
EXT={k:v+[72.,0,0] for k,v in (H|S|{'extension':base0['extension']}).items()}
for y in (96,104):EXT[f'rootAttach{y}']=xyz_frame('2780',I,[108.,y,40.])
def links(z):
   return {'carrier':slide(z-6)+[72.,0,0], 'cross6536':xyz_frame('6536',K,[96.,112.,z]),
     'eye15100':xyz_frame('15100',I,[88.,104.,z]), 'keyZ':xyz_frame('32062',R(90),[96.,112.,z-2]),
     'keyY':xyz_frame('32062',Y,[88.,101.6,z]), 'blade':xyz_frame('11478',R(90),[72.,97.2,z])}
raw=o('55013'); radial=np.linalg.norm(raw[:,:,1:],axis=2).max(1)
head=raw[(radial>2.45)&(raw[:,:,0].min(1)>=31.199999)];assert len(head)==64
Lo=np.rint(rot('z',-90)); Hi=np.rint(rot('z',90)); Qd=np.diag([-1,-1,1])@K
Vx=np.array([[0,0,1],[1,0,0],[0,1,0]])
local={'lowRest4519':xyz_frame('4519',R(90),[88,92,16]), 'frontReceiver6536':xyz_frame('6536',Qd,[88,92,8]),
 'crossEye15100':xyz_frame('15100',R(180),[96,100,8])}
upper={'verticalKey':xyz_frame('32062',Y,[96,104,8]),'upper6536':xyz_frame('6536',Vx,[96,108,8])}
R0={}
for s in sides:
    T=R(0 if s==1 else 180);F=native_old(1.)|{k:v@T.T for k,v in EXT.items()}
    low={k:v@T.T for k,v in local.items()};up={k:v@T.T for k,v in upper.items()}
    section={}; jams={}; alt={}
    for i in range(81):
       z=22+i*.05
       L0=links(z);del L0['keyY']; L={k:v@T.T for k,v in L0.items()};B=F|L
       bottom=np.array([88.,126.4,z]);top=np.array([88.,76.8,z]);headL=(head@Lo.T+bottom)@T.T
       inside=xyz_frame('55013',T@Lo,bottom@T.T);outside=xyz_frame('55013',T@Hi,top@T.T)
       assert not against(inside,B)
       assert not between({'headBody':inside+[0,-1.,0],'bladeDrop':L['blade']+[0,-1.,0]},F|{k:v for k,v in L.items() if k!='blade'})
       mate=against(headL+[0,.01,0],{'blade':L['blade']});assert set(mate)=={'blade'}
       assert not between(low,B|{'nativeHead':inside})
       acts={'negativeYReactionFromSupport':against(headL+[0,-.01,0],low),'positiveYPulseSupportIsNotAHold':against(headL+[0,.01,0],low)}
       assert set(acts['negativeYReactionFromSupport'])=={'lowRest4519'} and not acts['positiveYPulseSupportIsNotAHold']
       wrong=between(up,B|low|{'nativeHead':inside})
       assert 'upper6536/carrier' in wrong,wrong
       if i in (0,40,80):
          section[str(z)]={'isolatedHeadRetainsBladeInOneSign':mate,'restReactsOneSignOnly':acts,'staticNoForeignPairsLowPartOnly':{}}
          jams[str(z)]=wrong
          alt[str(z)]=against(outside,B)
    assert not alt['22.0'] and f'{s}:fixedFrame' in alt['26.0']
    H0=np.array([96.,108.,16.])@T.T; ext=(EXT['extension'])@T.T
    a=rays(up['upper6536'],H0,0); b=rays(ext,np.array([112.,104.,16.])@T.T,0);wrong=rays(ext,np.array([112.,108.,16.])@T.T,0)
    assert all(a['nativeRadialWall']) and all(b['nativeRadialWall']) and not all(wrong['nativeRadialWall'])
    R0[str(s)]={'stationZ22To26Increment05Count':81,
     'native55013HeadDown_vs_originalPinHeightNoForwardRetainingPath':section,
     'headUpWholeNativePartIndependentCollisions':alt,
     'allTestedStationsTopFixedTransferBlockedByMovingCarrierFirstAndMiddleAndLast':jams,
     'unattachedWorkingShoeSupportDoesNotReachTrueXHoleBore':{'candidateY108':a,'actualRootY104':b,'nonexistentRootAtY108':wrong}}
print(json.dumps({'status':'HOLD_NATIVE_HEADED_AXLE_BEARING_FOOT_LOCALLY_CONTACTS_BUT_OUTER_RETURN_HARD_COLLIDES',
 'fixedDatumsSHA256':POSITION_SHA,'bothSides':R0,'noModelForPoweredReleaseNoNewActuator':True,
 'notes':'55013 alone and shoulder together can drop 1 mm; the local 4519 and 6536 contacts change only the first geometric reaction, not overall assembly. The tested actual frame transfer conflicts through full side withdrawal. Positive-Y is intentionally not supported by the proposed rest. Work shoulder remains nominal and old four pins unchanged.'},indent=2))
