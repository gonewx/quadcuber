"""Map real cross-block axes to guide holes; screen candidate anchors, not pin insertion."""
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
import io,sys,runpy,json
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
geom=m['geom']; files=m['files']; test=m['test']; journal=m['transformed']
b=np.array(geom('6536.dat'))*.4
assert '1 16 0 20 10 1 0 0 0 0 1 0 -1 0 peghole.dat' in files['6536.dat']
assert '1 16 0 0 0 0 0 -1 0 1 0 1 0 0 bush0.dat' in files['6536.dat']
# 6536 local X is the axle; local Y gives pin-center offset; local Z is pin normal.
# Rotate without reflecting: local X -> -Z, local Y -> -X, local Z -> +Y.
M=np.array([[0,0,-1],[-1,0,0],[0,1,0]])
assert round(np.linalg.det(M))==1
root=m['p']['z-guide-1-1']
guide_lo,guide_hi=root.min(0),root.max(0)
assert np.allclose([guide_lo[1],guide_hi[1]],[-52,-44])
assert len([l for l in files['32278.dat'].splitlines() if l.startswith('1 16 ') and l.endswith(' beamhole.dat')])==14
guide_z=np.arange(-8,105,8)
rack=np.array(m['rack'])
def inspect(y,z):
    c=np.array([56,y,z]); poly=b@M+c
    lo,hi=poly.min(0),poly.max(0)
    pin=c+np.array([-8,0,0])
    # For Y-facing pin, distance through air between genuine axial beam end faces.
    facegap=(lo[1]-guide_hi[1]) if y>-48 else (guide_lo[1]-hi[1])
    k,pack=test(lo,hi)
    r=max((lo-rack[1]).max(),(rack[0]-hi).max())
    return dict(Z=z,anchor_axle_center=c.tolist(),cross_block_pin_axis_origin=pin.tolist(),
      native_guide_axis_matches=bool(z in guide_z),closest_inherited=k,
      inherited_aabb_margin_mm=round(pack,6),guide_face_distance_mm=round(float(facegap),6),
      rack_aabb_margin_mm=round(float(r),6),bounds=np.round([lo,hi],6).tolist())
# Two 6536 blocks toward each other, in the 24 mm span.
rr={}
for st in (-46.,-45.9):
    y=st+8
    s=[inspect(y,z) for z in (72,88,96,112)]
    rr[str(st)]=s
    assert all(o['native_guide_axis_matches'] for o in s[1:3])
    assert all(o['inherited_aabb_margin_mm']>.1 and o['rack_aabb_margin_mm']>0 for o in s[1:3])
    assert all(o['guide_face_distance_mm'] >= 2 for o in s[1:3])
    assert not s[-1]['native_guide_axis_matches']
    # Journal centres at 80/104. Installed axle-mouth planes (fixed Z normal),
    # the axial bounds touch; only the intended coaxial fastener can close the force path.
    v=[journal(np.pi,[56,st,z]) for z in (80,104)]
    gaps=[s[1]['bounds'][0][2]-float(v[0][:,2].max()),
          float(v[1][:,2].min())-s[2]['bounds'][1][2]]
    assert np.allclose(gaps,[0,0]), gaps
    for k,gg in zip((1,2),gaps):
        s[k]['journal_face_distance_mm']=round(gg,6)
print(json.dumps(dict(guide='z-guide-1-1 / 32278.dat',cross_block='6536.dat',
    results=rr,scope='Coaxial native receiver positions and conservative installed envelopes only. No stock fastener seating, frame antirotation, assembly or load claim.'),indent=2))
