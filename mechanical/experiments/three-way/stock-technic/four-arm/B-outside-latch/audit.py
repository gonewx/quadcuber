"""Existing B frame external stator, short axle latch trial, frozen OEM only."""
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
fixed_station=wit(stack,heads,fix);assert not fixed_station
named=[]
for i,n,g in stack:
    for j,k,h in stack:
        if j<=i:continue
        if w:=strict(g,h):
            assert i.startswith('long-spacer') and j=='pin'+i.partition('long-spacer')[2]
            named.append((i,n,j,k,w))
assert len(named)==2
def cut_x(g,x):
    V=[]
    for a,b in ((0,1),(1,2),(2,0)):
        u,w=g[:,a,:],g[:,b,:]
        p,q=u[:,0]-x,w[:,0]-x
        k=p*q<0;A,H=u[k],w[k]
        V.extend((A+(H-A)*((x-A[:,0])/(H[:,0]-A[:,0]))[:,None])[:,1:])
    return np.asarray(V)
inner=next(t[2]for t in fix if t[0]=='outer-frame')
bores=[]
for y in (-8,8):
    for z in (-112,-80):
        old=float(np.linalg.norm(cut_x(inner,-40)-[y,z],axis=1).min())
        new=float(np.linalg.norm(cut_x(out,-60)-[y,z],axis=1).min())
        axle=vec('32073.dat',-50,y,z)
        old_intersections=wit([('candidate-root','32073.dat',axle)],heads,fix)
        assert 2.34<old<2.41 and np.isclose(old,new)
        assert (z==-112)==bool(old_intersections)
        expected='B34' if y==-8 else 'B36'
        if z==-112:assert any(q[2]==expected and q[3]=='6558.dat'for q in old_intersections)
        bores.append(dict(y=y,z=z,oldRadius_mm=round(old,9),additionalFrameRadius_mm=round(new,9),
                          pinCandidateObstructions=old_intersections))
lip=[]
for d in (0,.25,1,4,4.25,5,6,7,8,9):
    g=vec('32054.dat',-60-d,24,-80)
    w=strict(g,out);assert w
    lip.append((d,w))
def shaft(d):
    return vec('4519.dat',-56-d,24,-80)
def drill(d):
    g=shaft(d)
    lo,hi=box(g);a,b=map(float,(lo[0],hi[0]))
    overlap=lambda x,y:round(max(0,min(y,b)-max(x,a)),6)
    overlaps=wit([('4519-lock-shaft','4519.dat',g)],heads,stack+fix)
    assert not overlaps
    return dict(retractFromWork_mm=d,xEnds_mm=[a,b],
                externalStatorBoreOverlap_mm=overlap(-64,-56),wingBoreOverlap_mm=overlap(-52,-44),strict=overlaps)
withdrawal=[drill(float(d))for d in np.linspace(0,28,113)]
assert withdrawal[36]['externalStatorBoreOverlap_mm']==8 and withdrawal[36]['wingBoreOverlap_mm']==0
assert withdrawal[80]['externalStatorBoreOverlap_mm']==0
terminal=[]
for a in (-20,-2,-1,-.5,-.1,0,.1,.5,1,2,20):
    row=[wit([('4519-lock-shaft','4519.dat',shaft(d))],[],wing(a)) for d in (0,9)]
    if a in (-.1,.1):assert any(x[2]=='rail-24' and x[3]=='32524.dat'for x in row[0])
    if not a:assert not row[0]
    assert not row[1]
    terminal.append((a,row))
turningB=[];swingingWing=[]
for a in np.linspace(0,50,101):
    w=wit(stack+[('4519-lock-shaft','4519.dat',shaft(9))],old_rot(float(a)))
    assert not w,(a,w)
    turningB.append((float(a),w))
for a in np.linspace(0,-20,81):
    w=wit(wing(float(a)),obs(M.OPEN_S,0),stack+[('4519-lock-shaft','4519.dat',shaft(9))])
    assert not w,(a,w)
    swingingWing.append((float(a),w))
print(json.dumps(dict(status='HOLD_NAKED_AXLE_AND_OUTER_FRAME_NOT_RETAINED',addedMotorCount=0,
    hardwareCommandsIssued=0,original6558WingAxisKept=True,
    fixedBearingAdded=dict(at_mm=[-60,0,-96],part='64179.dat',sameTwoRealStations=bores,
        unknownStaticMeshIntersections=fixed_station,onlyNamedAxleToBushInteractions=named,
        staticReturnAndAxialMountStrengthAreNotVerified=True),
    oldShouldered32054NotAFreeSlide=lip,external4519FreeWithdrawal=withdrawal,
    workingAndRetractedKeyAgainstSignedWing=terminal,
    positiveOpenBSweepWithKeyBack9=turningB,
    wingSwingToMinus20WithB0KeyBack9=swingingWing,
    noEndCaptureAndNoProofOfOperationalLatch=True),indent=2))
