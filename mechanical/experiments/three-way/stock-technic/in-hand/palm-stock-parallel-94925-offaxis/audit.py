"""Native fixed-hole radial veto. No commands outside read-only repository paths."""
from pathlib import Path
from zipfile import ZipFile
from functools import cache
from hashlib import sha256
import json, sys
import numpy as np

def verify(path, digest):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=digest:
        raise SystemExit(f"wrong source SHA: {path}")
    return blob

def refs(data):
    for l in data.splitlines():
        q=l.split()
        if q and q[0]=='1':
            yield (" ".join(q[14:]).lower(), np.array(q[2:5],float),
                   np.array(q[5:14],float).reshape(3,3))

def loader(table):
    @cache
    def mesh(k):
        out=[]
        for l in table[k].splitlines():
            a=l.split()
            if not a: continue
            if a[0]=='1':
                name,d,M=next(refs(l))
                out.extend(mesh(name) @ M.T + d)
            elif a[0] in ('3','4'):
                t=np.asarray(a[2:],float).reshape(-1,3)
                out.append(t[[0,1,2]])
                if a[0]=='4': out.append(t[[0,2,3]])
        return np.asarray(out).reshape(-1,3,3)
    return mesh

root=Path(sys.argv[1])
mp=root/'mechanical/inputs/baseline-machine-899.mpd'
zipname='mechanical/experiments/three-way/stock-technic/four-arm/axial/ldraw/94925.zip'
raw=verify(mp,'5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56')
zp=root/zipname
verify(zp,'6ef499040006252e8bfdf2359143be3d9a44d7d2d0e833803abb2eecef544e70')
table={n.lower():b for n,b in (f.split('\n',1) for f in raw.decode().replace(chr(92),'/').split('0 FILE ')[1:])}
with ZipFile(zp) as z:
    gt={n.split('/',1)[-1].lower():z.read(n).decode('utf-8-sig').replace(chr(92),'/')
        for n in z.namelist() if n.lower().endswith('.dat')}
mk=loader(table)
g=loader(gt)('94925.dat')*.4
pin=mk('6558.dat')*.4
rgear=np.linalg.norm(g[:,:,:2],axis=2).max()
rpin=np.linalg.norm(pin[:,:,1:],axis=2).max()
# Gear faces are native Z=+/-4; for the conservative full X stop gate
# separately report the max R of triangles touching an outer 4..2.4 mm slab.
outer=[np.linalg.norm(g[(sg*g[:,:,2]>=2.4-1e-10).any(axis=1)][:,:,:2],axis=2).max()
       for sg in (-1,1)]
assert np.allclose(outer,[4.8,4.8])
E=np.eye(3)
A=np.diag([1.,-1.,-1.])
M=np.array([E[1],-E[0],E[2]])
P={}
c2=[]
for f,t,B in refs(table['64179.dat']):
    if f!='s/64179s01.dat':
        continue
    for f2,u,C in refs(table[f]):
        if f2!='connhole.dat':
            continue
        c2.append((t+B@u,B@C@E[1]))
assert len(c2)==8 and np.allclose([abs((v@A@M)[0]) for _,v in c2],1.)
for x in (72.,104.):
    cent=np.array([x,-72.,8.])
    P[x]={tuple((.4*c@A@M+cent).tolist()) for c,_ in c2}
results=[]
for zz in (0.,16.):
    for x in P:
        a=np.array([x,-88.,zz])
        assert tuple(a) in P[x] # cannot borrow gear's own X bore
        remaining=sorted((p, float(np.linalg.norm(np.asarray(p)-a)))
                         for p in P[x] if p!=tuple(a))
        d=min(v for _,v in remaining)
        nearest=[p for p,v in remaining if v==d]
        assert d==16.
        results.append({'gear_z_mm':zz,'plate_x_mm':x,'nearest_true_off_axis_drills_mm':nearest,
                        'true_nearest_separation_mm':d,
                        'full_body_radial_gap_lower_mm':d-rgear-rpin,
                        'end_face_radial_gap_lower_mm':d-max(outer)-rpin})
assert min(v['full_body_radial_gap_lower_mm'] for v in results)>4.13
print(json.dumps({'status':'HOLD_OFF_AXIS_DIRECT_PIN_CANNOT_REACH_OEM_GEAR',
                  'actual_thrust_part':'6558.dat','actual_gear':'94925.dat',
                  'gear_full_max_radius_mm':rgear,'gear_outer_axial_slab_radius_mm':outer,
                  'pin_full_max_radius_mm':rpin,'tested_fixed_holes':{x:sorted(P[x]) for x in P},
                  'results':results,'scope':'Nothing can touch on these direct offset axes at any gear/pin phase or X offset even if neighboring holes were vacant. The closest holes are in fact occupied in the fixed study. Does not rule out a true newly rooted overhung thrust feature; does not certify dynamic torque, play, axle escape, retention, or hardware.'},
                indent=2))
