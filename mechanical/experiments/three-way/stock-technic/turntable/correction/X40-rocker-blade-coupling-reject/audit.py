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
YH=np.array([40.,104.,40.]); fix0=xyz_frame('32526',Q0,[48.,88.,72.]); hinge0=xyz_frame('2780',I,[44.,104.,40.]); nose0=xyz_frame('11478',R(90),[72.,97.2,26.])
root={}; arcs={}
for s in sides:
    Q=R(0 if s==1 else 180); fixedSupport=fix0@Q.T; hinge=hinge0@Q.T; nose=nose0@Q.T
    orig=A0|{k:A[k]+[0,8.,0] for k in keys}
    allowed={f'{s}:actualSideRoot32526':fixedSupport}
    for zz in (40,56):
       k=f'{s}:actualSideRoot2780:{zz}'; allowed[k]=xyz_frame('2780',Q,np.array([52.,88.,zz])@Q.T)
       assert set(against(allowed[k],orig)|against(allowed[k],{f'{s}:actualSideRoot32526':fixedSupport}))=={f'{s}:fixedFrame',f'{s}:actualSideRoot32526'}
    q=rays(fixedSupport,np.array([44.,104.,40.])@Q.T,0)
    assert not any(q['axisCore']) and all(q['nativeRadialWall'])
    assert set(against(hinge,orig|allowed))=={f'{s}:actualSideRoot32526'}
    results={}; noeye={}
    def pos(ang):
       M=rot('x',ang)@Q0
       k=YH+M@[0,0,16]
       E=k+[8,0,0]
       return (xyz_frame('32523',Q@M,(YH+M@[0,0,8])@Q.T),xyz_frame('15100',Q@R(180),E@Q.T),E@Q.T)
    for i in range(61):
       ang=-30.+i*.5
       rock,eye,c=pos(ang)
       m=against(rock,orig|allowed)|against(eye,orig|allowed)
       assert not m,(s,ang,m)
       assert strike(rock,hinge) and strike(rock,eye)
       res=rays(eye,c,1); assert not any(res['axisCore']) and all(res['nativeRadialWall'])
       if i%10==0:results[str(ang)]={'eyeYOrientedTrueCentreXYZmm':c.round(8).tolist(),'eyeRoundPort':res,
                   'intentionalNativeSnapMateWithRockerXYZmm':strike(eye,rock),'foreignStrict':m}
    for dd in (0.,.025,.05,.1,.25,.5,1.,2.,4.,8.):
       for sign in ((1,-1) if dd else (1,)):
          g=dd*sign
          T=((nose0-YH)@rot('x',g).T+YH)@Q.T
          w=against(T,orig)
          arcs[str(s)+':'+str(g)]=w
    assert not arcs[str(s)+':0.0']
    assert all(set(arcs[str(s)+':'+str(g)])=={f'{s}:fixed:56',f'{s}:fixed:88'} for g in (-.025,.025))
    assert not arcs[str(s)+':2.0'] and not arcs[str(s)+':4.0']
    exactAng=-math.degrees(math.acos(14/16)); _,eye,e=pos(exactAng)
    projected=[s*56,97.2,s*26];d=(np.asarray(projected)-e).round(8).tolist()
    assert abs(d[0])==8 and abs(d[1]-.94596669)<1.e-6
    g0=-25.;_,ey25,p25=pos(g0)
    root[str(s)]={'outerHingeWorldAxisLocalToSide':(Q[:,0]).tolist(),
     'outerPivotCentreXYZmm':(YH@Q.T).tolist(),'trueRoofSidePointOriginalTwoPins':[40,56],
     'sideUprightActualXPort':q,'uprightToFixedSideFrameActual2780s':len(allowed)-1,
     'pureLeverAndEye61AngleSamplesNoForeignStrictExterior':results,
     'sameZAsBladeIndependentDirect15100Projection':{'angleDegrees':exactAng,'eyeXYZmm':e.round(8).tolist(), 'firstBladeCrossPortXYZmm':projected,'offsetBladeMinusEyeXYZmm':d,
       'noDirectCoaxialNativeMating':True},
     'signAtLocalRightOrMirroredPivotForPureNegativeYForce':{'atMountedEye25DegMomentArmsInMmAboutLocalPositiveX':round(-abs(p25[2]-40*s),6),
       'atUnattachedBladeNominalMomentArmsInMmAboutLocalPositiveX':-14.,
       'leverMomentSignFromLoadAloneBiasesNegativeAngleNotAConfirmedStop':True}}
print(json.dumps({'status':'HOLD_239_NATIVE_X40_ROCKER_SEATS_BUT_NO_DIRECT_BLADE_COUPLING_AND_PURE_SWING_STRIKES_IMMEDIATELY',
 'fixedDatumsSHA256':POSITION_SHA,'unmodifiedCandidateParts':['32526','2780','32523','15100','11478'],
 'measuredFromNominalCadNotPhysical':True,'trueSideRootAndIsolatedRocker':root,
 'counterfactualRigidBladeAtActualPivotBothSignsAgainstWholeRaised239':arcs,
 'forbiddenInferences':['At +2 or +4 degrees the current sample is clear, not a reachable state from 0.','No real link connects the open blade to the rocker; this is its independent counterfactual motion test.','No validated actuating A or any new motor.','Requires separately supported pins before active side withdrawal; no maintenance path is a cycle.']},indent=2))
