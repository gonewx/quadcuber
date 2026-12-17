"""One-piece fixed outboard cap screen; same stator, two unchanged anchor lines."""
from functools import cache
from hashlib import sha256
from pathlib import Path
from itertools import product
import importlib.util
import sys,json,numpy as np

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
    h,rel=row.split('  ',1)
    assert sha256((root/rel).read_bytes()).hexdigest()==h,rel
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
base=root/'mechanical/experiments/three-way'
sc=importlib.util.spec_from_file_location('frozen_B',base/'four-arm/build.py')
B=importlib.util.module_from_spec(sc);sc.loader.exec_module(B)
C,M=B.C,B.M
nk=base/'stock-technic/turntable/correction/native_check.py'
kern={};exec(compile(nk.read_text(),'native_check.py','exec'),kern)
box,strict=kern['bounds'],kern['crossing']
prev=json.loads((base/'stock-technic/four-arm/fixed-B-cheek-stop/report.json').read_text())['new']
cage=[(row['id'],row['part'],(C.mesh(row['part'])@np.asarray(row['rotation']).T)*.4+row['xyz']) for row in prev]
seat=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(seat)==311 and len(cage)==14

def original(q,a):
    return C.state_parts({arm:(q if arm=='B' else M.OPEN_S,a if arm=='B' else 50)for arm in M.ARMS},True)
@cache
def corners(n):return np.array(list(product(*zip(*box(C.mesh(n))))))
@cache
def obs(q,a,ff=50):
    assert ff==50
    ids={};out=[]
    for p in seat+original(q,a):
        k=ids.get(p.arm,0);ids[p.arm]=k+1
        l,r=box((corners(p.name)@p.rot.T+p.pos)*.4)
        out.append((str(p.arm)+str(k),p.name,p,l,r))
    return out
def clashes(g,o,cage_flag=False):
    assert not cage_flag
    lo,hi=box(g)
    return [(i,n,v)for i,n,p,l,r in o if np.all(l<=hi+1e-8)and np.all(r>=lo-1e-8)
            and(v:=strict(g,C.world(p)))is not None]
B3=[(i,n,g)for i,n,g in cage if i in ('rail-24','shoe-24','shoe-24-72','shoe-24-64')]
Bfix=[(i,n,g)for i,n,g in cage if i!='rail-24-80' and i not in {t[0]for t in B3}]
Bshift=[(i,n,g)for i,n,g in cage if i not in ('wall-pin-16','wall-three-layer-pin-24')]
pivot=np.array([-48.,24.,-112.])
def wit(A,O,FR=(),hinge=False):
 out=[]
 for i,n,g in A:
  w=clashes(g,O,False)
  w.extend((j,k,v)for j,k,x in FR if j!=i and not(hinge and (i,j)==('rail-24','wall-three-layer-pin-24')) and (v:=strict(g,x)) is not None)
  out.extend((i,n,j,k,v)for j,k,v in w)
 return out
def old_rot(a):return [x for x in obs(M.OPEN_S,a,50) if x[0].startswith('B')and x[2].head]
Co=[(i,n,C.world(p))for i,n,p,l,r in old_rot(0)]
def bounds_minx(A,b):
 b=np.radians(b);o=[]
 for i,n,g in A:
  zlo,zhi=box(g)[0][2],box(g)[1][2];J=[]
  for j,k,h in Co:
   h=h[(h[:,:,2].min(1)<=zhi+1e-8)&(h[:,:,2].max(1)>=zlo-1e-8)]
   if not len(h):continue
   p=h.reshape(-1,3);cx=np.arctan2(-p[:,1],p[:,0])
   m=np.minimum(p[:,0],p[:,0]*np.cos(b)-p[:,1]*np.sin(b))
   for l in (-1,0,1):
    z=cx+np.pi+2*l*np.pi;q=(z>=min(0,b))&(z<=max(0,b))
    m[q]=np.minimum(m[q],-np.linalg.norm(p[q,:2],axis=1))
   J.append((float(m.min()),j,k))
  xmx=float(box(g)[1][0])
  if J:
   lo,j,k=min(J);o.append((xmx-lo,i,(j,k),xmx,lo))
 return sorted(o,reverse=True)
def bench(A,d):
 return [(a*d,k)for a in range(50,-1,-2) if(k:=wit(A,old_rot(a*d)))]


def vec(n,x,y,z,R=None):
    if R is None:R=np.eye(3)
    return (C.mesh(n)@R.T)*.4+[x,y,z]

carrierR=M.orient('+z','+x','+y')
out=vec('64179.dat',-60,0,-96,R=carrierR)
heads=obs(M.OPEN_S,0);fix=[(i,n,g)for i,n,g in cage if i!='rail-24-80']
def sharp(g,O=(),old=(),new=()):
    return [(i,n,v)for i,n,v in clashes(g,O,False) if i not in old]+[
      (i,n,w)for i,n,x in (new or fix)if i not in old and(w:=strict(g,x))is not None]

spR=M.orient('+y','+z','+x')
stack=[('stator-64179','64179.dat',out)]
for y in (-8,8):
 stack.extend([('pin'+str(y),'32073.dat',vec('32073.dat',-50,y,-80)),
               ('long-spacer'+str(y),'3713.dat',vec('3713.dat',-48,y,-80,R=spR)),
               ('short-spacer'+str(y),'32123a.dat',vec('32123a.dat',-54,y,-80,R=spR))])
def wing(a):return [(i,n,(g-pivot)@M.rot_x(a).T+pivot)for i,n,g in B3]


def cut_x(g,x):
    P=[]
    for a,b in ((0,1),(1,2),(2,0)):
        u,w=g[:,a,:],g[:,b,:];p,q=u[:,0]-x,w[:,0]-x;k=p*q<0;A,H=u[k],w[k]
        P.extend((A+(H-A)*((x-A[:,0])/(H[:,0]-A[:,0]))[:,None])[:,1:])
    return np.array(P)
short=vec('4519.dat',-56,24,-80)
catalog=['64179.dat','32524.dat','32316.dat','32523.dat','14720.dat','32056.dat','32278.dat','32526.dat']
aligned=[]; reaches=[]; slotted=0
tested=0;latched=[];early_fail=[]
for n in catalog:
    for angle in (0,90,180,270):
        nr=M.rot_x(angle)@(carrierR if n=='64179.dat'else M.BEAM_Z_HOLES_X)
        t=vec(n,-84,0,0,R=nr); sec=cut_x(t,-84)
        if not len(sec):continue
        for y in range(-32,33,8):
            for z in range(-128,-47,8):
                tested+=1
                d0=np.linalg.norm(sec-[-8-y,-80-z],axis=1).min()
                d1=np.linalg.norm(sec-[8-y,-80-z],axis=1).min()
                if not(2.34<=d0<=2.402 and 2.34<=d1<=2.402):continue
                i=dict(part=n,rotateAboutX_deg=angle,YZStation_mm=[y,z],holeRadius_mm=[round(float(d0),8),round(float(d1),8)])
                aligned.append(i)
                g=t+[0,y,z];v,w=box(g)
                if not(v[1]<26.4 and w[1]>21.6 and v[2]<-77.6 and w[2]>-82.4):continue
                reaches.append(i)
                p=np.linalg.norm(sec-[24-y,-80-z],axis=1).min()
                if 2.34<=p<=2.402:slotted+=1
                e=[(a,hit)for a in (8,9,12)if(hit:=strict(short+[-a,0,0],g))is not None]
                zhit=[(float(a),hit)for a in np.linspace(12.25,19.75,31)if(hit:=strict(short+[-a,0,0],g))is not None]
                if e:early_fail.append((i,e))
                if not e and zhit:latched.append((i,zhit))
assert (tested,len(aligned),len(reaches),len(early_fail),len(latched))==(3168,60,36,0,0)
a=vec('32073.dat',-50,8,-80)
assert np.isclose(box(a)[0][0],-70)
example=next(x for x in reaches if x['part']=='64179.dat' and x['rotateAboutX_deg']==0 and x['YZStation_mm']==[0,-96])
assert example
print(json.dumps(dict(status='HOLD_FIXED_EXTERNAL_END_CAP_NOT_CLOSED',
    parts=catalog,testedOrientationsAlongOnePlanePlusOffsets=tested,
    candidatePlaneX_mm=-84,bodyCentreNotFunctionalSurface=True,
    sameTwoStatorBoreCentreYZ_mm=[[-8,-80],[8,-80]],
    twoBoreMatches=len(aligned),grossSectionReachesPin=len(reaches),trueBoreAllowsPassAtPinAmongReach=slotted,
    noVeryEarlyHits=early_fail,noCarriageCapableCandidate=latched,referenceAlignedFrame=example,
    reachedCandidates=reaches,finishedMethodAssumedNominalCoaxialAxle=True,
    exactAnalyticWindowWithSame4519=dict(
       retractionMustExceedWingClearance_mm=8,
       retractionMustBeLessThanForAnyStationaryBoreOverlap_mm=20,
       windowToKeepNominal9mmOpeningAndFull8mmGuideOverlap_mm=[9,12],
       equivalentHardStopFaceX_mm=[-80,-77],
       currentRoot32073FarthestX_mm=-70,minimumGapToSuchRetainer_mm=7),
    finiteTestDoesNotRejectOtherNativeMechanisms=True,
    constructedEndCap=False,addedMountPins=0,addedMotors=0,hardwareCommandsIssued=0),indent=2))
