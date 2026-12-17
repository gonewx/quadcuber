#!/usr/bin/env python3
"""Stock 119 Z32: one passive round-eye lead-in, with first contact and withdrawal controls."""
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

POSITION_SHA='a63c65066f648e27a94f9bb2ab513af92e733b0ab9989d6ba3059f4f83b03fa2'
b=Path(__file__).with_name('locked-base-119.json').read_bytes()
assert hashlib.sha256(b).hexdigest()==POSITION_SHA
p=json.loads(b)
beds=p['upperAndBed58']
cup=p['stockVerticalRotor33']
old=p['migrationAndZ']
assert (len(beds),len(cup),len(old))==(58,33,28)
m=cup['nativeMotor']
ps={**beds,**cup,**old}
del ps['nativeMotor']
ps['B:fixedCase']={**m,'partId':'99550c01'}
ps['B:movingHub']={**m,'partId':'99617c01'}
X={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in ps.items()}
fixedExtra=[*beds,*[k for k in old if not k.startswith('Z')]]
oldCase=['B:fixedCase','statorSill','ear:16.0','ear:32.0']
moving=[k for k in X if k not in fixedExtra and k not in oldCase]
assert (len(fixedExtra),len(oldCase),len(moving))==(74,4,42)
R=lambda v:rot('y',v)
Q=np.rint(R(-90)@np.array([[0.,0.,-1.],[-1.,0.,0.],[0.,1.,0.]]))
Y=np.rint(rot('z',90))
assert np.linalg.det(Q)==1
N={}
def add(k,n,C,T=np.eye(3)):
 N[k]={'partId':n,'xyzMm':C,'rotationMatrix':T.tolist()}
 X[k]=xyz_frame(n,T,C)
for z in (-32,32):
 add(f'axle:{z}','44294',[0,56,z])
 for x in (-16,16):add(f'eye:{x}:{z}','15100',[x,56,z],Q)
rest={frozenset((f'eye:{x}:{z}',f'Zcap:{z}')) for x,z in itertools.product((-16,16),(-32,32))}
forbid={};mating={}
for a,b in itertools.combinations(X,2):
 if a not in N and b not in N:continue
 if w:=strike(X[a],X[b]):
    (mating if frozenset((a,b)) in rest else forbid)[a+'/'+b]=w
assert not forbid and len(mating)==4,(forbid,mating)
def minY(a):return float(a[:,:,1].min())
def maxY(a):return float(a[:,:,1].max())
def minR(a):
 l,h=np.asarray(bbox(a))[:,[0,2]]
 return float(np.linalg.norm(np.maximum(0,np.maximum(l,-h))))
def maxR(a):return float(np.linalg.norm(a[:,:,[0,2]],axis=2).max())
def full_yaw(names,stands):
 rs=[]
 for a,b in itertools.product(names,stands):
    A,B=X[a],X[b]
    dr=minR(B)-maxR(A);dy=max(minY(B)-maxY(A),minY(A)-maxY(B))
    assert max(dr,dy)>0,(a,b,dy,dr)
    rs.append((math.hypot(max(dy,0.),max(dr,0.)),a,b))
 g,a,b=min(rs)
 return {'pairs':len(rs),'minimumConservativeMm':g,'limitingPair':[a,b]}
baseYaw=full_yaw(moving,fixedExtra)
newYaw=full_yaw([*moving,*N],fixedExtra)
isolate=full_yaw(list(N),fixedExtra)
oldOwnStatorGap=min(minY(X[k])-maxY(X[n]) for k in N for n in oldCase)
assert baseYaw['minimumConservativeMm']==8.==newYaw['minimumConservativeMm']
Dty=44.+56/3
topGuide=max(maxY(X[k]) for k in N)
assert abs(topGuide-59.6)<1.e-7 and topGuide<Dty
rays={};fitting={};holding={}

def oriented_x_mesh(A,i):
    return A if i==0 else A[:,:,[i,0,3-i]]
def insertion_core(A,center,i,r,spans):
    P=oriented_x_mesh(A-np.array(center),i)
    t0,t1=spans
    raw={}
    for w in r:
       raw[str(w)]=[float(p) for p in along_x(P,*w) if t0<p<t1]
    return raw
core=((.081,.123),(-.127,.091),(.213,.371))
circle=tuple((2.7*math.cos(t),2.7*math.sin(t)) for t in (.221,.81,1.65,2.27))
for z in (-32,32):
   axle=X[f'axle:{z}']
   for x in (-16,16):
      a=f'eye:{x}:{z}'
      cap=X[f'Zcap:{z}']; eye=X[a]
      coreHost=insertion_core(cap,[x,48,z],1,core,(-3.95,3.95))
      wallsHost=insertion_core(cap,[x,48,z],1,circle,(-3.95,3.95))
      coreEye=insertion_core(eye,[x,56,z],0,core,(-3.95,3.95))
      wallsEye=insertion_core(eye,[x,56,z],0,circle,(-3.95,3.95))
      assert not any(coreHost.values()) and all(wallsHost.values()) and not any(coreEye.values()) and all(wallsEye.values())
      fitting[a]={'realHostYaxis':(coreHost,wallsHost),'realSideEyeXaxis':(coreEye,wallsEye)}
      firstRot={}
      for s in (-1,1):
        for j in range(1,181):
            delta=.25*j*s; c=np.asarray([x,56,z])
            if w:=strike((eye-c)@R(delta).T+c,axle):
                firstRot[str(s)]={'relativeYawFirstSampleDeg':delta,'XYZmm':w}
                break
      assert len(firstRot)==2,firstRot
      fitting[a]['rotationIfSharedRodFixed_NotZeroPlay']=firstRot
      rr=eye[:,:,[2,0,1]]
      L=[56.06,57.01,58.01,59.01]
      pts={str(y):min(z*np.sign(z) for z in along_x(rr,x+.13,y)) for y in L}
      assert all(pts[str(L[j])]<pts[str(L[j+1])] for j in range(len(L)-1)),pts
      rays[a]=pts
   ss={}
   for s in (-1,1):
     hits=[]
     for j in range(1,41):
        offset=.05*j*s; new=axle+[offset,0,0]
        if w:=strike(new,X[f'Zarm:{32*s}']):
            hits.append({'remainingClearSampleMm':offset-.05*s,'signedFirstStrictSampleMm':offset,'XYZmm':w,
               'minimumLengthStillEngagedInEither8mmSideEyeMm':min(max(0.,min(28.+offset,x+4.)-max(-28.+offset,x-4.)) for x in (-16,16))})
            break
     assert hits and hits[0]['minimumLengthStillEngagedInEither8mmSideEyeMm']==8.
     ss[str(s)]=hits[0]
   holding[str(z)]=ss

def box(w=56.):
 v=np.asarray([[x,y,z] for x in (-w/2.,w/2.) for y in (44.,44.+w) for z in (-w/2.,w/2.)])
 return np.asarray([v[i] for f in [[0,1,3,2],[0,4,5,1],[0,2,6,4],[7,5,4,6],[7,3,1,5],[7,6,2,3]] for i in [[f[0],f[1],f[2]],[f[0],f[2],f[3]]]])

oldNear=[k for k in moving if k.startswith(('hi-side:','lo-side:','Zarm:','Zcap:'))]
local=[*oldNear,*N]
closed=list(X)
@lru_cache(None)
def ordered_bounds(names):
    return np.asarray([bbox(X[k]) for k in names])
def has(A,which):
    lo,hi=bbox(A)
    names=tuple(which)
    U=ordered_bounds(names)
    mask=np.maximum(lo-U[:,1,:],U[:,0,:]-hi).max(1)<-1.e-7
    return {k:w for k,enabled in zip(names,mask) if enabled and (w:=strike(A,X[k]))}
def path(w,dx,dz,t,which):
 Q=box(w)@R(t).T+[dx,0,dz]
 for i in range(641,-1,-1):
    lift=.1*i
    if m:=has(Q+[0,lift,0],which):
         return {'YcubeBottomFirstStrictMm':round(44+lift,6),'XYZmm':m}
 return None
samples=[(56.,0.,0.,0.),(56.,0.,.5,0.),(56.,0.,-.5,0.),(56.,.15,.5,.35),
 (56.,-.15,-.5,-.35),(56.,.50,.50,1.),(56.,-.50,-.50,-1.),
 (56.,.20,.20,.42),(56.,-.20,-.20,-.42),(56.2,.20,.20,.21)]
landing=[]
for w,x,z,t in samples:
 landing.append({'size_dX_dZ_yaw':(w,x,z,t),'fixedPoseFirstStrictNewCupOnly':path(w,x,z,t,local),
  'sameWithout6NewPieces':path(w,x,z,t,oldNear),'sameIncludingActualClosedUpper':path(w,x,z,t,closed)})
assert [not landing[0]['fixedPoseFirstStrictNewCupOnly'],*[
    all(k.startswith('eye:') for k in landing[i]['fixedPoseFirstStrictNewCupOnly']['XYZmm']) for i in (1,2)]]==[True,True,True]
assert all(any(k.startswith('Zarm:') for k in landing[i]['fixedPoseFirstStrictNewCupOnly']['XYZmm']) for i in (5,6))
assert all(landing[i]['sameIncludingActualClosedUpper']['YcubeBottomFirstStrictMm']>
           landing[i]['fixedPoseFirstStrictNewCupOnly']['YcubeBottomFirstStrictMm'] for i in (5,6))
# Cross every sign without assuming a reflection is exact stock geometry.
signed_grid={}
for xAbs,zAbs,aAbs in ((.5,.5,1.),(.2,.2,.42)):
    for sx,sz,sa in itertools.product((-1,1),repeat=3):
        x,z,t=sx*xAbs,sz*zAbs,sa*aAbs
        lab=str((x,z,t))
        q=path(56.,x,z,t,local)
        h=path(56.,x,z,t,closed)
        assert q and h and max(q['YcubeBottomFirstStrictMm'],h['YcubeBottomFirstStrictMm'])>59.
        signed_grid[lab]={'local':q,'currentClosed125':h}
assert len(signed_grid)==16
# Distinguish collision-free externally positioned approach from an actual
# driven/self-guided motion. These positions do not come from a dynamic solve.
kin={}
for s in (-1,1):
 bad={}
 for i in range(201):
    h=20.-i*.1
    z=s*(.5-.34*np.clip((16.-h)/3.,0.,1.))
    for k,w in has(box()+[0.,h,z],local).items():
        bad[str(h)+'/'+k]=w
 assert not bad,bad
 kin[str(s)]={'samples':201,'pointSetOnly':True,'ZCommandedIdealExternallyFromToMm':[s*.5,s*.16],
     'correctionHeightAboveSeatBandMm':[16.,13.],'contacts':bad}
# Separate the local vertical unloading/old bypass, not real A release.
release={}
for s in (-1,1):
 lift={str(.1*i):has(box()+[0.,.1*i,s*.4],local) for i in range(161)}
 assert not any(lift.values())
 routes={}
 for h in (8.25,15.6,16.):
   hit=None
   for j in range(321):
      dz=s*(.4+.25*j)
      if q:=has(box()+[0.,h,dz],local):
         hit={'deltaFromBoundaryMm':.25*j,'localZmm':dz,'XYZmm':q}
         break
   routes[str(h)]=hit
 assert routes['8.25'] and not routes['16.0']
 release[str(s)]={'straightZBoundaryLiftTo16MmSamples':len(lift),'lateralAtLiftMm':routes,
   'NOTProofOfFixedUpperReleaseOrPowerlossRetention':True}

# Disassembly direction only for unmounted module; already assembled requires
# temporarily removing the old 32525 arms for the captured shafts.
def scan(first,ref,i,desc,axis):
 hit={}
 for j in range(i+1):
    delta=desc(j)
    for a in first:
      for b in ref:
        k=a+'/'+b
        if k in hit:continue
        if w:=strike(X[a]+np.eye(3)[axis]*delta,X[b]):
            hit[k]={'remainingSignedMm':delta,'XYZmm':w}
 return hit
order={}
for s in (-32,32):
 k=f'axle:{s}'
 eyes=[f'eye:{x}:{s}' for x in (-16,16)]
 order[str(s)]={'preassembleEyeDownIntoDetachedEndBeam':scan(eyes,[f'Zcap:{s}'],64,lambda i:16.-.25*i,1),
   'sideThreadUncagedAxleThroughTwoEyes':scan([k],[f'Zcap:{s}',*eyes],232,lambda i:58.-.25*i,0),
   'sideArmsLowerToTrapAxleBelow':scan(['Zarm:-32','Zarm:32'],[k,*eyes],64,lambda i:16.-.25*i,1)}
 assert len(order[str(s)]['preassembleEyeDownIntoDetachedEndBeam'])==2
 assert not order[str(s)]['sideThreadUncagedAxleThroughTwoEyes'] and not order[str(s)]['sideArmsLowerToTrapAxleBelow']

summary={'status':'HOLD_TRUE_Z_ROUND_LEAD_LOCAL_ONLY_ACTUAL_XZ_YAW_ENTRY_FAILS',
 'frozen119ProofSHA256':'41d3cdd04ece37e977451f6012b91837e83043c8ef96db73ae5b2b9ce7edea6d',
 'frozen119PositionsSha':POSITION_SHA,'changed119Records':0,
 'newFixedToRotorOnlySix':N,'BOMAdded':{'15100':4,'44294':2},'physicalRoots':125,
 'newStaticKnownSnap':mating,'unrelatedRigidCollision':forbid,
 'realSocketGeoAndSharedPositiveAngleLimiter':fitting,'concentricAxleBothSignedRigidStops':holding,
 'measuredInNominalCAD_ZOpeningRaysNotMetrology':rays,
 'allAngleEmptyVehicle':{'prior':baseYaw,'withLead':newYaw,'guideAlone':isolate,
    'continuousRelativeToOriginalFixedMotorPartsOnlyNewGuidesMinVerticalMm':oldOwnStatorGap,
    'guardMaxYmm':topGuide,'seatedDTopYmm':Dty,'coldGapToLayerSeamMm':Dty-topGuide},
 'inputOffsetsNotMeasured':landing,'allEightJointSignsInEachTwoNominalCases':signed_grid,'imposedKinematicPathForPureZ_NotPassiveProof':kin,
 'releaseOnlyLocalDigitalNoUpperActuationOrDevice':release,'unpoweredPartialAssemblySamples':order,
 'limits':'No second actuator or motion added to existing B. No mounted A release/input is evidenced; no proof of passive correction in presence of friction or simultaneous X/Z/yaw; no load, verification of plastics, or claimed loss-of-power safety. Do not operate or write remote.'}
print(json.dumps(summary,indent=2))
