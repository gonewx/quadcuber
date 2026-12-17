"""Original B0 stopped by a reversible-candidate external frame. Pure geometry."""
from pathlib import Path
from hashlib import sha256
import importlib.util
import json
import sys

import numpy as np

home=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else home.parents[5]
manifest=[row.split("  ",1) for row in (home/'SOURCE-SHA256SUMS').read_text().splitlines()]
for h,n in manifest:
    assert sha256((repo/n).read_bytes()).hexdigest()==h,n
assert {a.name for a in (repo/'mechanical/parts').glob('*.dat')}=={Path(n).name for _,n in manifest if n.startswith('mechanical/parts/')}
root=repo/'mechanical/experiments/three-way'
spec=importlib.util.spec_from_file_location('frozen_build',root/'four-arm/build.py')
B=importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
C,M=B.C,B.M
kernel={}
nk=root/'stock-technic/turntable/correction/native_check.py'
exec(compile(nk.read_text(),'native_check.py','exec'),kernel)
crossing,bounds=kernel['crossing'],kernel['bounds']
frame=(B.frame_parts()+B.pivot_parts()+[x for x in C.core_parts(40.8) if B.ROLE[x.note]!='lever']+B.lever(40.8)
       +[p.moved(np.eye(3),[0,0,(1 if a=='R' else -1)*60]) for a,p in zip('RL',B.index_parts())])

new=[]
def add(i,n,p,R,targets=(),cassette=True):
    mesh=(C.mesh(n)@R.T)*.4+p
    new.append(dict(id=i,part=n,xyz=p,mesh=mesh,targets=targets,rotation=R.tolist(),cassette=cassette))
add('outer-frame','64179.dat',[-40,0,-96],M.orient('+z','+x','+y'))
add('wall-pin-16','2780.dat',[-36,16,-112],np.eye(3),('outer-frame','B40'),False)
add('wall-three-layer-pin-24','6558.dat',[-40,24,-112],np.eye(3),('outer-frame','B40','rail-24'),False)
for y in [-24,24]:
    rail='rail-'+str(y); shoe='shoe-'+str(y)
    add(rail,'32524.dat',[-48,y,-88],M.BEAM_Z_HOLES_X)
    for z in [-112,-80]:
        if y==24 and z==-112:continue
        add(rail+str(z),'2780.dat',[-44,y,z],np.eye(3),('outer-frame',rail))
    add(shoe,'32523.dat',[-40,y,-64],M.BEAM_Z_HOLES_X)
    for z in [-72,-64]:
        add(shoe+str(z),'2780.dat',[-44,y,z],np.eye(3),(shoe,rail))
assert len(new)==14

def orig(openarms):
    parts=C.state_parts({a:(M.OPEN_S if a in openarms else 0,0) for a in M.ARMS},candidate=True)
    ns={}; old=[]
    for j,p in enumerate(frame+parts):
        if p.arm:
            i=ns.get(p.arm,0); ns[p.arm]=i+1; name=p.arm+str(i)
        else:name='base-'+str(j)+':'+p.note
        g=C.world(p)
        old.append((name,p,g,*bounds(g)))
    assert len(old)==979
    return old

held=orig('RL')
flip=orig('FB')
bclosed=orig('F')
lo0=np.min([bounds(p['mesh'])[0] for p in new],axis=0)
hi0=np.max([bounds(p['mesh'])[1] for p in new],axis=0)
def mask_old(parts,lo,hi):
    return [x for x in parts if np.all(x[3]<=hi+1e-8) and np.all(x[4]>=lo-1e-8)]
def hits(a,g,old):
    out=[]
    for i,p,h,_,__ in mask_old(old,*bounds(g)):
        w=crossing(g,h)
        if w is not None:out.append((i,p.name,w,i in a['targets']))
    return out
def fixed_static(old):
    expected=[]; unexpected=[]
    for j,a in enumerate(new):
        for b in new[:j]:
            w=crossing(a['mesh'],b['mesh'])
            if w is not None:
                q=(a['id'],b['id'],b['part'],w)
                (expected if b['id'] in a['targets'] or a['id'] in b['targets'] else unexpected).append(q)
        for i,n,w,named in hits(a,a['mesh'],old):
            (expected if named else unexpected).append((a['id'],i,n,w))
    return dict(expected=expected,unexpected=unexpected)
static={k:fixed_static(v) for k,v in [('FB-held-B0',held),('RL-held-FB-open-B0',flip),('RL-held-B-closed-F-open',bclosed)]}
assert all(not x['unexpected'] for x in static.values())
assert all(sum(i in (q[0] for q in x['expected'] if q[1]=='B40') for i in
 ('wall-pin-16','wall-three-layer-pin-24'))==2 for x in static.values())

shoes=[a for a in new if a['part']=='32523.dat']
nose_close=next(g for i,p,g,*_ in held if i=='B100')
nose_open=next(g for i,p,g,*_ in flip if i=='B100')
assert np.array_equal(nose_open,nose_close)

def area2(p):
    return float(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,np.roll(p,-1,axis=0))))
def area_bound(a,b):
    X=-36.
    A=a[np.all(np.abs(a[:,:,0]-X)<1e-7,axis=1)][:,:,1:]
    B=b[np.all(np.abs(b[:,:,0]-X)<1e-7,axis=1)][:,:,1:]
    xx=0.
    for pp in A:
        for q0 in B:
            q=q0 if area2(q0)>0 else q0[::-1]
            p=pp.copy()
            for i,j in zip(q,np.roll(q,-1,axis=0)):
                v=j-i; t=[]
                if len(p)<3:break
                for a,b in zip(p,np.roll(p,-1,axis=0)):
                    d1=v[0]*(a[1]-i[1])-v[1]*(a[0]-i[0])
                    d2=v[0]*(b[1]-i[1])-v[1]*(b[0]-i[0])
                    if d1>=0:t.append(a)
                    if (d1>=0)!=(d2>=0):t.append(a+(b-a)*(d1/(d1-d2)))
                p=np.asarray(t)
            if len(p)>=3:xx+=abs(area2(p))/2
    return round(xx,8)
contact=[(a['id'],area_bound(a['mesh'],nose_close)) for a in shoes]
assert all(a[1]>0 for a in contact)
disturbed=[]
for deg in [-1,-.5,-.1,0,.1,.5,1]:
    t=np.radians(deg);c,s=np.cos(t),np.sin(t)
    g=nose_close@np.array([[c,-s,0],[s,c,0],[0,0,1]]).T
    xx=[(a['id'],crossing(a['mesh'],g)) for a in shoes]
    assert sum(p is not None for _,p in xx)==int(deg!=0)
    if deg:assert xx[deg>0][1] is not None
    disturbed.append((deg,xx))
# v4 source varies jaw/servo parts by translations in local module XY and
# rotations about its normal; at B roll0 this preserves world X.
BB=[g for i,p,g,*_ in held if p.arm=='B']
aperture=[]
for fraction in np.linspace(0,1,13):
    parts=[p for p in C.state_parts({'B':(M.OPEN_S*fraction,0)},candidate=True) if p.arm=='B']
    gg=[C.world(p) for p in parts]
    assert all(np.allclose(g[:,:,0],h[:,:,0],atol=1e-9,rtol=0) for g,h in zip(BB,gg))
    moved=[h for g,h in zip(BB,gg) if not np.allclose(g,h,atol=1e-9,rtol=0)]
    near_x=min((bounds(h)[0][0] for h in moved),default=None)
    aperture.append((float(fraction),len(moved),None if near_x is None else float(near_x-hi0[0])))
assert np.isclose(min(r[2] for r in aperture if r[2] is not None),12.0)

def clip(vertices,k,sgn):
    out=[]
    if not len(vertices):return np.asarray(out)
    for a,b in zip(vertices,np.roll(vertices,-1,axis=0)):
        h=(a[0]-k)*sgn>=0;j=(b[0]-k)*sgn>=0
        if h:out.append(a)
        if h!=j:out.append(a+(b-a)*((k-a[0])/(b[0]-a[0])))
    return np.asarray(out)
def minabs(lo,hi):return 0 if lo<=0<=hi else min(abs(lo),abs(hi))
def cylinder(old):
    selected=[(i,g) for i,p,g,*_ in old if p.arm in ('R','L') and p.head]
    result=[]
    for a in new:
        lo,hi=bounds(a['mesh']);rmin=float(np.hypot(minabs(lo[1],hi[1]),minabs(lo[2],hi[2])))
        vmax=0; who=None
        for i,g in selected:
            for tri in g[(g[:,:,0].max(axis=1)>=lo[0])&(g[:,:,0].min(axis=1)<=hi[0])]:
                v=clip(clip(tri,lo[0],1),hi[0],-1)
                if len(v):
                    r=float(np.linalg.norm(v[:,1:],axis=1).max())
                    if r>vmax:vmax,who=r,i
        result.append((a['id'],who,rmin,vmax,rmin-vmax))
    assert all(x[-1]>0 for x in result)
    return result
continuous={'RL-closed-flip':cylinder(flip),'RL-open-return':cylinder(held)}

# Bring the cassette without the two wall fasteners from outside -X;
# then insert those pins separately with the cassette already in place.
# This is only a sampled straight test using rigid CAD; no hand-access or clip law.
assembly={}
for rec,shift in [('unfastened-cassette',24.),('wall-pin-16',16.),('wall-three-layer-pin-24',24.)]:
    members=[p for p in new if p['cassette']] if rec=='unfastened-cassette' else [next(p for p in new if p['id']==rec)]
    first=None; bad_n=0
    for travel in np.linspace(shift,0,int(shift*2)+1):
        delta=np.array([-travel,0.,0.])
        for a in members:
            g=a['mesh']+delta
            unexpected=[(i,n,w) for i,n,w,m in hits(a,g,flip) if not m]
            if rec!='unfastened-cassette':
                for b in new:
                    if b is a or not b['cassette'] or b['id'] in a['targets']:continue
                    w=crossing(g,b['mesh'])
                    if w is not None:unexpected.append((b['id'],b['part'],w))
            if unexpected:
                if first is None:first=(float(travel),a['id'],unexpected)
                bad_n+=1
    assembly[rec]=dict(step_mm=.5,firstNonmating=first,samplePartHits=bad_n)
print(json.dumps(dict(status='HOLD_B0_STATIC_FORM_LOCK_CANDIDATE_NOT_B50',
  new=[{k:v for k,v in a.items() if k!='mesh'} for a in new],static=static,
  nominalProjectedStopContact_mm2=contact,signedNoseOnlyDisturbances=disturbed,
  B0JawOpeningApertureFractionAndXSeparation_mm=aperture,
  RLContinuousCageOnly=continuous,sampledInstall=assembly,physicalAcceptance=False,
  supportsForceMeasured=False,approvesB50OrHighTray=False,commands=0),indent=2))
