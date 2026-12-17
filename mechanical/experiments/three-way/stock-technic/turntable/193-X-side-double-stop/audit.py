#!/usr/bin/env python3
"""Stock 193: real horizontal root and dual-signed X-axle end capture only; direct Z analogue fails."""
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

POSITION_SHA='057a0becbc1ee3e55c01807521a768e3e873c66bf3ab5fb1a5321405e6c49bd8'
raw=Path(__file__).with_name('fixed-193-plus-zero-pins-and-trial-datums.json').read_bytes()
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
G={};shafts={};capRows={};mates={};bounds0={k:bbox(b) for k,b in A.items()}
for s in sides:
  Q=R(0 if s>0 else 180)
  def put(k,part,c,O=np.eye(3)):
    c=np.asarray(c)@Q.T;W=Q@O
    capRows[k]={'partId':part,'xyzMm':c.tolist(),'rotationMatrix':W.tolist()}
    G[k]=xyz_frame(part,W,c)
  zcap=f'{s}:cap14720'
  put(zcap,'14720',[104,96,56],V)
  for z in (40,72):
    spacer=f'{s}:capSpacer:{z}';pin=f'{s}:capAnchor:{z}'
    put(spacer,'18654',[96,88,z],V)
    put(pin,'6558',[96,88,z])
    mates[pin]=(f'{s}:fixedFrame',spacer,zcap)
  for z in (48,64):
    k=f'{s}:ORTH:axleX:{z}'
    shafts[k]=xyz_frame('55013',Q,p['previousReal55013TrialPoses'][k]['actualCentreXYZmm'])
assert len(shafts)==4 and len(G)==10
D={**A,**shafts,**G}
bounds={k:bbox(d) for k,d in D.items()}
identity={k:v for k,v in G.items() if ':capAnchor:' in k}
known={frozenset((k,m)) for k,ms in mates.items() for m in ms}

def overlap(ab,cd):
   a,b=ab;c,d=cd
   return np.maximum(a-d,c-b).max()<-1.e-7
def against(v,H,Hb=None):
    b=bbox(v)
    return {k:w for k,d in H.items() if overlap(b,Hb[k] if Hb is not None else bbox(d)) and (w:=strike(v,d))}
def between(U,V):
    return {k+'/'+n:w for k,t in U.items() for n,w in against(t,V).items()}
def own(U):
    o={}
    for a,b in itertools.combinations(U,2):
      if (w:=strike(U[a],U[b])):o[a+'/'+b]=w
    return o
def axis_rays(T,C,ax,lo=-1e8,hi=1e8):
    N=(T-np.asarray(C))[:,:,[ax]+[i for i in (0,1,2) if i!=ax]]
    ray=lambda coords:[[v for v in along_x(N,u,w) if lo<v<hi] for u,w in coords]
    return {'axisCoreHits':ray(((.081,.123),(-.127,.091),(.213,.371))),
            'actualRadius2p7Wall':ray(tuple((2.7*math.cos(t),2.7*math.sin(t)) for t in (.221,.81,1.65,2.27)))}
reports=between(G,{k:V for k,V in D.items() if k not in G})|own(G)
assert reports and all(frozenset(k.split('/')) in known for k in reports),reports
for k,v in shafts.items():
   assert not against(v,{n:T for n,T in D.items() if n!=k})
old_control={}
for s in sides:
    c=f'{s}:cap14720'
    old_control[str(s)]=against(G[c],{k:A[k] for k in shafts if k.startswith(f'{s}:')})
    assert len(old_control[str(s)])==2,old_control
ports={};shoulders={}
for k,C in identity.items():
    W0=np.asarray(capRows[k]['rotationMatrix']);c=np.asarray(capRows[k]['xyzMm'])
    M=(C-c)@W0; Rr=np.linalg.norm(M[:,:,1:],axis=2).max(1)
    for n in mates[k]:
        q=axis_rays(D[n],c,0,-11.95,11.95)
        assert not any(q['axisCoreHits']) and all(q['actualRadius2p7Wall']),(k,n,q)
        ports[k+'/'+n]=q
    aa={}
    for sgn in sides:
        Q=M[(Rr>2.42)&((sgn*M[:,:,0]).max(1)<-11.199999)]
        assert len(Q)==104
        capB=Q@W0.T+c+sgn*.01*W0[:,0]
        out=against(capB,{n:D[n] for n in mates[k]})
        assert len(out)==1,(k,sgn,out)
        aa[str(sgn)]={'nativeRimTriangles':len(Q),'signedAxisStepMm':sgn*.01,'mateWitness':out}
    shoulders[k]=aa

# Check the axial displacements on each still-supported rod. Shaft position
# is expressed outward-positive on its own machine side.
travel={}
for k,q in shafts.items():
    side=int(k.split(':')[0]);z=int(k.rsplit(':',1)[-1])
    col=f'{side}:cap14720';eye=f'{side}:ORTH:fx:88:{z}'
    p0={}
    domain={m:O for m,O in D.items() if m!=k}
    Db={m:bounds[m] for m in domain}
    for d0 in sides:
        for j in range(1,361):
           delta=d0*.025*j
           P1=q+[side*delta,0.,0.]
           bad=against(P1,domain,Db)
           if bad:
              prev=delta-d0*.025
              seat=([52,60],[84,92]) # existing two X eye sleeves
              # Only the narrow actual main shaft to the shoulder's inner
              # plane counts towards bearing engagement.
              long0,long1=29.+prev,92.+prev
              engage=[max(0.,min(h,long1)-max(l,long0)) for l,h in seat]
              p0[str(d0)]={'lastFreeAxisSampleMm':prev,'firstStrictAxisSampleMm':delta,
                          'existingBearingEngagedUsingNarrowCoreProjectionMm':engage,
                          'partsFirstStrict':bad}
              break
        else:raise AssertionError((k,d0))
        assert set(bad)=={eye if d0<0 else col},(k,d0,p0)
        assert min(p0[str(d0)]['existingBearingEngagedUsingNarrowCoreProjectionMm'])>=7.
    travel[k]=p0

# Put each X rod in both its last obstruction-free axial samples (+ neutral)
# before it sees the 1 mm stage path. Locks must already be at +Y8 as in the
# signed previous gate. Do not allow simultaneous translating during a seated lock.
def posed(d):
    P1={k:A[k]+[int(k.split(':')[0])*d,0.,int(k.split(':')[0])*d] for k in end}
    P1.update({k:A[k]+[int(k.split(':')[0])*d,0.,0.] for k in intermediates})
    P1.update({k:A[k]+[0.,8.,0.] for k in keys})
    return P1
running={}
for j in range(41):
    d=.025*j
    dyn=posed(d);dynB={k:bbox(v) for k,v in dyn.items()}
    h=between(G,dyn)
    for k in shafts:
       side=int(k.split(':')[0])
       for off in (travel[k]['-1']['lastFreeAxisSampleMm'],0.,travel[k]['1']['lastFreeAxisSampleMm']):
          q=shafts[k]+[side*off,0.,0.]
          if w:=against(q,dyn,dynB):h[f'{k}:{off}']=w
    if h:running[str(d)]=h
assert not running,running

# Pure geometry for a cap that can be unsnapped with ordinary access from
# outboard X. Do not treat disassembly as an energized action. Two spacers
# are deliberately loose after the clips are withdrawn, and explicitly
# accounted for; no friction or hidden keeper.
service={}
for s in sides:
    M=[f'{s}:capAnchor:{z}' for z in (40,72)]
    cap=f'{s}:cap14720'
    sp=[f'{s}:capSpacer:{z}' for z in (40,72)]
    for k in M:
       R0={n:D[n] for n in D if n!=k}
       Hb={n:bounds[n] for n in R0}
       hits={}
       for j in range(97):
          r=24.-.25*j
          q=D[k]+[s*r,0.,0.]
          for n,c in against(q,R0,Hb).items():
             if n not in hits:hits[n]={'remainingSideMM':r,'XYZmm':c}
       assert set(hits)==set(mates[k]),(k,hits)
       service[k]={'snapsNotFreeRigid':True,'sideInsertionAndReverseSamples':97,'namedContacts':hits}
    for k in [cap,*sp]:
       omitted=([*M,k] if k==cap else [*M,cap,k])
       R1={n:D[n] for n in D if n not in omitted}
       Hb={n:bounds[n] for n in R1}
       traces={}
       for h in range(97):
          r=.25*h
          W=D[k]+[s*r,0.,0.]
          if hits:=against(W,R1,Hb):traces[str(r)]=hits
       assert not traces,(k,traces)
       service[k]={'onlyAfterBothSidePinsRemoved':True,'reversibleOutboard24mmSamples':97,'nonmatingStrict':traces}

# The side cap must leave the extraction ray, not merely slide 24 mm
# farther out on that same ray. Digitally lift after lateral removal,
# then prove full outward stock shaft extraction. No energized removal.
serviceFinal={}
for s in sides:
    cap=f'{s}:cap14720'
    remove0=(cap,f'{s}:capAnchor:40',f'{s}:capAnchor:72',f'{s}:capSpacer:40',f'{s}:capSpacer:72')
    remaining={k:v for k,v in D.items() if k not in remove0}
    rb={k:bbox(v) for k,v in remaining.items()}
    lifted={}
    for j in range(65):
       y=.25*j
       C=G[cap]+[s*24.,y,0.]
       if q:=against(C,remaining,rb):lifted[str(y)]=q
    assert not lifted,(s,lifted)
    futureCap=G[cap]+[s*24.,16.,0.]
    parkedear={}
    for z in (48,64):
        k=f'{s}:ORTH:axleX:{z}'; H=shafts[k]
        graph={**{n:V for n,V in remaining.items() if n!=k},'capNowLiftedAboveExit':futureCap}
        a,b=bbox(H);c,d=bbox(H+[s*124.,0.,0.]); area=(np.minimum(a,c),np.maximum(b,d))
        gb={n:bbox(V) for n,V in graph.items() if overlap(area,bbox(V))}
        working={n:graph[n] for n in gb}
        hit={}
        for j in range(249):
            t=.5*j
            if w:=against(H+[s*t,0.,0.],working,gb):hit[str(t)]=w
        assert not hit,(s,z,hit)
        gap=bbox(futureCap)[0][1]-bbox(H)[1][1]
        assert gap>1.19
        parkedear[str(z)]={'actualCapLowerToShaftTopClearGapMm':gap,
              'fullyOffAllFiniteBearingBodiesAtMm':124.,
              'numberOfStrictVertexSamples':249,'hardCrossing':hit}
    serviceFinal[str(s)]={'atX24ThenLiftY16RealCapSamples':65,'unknownCrossings':lifted,
                         'afterBothSidePinsAndSpacersRemovedAndCapOutOfAxisRay':parkedear}
Zcounter={}
# Z-axis caps would have to track X-intermediate motion. Do not borrow the
# fixed 64179 X side root or put an axial stop onto the moving Z output.
for s in sides:
    H=A[f'{s}:ORTH:stageX']
    lo,hi=bbox(H)
    expected=(abs(lo[0]-hi[0]),32.)
    assert abs(expected[0]-23.2)<1.e-8 and expected[1]>expected[0]
    probe={}
    for x in (56,64,80,88):
       q=axis_rays(H,[s*x,96,s*72],2)
       if x in (56,88):
          assert not any(q['axisCoreHits']) and not any(q['actualRadius2p7Wall']),q
          proof='ray misses all material (outside intermediate face), not a bearing'
       else:
          assert all(q['axisCoreHits']),q
          proof='true native material interrupts all three axial core rays, not a Z bore'
       probe[str(x)]={'rays':q,'proof':proof}
    Zcounter[str(s)]={'notTheFixedXWall':True,'orthogonalIntermediateWorldBoundsMm':boxjson(H),
           'alternativeSameCapWidthVsCenterSeparationMm':expected,
           'outwardDirectZAnalogueRootChoices':probe,
           'originalZGuideBearingsWereNotChanged':True,
           'notAnExhaustiveSearchOfNewHigherBridge':True}
summary={'status':'HOLD_X_FOUR_REAL_BILATERAL_END_CAPTURES_Z_SEPARATE_MOVING_ROOT_REJECTED',
 'frozen193ZeroPreviousProofSHA256':'47d8720df049ff376b4089258038fa6d13f966f083220e71dfc4ffc4b920d6d9',
 'positionSourceSHA':POSITION_SHA,
 'original193UnchangedAnnotation':'Overlay only; four zero pins separate. Replacing four X axles need-be actual 55013—not the frozen original 3708.',
 'overlayClosedCountIncludingFourZeroPinsAndTenSideAnchoredPieces':len(D)-1,
 'additionalTwoSideCapsOnlyParts':{'14720':2,'18654':4,'6558':4},
 'candidateOneForOneAxleSubstitutionsOnlyForX':{'original3708':4,'stock55013':4},
 'onlyReusesTwoGenuineOriginalXRootsEachSideAndNoOriginalYHole':capRows,
 'originalUnshortenedXAxlesWouldStrikeRealCap':old_control,
 'knownStaticTrueFitPairs':reports,'axialRootsCircleWitnesses':ports,
 'fourCapFastenersBothPositiveSnapShoulders':shoulders,'bothSignedAxialStopsAndBearingOverlap':travel,
 'nominalClipUp8AndFullCombinedOpenReverseTests':{'eachWaySamples':41,'threeAxisLashSampleCasesPerXAxleAndPhase':True,'strictUnintended':running},
 'serviceOrderWithExistingTechnologyOnly':service,
 'actualLiftingCapAboveRailAndUncagedWholeAxleRemoval':serviceFinal,'ZCannotCopyNewCapOntoActualMovingXBody':Zcounter,
 'limits':'No full axis cage or A link. Four X axles now have real bilateral geometric stops after 55013 substitution; slack is not a precision datum, and the Z anti-drop line is not physically closed. No real tools/motor/purchase/test or remote modification.'}
assert len(D)==208
print(json.dumps(summary,indent=2))
