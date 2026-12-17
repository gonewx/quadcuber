#!/usr/bin/env python3
"""Stock 125 upper jaws: rigid side-installed riser linking the real orthogonal output."""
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

POSITION_SHA='27e40fb05ad6e8fbd290ff302353fa493f2462cd33e84c2b874296578453b70b'
raw=Path(__file__).with_name('locked-125-and-guide.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==POSITION_SHA
p=json.loads(raw)
allStock={**p['upperAndBed58'],**p['stockVerticalRotor33'],**p['migrationAndZ'],**p['ZGuide']}
assert len(allStock)==125
P={**allStock}
motor=P.pop('nativeMotor')
P['B:fixedShell']={**motor,'partId':'99550c01'}
P['B:movingHub']={**motor,'partId':'99617c01'}
A={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in P.items()}
R=lambda a:np.rint(rot('y',a)) if a%90==0 else rot('y',a)
RX=np.rint(rot('x',180));RZ=np.rint(rot('z',180));Y=np.rint(rot('z',90))
QX=R(-90)@np.array([[0.,0.,-1.],[-1.,0.,0.],[0.,1.,0.]])
QY=RX@QX
Qstand=np.array([[0.,1.,0.],[0.,0.,1.],[1.,0.,0.]])
rootKinds=('longBeam','MHardFace','UHardFace','jaw:16','jaw:24')
sides=(-1,1)
oldJaws=[f'{s}:{v}' for s in sides for v in rootKinds]
originalLockPins=[f'{s}:fixed:{a}' for s,a in itertools.product(sides,(56,88))]
# Intentional interface change: only these old direct mounting clips are
# excluded from the overlay, not the actual posts, contact faces or deck.
for k in originalLockPins:del A[k]
F={k:a for k,a in A.items() if k not in oldJaws}
G={};fixedOrth={};movingIntermediate={};movingJaw={s:{} for s in sides}
for s in sides:
   for k,v in p['orthRootedEachSide'][str(s)].items():
      n=f'{s}:ORTH:{k}'
      P[n]=v
      a=xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm'])
      A[n]=a
      if k.startswith(('fx:','axleX:')):fixedOrth[n]=a
      elif k=='stageZ':movingJaw[s][n]=a
      else:movingIntermediate[n]=a
   movingJaw[s].update({k:A[k] for k in oldJaws if k.startswith(f'{s}:')})
F.update(fixedOrth)

new={};mates={};peg={};assem={};loc={}
for s in sides:
   Q=R(0 if s>0 else 180)
   def add(k,n,xyz,O=np.eye(3)):
      m=f'{s}:{k}'
      C=np.asarray(xyz)@Q.T
      U=Q@O
      row={'partId':n,'xyzMm':C.tolist(),'rotationMatrix':U.tolist()}
      P[m]=row;new[m]=row
      A[m]=xyz_frame(n,U,C)
      movingJaw[s][m]=A[m]
      return m
   def joint(k,j,rz,tier):
      a=f'{s}:{k}'
      mates[a]={'receivers':[f'{s}:{n}' for n in j],'trueMaleAxis':rz,
                'motionDirectionForAssemblyGivenReceiverRoots':np.asarray(tier).tolist()}
   def press(k,j,cen):
      peg[f'{s}:{k}']={'receiver':f'{s}:{j}','realWorldYAxisBoreCenter':(np.asarray(cen)@Q.T).tolist()}
   add('lower32526','32526',[40,72,64],RX)
   for x in (40,48):
      add(f'lowerFootPin:{x}','2780',[x,76,32],Y)
      joint(f'lowerFootPin:{x}',('lower32526','longBeam'),'Y',(0,1,0))
   for z in (56,64):
      add(f'lowerEye:{z}','15100',[40,80,z],QX)
      press(f'lowerEye:{z}','lower32526',[40,72,z])
      add(f'lowerSidePin:{z}','2780',[36,80,z])
      joint(f'lowerSidePin:{z}',('riser14720',f'lowerEye:{z}'),'X',(-s,0,0))
   stand=add('riser14720','14720',[32,96,56],Qstand)
   add('upperL32526','32526',[56,120,24],RZ) # z48,56 at x56 and eye at x40,z56.
   add('upperLong32524','32524',[64,120,64],R(90)) # shortest straight standard for X40–88 endpoints.
   for x,z,g in [(56,48,'upperL32526'),(56,56,'upperL32526'),(56,64,'upperLong32524'),(88,64,'upperLong32524')]:
      suffix=f'{x}:{z}'
      add(f'highSpacer:{suffix}','18654',[x,112,z])
      add(f'highStackPin:{suffix}','6558',[x,112,z],Y)
      joint(f'highStackPin:{suffix}',('ORTH:stageZ',f'highSpacer:{suffix}',g),'Y',(0,1,0))
   for z,g in [(56,'upperL32526'),(64,'upperLong32524')]:
      add(f'highEye:{z}','15100',[40,112,z],QY)
      press(f'highEye:{z}',g,[40,120,z])
      add(f'highSidePin:{z}','2780',[36,112,z])
      joint(f'highSidePin:{z}',('riser14720',f'highEye:{z}'),'X',(-s,0,0))
   loc[str(s)]={'oldLowTwoYZContacts':[(s*x,72.,s*32) for x in (40,48)],
                         'requiredOriginalLowEndpointPreserved':(48*s,72,32*s),
                         'requiredOriginalHighEndpointPreserved':(56*s,104,48*s),
                         'originalFixedRoofAndBothLoadBearingTopPinsUnmodified':True}

def boxes(B):return {k:bbox(v) for k,v in B.items()}
def over(ab,cd):
    a,b=ab;c,d=cd
    return np.maximum(a-d,c-b).max()<-1.e-7
def cross(A,B):
    l=boxes(A);r=boxes(B)
    return {k+'/'+n:w for k,U in A.items() for n,V in B.items()
            if over(l[k],r[n]) and (w:=strike(U,V))}
def inter(A):
    H=boxes(A)
    return {k+'/'+n:w for k,n in itertools.combinations(A,2)
            if over(H[k],H[n]) and (w:=strike(A[k],A[n]))}
def shift(A,v):
    return {k:H+np.asarray(v) for k,H in A.items()}
def center_of(k):return np.asarray(P[k]['xyzMm'])
def orth(k):return np.asarray(P[k]['rotationMatrix'])
def probes_mesh(A0,center,axis,t0=-1e7,t1=1e7):
    H=(A0-np.asarray(center))[:,:,[axis]+[j for j in (0,1,2) if j!=axis]]
    def rays(uv):
        return [[v for v in along_x(H,*s) if t0<v<t1] for s in uv]
    near=rays(((.081,.123),(-.127,.091),(.213,.371)))
    walls=rays(tuple((2.7*math.cos(t),2.7*math.sin(t)) for t in (.221,.81,1.65,2.27)))
    assert not any(near) and all(walls),(axis,center,near,walls)
    return {'nearAxisAir':near,'actualRadialWall':walls}
def key_p(a,b):return frozenset((a,b))
explicit={key_p(a,n) for a,p0 in mates.items() for n in p0['receivers']}
explicit.update(key_p(a,v['receiver']) for a,v in peg.items())
own_assemblies={}
for s,M in movingJaw.items():
  report={};unexpected={}
  for k,v in inter(M).items():
      a,b=k.split('/')
      if a not in new and b not in new:continue
      (report if key_p(a,b) in explicit else unexpected)[k]=v
  assert not unexpected,(s,unexpected)
  own_assemblies[str(s)]={'trueNamedPressedParts':report,'forbidden':unexpected}

ports={};retention={}
for a,d in mates.items():
   C=center_of(a);U=orth(a);T=(A[a]-C)@U;p0=P[a]['partId']
   dim=0 if d['trueMaleAxis']=='X' else 1
   h=12. if p0=='6558' else 8.
   rr=T[:,:,0];r0=np.linalg.norm(T[:,:,1:],axis=2).max(1)
   for q in d['receivers']:
      ports[a+'/'+q]=probes_mesh(A[q],C,dim,-h+.05,h-.05)
   outcomes={}
   for sign in (-1,1):
      # outer retention flange at the remote end in male-local X.
      flange=T[(r0>2.42)&((sign*rr).max(1)<-h+.8+1.e-6)]
      assert len(flange)==104,(a,sign,len(flange))
      put=flange@U.T+C+U[:,0]*sign*.01
      found={b:w for b in d['receivers'] if (w:=strike(put,A[b]))}
      assert len(found)==1,(a,sign,found)
      outcomes[str(sign)]={'axisStepMm':.01*sign,'isolatedShoulderFaces':len(flange),'witness':found}
   retention[a]=outcomes
for a,d in peg.items():
   b=d['receiver'];C=np.asarray(d['realWorldYAxisBoreCenter'])
   ports[a+'/'+b]=probes_mesh(A[b],C,1)
   U=orth(a); M=(A[a]-center_of(a))@U
   radius=np.linalg.norm(M[:,:,1:],axis=2).max(1)
   # Native 15100 plugs in the local +X direction. Test its isolated tip
   # retention flange while retracting, and body seating independently.
   ring=M[(radius>2.42)&(M[:,:,0].min(1)>=11.199999)]
   assert len(ring)>=48,(a,len(ring))
   shoulder=strike(ring@U.T+center_of(a)-U[:,0]*.01,A[b])
   # Tube head's native negative-side flange is a face-to-face stop at
   # the port mouth. Keep an explicit whole-body perturbation, not a load.
   inward=strike(A[a]+U[:,0]*.025,A[b])
   assert shoulder and inward,(a,shoulder,inward)
   retention[a]={'withdrawalOnlyPositiveRetentionRimXYZ':shoulder,
                 'advanceOfBodyIntoMatingSurfaceXYZ':inward,
                 'nativeRimTriangles':len(ring),'noFrictionCounted':True}

def stage(d):
    I={k:H+[int(k.split(':',1)[0])*d,0,0] for k,H in movingIntermediate.items()}
    M={k:H for s in sides for k,H in shift(movingJaw[s],[s*d,0,s*d]).items()}
    return I,M
mid0,move0=stage(0.)
std={k:np.asarray(v,dtype=float) for k,v in A.items()}
# The old lower + upper guide geometry is present in all tests. Test only
# novel pairings for the 1mm combined and do not waive earlier motor contacts.
dynamic={}
for i in range(41):
   d=i*.025
   I,M=stage(d)
   NN={k:H for k,H in M.items() if k in new}
   farPairs=cross(NN,F)|cross(NN,I)
   # Own-side jaw/transfer joints translate rigidly together; exact static
   # mating already verified above. Only cross-side relative poses vary.
   across={}
   for s in sides:
      across.update(cross({k:w for k,w in NN.items() if k.startswith(f'{s}:')},
          {k:w for k,w in M.items() if k.startswith(f'{-s}:')}))
   if farPairs or across:dynamic[str(d)]={'fixedOrIntermediateBody':farPairs,'oppositeMovingBody':across}
assert not dynamic,dynamic

movement={}
excluded=[k for k in mates if 'SidePin' in k]
for s in sides:
  still={k:v for k,v in A.items() if k not in excluded and k!=f'{s}:riser14720'}
  memo={}
  for i in range(97):
     d=24.-i*.25
     G={f'{s}:riser14720':A[f'{s}:riser14720']+[-s*d,0.,0.]}
     h=cross(G,still)
     if h:memo[str(d)]=h
  assert not memo,(s,memo)
  movement[f'{s}:riserBodySidePresentation']={'fromInsideAlongX24Mm':True,'samples':97,'unexpected':memo}
for k,n in mates.items():
  if 'SidePin' not in k and 'highStackPin' not in k:continue
  ax,norm=(0,-int(k.split(':')[0])) if 'SidePin' in k else (1,1)
  still={v:X for v,X in A.items() if v!=k}
  B=boxes(still)
  hits={}
  for i in range(97):
     d=24.-i*.25
     X=A[k]+np.eye(3)[ax]*d*norm; x=bbox(X)
     for name,T in still.items():
        if name in hits:continue
        if over(x,B[name]) and (w:=strike(X,T)):hits[name]={'remainingAlongInstallMm':d,'XYZmm':w}
  assert set(hits)<=set(n['receivers']) and len(hits)>0,(k,hits,n)
  movement[k]={'pressFitSamplingOnly':97,'debrisOrToolClearanceNotChecked':True,'nativeReceiverOnlyContacts':hits}

oldRow={}
for s in sides:
  R0=R(0 if s==1 else 180)
  L=xyz_frame('14720',R0@Qstand,np.array([32,96,48])@R0.T)
  hit=strike(L,A[f'{s}:ORTH:axleX:48'])
  assert hit,(s,hit)
  oldRow[str(s)]={'Z48RiserDipsIntoActualXAxle':hit,'selectedZ56PassesCombinedPath':True}

# Force chain to the actual moving output only. Neither bare guide has a
# mechanical working lock, so there is no claim of closing torque to frame
# under axial load or on power loss. Individual connectors keep rigid angular
# constraints because each lower/higher X-axis pair is spaced in Z by 8mm.
edges0={k:set() for k in A}
def link(a,b):
  edges0[a].add(b);edges0[b].add(a)
for k,v in mates.items():
  for b in v['receivers']:link(k,b)
for k,v in peg.items():link(k,v['receiver'])
for s in sides:
 for q in (16,24):
  for k in ('MHardFace','longBeam','UHardFace'):link(f'{s}:jaw:{q}',f'{s}:{k}')
def route(a,b,r=()):
  explored={a,*r};todo=[[a]]
  for h in todo:
     if h[-1]==b:return h
     for d in sorted(edges0[h[-1]]-explored):
        explored.add(d);todo.append(h+[d])
  return None
routes={}
for s in sides:
    B=f'{s}:ORTH:stageZ'
    v={}
    for t in ('M','U'):
       O=f'{s}:{t}HardFace'
       v[t]={str(z):route(O,B,(f'{s}:lowerSidePin:{120-z}',f'{s}:highSidePin:{120-z}')) for z in (56,64)}
       assert all(v[t].values())
       assert route(O,B,(f'{s}:highSidePin:56',f'{s}:highSidePin:64')) is None
    routes[str(s)]={'separatePowerOffNotProven':True,'eachUAndMContactToNativeZOutputViaEachUpperSide':v,
                   'bothUpperPinsRemovedBreakBothLayers':True,
                   'spacedAxesZmm':8.}

def cube_layer(y0,y1):
    pts=np.asarray([[x,y,z] for x in (-28.,28.) for y in (y0,y1) for z in (-28.,28.)])
    return np.asarray([pts[i] for q in [[0,1,3,2],[0,4,5,1],[0,2,6,4],[7,5,4,6],[7,3,1,5],[7,6,2,3]]
                       for i in [[q[0],q[1],q[2]],[q[0],q[2],q[3]]]])
# Same original contact faces, on the new transfer at nominal closed zero:
# signed initial contacts are evidence of direction and chain to the output,
# not axial restraint on the orthogonal output, nor load capability.
D1=44.+56./3.
M1=44.+112./3.
signedContacts={}
for sgn in (-1,1):
    levels={}
    for tier,y0,y1 in [('M',D1,M1),('U',M1,100.)]:
        layer=cube_layer(y0,y1)@R(sgn*.83).T
        hits=cross({tier+'-ideal':layer},{f'{s}:{tier}HardFace':A[f'{s}:{tier}HardFace'] for s in sides})
        assert len(hits)==2,(sgn,tier,hits)
        levels[tier]=hits
    signedContacts[str(sgn)]={'idealRelativeYawDeg':sgn*.83,'originalFacesBothSignsToSameNewOutput':levels}
rotorOriginal=[k for k,v in p['stockVerticalRotor33'].items() if k!='nativeMotor' and not k.startswith(('statorSill','ear:'))]
rotorOriginal.extend(['B:movingHub',*p['migrationAndZ'].keys(),*p['ZGuide'].keys()])
rotorOriginal=[k for k in rotorOriginal if (k not in p['migrationAndZ'] or k.startswith('Z'))]
rY=max(bbox(A[k])[1][1] for k in rotorOriginal)
lowY=min(bbox(A[k])[0][1] for k in new)
assert rY==60. and lowY==68.
from collections import Counter
summary={'status':'HOLD_TRUE_SIDE_ASSEMBLED_RISER_CONNECTS_BOTH_CLAMP_LEVELS_TO_ORTHOGONAL_MOVING_OUTPUT_NO_AXIS_LOCK_A',
 'frozen125andGuidePositionsSHA256':POSITION_SHA,'pinnedOrthogonalWitnessSHA256':'89afc6eb043cc07e6be88b42a2ad787ff93bddd4a92dc92a716185df14788cb9',
 'sourceCount125Plus28OrthMinus4NamedOldDirectPinsPlus44Riser':len(A)-1,
 'newRiserStockPartCounts':dict(sorted(Counter(v['partId'] for v in new.values()).items())),
 'originalDirectJawPinsOnlyRemovedForNewOverlay':originalLockPins,'newRiserPositions':new,
 'referenceLowAndHighEndpoints':loc,
 'realJointPorts':ports,'actualSnapShoulderOrPegWitnesses':retention,'retainedIntentionalSnapPairs':own_assemblies,
 'sameFinishedRiserBothSignedSidesForwardAndReverseAlongIdealOneOne':{'jointSamplesEachWay':41,'onlyNewCrossings':dynamic,'noProgrammedA':True},
 'unpoweredPhysicalSideInsertionCADSampling':movement,'riserLowerZNativeFirstCollisionNegativeControl':oldRow,
 'positiveTransferToZOutput_notIndependentMechanicalWorkingStops':routes,
 'signedWorkContactsRequireFutureTrueAxialLock':signedContacts,
 'newRiserVsOldEmptyMovingBVerticalAllYawMm':lowY-rY,
 'nominalIdealDTopToNewRiserLowerBoundMm':lowY-D1,
 'hold':'The tested original unpowered orthogonal output has two independent rails; no axial end lock or A synchronizer. Riser rigid geometry transmits both M/U force loci to the actual Z carriage only. Chapter does not prove torsional frame lock, real preload, elastic insertion, load capacity, a physical run, stock availability, changes to the old assembly, or remote publication.',
}
assert len(A)==194 and len(new)==44 # mesh count uses native motor split into two moving/fixed bodies
print(json.dumps(summary,indent=2))
