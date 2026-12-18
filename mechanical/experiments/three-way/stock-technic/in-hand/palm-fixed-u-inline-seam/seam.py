"""Test whether separating the original twin fixed guides in place can preserve interface coverage."""
import io,json,runpy,sys
from contextlib import redirect_stdout
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
a=np.asarray(m['p']['z-guide-1--1']);b=np.asarray(m['p']['z-guide-1-1'])
assert np.allclose(a.min(0)[:2],[44.4,-52.]) and np.allclose(b.min(0)[:2],[44.4,-52.])
vin=3.6
# Two original guides contain holes at +/-56 mm from their centres. The standard grid is 8 mm.
staging=[]
for shift in range(0,41,8):
    allpos=[]
    body_ranges=[]
    for sign,c,q in [(-1,-48,a),(1,48,b)]:
        origin=c+sign*shift
        allpos.extend([origin+i for i in range(-56,57,8)])
        body_ranges.append([float(q[:,2].min()+sign*shift),float(q[:,2].max()+sign*shift)])
    A,B=body_ranges
    A=list(np.round(A,6));B=list(np.round(B,6))
    ends_missing=[v for v in range(-104,105,8) if v not in allpos]
    staging.append(dict(rebase_mm=shift,ends_mm=[A,B],material_separation_mm=round(B[0]-A[1],6),
                        absent_original_hole_stations_mm=ends_missing,
                        middle_twin_fixture_Z_minus8_and_plus8_both_exist=all(z in allpos for z in [-8,8])))
assert next(r for r in staging if r['material_separation_mm']>0 and r['rebase_mm']==16)['absent_original_hole_stations_mm']==[0]
assert all(r['material_separation_mm']<=0 for r in staging if r['rebase_mm']<16)
# Exact native body collisions at a held pose versus all non-replaced pieces.
kernel=runpy.run_path(str(m['r']/'mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py'))
tested=[]
for label,world in [('closed',m['p']),('withdrawn',m['q'])]:
    for sign,k in [(-1,'z-guide-1--1'),(1,'z-guide-1-1')]:
        mesh=(world[k]+[0,0,sign*16]).reshape(-1,3,3)
        wrong=[]
        for n,pts in world.items():
            if n in ('z-guide-1--1','z-guide-1-1'):continue
            P=pts.reshape(-1,3,3)
            if kernel['gap'](mesh,P)>=-1e-8:continue
            point=kernel['crossing'](mesh,P)
            if point is not None:wrong.append(dict(with_part=n,point_mm=np.round(point,6).tolist()))
        tested.append(dict(pose=label,rail=k,intersections=wrong))
print(json.dumps(dict(scope='Necessary geometric datum test at preserved X/Y. No stock anchor or side-cup motion promoted.',
     initial_duplicate_overlap_mm=23.2, result=staging,shift_16_installed_native_screen=tested),indent=2))
