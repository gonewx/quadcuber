"""Two genuine 43857 support journals and true 3707 axle; nominal packaging only."""
from pathlib import Path
from functools import lru_cache
import hashlib,sys,json,subprocess,itertools
import numpy as np
r=Path(sys.argv[1]); ext=Path(sys.argv[2])
assert hashlib.sha256(ext.read_bytes()).hexdigest()=='6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510'
src=(r/'mechanical/inputs/baseline-machine-899.mpd').read_bytes()
assert hashlib.sha256(src).hexdigest()=='5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56'
files={}
for sec in src.decode().replace('\\','/').split('0 FILE ')[1:]:
    name,body=sec.split('\n',1); files[name.lower()]=body
@lru_cache(None)
def geom(name):
    bb=[]
    for row in files[name].splitlines():
        v=row.split()
        if not v:continue
        if v[0]=='1':
            bb.extend(geom(' '.join(v[14:]).lower()) @ np.array(v[5:14],float).reshape(3,3).T + np.array(v[2:5],float))
        elif v[0] in ('3','4'):
            bb.extend(np.array(v[2:],float).reshape(-1,3))
    return np.array(bb).reshape(-1,3)
beam=geom('43857.dat')
assert all(ref in files['43857.dat'] for ref in ['0 10 10 1 0 0 0 -1 0 0 0 -1 peghole.dat','0 10 -10 1 0 0 0 -1 0 0 0 -1 peghole.dat'])
# Move bearing hole local z=+10 to origin; other pin hole is 8 mm away.
beam[:,2]-=10
Ax={}
for part,half in [('3706.dat',59.5),('3707.dat',80)]:
    A=geom(part)
    assert np.allclose([A[:,0].min(),A[:,0].max()],[-half,half]), (part,A.min(0),A.max(0))
    A=A[:,[1,2,0]]*.4
    assert np.max(np.linalg.norm(A[:,:2],axis=1)) < 2.5
    Ax[part]=A
def transformed(theta,pt):
    c,s=round(np.cos(theta),8),round(np.sin(theta),8)
    return (beam[:,[0,2,1]]*.4) @ [[c,s,0],[-s,c,0],[0,0,1]] + pt
def roots(x):
    d=json.loads(subprocess.check_output(['node',str(ext),str(r),str(x)]))
    return {p['id']:np.asarray(p['positions']).reshape(-1,3) for p in d['inherited']}
p,q=roots(0),roots(48)
roll={}; static={}
for k,v in p.items():
    dv=q[k]-v
    assert np.allclose(dv,dv[0],atol=1e-7)
    l=np.minimum(v.min(0),q[k].min(0)); h=np.maximum(v.max(0),q[k].max(0))
    if k.startswith(('x-p-','x-n-','z-p-','z-n-')) and not k.endswith(('-turntable-base','-motor','-pinion')):
        i=0 if k.startswith('x-') else 2
        roll[k]=(i,l[i],h[i],np.linalg.norm(np.delete(v,i,1),axis=1).max())
    else: static[k]=(l,h)
assert len(roll)==92 and len(static)==106
def test(l,h):
    ll={k:float(max((l-hi).max(),(lo-h).max())) for k,(lo,hi) in static.items()}
    for k,(i,lo,hi,R) in roll.items():
        d=np.delete(np.maximum(np.maximum(l,-h),0),i)
        ll[k]=float(max(l[i]-hi,lo-h[i],np.linalg.norm(d)-R))
    return min(ll.items(),key=lambda x:x[1])
# Drawn shoulder Z112. Reservation screen, not coupling depth.
Y=-46; X=56
rack=[[-24,-64,68],[128,-55.9998,76]]
def cluster(y):
    opts={}
    for z,n in itertools.product((80,88,96,104),range(4)):
        v=transformed(n*np.pi/2,np.array([X,y,z]))
        lo,hi=v.min(0),v.max(0)
        k,frame_gap=test(lo,hi)
        rack_gap=max((lo-rack[1]).max(),(np.array(rack[0])-hi).max())
        # AABB separation against gear's known extruded face envelope (72 +/- 1.9 mm),
        # not against a pretend solid gear disk.
        gear_gap=lo[2]-(72+1.9)
        body_gap=112-hi[2]
        # Rotation maps hole at local z=-10 to the following in-plane offset.
        c,s=round(np.cos(n*np.pi/2)),round(np.sin(n*np.pi/2))
        extra_pin=[X+8*s,y-8*c,z]
        opts[z,n]=dict(z=z,rotation_quarter_turns=n,anchor_hole=extra_pin,
            inherited_envelope=round(frame_gap,6),near_inherited=k,rack_envelope=round(float(rack_gap),6),
            gear_face=round(float(gear_gap),6),shoulder_plane=round(float(body_gap),6))
    good=lambda a:min(a[i] for i in ('inherited_envelope','rack_envelope','gear_face','shoulder_plane'))>1e-5
    # Pair uses same orientation so that its second holes align to one possible rail.
    pairs=[]
    for (z0,z1),n in itertools.product(itertools.combinations((80,88,96,104),2),range(4)):
        if z1-z0<16:continue
        if good(opts[z0,n]) and good(opts[z1,n]):
            pairs.append([z0,z1,n])
    # Whole, unmodified 6L / 8L at each 8 mm shaft indexing choice.
    # It needs to cover gear and both journals, but no overlap with guessed servo output
    # is accepted as a coupling. Shaft overlap with the rack is also compared.
    axle=[]
    for (part,A),z in itertools.product(Ax.items(),(88,96,104,112)):
        v=A+[X,y,z]
        lo,hi=v.min(0),v.max(0); k,gap=test(lo,hi)
        axle.append(dict(part=part,centerZ=z,ends=np.round([lo[2],hi[2]],6).tolist(),
                         inherited_gap_mm=round(gap,6),nearest=k,
                         covers_gear_and_both_80_104=bool(lo[2]<=70.1 and hi[2]>=108),
                         end_beyond_shoulder_plane_mm=round(float(hi[2]-112),6)))
    return dict(Y=y,journals=list(opts.values()),bearing_pairs_same_clocking_16mm_min=pairs,axle_options=axle)
results=[cluster(y) for y in (-46,-45.9)]
for x in results:
    assert len(x['bearing_pairs_same_clocking_16mm_min'])==7
    assert [80,104,2] in x['bearing_pairs_same_clocking_16mm_min']
    short=next(o for o in x['axle_options'] if o['part']=='3706.dat' and o['centerZ']==88)
    assert short['ends']==[64.2,111.8] and short['covers_gear_and_both_80_104']
print(json.dumps(dict(beam='43857.dat',axles=list(Ax),results=results,
    scope='Nominal stock meshes, installed broad-phase only. Both beam anchoring holes remain free; retention, actual cross-axle coupling and assembly order remain unsigned.'),indent=2))
