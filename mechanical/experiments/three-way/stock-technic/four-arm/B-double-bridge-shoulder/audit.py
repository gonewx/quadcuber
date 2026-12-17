"""Two fixed outboard beams and one real shoulder, independent from the earlier single-piece screen."""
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

Re=M.rot_x(90)@M.BEAM_Z_HOLES_X
parts=[('bridge-inner','32316.dat',vec('32316.dat',-92,8,-80,R=Re)),
       ('bridge-outer','32316.dat',vec('32316.dat',-100,8,-80,R=Re))]
long=[('root-'+str(y),'23948.dat',vec('23948.dat',-76,y,-80)) for y in (-8,8)]
allnew=parts+long
pos=vec('32054.dat',-92,24,-80,R=M.rot_z(np.pi))

def keytr(d):return vec('4519.dat',-56-float(d),24,-80)
assert [tuple(r[0])for r in (box(pos),)]==[(-104.,20.4,-83.6)] or np.allclose(box(pos)[0],[-104,20.4,-83.6])
assert np.allclose(box(pos)[1],[-80,27.6,-76.4])
snap=wit([('32054-end-shoulder','32054.dat',pos)],[],parts)
assert {row[2]for row in snap}=={'bridge-inner','bridge-outer'}
anglePhase={}
for phi in (0,22.5,45,67.5):
    end=vec('32054.dat',-92,24,-80,R=M.rot_x(phi)@M.rot_z(np.pi))
    outputs=[]
    for d in np.linspace(8,24,161):
        w=strict(keytr(d),end)
        if w:outputs.append((round(float(d),6),w))
    assert outputs and np.isclose(outputs[0][0],20.1 if phi==0 else 12.1)
    anglePhase[str(phi)]=dict(firstAt0p1mm=outputs[0],strictRetreatSteps=len(outputs),testedCount=161)
def bore(d):
    p=keytr(d);lo,hi=box(p)
    overlap=lambda a,b:round(max(0,min(b,hi[0])-max(a,lo[0])),6)
    return dict(X_mm=[round(float(lo[0]),6),round(float(hi[0]),6)],
                externalStatorBoreOverlap_mm=overlap(-64,-56),wingBoreOverlap_mm=overlap(-52,-44))
assert bore(20.1)['externalStatorBoreOverlap_mm']==0
candidate=allnew+[('32054-end-shoulder','32054.dat',pos)]
sampleB=[]
for a in range(0,51,2):
    w=wit(candidate,obs(M.OPEN_S,a),fix);assert not w
    sampleB.append((a,w))
plateApproach=[]
for d in (16,12,8,4,2,.5,0):
    b=wit([(i,n,g+[-d,0,0])for i,n,g in parts],heads,fix+long)
    assert not b
    plateApproach.append((d,b))
assembly=[]
for d in (24,16,12,8,4,2,.5,0):
    b=wit([('32054-end-shoulder','32054.dat',pos+[d,0,0])],heads,parts+long+fix)
    assert all(w[2] in {'bridge-inner','bridge-outer'}for w in b)
    assembly.append((d,b))
minabs=lambda lo,hi:max(lo,-hi,0)
radial=[]
for q in (0,M.OPEN_S*.25,M.OPEN_S*.5,M.OPEN_S*.75,M.OPEN_S):
    old=C.state_parts({a:(q,0)for a in M.ARMS},True)
    rl={a:[]for a in 'RL'}; fg=[]
    for j,p in enumerate(old):
        if p.arm not in 'RLF' or not p.head:continue
        g=C.world(p);l,h=box(g)
        for i,n,x in candidate:
            v,w=box(x)
            if p.arm=='F':
                fg.append((float(l[2]-w[2]),i,j,p.name))
            elif l[0]<=w[0] and h[0]>=v[0]:
                ll,hh=g.min(1),g.max(1)
                t=g[(ll[:,0]<=w[0]+1e-8)&(hh[:,0]>=v[0]-1e-8)]
                upper=float(np.linalg.norm(t[:,:,1:],axis=2).max())
                lower=float(np.hypot(minabs(v[1],w[1]),minabs(v[2],w[2])))
                rl[p.arm].append((lower-upper,i,j,p.name))
    assert not rl['R'] and min(rl['L'])[0]>22.49 and min(fg)[0]>93.5
    radial.append(dict(q_LDU=q,R_XProjectionDisjoint=True,L_RadialLowerBound_mm=min(rl['L']),
                       F_ZSeparationLowerBound_mm=min(fg)))
inward=[]
for d in (0,1,2,4,6,8,10,12,16,20,24,26,28,30,32):
    h=wit([('4519-latch','4519.dat',keytr(-d))],obs(M.OPEN_S,0),fix+candidate)
    assert not h
    inward.append(dict(advanceInward_mm=d,**bore(-d),strict=h))
assert next(x for x in inward if x['advanceInward_mm']==24)['externalStatorBoreOverlap_mm']==0
print(json.dumps(dict(status='HOLD_AXIAL_ENDS_REJECTED_NOT_OPERATIONAL',thirdMountRootAdded=False,
    driveCountIncrease=0,hardwareCommandsIssued=0,sameRootYZ_mm=[[-8,-80],[8,-80]],
    newBridgeParts=[(i,n)for i,n,g in candidate],oldGuideStationX_mm=-60,nominalShoulderFaceX_mm=-80,
    snapPinMatingTrianglesNotIgnored=snap,approachFromOutsideSamples=plateApproach,
    capInstallPathAdditionalNamedMatingSamples=assembly,oldPositiveBDiscreteOpenSamples=sampleB,
    continuousAngleSeparationAtFiveAperturesOnly=radial,
    realPinHeadRelativeOrientationCounterexample=anglePhase,guideAtFirstZeroPhaseHardMesh=bore(20.1),
    inwardIndependentEndStopRejected=inward,bridgeAttachmentAxialRetentionProven=False,
    upperTrayLoadAndInterlockProven=False),indent=2))
