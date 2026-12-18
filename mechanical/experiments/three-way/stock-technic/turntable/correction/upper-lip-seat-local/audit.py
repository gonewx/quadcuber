#!/usr/bin/env python3
"""Stock 239, original pin lips in fixed high seat: propagation and unresolved snap release."""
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
N={};geom={};frames={};pegs={};legit=set()
for s in sides:
   Q=R(0 if s==1 else 180)
   def add(k,n,c,O=I):
      k=f'{s}:seat:{k}'
      C=np.asarray(c)@Q.T;U=Q@O
      geom[k]={'partId':n,'xyzMm':C.tolist(),'rotationMatrix':U.tolist()}
      N[k]=xyz_frame(n,U,C)
   def joint(k,ns):
      a=f'{s}:seat:{k}'
      b=[f'{s}:'+v[1:] if v.startswith('/') else f'{s}:seat:{v}' for v in ns]
      for n in b:legit.add(frozenset((a,n)))
      frames[a]=b
   add('cover14720','14720',[72,96,32],R(90))
   add('sideSupport32526','32526',[48,88,72],Q0)
   for z in (40,56):
      add(f'framePin:{z}','2780',[52,88,z])
      joint(f'framePin:{z}',('/fixedFrame','sideSupport32526'))
   add('fixedEye15100','15100',[56,104,40],QX)
   pegs[f'{s}:seat:fixedEye15100']=f'{s}:seat:cover14720'
   legit.add(frozenset((f'{s}:seat:fixedEye15100',pegs[f'{s}:seat:fixedEye15100'])))
   add('upperLink2780','2780',[52,104,40])
   joint('upperLink2780',('sideSupport32526','fixedEye15100'))
all0={**A,**N}
boxAll=bounds(all0)
hits=between(N,A)|own(N)
assert hits and all(frozenset(k.split('/')) in legit for k in hits),hits
ports={};guard={}
for k,ns in frames.items():
   O=np.asarray(geom[k]['rotationMatrix']);C=np.asarray(geom[k]['xyzMm'])
   T=(N[k]-C)@O;r=np.linalg.norm(T[:,:,1:],axis=2).max(1)
   lip_stops={}
   for v in ns:
      r0=rays(all0[v],C,0)
      # restrict to the actual male pin axial range; old fixed frame has
      # another face beyond this transverse port.
      r0={k:[[v for v in w if -7.95<v<7.95] for w in row] for k,row in r0.items()}
      assert not any(r0['axisCore']) and all(r0['nativeRadialWall']),(k,v,r0)
      ports[k+'/'+v]=r0
   for sign in sides:
      F=T[(r>2.42)&((sign*T[:,:,0]).max(1)<-7.199999)]
      V=F@O.T+C+sign*.01*O[:,0]
      q=against(V,{v:all0[v] for v in ns})
      assert len(F)==104 and len(q)==1,(k,q)
      lip_stops[str(sign)]={'lipTriangles':len(F),'axisStepMm':.01*sign,'mate':q}
   guard[k]=lip_stops
for k,v in pegs.items():
    O=np.asarray(geom[k]['rotationMatrix']);C=np.asarray(geom[k]['xyzMm'])
    T=(N[k]-C)@O;r=np.linalg.norm(T[:,:,1:],axis=2).max(1)
    q=rays(N[v],C+O[:,0]*8.,1)
    assert not any(q['axisCore']) and all(q['nativeRadialWall'])
    ports[k+'/'+v]=q
    F=T[(r>2.42)&(T[:,:,0].min(1)>=11.199999)]
    m=against(F@O.T+C-.01*O[:,0],{v:N[v]})
    assert len(F)==84 and m,(k,m)
    guard[k]={'isolatedTip84Triangles':m}
shapeHold={}
for s in sides:
    k=f'{s}:seat:cover14720';p0=np.asarray(geom[f'{s}:seat:upperLink2780']['xyzMm'])
    vals={}
    for t in (-.25,-.025,0.,.025,.25):
        V=(N[k]-p0)@rot('x',t).T+p0
        x=strike(V,A[f'{s}:fixedFrame'])
        assert bool(t)==bool(x),(s,t,x)
        vals[str(t)]=x
    shapeHold[str(s)]={'roofBlocksRemainingPureXPivotBothSign':vals,
                        'constraintNotElasticOrLoadRated':True}

def section_cloud(a,yy):
    p=[]
    for a0,b0 in zip(a.transpose(1,0,2),a[:,[1,2,0],:].transpose(1,0,2)):
       vv=(a0[:,1]-yy)*(b0[:,1]-yy)<0
       f=a0[vv];e=b0[vv]
       p.extend(f+(e-f)*((yy-f[:,1])/(e[:,1]-f[:,1]))[:,None])
    return np.asarray(p).reshape(-1,3)
kdata={}
for s,x in itertools.product(sides,(56,88)):
   k=f'{s}:fixed:{x}';cover=f'{s}:seat:cover14720'
   O=np.asarray(P[k]['rotationMatrix']);B=np.asarray(P[k]['xyzMm']);T=(A[k]-B)@O
   r=np.linalg.norm(T[:,:,1:],axis=2).max(1)
   hLip=T[(r>2.42)&(T[:,:,0].min(1)>=7.199999)]@O.T+B
   altCore=T[(r<2.42)&(np.abs(T[:,:,0]).max(1)<7.19)]@O.T+B
   assert (len(hLip),len(altCore))==(104,528)
   bore=rays(N[cover],[s*x,96,s*32],1)
   assert not any(bore['axisCore']) and all(bore['nativeRadialWall'])
   body={}
   for label,shape in [('originalWhole',A[k]),('isolatedUpperLip104',hLip),('narrowInteriorCore528',altCore)]:
      coll={}
      for i in range(321):
        y=.025*i
        if w:=strike(shape+[0,y,0],N[cover]):
           coll[str(y)]=w
      body[label]={'countStrict':len(coll),'firstAndLastMm':None if not coll else [float(next(iter(coll))),float(next(reversed(coll)))],
                   'knownPressShapeAt8':coll.get('8.0')}
   assert body['originalWhole']['countStrict']==288 and body['isolatedUpperLip104']['countStrict']==287 and not body['narrowInteriorCore528']['countStrict'],(s,x,body)
   shoulders={}
   for sign in sides:
      F=T[(r>2.42)&((sign*T[:,:,0]).max(1)<-7.199999)]
      capF=F@O.T+B+[0,8.,0.]
      pair=N[cover] if sign<0 else A[f'{s}:fixedFrame']
      assert len(F)==104 and not strike(capF,pair)
      w=strike(capF+[0,.01*sign,0],pair)
      assert w,(s,x,sign)
      shoulders[str(sign)]={'isolatedStrictAtSignedYStepMm':sign*.01,'XYZmm':w,
                  'actualPart':cover if sign<0 else f'{s}:fixedFrame'}
   partial={}
   for y in (0.,7.95,7.975,7.99,8.,8.01):
      partial[str(y)]={str(d):strike(hLip+[0,y+d,0],N[cover]) for d in (0.,-.01,.01)}
   assert partial['7.95']['0.0'] and partial['7.99']['0.0'] and not partial['8.0']['0.0']
   station=section_cloud(N[cover],96.001);e=section_cloud(hLip+[0.,4.4,0],96.001)
   c=np.array([s*x,s*32])
   r0=np.linalg.norm(station[:,[0,2]]-c,axis=1)
   b1=float(min(v for v in r0 if v>1e-5))
   r1=float(np.linalg.norm(e[:,[0,2]]-c,axis=1).max())
   assert r1>b1,(k,r1,b1)
   # The radial figures are extrema of actual sampled sections, not
   # required elastic deformation or a material model.
   kdata[k]={'actualAboveOriginalPinAxisBore':bore,
      'knownOneDimensionalTrajectoryUpCanOnlyPressAndDownReverseSameShape':body,
      'negative7p95NotFullyThroughUpperLip':partial,'twoNativeGeometricLipFacesAtParked8':shoulders,
      'samePlaneSectionY96p001AtRised4p4':{'keeperTrueNearestBoundaryRadiusMm':b1,'outerTipRadialMaximumMm':r1,
                'sectionExtremaDifferenceMmNotRequiredElasticStrain':r1-b1},
      'noModelForControlledReleaseOrAbsolutePowerLoss':True}

# Frozen 239 keeps both shaft cages and their tested runout points.
def at_old(k,dx,dz,up):
    if k in keys:return A[k]+[0,up,0]
    if k not in (J|X):return A[k]
    s=int(k.split(':',1)[0]);return A[k]+[s*dx,0.,s*dz if k in J else 0.]
def old_extrema(k):
    if ':ORTH:axleX:' in k:
        s=int(k.split(':',1)[0]);return [[s*d,0,0] for d in (-.8,0.,7.6)]
    if ':ORTH:axleZ:' in k:
        s=int(k.split(':',1)[0]);t=p['nominalZStopSamples'][k]
        return [[0,0,s*d] for d in (t['-1']['lastClearMm'],0.,t['1']['lastClearMm'])]
    return [[0.,0.,0.]]
# Existing native pivot contacts are named; exclude only the tested key /
# fixed cap pressure interface from strict foreign pairs.
phases={}
for i in range(41):
    d=i*.025
    raw={k+'@'+str(j):at_old(k,d,d,8.)+t for k in A for j,t in enumerate(old_extrema(k))}
    rotset={}
    for q,w in between(N,raw).items():
       a,b=q.split('/');b=b.split('@')[0]
       if frozenset((a,b)) in legit:continue
       if b in keys and a==b.split(':')[0]+':seat:cover14720':continue
       rotset[q]=w
    if rotset:phases[str(d)]=rotset
assert len(phases)==8 and abs(float(next(iter(phases)))-.825)<1e-10
assert all(set(v)=={f'{s}:seat:cover14720/{s}:ORTH:stageX@0' for s in sides} for v in phases.values()),phases
# Maintenance only in the true original closed phase, not while four pins
# are caught at open. Remove the actual side link first, then front-exit the
# cover-and-eye at constant height; no claims of elastic manipulation force.
svc={};holdCheck={}
for s in sides:
   k=f'{s}:seat:upperLink2780'
   a=f'{s}:seat:cover14720';e=f'{s}:seat:fixedEye15100'
   R0={p:v for p,v in all0.items() if p!=k}
   bb=bounds(R0); observed={}
   for j in range(97):
      d=24.-.25*j
      Pk=N[k]+[-s*d,0.,0.]
      for q,w in against(Pk,R0,bb).items():
         if q not in observed:observed[q]={'remainingAlongInsideXValueMm':d,'XYZmm':w}
   assert set(observed)==set(frames[k]),(k,observed)
   openR={n:v for n,v in R0.items() if n not in (a,e)}
   clips={}
   for j in range(97):
      d=.25*j
      picked={a:N[a]+[0,0,-s*d],e:N[e]+[0,0,-s*d]}
      if w:=between(picked,openR):clips[str(d)]=w
   assert not clips,clips
   svc[str(s)]={'XInwardRemovalAndReverse97Samples':observed,
      'trueClosedCoverSlidesForward24mmAfterPinRemoved97Samples':clips,'notAReleaseAtParkedOpen':True}
   pv={f'{s}:fixed:{x}':A[f'{s}:fixed:{x}']+[0.,8.,0.] for x in (56,88)}
   q=against(N[a]+[0.,0.,-.025*s],pv)
   assert q
   holdCheck[str(s)]={'coverAtLift8CannotJustSlideAwayNominalForwardWrongService':q}
result={'status':'HOLD_FIXED_STOCK_UPPER_LIP_SEAT_LOCALLY_CAPTURES_ORIGINAL_LOCK_PINS_NO_CONTROLLED_RELEASE_TO_TRUE_ZERO_PROVEN',
 'reference239GeometrySHA256':POSITION_SHA,'sourceZCaptureSHA256':'609a6efafe3304d408ceb023472bb9ec0fd9d45319229b4a6e61ef030f182b5d',
 'original4x2780YZeroLockUnchanged':True,'newOverlayHoldStock12OnlyPositions':geom,
 'newFixedSideRootProvenNativeAnnuli':ports,'actualLeafSnapShouldersNotElasticForces':guard,
 'knownMatingOnlyAtClosedAll239':hits,'capAntiXRotationPressureFaces':shapeHold,
 'separatePinShellAndCoreY0to8NotAFreePass':kdata,
 'axisMotionNominal41SamplesOpenAndReverseWithPark8AndShaftEndpointAxialLash':phases,
 'closedStageOnlyCapRemovalGeometry':svc,'notAbleToSlipCoverFromStillRaisedPins':holdCheck,
 'mustNotCallRunnableOrAutomatic':'Whole native upper clip lips interfere both entering and reverse; core-clear does not imply assembled transition. Geometric parking only at nominal true 8 mm. Real elastic snap force, release geometry, A integration, physical tolerances, and de-energized loads not validated. No hardware, remote or old model changes.'}
assert len(geom)==12
print(json.dumps(result,indent=2))
