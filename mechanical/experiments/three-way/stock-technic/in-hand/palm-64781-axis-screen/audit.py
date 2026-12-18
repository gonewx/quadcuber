"""First corridor screen for an unmodified 64781 in a frozen palm pose."""
import hashlib,json,runpy,subprocess,sys
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile
import numpy as np
r=Path(sys.argv[1])
stock=r/'mechanical/experiments/three-way/stock-technic'
archive=stock/'four-arm/axial/ldraw/64781.zip'
native=stock/'turntable/correction/native_check.py'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=="26dd0f05a5b9a4336833ec6796740137a5e3095da12435e9722889c7abec0ff7"
assert hashlib.sha256(native.read_bytes()).hexdigest()=="85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb"
cross=runpy.run_path(str(native))['crossing']
extract=Path(sys.argv[2])
assert hashlib.sha256(extract.read_bytes()).hexdigest()=="d248ef86b012ff0d2c722a0194c1c6069aed71af0f571ac59a739d7520213638"
ctx=json.loads(subprocess.check_output(['node',str(extract),str(r)]))
assert len(ctx['inherited'])==198
assert all(ctx['pose'][k]==48 for k in ('x-p-slide','x-n-slide','z-p-slide','z-n-slide'))
g={p['id']:np.array(p['positions']).reshape(-1,3,3) for p in ctx['inherited']}
fixed={p['id'] for p in ctx['inherited'] if p['group'] in ('original_palm_static','original_center_unchanged')}
with ZipFile(archive) as z:
    files={n.removeprefix('parts/').removeprefix('p/').lower():z.read(n).decode() for n in z.namelist() if n.endswith('.dat')}
@lru_cache(None)
def load(name):
    out=[]
    for s in files[name].splitlines():
        t=s.split()
        if not t:continue
        if t[0]=='1':
            out.extend(load('/'.join(t[14:]).replace(chr(92),'/').lower())@np.asarray(t[5:14],float).reshape(3,3).T+np.asarray(t[2:5],float))
        elif t[0] in ('3','4'):
            verts=np.asarray(t[2:],float).reshape(-1,3)
            out.append(verts[:3])
            if len(verts)==4:out.append(verts[[0,2,3]])
    return np.asarray(out).reshape(-1,3,3)
# Correct Y-up conversion: tooth tips have negative local Y.
rack=load('64781.dat')*[.4,-.4,-.4]
def bounds(shape):
    return np.array([shape.min((0,1)),shape.max((0,1))])
def intersect(a,b):
    return ((a[0]<b[1]-1.e-8)&(b[0]<a[1]-1.e-8)).all()
local=bounds(rack)
assert np.allclose(local[:,0],[-52,52])
boxes={k:bounds(v) for k,v in g.items()}
ans={}
for y in (-60,-52,-44,-36):
    for z in (48,56,64,72):
        a=np.array([28,y,z])
        sweep=local+a+np.array([[0,0,0],[48,0,0]])
        broad=sorted(k for k,b in boxes.items() if intersect(sweep,b))
        first={}
        for dx in sorted(set(range(0,49,4))|{1,2}):
            sample=rack+a+[dx,0,0]
            for k in broad:
                if k in first:continue
                witness=cross(sample,g[k])
                if witness is not None:first[k]=[dx,np.asarray(witness).round(7).tolist()]
        ans[f"{y}:{z}"]={'envelope':sweep.round(6).tolist(),'fixed_envelope_candidates':[k for k in broad if k in fixed],
                        'all_snapshot_envelope_candidates':broad,'strict_sample_witnesses':first}
assert any('wrist-column48-48' in v['strict_sample_witnesses'] for v in ans.values())
print(json.dumps({'fixedRootCount':len(fixed),'frozenPose':ctx['pose'],'rackLocalGuidedBoundsMm':local.round(6).tolist(),
 'conditions':'No verified new carrier, orientation support, 3648b, Geekservo shell, lock, moving cup synchrony or assembly. A mesh sample intersection rules out only that path. Empty broad phase is limited to the frozen verified stock geometry.',
 'cases':ans},indent=2,sort_keys=True))
