#!/usr/bin/env python3
"""Stock 193 + independent X caps: moving intermediate high-root Z axle captivity."""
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

POSITION_SHA='7e7ebda4a010cd5c8b533e84a95c60f9ff5a372f6b41cd5236904a45ef8cff28'
raw=Path(__file__).with_name('fixed-193-X-cap-zero-datums.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==POSITION_SHA
p=json.loads(raw)
P={**p['upperAndBed58'],**p['stockVerticalRotor33'],**p['migrationAndZ'],**p['ZGuide']}
assert len(P)==125
a=P.pop('nativeMotor');P['B:fixedShell']={**a,'partId':'99550c01'};P['B:movingHub']={**a,'partId':'99617c01'}
R=lambda a:np.rint(rot('y',a))
V=np.rint(rot('z',-90))
sides=(-1,1)
oldJ=[f'{s}:{n}' for s in sides for n in ('longBeam','MHardFace','UHardFace','jaw:16','jaw:24')]
keys=[f'{s}:fixed:{x}' for s,x in itertools.product(sides,(56,88))]
fixed=set(P)-set(oldJ)-set(keys)
intermediates=set();end=set(oldJ)
for s in sides:
   for k,v in p['orthRootedEachSide'][str(s)].items():
     n=f'{s}:ORTH:{k}';P[n]=v
     if k.startswith(('fx:','axleX:')):fixed.add(n)
     elif k=='stageZ':end.add(n)
     else:intermediates.add(n)
end.update(p['movingRiser'])
P.update(p['movingRiser'])
A={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in P.items()}
assert len(A)==198 and fixed|intermediates|end|set(keys)==set(A)
# All static X cap parts and restored phase-zero keys are as separately
# checked. New stack has no interface with old fixed 64179 Y grid.
LO=np.array([[0.,0.,-1.],[-1.,0.,0.],[0.,1.,0.]])
Y=np.rint(rot('z',90))
L=np.rint(rot('x',-90))
N={};newP={};newMate={};actualOldAxes={};sub={}
for k,n in p['existingXCap'].items():
    V=xyz_frame(n['partId'],np.asarray(n['rotationMatrix']),n['xyzMm'])
    P[k]=n;A[k]=V;fixed.add(k)
for s in sides:
   Q=R(0 if s==1 else 180)
   def put(k,n,c,orientation=np.eye(3)):
       name=f'{s}:ZC:{k}';C=np.asarray(c)@Q.T;U=Q@orientation
       newP[name]={'partId':n,'xyzMm':C.tolist(),'rotationMatrix':U.tolist()}
       N[name]=xyz_frame(n,U,C)
   def mates(k,others):
       newMate[f'{s}:ZC:{k}']=tuple(f'{s}:'+p for p in others)
   put('base112','14720',[72,112,56])
   put('base128','14720',[72,128,56])
   for z in (40,72):
       put(f'lowerSpacer:{z}','18654',[72,104,z])
       put(f'lowerPin:{z}','6558',[72,104,z],Y)
       mates(f'lowerPin:{z}',('ORTH:stageX',f'ZC:lowerSpacer:{z}','ZC:base112'))
   for x in (64,80):
       put(f'upperSpacer:{x}','18654',[x,120,40])
       put(f'upperPin:{x}','6558',[x,120,40],Y)
       mates(f'upperPin:{x}',('ZC:base112',f'ZC:upperSpacer:{x}','ZC:base128'))
       put(f'eye:{x}','15100',[x,136,72],LO)
       mates(f'eye:{x}',('ZC:base128',))
       put(f'capPin:{x}','6558',[x,136,80],R(-90))
       mates(f'capPin:{x}',(f'ZC:eye:{x}','ZC:curtain64','ZC:curtain80'))
   put('curtain64','32526',[64,104,80],L)
   put('curtain80','32526',[80,104,88],R(180)@L)
   for typ,coords in [('X',(48,64)),('Z',(64,80))]:
       for a in coords:
          k=f'{s}:ORTH:axle{typ}:{a}'
          C=np.asarray(p['previousReal55013TrialPoses'][k]['actualCentreXYZmm'])
          M=Q@(np.eye(3) if typ=='X' else R(-90))
          actualOldAxes[k]=A[k]
          sub[k]={'actualPart':'55013','xyzMm':C.tolist(),'rotation':M.tolist()}
          A[k]=xyz_frame('55013',M,C)
A.update(N)
P.update(newP)
intermediates.update(N)
assert len(A)==240 and len(N)==32

def overlap(ab,cd):
   a,b=ab;c,d=cd
   return np.maximum(a-d,c-b).max()<-1.e-7
def against(v,H,Hb=None):
    b=bbox(v)
    return {k:w for k,d in H.items() if overlap(b,Hb[k] if Hb is not None else bbox(d)) and (w:=strike(v,d))}
def between(U,V):
    vb={k:bbox(m) for k,m in V.items()}
    return {k+'/'+n:w for k,t in U.items() for n,w in against(t,V,vb).items()}
def own(U):
    o={}
    for a,b in itertools.combinations(U,2):
      if (w:=strike(U[a],U[b])):o[a+'/'+b]=w
    return o
def axis_rays(T,C,ax,lo=-1e8,hi=1e8):
    N0=(T-np.asarray(C))[:,:,[ax]+[i for i in range(3) if i!=ax]]
    ray=lambda coords:[[v for v in along_x(N0,u,w) if lo<v<hi] for u,w in coords]
    return {'axisCoreHits':ray(((.081,.123),(-.127,.091),(.213,.371))),
            'actualRadius2p7Wall':ray(tuple((2.7*math.cos(t),2.7*math.sin(t)) for t in (.221,.81,1.65,2.27)))}
rounded=lambda a:np.asarray(a).round(8).tolist()
explicit={frozenset((a,b)) for a,bb in newMate.items() for b in bb}
static=between(N,{k:V for k,V in A.items() if k not in N})|own(N)
assert static and all(frozenset(k.split('/')) in explicit for k in static),static
ports={};fasteners={}
for a,H in N.items():
    if a not in newMate:continue
    k=P[a];C=np.asarray(k['xyzMm']);U=np.asarray(k['rotationMatrix'])
    h=12. if k['partId']=='6558' else 8.
    T=(H-C)@U;r0=np.linalg.norm(T[:,:,1:],axis=2).max(1)
    ax=2 if ':capPin:' in a else 1
    reports={}
    for b in newMate[a]:
        if k['partId']=='15100':
            p0=C+U[:,0]*8.
            q=axis_rays(A[b],p0,1)
        else:q=axis_rays(A[b],C,ax,-h+.05,h-.05)
        assert not any(q['axisCoreHits']) and all(q['actualRadius2p7Wall']),(a,b,q)
        ports[a+'/'+b]=q
    if k['partId']=='15100':
        ring=T[(r0>2.42)&(T[:,:,0].min(1)>=11.199999)]
        withdrawal=against(ring@U.T+C-U[:,0]*.01,{b:A[b] for b in newMate[a]})
        assert withdrawal and len(ring)==84,(a,withdrawal)
        reports={'isolatedPegEndRetainerTriangles':len(ring),'withdrawalNominalNegativePoint':withdrawal}
    else:
        for sgn in sides:
           O=T[(r0>2.42)&((sgn*T[:,:,0]).max(1)<-h+.8+1.e-6)]
           S=O@U.T+C+U[:,0]*sgn*.01
           q=against(S,{b:A[b] for b in newMate[a]})
           assert len(O)==104 and len(q)==1,(a,sgn,len(O),q)
           reports[str(sgn)]={'signedAxisMm':sgn*.01,'rimTriangleCount':len(O),'XYZmm':q}
    fasteners[a]=reports
# Work out bilateral caps, using signed local axis (mirrored right <-> left).
firstStops={};clearCaps={};phases={}
for s,x in itertools.product(sides,(64,80)):
    name=f'{s}:ORTH:axleZ:{x}'
    eye=f'{s}:ORTH:fz:{x}:72'
    cap=f'{s}:ZC:curtain{x}'
    C=np.asarray(sub[name]['xyzMm']);U=np.asarray(sub[name]['rotation'])
    others={k:Z for k,Z in A.items() if k!=name}
    bnd={k:bbox(Z) for k,Z in others.items()}
    base=A[name]
    axis=U[:,0]
    candidate={}
    for sign in sides:
        for j in range(1,421):
           d=sign*j*.025
           q=against(base+axis*d,others,bnd)
           if q:
              assert set(q)=={eye if sign<0 else cap},(name,sign,d,q)
              prev=d-sign*.025
              # At each limiting clear sample the slender stock core spans
              # both real existing Z-bearing side eyes, independent of new caps.
              low,high=(13.+prev,76.+prev)
              eng=[max(0.,min(b,high)-max(a,low)) for a,b in ((36.,44.),(68.,76.))]
              assert min(eng)>=7.19,(name,d,eng)
              candidate[str(sign)]={'lastClearMm':prev,'firstStrictMm':d,'coreBearingProjectionMm':eng,'trueEarOrCurtain':q}
              break
        else:raise AssertionError((name,sign))
    firstStops[name]=candidate
    ph={}
    for phi in (0.,22.5,45.,67.5):
        Q0=U@rot('x',phi)
        baseph=xyz_frame('55013',Q0,C)
        seat=against(baseph-axis*.4,others,bnd)
        if seat:
            assert phi!=0.,(name,phi,seat)
            ph[str(phi)]={'notAdmissibleNominalPreset':seat,'notAllowUncheckedShaftSpin':True}
            continue
        stop={}
        for sgn in sides:
           start=-.4
           for j in range(1,481):
              z=start+sgn*j*.025
              point=against(baseph+axis*z,others,bnd)
              if point:
                 assert set(point)=={eye if sgn<0 else cap},(name,phi,sgn,z,point)
                 stop[str(sgn)]={'firstSignedMm':z,'nativeWitness':point}
                 break
           else:raise AssertionError((name,phi,sgn))
        ph[str(phi)]={'unloadedAssemblyParkMinusPoint4':True,'sampleSignedResults':stop}
    phases[name]=ph
    clearCaps[name]={'ordinary3708NotCountedInSolution':True,'actual55013ReplacementReal':sub[name]}
# Phase travel with X/Z in equal 1mm command and X lash from its separate
# witness; Z lash spans last-clear axial endpoints. Broad phase uses full
# swept boxes so a lack of original adjacency is not a reason to skip.
def pose(k,d,closed=False,z_delta=None):
    if k in keys:return A[k]+[0.,0. if closed else 8.,0.]
    if k in fixed:return A[k]
    j=int(k.split(':',1)[0])
    if k in intermediates:return A[k]+[j*d,0.,0.]
    assert k in end,k
    return A[k]+[j*d,0.,j*(d if z_delta is None else z_delta)]
legacyX={k:(-.8,0.,7.6) for k in A if ':ORTH:axleX:' in k}
allLash={**legacyX,**{k:(h['-1']['lastClearMm'],0.,h['1']['lastClearMm']) for k,h in firstStops.items()}}
bodyPairs=[]
swept={}
for k in A:
    a,b=bbox(pose(k,0.));c,e=bbox(pose(k,1.))
    q0=np.minimum(a,c);q1=np.maximum(b,e)
    if k in allLash:
       j=int(k.split(':',1)[0]); d=np.array([j,0.,0.] if k in legacyX else [0.,0.,j])
       low,_,hi=allLash[k]
       q0=q0+np.minimum(d*low,d*hi);q1=q1+np.maximum(d*low,d*hi)
    swept[k]=(q0,q1)
for a,b in itertools.combinations(A,2):
    # Only added items or a changed Z shaft can be newly problematic.
    if not (a in N or b in N or a in firstStops or b in firstStops):continue
    if frozenset((a,b)) in explicit:continue
    if overlap(swept[a],swept[b]):bodyPairs.append((a,b))
def sample_meshes(k,d,z=None):
    base=pose(k,d,z_delta=z)
    if k not in allLash:return [base]
    j=int(k.split(':',1)[0]); axis=np.array([j,0.,0.] if k in legacyX else [0.,0.,j])
    return [base+axis*q for q in allLash[k]]
full={}
for j in range(41):
    d=.025*j
    uses={k:sample_meshes(k,d) for a,b in bodyPairs for k in (a,b)}
    bad={}
    for a,b in bodyPairs:
       for a0,b0 in itertools.product(uses[a],uses[b]):
          if w:=strike(a0,b0):bad[a+'/'+b]=w
    if bad:full[str(d)]=bad
assert not full,full
off_diagonal={}
for x,z in ((1.,0.),(0.,1.)):
    uses={k:sample_meshes(k,x,z) for a,b in bodyPairs for k in (a,b)}
    bad={}
    for a,b in bodyPairs:
        for a0,b0 in itertools.product(uses[a],uses[b]):
            if w:=strike(a0,b0):bad[a+'/'+b]=w
    off_diagonal[str((x,z))]=bad
clip={}
for k in keys:
    q={}
    for i in range(33):
       d=.25*i
       H=A[k]+[0.,d,0.]
       if w:=against(H,N):q[str(d)]=w
    assert not q,(k,q)
    clip[k]=q

# Quantify the shorter layer deletion: high Z curtain branch cannot be lowered
# by one stud without hitting the existing upper jaw transfer and/or fixed roof.
refute={}
for s in sides:
    for k in (f'{s}:ZC:base128',f'{s}:ZC:curtain64',f'{s}:ZC:curtain80'):
        v=N[k]+[0.,-8.,0.]
        bodies={n:G for n,G in A.items() if n not in N}
        hits=against(v,bodies)
        if k.endswith('base128'):assert hits,(s,k)
        refute[k]=hits

# Service with everything stationary. No A connected or used. Extract the two
# top Z pins first. Take outer Z88 curtain out to +24 and lift32, then Z80
# curtain out+24 and lift16. Test exact real shaft exit with both moved out.
service={}
for s in sides:
    tag=f'{s}:ZC:'
    K=[tag+'capPin:64',tag+'capPin:80']
    C0=tag+'curtain64';C1=tag+'curtain80'
    for a in K:
        stage={k:V for k,V in A.items() if k!=a}
        bb={k:bbox(V) for k,V in stage.items()}
        contacts={}
        for j in range(97):
           z=24.-j*.25
           Kp=A[a]+[0,0,(-s)*z] # install from the inside first; no opening while lowering
           for b,d in against(Kp,stage,bb).items():
              if b not in contacts:contacts[b]={'remainingFromChosenInsideMm':z,'XYZmm':d}
        assert set(contacts)==set(newMate[a]),(a,contacts)
        service[a]={'insideAxisExtractionOrReverseSamples':97,'knownActualInterfaces':contacts}
    active={k:V for k,V in A.items() if k not in K}
    parked={}
    for a,up in ((C1,32.),(C0,16.)):
       H=active.pop(a)
       bb={k:bbox(V) for k,V in active.items()}
       hit={}
       for j in range(97):
           d=j*.25
           if q:=against(H+[0.,0.,s*d],active,bb):hit[str(d)]=q
       assert not hit,(a,hit)
       for j in range(int(up/.25)+1):
           y=j*.25
           if q:=against(H+[0.,y,s*24.],active,bb):hit['afterSide:'+str(y)]=q
       assert not hit,(a,hit)
       active[a]=H+[0.,up,s*24.]
       parked[a]={'outwardsSamples':97,'thenUpSamples':int(up/.25)+1,'upMm':up,'hardCrossing':hit}
    leave={}
    for x in (64,80):
       k=f'{s}:ORTH:axleZ:{x}'; H=A[k]
       others={a:V for a,V in active.items() if a!=k}
       lo,hi=bbox(H);l2,h2=bbox(H+[0,0,s*124.])
       env=(np.minimum(lo,l2),np.maximum(hi,h2))
       bb={a:bbox(V) for a,V in others.items() if overlap(bbox(V),env)}
       others={a:others[a] for a in bb}
       hit={}
       for j in range(249):
          dz=.5*j
          if q:=against(H+[0.,0.,s*dz],others,bb):hit[str(dz)]=q
       assert not hit and not any(overlap(bbox(H+[0,0,s*124.]),b) for b in bb.values()),(k,hit)
       leave[k]={'samplesOfCompleteOutwardExtraction':249,'deltaUntilBeyondTrueAllBodiesMm':124.,'hardCrossing':hit}
    service[str(s)]={'unpoweredRemovedPinsBeforeBothCurtains':parked,'ZaxlesOnlyAfterBothCurtainsOutside':leave}
# Document that the stop path goes only through actual intermediate, not from
# the removable keeper to a nominal plane or any stationary frame member.
load={}
for s,x in itertools.product(sides,(64,80)):
   a=[f'{s}:ZC:curtain{x}',f'{s}:ZC:capPin:{x}',f'{s}:ZC:eye:{x}',f'{s}:ZC:base128',
      f'{s}:ZC:upperPin:{x}',f'{s}:ZC:base112',f'{s}:ZC:lowerPin:72',f'{s}:ORTH:stageX']
   assert all(k in A for k in a)
   load[str((s,x))]=a
from collections import Counter
report={
 'status':'HOLD_FOUR_MOVING_Z_AXLES_NOW_BILATERALLY_CAPTURED_AT_SEPARATE_HIGH_ROOT_NO_A',
 'sourceXSideAxleSHA256':'cf7de11c7690b49af74b132bc31bc806a0d1006d7345c227280f55890114759d',
 'sourcePositionDigest':POSITION_SHA,
 'overlayPhysicalCountWithPriorXSideCapsAndFourClosedPins':len(A)-1,'onlyCurrentZSidePartsAdded':dict(sorted(Counter(x['partId'] for x in newP.values()).items())),
 'newZSideRealOEMPositions':newP,
 'trueExistingAxisCoordinatesKeptAndOnlyZAxlesNewlySubstituted':clearCaps,
 'nominalOnlyKnownSnapContacts':static,'nativeHolesAndActualRetentionSnapShoulders':(ports,fasteners),
 'shorterOneLevelNoRoomForCurtainsOrRaisedPlatform':refute,
 'nominalSignedZAxleStops':firstStops,'axleClockingSamplesNotTolerance':phases,
 'nominalParkZero8LiftAndAllOneMmAxisBoundaryCornerSamples':{'newHardContactsDuringLift':clip,'newHardContactsDuringPath':full,
     'twoDirectionsSamplesEach':41,'notASeparateFullCartesianScan':True,'extraOffDiagonalStatesOnly':off_diagonal,'pairedAxialLashEndpointsOnEachAxis':True},
 'newPartnerMaximumYmm':max(float(bbox(V)[1][1]) for V in N.values()),'unpoweredSeparateCapUnlockAndRealService':service,'geometryReactionToMovingXBodyOnly':load,
 'limits':'No full physical test or actuator integration. Two different Z-side stops are not precision origin. The prior lock pins still independently ground upper torque only at true zero and still have no implemented parked holding. No real payload, third actuator, parts purchase, or remote modification.'
}
print(json.dumps(report,indent=2))
