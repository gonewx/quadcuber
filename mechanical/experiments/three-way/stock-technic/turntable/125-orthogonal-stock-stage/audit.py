#!/usr/bin/env python3
"""Stock 125 upper jaws: orthogonal 14720 guide, true fixed anchors, and short true jaw bridge refusal."""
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

# Positive re-use of a different set of four Y root holes per side. The
# Only native stock geometry is modeled; no physical support rating.
LO=np.array([[0.,0.,-1.],[-1.,0.,0.],[0.,1.,0.]])
QX=np.rint(R(-90))@LO
QZ=LO
I=np.eye(3)
Y90=np.rint(R(90))
A0=list(X)
parts_added={}
for s in sides:
   RS=np.rint(R(0. if s==1 else 180.))
   positions={}
   def add(k,a,xyz,O=I):
      C=np.asarray(xyz)@RS.T
      positions[k]={'partId':a,'xyzMm':C.tolist(),'rotationMatrix':(RS@O).tolist()}
      return xyz_frame(a,RS@O,C)
   F={f'fx:{x}:{z}':add(f'fx:{x}:{z}','15100',[x,96,z],QX)
        for x,z in itertools.product((56,88),(48,64))}
   F.update({f'axleX:{z}':add(f'axleX:{z}','3708',[72,96,z]) for z in (48,64)})
   C={'stageX':add('stageX','14720',[72,96,56])}
   C.update({f'fz:{x}:{z}':add(f'fz:{x}:{z}','15100',[x,104,z],QZ)
        for x,z in itertools.product((64,80),(40,72))})
   C.update({f'axleZ:{x}':add(f'axleZ:{x}','3708',[x,104,56],Y90) for x in (64,80)})
   E={'stageZ':add('stageZ','14720',[72,104,56],Y90)}
   parts_added[s]=(F,C,E,positions)
def radial_and_core(A,center,axis,span=None):
    G=(A-np.asarray(center))[:,:,[axis]+[i for i in (0,1,2) if i!=axis]]
    def clip(lists):
        if span:
           return [[x for x in a if span[0]<x<span[1]] for a in lists]
        return lists
    c=clip([along_x(G,u,v).tolist() for u,v in ((.081,.123),(-.127,.091),(.213,.371))])
    r=clip([along_x(G,2.7*math.cos(q),2.7*math.sin(q)).tolist() for q in (.221,.81,1.65,2.27)])
    assert not any(c) and all(r),(center,axis,c,r)
    return {'axisCore':c,'actualRadialWall':r}
bearing={}
for s,(F,C,E,N) in parts_added.items():
  for k in ('stageX','stageZ'):
      axis=0 if k=='stageX' else 2
      h=C[k] if k=='stageX' else E[k]
      for v in (-8,8):
          region=[72,96,56+v] if k=='stageX' else [72+v,104,56]
          center=np.array(region)*[s,1,s]
          bearing[str((s,k,v))]=radial_and_core(h,center,axis)
  for k,V in F.items():
      if not k.startswith('fx'):continue
      xc,y,zc=N[k]['xyzMm']
      bearing[str((s,k))]=radial_and_core(X[f'{s}:fixedFrame'],[xc,88,zc],1)
  for k,V in C.items():
      if not k.startswith('fz'):continue
      xc,y,zc=N[k]['xyzMm']
      bearing[str((s,k))]=radial_and_core(C['stageX'],[xc,96,zc],1)

def pair_hits(A,B):
    AB=bxs(A);BB=bxs(B)
    return {k+'/'+n:w for k,a in A.items() for n,b in B.items()
             if overlap(AB[k],BB[n]) and (w:=strike(a,b))}
def internal(C):
    box=bxs(C)
    return {k+'/'+n:w for k,n in itertools.combinations(C,2)
            if overlap(box[k],box[n]) and (w:=strike(C[k],C[n]))}
def shift(A,d):
    return {k:v+np.asarray(d) for k,v in A.items()}
def first_narrow_axis(A, C, ax, m=24.):
    hits={}
    cache=bxs(C)
    for j in range(97):
       d=m-j*.25
       B=A+np.eye(3)[ax]*d
       tb=bbox(B)
       for n,V in C.items():
           if n not in hits and overlap(tb,cache[n]) and (w:=strike(B,V)):
               hits[n]={'remainingAxisMM':d,'XYZmm':w}
    return hits

good_beds={}
guide_sides={}
guides=[]
for s,(F,C,E,N) in parts_added.items():
    known={k+'/ORIGINAL:'+f'{s}:fixedFrame' for k in F if k.startswith('fx')}
    fixedHits=pair_hits(F,{'ORIGINAL:'+n:X[n] for n in X})
    assert set(fixedHits)==known,(s,fixedHits)
    assert not internal(F)
    namedC={f'stageX/{k}' for k in C if k.startswith('fz')}
    innerX=internal(C)
    assert set(innerX)==namedC,(s,innerX)
    ySep=float(min(bbox(v)[0][1] for v in E.values())-max(bbox(v)[1][1] for v in F.values()))
    assert ySep>.39999
    # Since fixed eye cases and output Z carrier are disjoint in Y for any
    # X or Z shift, only two independent relative motions need checking.
    # The Cartesian grid is the product of those two sets, not interpolated.
    xTrial={}; zTrial={}
    for j in range(41):
      d=.025*j
      if h:=pair_hits(F,shift(C,[s*d,0.,0.])):xTrial[str(d)]=h
      if h:=pair_hits(C,shift(E,[0.,0.,s*d])):zTrial[str(d)]=h
    assert not xTrial and not zTrial
    old_other={k:v for k,v in X.items() if k not in pins}
    assert not pair_hits(C,old_other) and not pair_hits(E,old_other)
    close_first={}
    for k,A in F.items():
       if k.startswith('fx:'):
         hit=first_narrow_axis(A,X,1)
         assert list(hit)==[f'{s}:fixedFrame'] and hit[f'{s}:fixedFrame']['remainingAxisMM']==7.0
         close_first[k]=hit
    good_beds[str(s)]={'realFixedPosesNoOriginalPartsDetached':N,
                       'knownStaticPressOnly':fixedHits,'actualInsertionTrueFrameOnly':close_first}
    guide_sides[str(s)]={'usefulIndependentXAndZProductSampleSizes':[41,41],
      'rigidStrictNewStationaryFixtureVsX':xTrial,'rigidStrictMovingXVsRelativeZ':zTrial,
      'nonintersectingFixedVsZAllShiftsVerticalGapMm':ySep,
      'movingLowestYmmNotProvenUnderLoad':min(bbox(a)[0][1] for a in C.values()),
      'nominalOnlyIntendedFourMovingEyeSeats':innerX,
      'firstLayerY96_secondY104_axisSeparationMm':8.,
      'nominalXzRodSurfaceGapAtCrossingMm':3.2,
      'kinematicRankTwo_offDiagonalActualSamplesMm':[[1.,0.],[0.,1.],[1.,1.]],
      'noCouplingOrTerminalLocksInEitherDirection':True}
    guides.append((s,F,C,E))
free={}
for s,F,C,E in guides:
 for n,A in {**F,**C}.items():
   if not n.startswith('axle'):continue
   a=(0 if n.startswith('axleX') else 2)
   Astands={k:v for k,v in {**F,**C,**E}.items() if k!=n}
   bounds=bxs(Astands)
   w={}
   for b in (-1,1):
       hit={}
       for i in range(249):
          d=.5*i*b*s
          B=A+np.eye(3)[a]*d; bb=bbox(B)
          for k,V in Astands.items():
             if k not in hit and overlap(bb,bounds[k]) and (r:=strike(B,V)):hit[k]={'signedMm':d,'XYZmm':r}
       assert not hit,(s,n,b,hit)
       end=A+np.eye(3)[a]*124*b*s
       assert all(not overlap(bbox(end),q) for q in bounds.values())
       w[str(b)]={'signedAxisTravelToProvenFullyOutsideOverlapsMm':124*b*s,
                  'checkedSamples':249,'strictWallHits':hit}
   free[str((s,n))]=w

# 43857 at y88 places two physical pin holes into otherwise unused old 32278
# positions X40/48; it has only 0.4 mm physical gap to the fixed frame.
bridge={}
for s in sides:
 rs=np.rint(R(0 if s==1 else 180))
 for cent in (36,44,52):
     k=str((s,cent)); A=xyz_frame('43857',rs@Y90,np.asarray([cent,88,32])@rs.T)
     ports={}
     for x in (cent-4,cent+4):
         root0=[s*x,84,s*32]
         ports[str(x)]={    # note separate genuine two holes at each stack
                         'carrier43857':radial_and_core(A,root0,1),
                         'oldWhole32278':radial_and_core(X[f'{s}:longBeam'],root0,1)}
     V={k:w for k,w in X.items() if k not in pins}
     xyz0=pair_hits({'bridge':A},V)
     if cent==44:assert not xyz0
     elif cent==36:assert set(xyz0)=={f'bridge/{s}:UHardFace'},xyz0
     else:assert set(xyz0)=={f'bridge/{s}:fixedFrame'},xyz0
     h={}
     for j in range(101):
        d=.01*j
        W=A+np.array([s*d,0.,s*d])
        if w:=pair_hits({'bridge':W},V):
            h={'firstSignedXZmmEach':d*s,'previousSampleMmEach':(.01*(j-1)*s if j else None),'XYZmm':w}
            break
     if cent==44:
        assert h and abs(h['firstSignedXZmmEach']-s*.41)<1.e-9 and set(h['XYZmm'])=={f'bridge/{s}:fixedFrame'},h
     bridge[k]={'bridgePart':'43857','thickNotThinByYBounds':list(bbox(A)[i][1] for i in (0,1)),
          'twoRealReceiverRowsMovingWithOldJaw':ports,
          'unrelatedAtOriginalNeutral':xyz0,'synchronizedOutwardsBothDirectionsFirstStrict':h,
          'centerPerSideBeforeShiftXYZmm':[s*cent,88,s*32]}
# First true alternative half of the single jaw transfer module: use the
# same 43857 below 32278, opposed two real 2780. This is NOT a connection
# between the low jaw bracket and the noninterfering 14720 output stage.
lowerBridge={}
transferPoints={}
for s,(F,C,E,N) in parts_added.items():
    rs=np.rint(R(0 if s==1 else 180))
    q=lambda c:np.asarray(c)@rs.T
    bb=xyz_frame('43857',rs@Y90,q([44,72,32]))
    pl={};ray={}
    for x in (40,48):
        center=q([x,76,32])
        a='pinLow:'+str(x)
        pl[a]=xyz_frame('2780',rs@Y,center)
        ray[a]={'bracketAxis':radial_and_core(bb,center,1),
                'unchanged32278Axis':radial_and_core(X[f'{s}:longBeam'],center,1)}
    members={k:X[k] for k in jaw if k.startswith(str(s)+':')}
    members.update({'lower43857':bb,**pl})
    movableStill={k:v for k,v in X.items() if k not in members and k not in pins}
    zeroKnown=internal(members)
    # Ignore unchanged internal mate pairs only, and require each new
    # intersection to be its own pin-to-bracket/old parent and nothing else.
    for k in zeroKnown:
        aa,b=k.split('/')
        if aa in jaw and b in jaw:continue
        assert (aa in ('lower43857',f'{s}:longBeam') and b in pl) or (b in ('lower43857',f'{s}:longBeam') and aa in pl),(s,k)
    hits={}
    for i in range(41):
        d=i*.025
        W=shift(members,[s*d,0.,s*d])
        if h:=pair_hits(W,movableStill):hits[str(d)]=h
    assert not hits,(s,hits)
    lowerBridge[str(s)]={'mounts':ray,'stockExactPositionsXYZmm':{'low43857Center':q([44,72,32]).tolist(),
                          'lowPin40':q([40,76,32]).tolist(),'lowPin48':q([48,76,32]).tolist()},
                          'directOpposedClearancePathSamples':41,'foreignCrossing':hits,
                          'newBodyLowestYmm':float(min(bbox(v)[0][1] for v in (bb,*pl.values()))),
                          'intentionalExistingAndNewJointIntersections':zeroKnown}
    lower=q([48,72,32]); upper=q([56,104,48])
    transferPoints[str(s)]={'lowerTrueYaxis':radial_and_core(bb,lower,1),
       'upperTrueYaxis':radial_and_core(E['stageZ'],upper,1),
       'twoNominalHoleCentersXYZmm':(lower.tolist(),upper.tolist()),
       'worldDifferenceMm':(upper-lower).tolist(),
       'bridgingPartNotModeledOrGranted':True}
summary={'status':'HOLD_REAL_FREE_ORTHOGONAL_FIXTURE_POSITIVE_BUT_HARD_REFUSAL_OF_REAL_MOVING_JAW_TRANSFER',
 'previous125Digest':POSITION_SHA,'previousPublished125WitnessSHA256':'57f22a8a2063dadec227380a77c8c2e8b06b86440921c161aafda277255963f2',
 'BOMOfBareOrthogonalStagesBothSides':{'15100':16,'14720':4,'3708':8},
 'lowAttachmentCandidateOnlyNotInRunningBOM':{'43857':2,'2780':4},
 'actualOriginal64179NewFixedOnlyNoOccupiedTopPin':good_beds,
 'realSignedNativeAxisAndAnnulusChecks':bearing,
 'stockOrthogonalMathProductOfActualIndependentMoves':guide_sides,
 'actualSupportsButFreeRodLossEachSign':free,
 'directExistingJawCouplerTrackFirstCollision':bridge,
 'knownLowerJawAttachmentNotYetConnectedToSlides':lowerBridge,
 'actualStillUnbridgedTwoStockYaxisDatums':transferPoints,
 'A':'X and Z remain mechanically independent prismatic variables (actual off-diagonal positions). Existing 125 contains only geometry of B. A separate positive synchronizer and hard working detents are necessary even after designing a valid transfer. No motor, no lock, and no part-count inflation to claim finished.',
 'recommendedOneNextModule':'Replace only the jaw-to-guide riser. The old Y84..92 corridor closes at 0.4mm nominal. A two-pin 43857 below y72 reaches the required 1mm each way but is not attached to the high guide. The nearest documented low/high true hole centers differ by 8mm in X, 32mm in Y and 16mm in Z. Prove the new riser clears the fixed frame and both mouth conditions before adding A.',
 'noSafetyOrPhysicalClaims':'Unloaded CAD only. Unknown plastic snap, loads and fail-safe. Existing 125 remain unchanged; no actual assembly, no output motor command, no remote.'
}
print(json.dumps(summary,indent=2))
