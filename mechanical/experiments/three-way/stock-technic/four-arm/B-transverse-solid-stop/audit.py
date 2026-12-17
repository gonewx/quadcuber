"""Transverse OEM 32062, phase-independent nominal body proof and recoverable outboard trial."""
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

def dist_tri(t,p):
    A=t[:,0];E=t[:,1]-A;F=t[:,2]-A
    norm=np.cross(E,F); nn=(norm*norm).sum(1)
    height=np.sum((p-A)*norm,axis=1)
    q=p-(np.divide(height,nn,out=np.zeros_like(nn),where=nn>1e-16))[:,None]*norm
    pq=q-A
    den=(E*E).sum(1)*(F*F).sum(1)-(E*F).sum(1)**2
    y=np.divide((F*F).sum(1)*(pq*E).sum(1)-(E*F).sum(1)*(pq*F).sum(1),den,out=np.zeros_like(den),where=den>1e-16)
    z=np.divide((E*E).sum(1)*(pq*F).sum(1)-(E*F).sum(1)*(pq*E).sum(1),den,out=np.zeros_like(den),where=den>1e-16)
    lam=(y>=-1e-12)&(z>=-1e-12)&(y+z<=1+1e-12)&(nn>1e-16)
    D=[np.min(np.linalg.norm((q-p)[lam],axis=1),initial=np.inf)]
    for a,b in ((0,1),(1,2),(2,0)):
        u,w=t[:,a],t[:,b];e=w-u;z=(e*e).sum(1);kk=np.divide(((p-u)*e).sum(1),z,out=np.zeros_like(z),where=z>1e-16)
        X=u+np.minimum(1,np.maximum(0,kk))[:,None]*e
        D.append(np.min(np.linalg.norm(X-p,axis=1)))
    return float(min(D))
def crossings(t,p,v):
    e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];h=np.cross(v,e2);a=(e1*h).sum(1)
    y=p-t[:,0];q=np.cross(y,e1);g=np.abs(a)>1e-10
    u=np.divide((y*h).sum(1),a,out=np.zeros_like(a),where=g)
    w=np.divide((v*q).sum(1),a,out=np.zeros_like(a),where=g)
    T=np.divide((e2*q).sum(1),a,out=np.zeros_like(a),where=g)
    hits=np.unique(np.round(T[g&(u>=-1e-10)&(w>=-1e-10)&(u+w<=1+1e-10)&(T>1e-9)],8))
    return [float(k)for k in hits]

Z=M.orient('+z','+y','-x');Q=M.rot_z(np.pi)@Z
stop=vec('32062.dat',-80,24,-80,R=Z)
long=[('return-axis-'+str(y),'23948.dat',vec('23948.dat',-76,y,-80))for y in(-8,8)]
origStack=[x for x in stack if not x[0].startswith('pin')]
R1=M.orient('+z','+x');R2=M.orient('-z','-x')
ne=('near32526','32526.dat',vec('32526.dat',-88,-16,-80,R=R1))
ff=('far32526','32526.dat',vec('32526.dat',-96,-16,-80,R=R2))
pinN=('near2780','2780.dat',vec('2780.dat',-84,16,-72))
pinF=('far6558','6558.dat',vec('6558.dat',-88,16,-88))
bN=('near6536','6536.dat',vec('6536.dat',-80,24,-72,R=Q))
bF=('far6536','6536.dat',vec('6536.dat',-80,24,-88,R=Q))
aux=[ne,ff,pinN,pinF,bN,bF,('stop32062','32062.dat',stop)]
def move(arr,v):return [(i,n,g+v)for i,n,g in arr]

rays=[[.7163,.239,.4765],[.3,-.476,.9186],[-.72,-.37,.13]]
balls={}
for n,x in [('32062.dat',0),('4519.dat',-11.7)]:
    m=C.mesh(n)*.4;p=np.array([x,0,0],float)
    D=dist_tri(m,p);rr=[crossings(m,p,v)for v in rays]
    assert all(len(k)%2==1 for k in rr)
    balls[n]=dict(worldRotationInvariantOnAxis=True,localCenter_mm=p.tolist(),minimumTriangleBoundaryDistance_mm=D,rays=rr)
assert balls['32062.dat']['minimumTriangleBoundaryDistance_mm']>1.13
assert balls['4519.dat']['minimumTriangleBoundaryDistance_mm']>.29
rh=float(np.linalg.norm((C.mesh('32062.dat')*.4)[:,:,1:],axis=2).max())
apart=-77-(-80+rh);assert apart>.59
# At d11.5: intersecting interior balls and thus a genuine shared interior.
world_stop=np.array([-80,24,-80],float)
world_axle=np.array([-56-11.5-11.7,24,-80],float)
sp=np.linalg.norm(world_stop-world_axle)
assert np.isclose(sp,.8) and sp<1.13
proof=dict(atRetract9MinXPlaneSeparationAnyPhase_mm=apart,
    sharedInteriorAt11p5EveryAxleAndStopPhase=True,axleCenterWorld_mm=world_axle.tolist(),
    stopCenterWorld_mm=world_stop.tolist(),
    sharedInteriorBallConservativeRadius_mm=.28,
    allPhaseProofAssumesNominalSolidMeshAndFixedTransverseCenter=True,
    componentInsideBallProof=balls)
tests=[]
for phi in (0,22.5,45,75):
    s=vec('32062.dat',-80,24,-80,R=M.rot_z(np.radians(phi))@Z)
    for ang in (0,22.5,45,75):
        first=None
        for d in np.linspace(9,12,61):
            p=vec('4519.dat',-56-d,24,-80,R=M.rot_x(ang))
            if w:=strict(s,p):
                first=(round(float(d),6),w);break
        assert first and first[0] in (9.65,9.85)
        tests.append((phi,ang,first))
# Named elastic round-pin assemblies explicitly distinct from hard clashes.
fits=[]
for a,n,g in aux:
    for j,k,t in aux:
        if j<=a:continue
        if p:=strict(g,t):
            fits.append((a,n,j,k,p))
allowed={frozenset(x)for x in [('far32526','far6558'),('far6558','far6536'),
                              ('near2780','near32526'),('near2780','near6536')]}
assert {frozenset([r[0],r[2]])for r in fits}==allowed
assembly=[]
for d in np.linspace(16,0,33):
    w=wit(move(aux,[-d,0,0]),heads,fix+origStack+long)
    assert not w
    assembly.append((float(d),w))
wrong=wit([('near32526','32526.dat',ne[2]+[-12,0,0])],heads,[ff])
assert wrong and wrong[0][2]=='far32526'
service=[]
for dz in np.linspace(-24,24,97):
    g=stop+[0,0,dz]
    w=wit([('stop32062','32062.dat',g)],heads,aux[:-1]+fix+origStack+long)
    assert not w
    sweep_z=[round(-88+float(dz),6),round(-72+float(dz),6)]
    support=lambda a,b:round(max(0,min(b,sweep_z[1])-max(a,sweep_z[0])),6)
    service.append(dict(Z_displacement_mm=float(dz),Z_interval_mm=sweep_z,
        endBoreOverlap_mm=[support(-92,-84),support(-76,-68)],strict=w))
assert service[48]['endBoreOverlap_mm']==[4,4]
assert service[40]['endBoreOverlap_mm']==[8,0] and service[56]['endBoreOverlap_mm']==[0,8]
wing_path=[];b_path=[]
for a in np.linspace(0,-20,81):
    ww=[(i,n,(g-pivot)@M.rot_x(a).T+pivot)for i,n,g in B3]
    w=wit(aux,heads,fix+origStack+long+ww)
    assert not w
    wing_path.append((float(a),w))
for a in np.linspace(0,50,101):
    w=wit(aux+long,obs(M.OPEN_S,float(a)),fix)
    assert not w
    b_path.append((float(a),w))
radial=[]
for q in (0,M.OPEN_S*.25,M.OPEN_S*.5,M.OPEN_S*.75,M.OPEN_S):
    op=C.state_parts({a:(q,0) for a in M.ARMS},True)
    rad={a:[] for a in 'RL'}; F=[]
    for j,p in enumerate(op):
        if p.arm not in 'RLF' or not p.head:continue
        g=C.world(p);l,h=box(g)
        for i,n,x in aux+long:
            m,s=box(x)
            if p.arm=='F':F.append((float(l[2]-s[2]),i,j,p.name))
            elif l[0]<=s[0] and h[0]>=m[0]:
                lo=np.min(g,axis=1);hi=np.max(g,axis=1)
                t=g[(lo[:,0]<=s[0]+1e-8)&(hi[:,0]>=m[0]-1e-8)]
                rmax=float(np.linalg.norm(t[:,:,1:],axis=2).max())
                rl=float(np.hypot(max(0,m[1],-s[1]),max(0,m[2],-s[2])))
                rad[p.arm].append((rl-rmax,i,j,p.name))
    assert not rad['R'] and min(rad['L'])[0]>14.81 and min(F)[0]>77.5
    radial.append(dict(q_LDU=q,R_XProjectionDisjoint=True,L_RadialLowerBound_mm=min(rad['L']),
                       F_ZSeparationLowerBound_mm=min(F)))
print(json.dumps(dict(status='HOLD_OUTSIDE_SOLID_STOP_GEOMETRY_PROVEN_SUPPORT_NOT_CAPTIVE',
    addedMotorCount=0,hardwareCommandsIssued=0,otherClosingEndNotEstablished=True,
    highTrayActualSupportOrSequenceNotEstablished=True,
    singleTransverseStopPart=dict(part='32062.dat',worldCenter_mm=[-80,24,-80],axis='+Z'),
    originalTwoStaticAnchorYZ_mm=[[-8,-80],[8,-80]],
    remainingPartList=[(i,n)for i,n,g in aux+long],
    continuousRelativePhaseProof=proof,phaseGridNativeTriangleWitness=tests,
    namedRoundPinMatingIntersections=fits,assembledSubmoduleApproachFromOutside=assembly,
    singleNearPlateApproachWithFarPlateAlreadyPresentCollision=wrong,
    wingAndBPositiveSamples=dict(wingAtB0=wing_path,BSweepWithWingSeparated=b_path),
    F_and_RL_SweepBoundsAtFiveApertures=radial,
    nominalRoomForServiceMeansAxisCanEscapeInBothDirections=service,
    eachNominalTransverseEndBoreEngagement_mm=4,
    retainAtLeast2mmEngagementRequiresHardStopTravelAtMost2mmEachDirection=True,
    existingEndFlushCapsWouldAllow0mmAtOppositeBearing=True,
    actualFrameStrengthOrAxialRetentionTested=False),indent=2))
