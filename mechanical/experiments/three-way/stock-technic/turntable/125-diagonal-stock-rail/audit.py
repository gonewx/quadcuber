#!/usr/bin/env python3
"""Stock 125 upper jaws: one genuine diagonal dual-axis guide and its independent interface failures."""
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

# A movable bare 15100 eye rides each 3708 shaft. 39793 is the one attempted
# direct bridge to two existing 32278 Y holes. No A or endpoint lock assumed.
LO=np.array([[0.,0.,-1.],[-1.,0.,0.],[0.,1.,0.]])
Q=R(-45)@R(-90)@LO
T=R(-45)
AX=T[:,0]
P=np.array([-1.,0.,1.])/math.sqrt(2.)
assert abs(np.linalg.det(Q)-1.)<1e-8 and abs(AX@P)<1e-8
trueEyes={}
fitKinds={'15100':o('15100'),'3708':o('3708'),'39793':o('39793'),'2780':o('2780')}
bridgeTest={}
fixedTest={}
partPos={}
insertion={}
isolated={}
freeEnd={}
offsetProbe={}
holes={}
for side in sides:
   reflection=R(0 if side>0 else 180) # mirrored whole orientation via proper rotation
   g=lambda v:np.asarray(v)@reflection.T
   S=lambda n,C,M0:xyz_frame(n,reflection@M0,g(C))
   seq=[]
   frame=X[f'{side}:fixedFrame']
   # candidate Y sockets screened on both original side frames in the 8 mm
   # physical hole lattice; true rim and a clear core required separately.
   grid={}
   for u,z in itertools.product(range(56,89,8),range(32,81,8)):
      center=g([u,88.,z])
      F=(frame-center)[:,:,[1,0,2]]
      core=[along_x(F,x,y).tolist() for x,y in ((.081,.123),(-.127,.091),(.213,.371))]
      rad=[along_x(F,2.7*math.cos(a),2.7*math.sin(a)).tolist() for a in (.22,.81,1.65,2.27)]
      # Discard open space devoid of an annulus.
      if not any(core) and all(rad):
         grid[(u,z)]={'worldYCore':core,'trueRadialYWall':rad}
   assert len(grid)==8,grid
   for a,b in itertools.combinations(grid,2):
       if b[0]-a[0]>0 and b[0]-a[0]==b[1]-a[1]:seq.append([a,b])
   assert seq==[[(56,32),(88,64)],[(56,48),(88,80)]],seq
   holes[str(side)]={'positiveWorld45AxisCandidatesLocal':seq,
                          'allEightTrueYRootGrid':{str(k):v for k,v in grid.items()}}
   pairs={};movingEyes={};rods={}
   for i in (0,1):
     rods[i]=S('3708',[72.,96.,48.+16*i],T)
     movingEyes[i]=S('15100',[48.,96.,24.+16*i],Q)
     for j in (0,1):
        k=f'{side}:fixedEye:{i}:{j}'
        C=[56.+32*j,96.,32.+16*i+32*j]
        A=S('15100',C,Q)
        pairs[(i,j)]=A
        partPos[k]={'part':'15100','xyzMm':g(C).round(7).tolist(),'rotation':(reflection@Q).round(7).tolist()}
        H=(A-g(C))@(reflection@T)
        track=[along_x(H,y,z).tolist() for y,z in ((.081,.123),(-.127,.091),(.213,.371))]
        rim=[along_x(H,2.7*math.cos(t),2.7*math.sin(t)).tolist() for t in (.22,.81,1.65,2.27)]
        def crop(L):
          return [[w for w in h if -3.95<w<3.95] for h in L]
        # The returned axial mesh bounds are beyond the rim; a true airway
        # plus actual rounded annulus distinguishes this from a virtual slot.
        # Some wall probes hit exactly at the axial eye end faces, at +/-4.
        assert not any(crop(track))
        trueEyes[k]={'coreOnDiagonalAxis':crop(track),'outerR2p7RayNativeCrossings':rim}
        vertex=outer[f'{side}:fixedFrame']
        forbidden={}
        for n,V in X.items():
            if n in pins:continue # the 4 original direct jaw screws are off only for this hypothetical mounting
            if w:=strike(A,V):
                forbidden[n]=w
        if (i,j)==(1,1):
            assert set(forbidden)=={f'{side}:fixedFrame',f'{side}:topPin:88'},forbidden
        else:
            assert set(forbidden)=={f'{side}:fixedFrame'},forbidden
        fixedTest[k]=forbidden
        shift={}
        for h in range(97):
            d=24.-h*.25
            B=A+[0.,d,0.]
            b0=bbox(B)
            for n,V in X.items():
                if n in pins or n in shift:continue
                if overlap(b0,outer[n]) and (w:=strike(B,V)):shift[n]={'remainingPlusYMm':d,'XYZmm':w}
        assert set(shift)==set(forbidden),(k,shift,forbidden)
        insertion[k]=shift
   assert all(not strike(A,B) for A in rods.values() for B in pairs.values())
   baseAddon={f'fx{i}/{j}':A for (i,j),A in pairs.items()}
   baseAddon.update({f'shaft{i}':a for i,a in rods.items()})
   r1={str(i):{'BorePosXYZmm':g([48.,96.,24.+16*i]).round(7).tolist(),
                'rodBoundsXYZmm':boxjson(rods[i])} for i in (0,1)}
   errors={}
   for j in range(41):
      d=.025*j
      for i,A in movingEyes.items():
         V=A+g([d,0.,d])
         for k,B in baseAddon.items():
             if w:=strike(V,B):errors[str((d,i,k))]=w
   assert not errors,errors
   isolated[str(side)]={'trueBareWithoutAttachedJaw':r1,'shortRunEqualSignedXZComponentsMm':[0.,1.],
       'outputMagnitudeMm':math.sqrt(2.),'reportedSamples':41,'unrelatedMeshIntersections':errors,
       'retentionByFrictionNotAssumed':True}
   for i in (0,1):
      ax=rods[i]
      supports={k:V for k,V in baseAddon.items() if not k.startswith('shaft')}
      supports.update({f'mobile{i}':movingEyes[i]})
      ss={}
      for sgn in sides:
         dic={}
         for j in range(249):
            offset=.5*j*sgn
            Rr=ax+g(AX*offset)
            for k,B in supports.items():
                if (w:=strike(Rr,B)) and k not in dic:dic[k]=(offset,w)
         assert not dic,dic
         fin=ax+g(AX*124*sgn)
         assert all(not overlap(bbox(fin),bbox(v)) for v in supports.values())
         ss[str(sgn)]={'fullyBeyondFiniteSupportsAtSignedMm':124*sgn,
                'meshSampleCount':249,'hardCrossings':dic}
      freeEnd[f'{side}:{i}']=ss
      sx={}
      for label,direction in [('Y',[0.,1.,0.]),('crossDiag',g(P))]:
         for sign in (-1,1):
             for q in range(1,41):
                 mm=sign*.025*q
                 B=movingEyes[i]+np.array(direction)*mm
                 if w:=strike(ax,B):
                    sx[str((label,sign))]=(mm,w);break
      assert len(sx)==4,sx
      offsetProbe[f'{side}:{i}']=sx
   for x in (40,48,56):
      C=[float(x),88.,32.]
      G=S('39793',C,np.eye(3))
      clash={}
      for n,V in X.items():
          if n in pins:continue
          if w:=strike(G,V):clash[n]=w
      if x==40:assert set(clash)=={f'{side}:UHardFace'},clash
      else:assert set(clash)=={f'{side}:fixedFrame'},clash
      # Cross-shaped 39793 is a real two-pin lower attachment in this pose,
      # but true coincident sockets do not mitigate its unrelated hard clash.
      joins={}
      for u in (x-8,x):
         Cn=g([u,84.,32.])
         result={}
         for n,V in [('block39793',G),(f'{side}:longBeam',X[f'{side}:longBeam'])]:
            Gh=(V-Cn)[:,:,[1,0,2]]
            core=[along_x(Gh,b,c).tolist() for b,c in ((.081,.123),(-.127,.091),(.213,.371))]
            ring=[along_x(Gh,2.7*math.cos(t),2.7*math.sin(t)).tolist() for t in (.221,.81,1.65,2.27)]
            assert not any(core) and all(ring),(x,u,n,core,ring)
            result[n]={'airAtY':core,'YAnnulus':ring}
         joins[str(u)]=result
      bridgeTest[str((side,x))]={'originalTwoAttachmentYAxisProof':joins,
           'independentInitialForeignCollisions':clash,
           'sideEyeCenterErrorNormalToDesiredRailMm':(x-48)/math.sqrt(2.),
           'matchesBothDiagonalMobileAxesOnlyAtX48':x==48,'centerXYZmm':g(C).round(7).tolist()}

for k,H in trueEyes.items():
    assert all(H['outerR2p7RayNativeCrossings']),(k,H)
summary={'status':'HOLD_STOCK_DIAGONAL_BARE_SLIDE_ONLY_NATIVE_CANNOT_MOUNT_ON_TRUE_ROOT_AND_NO_ANTI_EXIT',
 'unmodifiedBase125SHA256':POSITION_SHA,
 'known125PreviousWitnessSHA256':'57f22a8a2063dadec227380a77c8c2e8b06b86440921c161aafda277255963f2',
 'priorAInterfaceProofSHA256':'b6ce32495a2692105ae47dd1e4abdfd85e2aae641242f9670b820ec3ef6cae78',
 'twoTrueYrootsForEachGuideInThisFrameOnly':holes,
 'fourNewStationaryEyesEachSidePoses':partPos,'genuineEyeDiagonalBores':trueEyes,
 'mountedFixedBearingActualIntersections':fixedTest,'fixedEyeSnapAndOccupiedRootFromAbove':insertion,
 'oneBareTrackAssemblyInEitherSideGeometricStroke':isolated,
 'twoShaftFreeAxialLossCounterexamples':freeEnd,
 'bothSignsNativeTransverseConstraintSample':offsetProbe,
 'majorIndependentDirectMobileBridgeInterferenceAndSocketAxes':bridgeTest,
 'forceDirectionGate':{'openAxisRightUnit':AX.tolist(),
     'rotorUpperLoadXOrZNormalSignedComponentMagnitude':1./math.sqrt(2.),
     'axialHoldCannotBeInferredFromTransverseSeparation':True,
     'closedLinearStops_OneEachDirectionNotDesigned':True,'priorActualOpposedTorquesRetainedOnlyInUnchanged125':True},
 'AIntegration':'No installed A or closed common link. There is no valid loaded journal mount, no valid direct moving two-point interface, and no independent mechanical lock in either signed direction. Replacing an occupied through pin by a floating eye would change the actual load path, so not done.',
 'scopeAndNoLiveOperations':'Geometric diagnostic only. No B move request, physical assembly, final integration, assets redistribution, or remote',
}
print(json.dumps(summary,indent=2))
