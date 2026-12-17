#!/usr/bin/env python3
"""Stock 95658: one rear port migration, one seated Z hard-stop candidate."""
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

POSITION_SHA='119da4580f0cc620678709d2c5e01c85f7d55ec1a6760fc1a9f90a2434ea08b7'
raw=Path(__file__).with_name('fixed-58-and-33.json').read_bytes()
if hashlib.sha256(raw).hexdigest()!=POSITION_SHA:raise ValueError('incorrect 58/33 frozen positions')
dat=json.loads(raw)
B0=dat['upperAndBed58']; M0=dat['stockVerticalRotor33']
assert len(B0)==58 and len(M0)==33
M={**M0};m=M.pop('nativeMotor')
M['fixedMotorCase']={**m,'partId':'99550c01'}
M['movingMotorHub']={**m,'partId':'99617c01'}
bg={**B0,**M}
X={k:xyz_frame(v['partId'],np.asarray(v['rotationMatrix']),v['xyzMm']) for k,v in bg.items()}
Rg=lambda a:rot('y',a)
Y=rot('z',90); Z=rot('x',-90)
allFixed=[k for k in M if k=='fixedMotorCase' or k=='statorSill' or k.startswith('ear:')]
actualRotor=[k for k in M if k not in allFixed]
def spec(case):
 new={}; mesh={}; receivers={}
 def put(k,n,p,Q=np.eye(3),at=()):
    new[k]={'partId':n,'xyzMm':np.asarray(p,float).tolist(),'rotationMatrix':np.asarray(Q).round(8).tolist()}
    mesh[k]=xyz_frame(n,Q,p)
    if at:receivers[k]=at
 if case=='direct':
    zz=(-8,8); colX=-24
    put('sillNeck','32523',[-24,0,0])
 else:
    zz=(-24,-16) if case=='baseline' else (-32,-24); colX=-16
 for z in zz:
    neck='sillNeck'
    if case!='direct':
       neck=f'rearSillNeck:{z}'
       put(neck,'32523',[-24,0,z],Rg(90))
    put(f'bridgeColumn:{z}','64179',[colX,-32,z],Z)
    if case=='direct':
       put(f'upperPin:{z}','6558',[-24,0,z],Y,(f'bridgeColumn:{z}',neck,'statorSill'))
    else:
       put(f'columnHeadPin:{z}','2780',[colX,-4,z],Y,(f'bridgeColumn:{z}',neck))
       put(f'upperPin:{z}','2780',[-24,4,z],Y,(neck,'statorSill'))
    target=f'bedCross:{z}'
    if case!='direct':
       target=f'addBedCross:{z}'
       put(target,'40490',[-40,-64,z],Rg(90))
       for i in (40,56):
          put(f'sideBedPin:{i}:{z}','2780',[-i,-60,z],Y,(target,f'-1:bedLong:{i}'))
    put(f'lowerPin:{z}','2780',[colX,-60,z],Y,(target,f'bridgeColumn:{z}'))
 return new,mesh,receivers


# Original rear and revised rear share −24; no base part moves. Keep the old
# loaded branch separate. It is reproduced as the negative clearance control.
BaseAdd,baseAdded,baseJoins=spec('baseline')
B,nb,joins=spec('rear')
assert len(B)==len(BaseAdd)==16
assert {k:v for k,v in B.items() if k not in BaseAdd} == {k:v for k,v in B.items() if k.endswith(':-32')}
assert {k for k in BaseAdd if k not in B}=={k for k in BaseAdd if k.endswith(':-16')}
N={}; nr={}; zn={}
def zput(k,n,p,Q=np.eye(3),at=()):
    N[k]={'partId':n,'xyzMm':np.asarray(p,float).tolist(),'rotationMatrix':np.asarray(Q).round(8).tolist()}
    nr[k]=xyz_frame(n,Q,p)
    if at:zn[k]=at
for x in (-32,32):
    zput(f'Zarm:{x}','32525',[x,56.,0.])
    for z in (-16,16):
        zput(f'ZarmPin:{x}:{z}','2780',[x,52.,z],Y,(f'hi-side:{x}.0',f'Zarm:{x}'))
for z in (-32,32):
    zput(f'Zcap:{z}','40490',[0.,48.,z],Rg(90))
    for x in (-32,32):
        zput(f'ZcapPin:{x}:{z}','2780',[x,52.,z],Y,(f'Zcap:{z}',f'Zarm:{x}'))
assert len(N)==12
full={**X,**nb,**nr}; ps={**bg,**B,**N}
assert len(B0)+len(M0)+len(B)+len(N)==119 and len(full)==120
explicit={**joins,**zn}
pairWhitelist={frozenset((a,b)) for a,ls in explicit.items() for b in ls}
nominalKnown={};nominalForeign={}
for k,j in itertools.combinations(full,2):
    if k not in B and j not in B and k not in N and j not in N:continue
    if w:=strike(full[k],full[j]):
       (nominalKnown if frozenset((k,j)) in pairWhitelist else nominalForeign)[k+'/'+j]=w
assert not nominalForeign,nominalForeign
air={}; rims={}; bearing={}
testGraph={**joins,**zn,'ear:16.0':('fixedMotorCase','statorSill'),'ear:32.0':('fixedMotorCase','statorSill')}
near=((.081,.123),(-.127,.091),(.213,.371)); radial=(.221,.81,1.65,2.27)
for k,names in testGraph.items():
 q=ps[k]; C=np.asarray(q['xyzMm']);Q=np.asarray(q['rotationMatrix'])
 A=(full[k]-C)@Q;r=np.linalg.norm(A[:,:,1:],axis=2).max(1)
 a0=A[:,:,0].min()+.05;a1=A[:,:,0].max()-.05
 for name in names:
    H=(full[name]-C)@Q
    def ray(y,z):return [float(w) for w in along_x(H,y,z) if a0<w<a1]
    core=[ray(*t) for t in near];wall=[ray(2.7*math.cos(t),2.7*math.sin(t)) for t in radial]
    assert not any(core) and all(wall),(k,name)
    air[k+'/'+name]={'stockBoreYDirectionCore':core,'radialWallR2p7':wall}
    bearing[k+'/'+name]={f'{ax}:{delta}':strike(full[k]+np.eye(3)[ax]*delta,full[name])
                             for ax in (0,2) for delta in (-.05,.05)}
    assert all(bearing[k+'/'+name].values()),(k,name)
 for sign in (-1,1):
   w=A[(r>2.42)&((sign*A[:,:,0]).max(1)<-7.199999)]
   # Assign receivers in male-local X order. All these pins have actual axis +Y.
   name=names[0 if sign==1 else -1]
   hit=strike(w@Q.T+C+np.array([0,sign*.01,0]),full[name])
   assert len(w)==104 and hit,(k,name)
   rims[k+':'+str(sign)]={'part':name,'signedTranslationMm':sign*.01,'nativeShoulderTriangles':len(w),'xyzMm':hit}
assert len(air)==40 and len(rims)==40

# Combined graph: never introduce artificial ground. The two new stock bridge
# pin rows reach the original left long rails through actual bottom cross-members.
# Bring in only the already verified 58-bed connections, not any old rejected
# fixed dock. Check the exact local source coordinate matches on all links used.
oldEdges={}
for s in (-1,1):
  K=lambda a:f'{s}:{a}'
  for j in (56,88):
    oldEdges[K(f'topPin:{j}')]=(K(f'post:{j}:48'),K('crossTie:80'),K('fixedFrame'))
    oldEdges[K(f'midPin:{j}')]=(K(f'post:{j}:-16'),K('crossTie:16'),K(f'post:{j}:48'))
  oldEdges[K('footPin:56')]=(K('bedLong:56'),K('crossTie:-48'),K('post:56:-16'))
  oldEdges[K('footPin:88')]=(K('crossTie:-48'),K('post:88:-16'))
  oldEdges[K('footPin:40')]=(K('bedLong:40'),K('crossTie:-48'))
  for x in (40,56):
   for z in (-8,8):oldEdges[K(f'bedPin:{x}:{z}')]=(f'bedCross:{s*z}',K(f'bedLong:{x}'))
  oldEdges[K('fixed:56')]=(K('longBeam'),K('fixedFrame'))
  oldEdges[K('fixed:88')]=(K('longBeam'),K('fixedFrame'))
  for i in (16,24):oldEdges[K(f'jaw:{i}')]=(K('MHardFace'),K('longBeam'),K('UHardFace'))
graph={k:set() for k in full}
for k,ns in {**oldEdges,**testGraph}.items():
 for n in ns:
   graph[k].add(n);graph[n].add(k)
def route(a,b,remove=()):
 reached={a,*remove};todo=[[a]]
 for h in todo:
    if h[-1]==b:return h
    for x in sorted(graph[h[-1]]-reached):reached.add(x);todo.append(h+[x])
 return None
physicalGraph={str(s):{tier:route('fixedMotorCase',f'{s}:{tier}HardFace') for tier in ('M','U')} for s in (-1,1)}
assert all(all(j.values()) for j in physicalGraph.values())
withoutRearPins={str(z):{
    'eachUpperFixtureStillHasGraphPathNotLoadQualification':{
       str(s):route('fixedMotorCase',f'{s}:MHardFace',(f'upperPin:{z}',)) for s in (-1,1)}}
             for z in (-32,-24)}
assert all(all(v['eachUpperFixtureStillHasGraphPathNotLoadQualification'].values()) for v in withoutRearPins.values())
assert route('fixedMotorCase','1:MHardFace',('upperPin:-32','upperPin:-24')) is None

def minR(A):
 lo,hi=np.asarray(bbox(A))[:,[0,2]]
 return float(np.linalg.norm(np.maximum(0,np.maximum(lo,-hi))))
def maxR(A):return float(np.linalg.norm(A[:,:,[0,2]],axis=2).max())
def maxY(A):return float(A[:,:,1].max())
def minY(A):return float(A[:,:,1].min())
# Analytic stationary annulus separation through all B yaw angles. We exclude
# the unchanged original motor/sill/hub bearings from the new-clearance claim.
fixedAdditional={**{k:X[k] for k in B0},**nb}
def rotor_clear(additional):
 mm=[]
 for k in actualRotor:
    v=X[k];r=maxR(v);l,h=minY(v),maxY(v)
    for name,B0 in additional.items():
       R=minR(B0);z=max(minY(B0)-h,l-maxY(B0))
       sep=z>=-1.e-7 or R>r
       if not sep:raise RuntimeError('unproved all-angle separation: '+k+'/'+name)
       g=math.hypot(max(0,z),max(0,R-r))
       mm.append((g,k,name,z,R-r))
 w=min(mm)
 return {'pairCount':len(mm),'minConservativeGapMm':round(w[0],8),'nearestNamedPair':list(w[1:3]),
     'nearestYAndRadialSeparationsMm':list(w[3:]),'anglesCoveredByInvarianceDeg':[-180.,180.]}
oldRotor=rotor_clear({**{k:X[k] for k in B0},**baseAdded})
rotor=rotor_clear(fixedAdditional)
X.update(nr)
actualRotor.extend(nr)
rotorZ=rotor_clear(fixedAdditional)
assert oldRotor['minConservativeGapMm']<.4 and rotorZ['minConservativeGapMm']>=2.,(oldRotor,rotorZ)
# Bound ideal D cylinder against all upper-frame and added interface (no tray
# collisions counted by design, as the nominal bottom layer is seated on it).
D0,D1,R6=44.,44.+56/3.,28*math.sqrt(2)
dProof={}
for k,A in fixedAdditional.items():
 if maxY(A)<=D0 or minY(A)>=D1:continue
 assert minR(A)>R6
 dProof[k]={'radialGapMm':round(minR(A)-R6,8),'YminMaxMm':[minY(A),maxY(A)]}
assert len(dProof)==4



# Either old low cross still gives left–right graph connectivity by itself.
crossNodes=('bedCross:-8','bedCross:8')
crossRoutes={kept:{t:route('fixedMotorCase',f'1:{t}HardFace',
                  tuple(x for x in crossNodes if x!=kept)) for t in ('M','U')} for kept in crossNodes}
assert all(all(x.values()) for x in crossRoutes.values())
assert all(route('fixedMotorCase',f'-1:{t}HardFace',crossNodes) for t in ('M','U'))
assert not any(route('fixedMotorCase',f'1:{t}HardFace',crossNodes) for t in ('M','U'))

case=X['fixedMotorCase']
hullZ=float(bbox(case)[0][2])
rearStationaryDistance={
    'oldMinus16CaseToColumnMm':hullZ-float(bbox(baseAdded['bridgeColumn:-16'])[1][2]),
    'newCaseToRearInterfaceMm':hullZ-max(float(bbox(v)[1][2]) for v in nb.values()),
    'newCaseToNearestColumnMm':hullZ-float(bbox(nb['bridgeColumn:-24'])[1][2])}
sensitivity={}
for q in (-8.4,-8.399,-2.,-.4,0.,.4,2.):
    sensitivity[str(q)]={k:w for k,V in nb.items() if (w:=strike(case+[0.,0.,q],V)) is not None}
assert sensitivity['-8.4'] and not sensitivity['-8.399']
assert all(not sensitivity[str(d)] for d in (-2.,-.4,0.,.4,2.))

# The original hub/case mating is unchanged and is not claimed to be disjoint.
newZVsOriginalStator={}
for k,A in nr.items():
    newZVsOriginalStator[k]={b:round(minY(A)-maxY(X[b]),8) for b in allFixed}
assert min(g for d in newZVsOriginalStator.values() for g in d.values())>0.

def box(w,x0=0.,z0=0.,y0=44.,y1=100.):
    v=np.asarray([[x+x0,y,z+z0] for x in (-w/2.,w/2.) for y in (y0,y1) for z in (-w/2.,w/2.)])
    return np.asarray([v[i] for p in [[0,1,3,2],[0,4,5,1],[0,2,6,4],[7,5,4,6],[7,3,1,5],[7,6,2,3]] for i in [[p[0],p[1],p[2]],[p[0],p[2],p[3]]]])

Dseam=44.+56./3.
Yguard=max(maxY(v) for v in nr.values())
assert abs(Yguard-60.)<1e-8 and min(minY(v) for v in nr.values())==44.
def walls_for(q):return {k:w for k in ['hi-side:-32.0','hi-side:32.0',*nr] if (w:=strike(q,X[k])) is not None}
def lowest_layer(w=56.,sign=1.,dz=0.,theta=0.,dx=0.):
    return box(w,y1=Dseam)@Rg(theta).T+[dx,0.,sign*dz]

capRealWall={}
nominalSigned={}
for sign in (-1,1):
    k=f'Zcap:{32*sign}'
    cap=nr[k]
    capRealWall[str(sign)]={'axisOfReaction':'Z','actualSidePlaneZMm':float(bbox(cap)[0 if sign>0 else 1][2]),
      'XYZProbeRaysNormalToWall':[{'x':x,'y':y,'planesMm':along_x(cap[:,:,[2,0,1]],x,y).tolist()}
         for x,y in ((4.03,47.03),(-4.11,48.37),(11.83,47.51))]}
    assert all(any(abs(z-28.4*sign)<1.e-6 for z in row['planesMm'])
               for row in capRealWall[str(sign)]['XYZProbeRaysNormalToWall'])
    snippets={str(d):walls_for(lowest_layer(sign=sign,dz=d)) for d in (0.,.39,.4,.41,.5)}
    assert not snippets['0.39'] and not snippets['0.4'] and set(snippets['0.41'])=={k} and set(snippets['0.5'])=={k}
    baselineFreedom={str(d):{n:w for n in ['hi-side:-32.0','hi-side:32.0']
                            if (w:=strike(lowest_layer(sign=sign,dz=d),X[n]))} for d in (.41,20.)}
    assert not any(baselineFreedom.values())
    nominalSigned[str(sign)]={'seated56Y44ExpectedZFaceMm':28.4*sign,
                               'sameCADFirstTestedRealZCrossingsMm':snippets,
                               'without12NewRootsOld33SignedZControlMm':baselineFreedom}
# Existing rotor graph edges are from the original 33 frozen topology, not
# another external floor or a coupling. New eight pins were probed above.
rotorGraph={**zn}
for x,z in itertools.product((-32.,32.),(-8.,8.)):
    rotorGraph[f'side-column:{x}:{z}']=(f'hi-side:{x}',f'lo-side:{x}',f'floor-cross:{z}')
for x,z in itertools.product((-16.,16.),(-8.,8.)):
    rotorGraph[f'floor-root-pin:{x}:{z}']=(f'floor-cross:{z}','topFrame')
for z in (-24.,24.):
    for x in (-16.,16.):rotorGraph[f'frame:{x}:{z}']=(f'cross:{z}','topFrame')
    rotorGraph[f'mid:{z}']=(f'cross:{z}','rotBeam')
for z in (-8.,8.):
    rotorGraph[f'long:{z}']=('rotBeam','input','movingMotorHub')
for x in (-8.,8.):
    rotorGraph[f'short:{x}']=('input','movingMotorHub')
for k,ns in rotorGraph.items():
    for j in ns:graph[k].add(j);graph[j].add(k)
capLoadGraph={}
for z in (-32,32):
    capLoadGraph[str(z)]={
       'toOriginalNativeRotorViaEitherRail':{str(x):route(f'Zcap:{z}','movingMotorHub',(f'ZcapPin:{-x}:{z}',))
                              for x in (-32,32)},
       'disconnectWhenBothPresentPinsRemoved':route(f'Zcap:{z}','movingMotorHub',
                                        (f'ZcapPin:-32:{z}',f'ZcapPin:32:{z}')) is None}
assert all(all(o['toOriginalNativeRotorViaEitherRail'].values()) and o['disconnectWhenBothPresentPinsRemoved']
           for o in capLoadGraph.values())

directionCases=[]
for w,dx,dz,a in [(56.,0.,0.,0.),(56.,0.,0.,.82),(56.,0.,0.,.83),
                  (56.,.2,.2,.40),(56.,.2,.2,.42),(56.,-.2,-.2,-.42),
                  (56.,.5,0.,0.),(56.2,.2,.2,.21),(56.8,0.,0.,.1)]:
    theta=math.radians(a)
    m=w*.5*(abs(math.cos(theta))+abs(math.sin(theta)))
    boundary=[round(28.4-m-abs(v),8) for v in (dx,dz)]
    q=walls_for(lowest_layer(w,dz=dz,theta=a,dx=dx))
    assert bool(q)==(min(boundary)<-1.e-7),(w,dx,dz,a,boundary,q)
    directionCases.append({'w_dx_dz_yaw':(w,dx,dz,a),'mathMarginXZMm':boundary,'nativeStrictPairs':q})
# Independent escape of the local cup if vertical restraint is lost. Fixed
# upper bodies are deliberately not claimed openable or checked here.
escape={}
for sign in (-1,1):
    q_list=[(j*.25,sign*.4) for j in range(34)]
    q_list.extend((8.25,sign*(.4+.25*j)) for j in range(1,321))
    esc={}
    for dy,z in q_list:
       if w:=walls_for(box(56.,z0=z)+[0,dy,0]):esc[str((dy,z))]=w
    assert not esc,esc
    escape[str(sign)]={'localUnrestrainedRiseMm':8.25,'thenAdditionalSignedZMm':sign*80.,
                       'samples':len(q_list),'strictWallWitnesses':esc}

def scan(first,second,shifts,skip=()):
    A={k:bbox(v) for k,v in first.items()}; H={k:bbox(v) for k,v in second.items()}
    result={}
    for dy,S in shifts:
      for a,A0 in first.items():
        lo,hi=A[a]
        for b,B1 in second.items():
            k=a+'/'+b
            if k in result:continue
            b0,b1=H[b]
            if np.maximum(lo+S-b1,b0-hi-S).max()>=-1.e-7:continue
            if w:=strike(A0+S,B1):result[k]={'remainingMm':dy,'XYZmm':w,'knownElasticSnapOnly':frozenset((a,b)) in skip}
    return result
capAssembly=scan(nr,{k:X[k] for k in M},[(16-.25*i,[0,16-.25*i,0]) for i in range(65)],pairWhitelist)
assert set(capAssembly)=={k+'/'+f'hi-side:{x}.0' for x in (-32,32) for z in (-16,16)
                           for k in [f'ZarmPin:{x}:{z}']}
assert all(v['knownElasticSnapOnly'] for v in capAssembly.values())
pins=('upperPin:-32','upperPin:-24')
standBefore={k:v for k,v in fixedAdditional.items() if k not in pins}
unit={**{k:X[k] for k in M},**nr}
present=scan(unit,standBefore,[(96-.5*i,[0,0,96-.5*i]) for i in range(193)])
assert not present,present
unitPins={}
for k in pins:
   r=scan({k:full[k]},{j:w for j,w in full.items() if j!=k},
           [(24-.25*i,[0,24-.25*i,0]) for i in range(97)],pairWhitelist)
   assert all(v['knownElasticSnapOnly'] for v in r.values())
   assert set(r)=={k+'/'+x for x in joins[k]},(k,r)
   unitPins[k]=r

def bom(parts0):
    from collections import Counter
    return dict(sorted(Counter(v['partId'] for v in parts0.values()).items()))
res={
 'status':'HOLD_ZERO_HARDWARE_REAR_RELOCATION_8MM_AND_SEATED_Z_STOP_NOMINAL_ONLY',
 'frozenIdentities':{'original58And33PositionFileSha256':POSITION_SHA,
                        'original107ProofSha256':'a8341f5e34e449e5ffe2ca8ce523cfd0ba2b6c5a55ee72c067875c7a069c9fff'},
 'BOM':{'original58':bom(B0),'original33':bom(M0),'relocatedRear16':bom(B),
        'newZModule12':bom(N),'all119':bom({**B0,**M0,**B,**N}),
        'oneEV3_95658':True,'AHardwareNotInCandidate':True},
 'originalEmpty107vsRearRelocated107vsNew119AllSignedYaw':{'old':oldRotor,'newNoZ':rotor,'newWithZ':rotorZ,
     'newZvsOldStator':newZVsOriginalStator,'engineeringScreenMm':2.,
     'relativeRigidTranslationIfEuclideanBoundCmmUnknown':'A relative rigid translation bounded E may reduce this calculated 8 mm geometric bound by at most E. No allowable E is assigned.'},
 'minimumFixedCaseZProjectionAndSignedRelativeSensitivityNotTolerance':{**rearStationaryDistance,'samples':sensitivity},
 'trueMigrationAndZPositions':{**B,**N},
 'nominalUnknownIntersections':nominalForeign,'nominalKnownElasticContact':nominalKnown,
 'actualYPortsAndRealWallsSample':air,'independentShearSignsGeometryNotStiffness':bearing,
 'signedRealSnapRimEvidenceNotElasticInsertionOrLoad':rims,
 'twoRealUpperReactionSidesToActualCase':physicalGraph,
 'oneExistingLowCrossDeletedAtATimeSeparateForceGraphNotNminus1Rating':crossRoutes,
 'bothLowCrossesDeletedDisconnectsRightWhileLeftStillConnected':True,
 'signedUnitCoupleForceAtExisting16mmCaseEarsN':.0625,
 'signedUnitCoupleForceAtMigrated8mmRealSillPairN':.125,
 'ideal56DLayerContinuousYawAgainstAdditionalFixedBedAndClamp':{
     'Ymm':[44.,Dseam],'rMaxMm':R6,'verticalUpperJawGapMm':68.-Dseam,
     'boundAtFixedPartsWithOverlappingY':dProof,
     'addedRearFixedYmaxMm':max(maxY(v) for v in nb.values()),
     'movingZAuxBelowNominalD_MSeamMm':Dseam-Yguard},
 'signedNoFrictionZStopsAtSeatedAxisAligned56':nominalSigned,
 'axialRayWitnessesActualZCaps':capRealWall,'ZCapLoadPathsToOriginalNativeHub':capLoadGraph,
 'sameFrameRigidWidthOffsetYawNotFieldTol':directionCases,
 'ZModuleAloneNotAverticalOrPowerLossKeeper':escape,
 'emptyAssemblyOrderSamples':{
     'detachedZModuleFromPlusYOnStock33':{'count':65,'hits':capAssembly},
     'alreadyAssembledEmpty33PlusZModuleFromPlusZBeforeTwoSillPins':{'count':193,'hits':present},
     'bothFinalSillClipsFromPlusY':{'countEach':97,'hits':unitPins},
     'elasticInsertionAndToolHandClearanceNotValidated':True},
 'limits':'No loaded hardware, breakout torque, calibrated Z/D capture or autonomous seating tolerance; no A mounting/sequence, no real sensor indication, no retention on loss of power, no stocked-part assertions, no outgoing instructions to operate equipment, no remote.',
}
assert sum(res['BOM']['all119'].values())==119 and res['BOM']['all119']['95658']==1
print(json.dumps(res,indent=2))
