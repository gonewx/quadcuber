"""Original high-tray CAD and a previously published local working-position fixture."""
from pathlib import Path
from hashlib import sha256
import importlib.util
import json
import sys

import numpy as np

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
    h,n=row.split('  ',1)
    assert sha256((repo/n).read_bytes()).hexdigest()==h,n
assert {p.name for p in (repo/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
base=repo/'mechanical/experiments/three-way'
spec=importlib.util.spec_from_file_location('original_build',base/'four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
C,M=B.C,B.M
ns={}
f=base/'stock-technic/turntable/correction/native_check.py'
exec(compile(f.read_text(),'native_check.py','exec'),ns)
cruz,bounds=ns['crossing'],ns['bounds']
seat=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(seat)==311
def mesh(group):
    seen={}; xs=[]
    for j,p in enumerate(group):
        i=seen.get(p.arm,0);seen[p.arm]=i+1
        g=C.world(p);xs.append((p.arm+str(i) if p.arm else 'base'+str(j)+p.note,p,g,*bounds(g)))
    return xs
def with_arms(B=50,F=50):
    return C.state_parts({a:(M.OPEN_S,B if a=='B' else F if a=='F' else 50) for a in M.ARMS},candidate=True)
def hits(g,lo,hi,old,ignore=()):
    return [(i,p.name,w) for i,p,h,l,r in old if i not in ignore and np.all(l<=hi+1e-8) and np.all(r>=lo-1e-8)
            and (w:=cruz(g,h)) is not None]

sweeps={}
for side, Bfixed, Ffixed in [('B',50,50),('F',0,50)]:
    old=mesh(seat+[p for p in with_arms(Bfixed,Ffixed) if p.arm!=side])
    stages=[]
    for a in range(50,-1,-2):
        test=with_arms(a,Ffixed) if side=='B' else with_arms(Bfixed,a)
        strict=[(i,p.name,*h) for i,p,g,l,r in mesh([p for p in test if p.arm==side]) if p.head
                for h in hits(g,l,r,old)]
        stages.append((a,strict))
    assert len(stages)==26 and all(not q for _,q in stages)
    sweeps[side]=stages

safe=base/'stock-technic/four-arm/fixed-B-cheek-stop/report.json'
prev=json.loads(safe.read_text())
new=[]
for row in prev['new']:
    i,n=row['id'],row['part']
    g=(C.mesh(n)@np.asarray(row['rotation']).T)*.4+row['xyz']
    new.append((i,n,g,row['targets'],row['cassette']))
assert len(new)==14
zmax=max(bounds(g)[1][2] for i,n,g,t,in_cassette in new)
key_gaps={key.note:round(float(bounds(C.world(key))[0][2]-zmax),8) for key in B.index_parts()}
assert sorted(key_gaps.values())==[32.4,48.4]
def install(B_angle,F_angle):
    old=mesh(seat+with_arms(B_angle,F_angle))
    M={}
    for step,dist in [('cassette',24),('wall-pin-16',16),('wall-three-layer-pin-24',24)]:
        roles=[x for x in new if x[-1]] if step=='cassette' else [x for x in new if x[0]==step]
        failures=[]
        for i,n,g,targets,_ in roles:
            lo,hi=bounds(g)
            nearby=[x for x in old if np.all(x[3]<=hi+1e-8) and np.all(x[4]>=lo-[dist,0,0]-1e-8)]
            for d in np.linspace(dist,0,2*dist+1):
                trial=g+[-d,0,0]
                bad=hits(trial,*bounds(trial),nearby,targets)
                if step!='cassette':
                    bad.extend((j,k,p) for j,k,h,z,v in new if v and j not in targets
                               and (p:=cruz(trial,h)) is not None)
                if bad:failures.append((float(d),i,bad))
        M[step]=dict(steps=2*dist+1,strictFailures=failures)
    assert all(not x['strictFailures'] for x in M.values())
    return M
inst={str(b)+'_'+str(f):install(b,f) for b,f in [(0,0),(0,50),(50,50)]}
shoe_phases={}
for a in [0.,-.1,.1,50.,49.9,50.1,49.,51.]:
    z=[p for p in with_arms(a,50) if p.arm=='B'][100]
    shoe_phases[str(a)]=[(i,cruz(C.world(z),g)) for i,n,g,t,c in new if n=='32523.dat']
assert all(p is None for a in ['50.0','49.9','50.1','49.0','51.0'] for i,p in shoe_phases[a])
assert sum(p is not None for i,p in shoe_phases['-0.1'])==1
assert sum(p is not None for i,p in shoe_phases['0.1'])==1
installed=[]
fake_old=[(i,n,g,*bounds(g)) for i,n,g,t,c in new]
for a in range(50,-1,-2):
    xs=mesh([p for p in with_arms(a,50) if p.arm=='B'])
    xs2=[]
    for label,p,g,l,h in xs:
        if not p.head:continue
        for i,n,k,ll,hh in fake_old:
            if np.all(ll<=h+1e-8) and np.all(hh>=l-1e-8) and (v:=cruz(g,k)) is not None:
                xs2.append((label,p.name,i,n,v))
    if xs2:installed.append((a,xs2))
assert installed[0][0]==46

def clip(v,i,k,sign):
    out=[]
    for p,q in zip(v,np.roll(v,-1,axis=0)):
        c=sign*(p[i]-k)>=0;d=sign*(q[i]-k)>=0
        if c:out.append(p)
        if c!=d:out.append(p+(q-p)*(k-p[i])/(q[i]-p[i]))
    return np.asarray(out)
vertical={}
for a in [50,0]:
    ll=np.array([-28.,-128.,-28.])+1e-5; hh=np.array([28.,28.,28.])-1e-5
    strict=[]
    for i,p,g,l,h in mesh(seat+with_arms(a,50)):
        for tri in g[((g.min(axis=1)<hh)&(g.max(axis=1)>ll)).all(axis=1)]:
            v=tri
            for j in range(3): v=clip(clip(v,j,ll[j],1),j,hh[j],-1)
            if len(v)>=3:
                strict.append((i,p.name,np.mean(v,axis=0).round(6).tolist()))
                break
    vertical[str(a)]=strict
assert not vertical['50'] and len(vertical['0'])==5
print(json.dumps(dict(status='HOLD_MANUAL_ONLY_NOT_PRODUCT',highFixtureInstances=311,
    lockedCageWasAbsentDuringFreeSweeps=sweeps,noCubeInArmToArmSweep=True,
    retainedKeysZTightestSeparationDuringXOnlyCageInstall_mm=key_gaps,
    sampledHighCassetteAndRootFasteners=inst,B50CanFalselyAcceptPhysicalInstallation=True,
    lockingContactMustBeIndependentlyIndexed=shoe_phases,
    cageAlreadyInstalledB50To0HardSamples=installed,verticalIdealCubeBoxSweep=vertical,
    actualSupportMeasured=False,hardwareCommandsIssued=0),indent=2))
