"""Native two-plane bridges for the fixed-U anti-torque path, as-installed screen."""
from contextlib import redirect_stdout
import io,runpy,sys,itertools,json
from pathlib import Path
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
p=m['p']; q=m['q']; geom=m['geom']; loHi=m['test']

beam=geom('32523.dat')*.4
assert np.allclose(beam.min(0),[-3.6,-4,-11.6]) and np.allclose(beam.max(0),[3.6,4,11.6])
# Lower cage X +32, Y -24 has real vertical pegholes at Z +8 and -8.
# Fixed Z rail X +48,Y -48 has genuine holes at the same Z coordinates.
# Pair of 3L beams + original 8 mm-thick layers makes four layers.
bounds=dict(cage=[-28,-20],upper_tie=[-36,-28],lower_tie=[-44,-36],static_rail=[-52,-44])
base=np.array([40,-32,8])
beam=beam[:,[2,1,0]]
stack=[beam+base,beam+base+[0,-8,0]]
def sign_clear(x,g):
    L=x.min(0);U=x.max(0)
    lo=g.min(0);hi=g.max(0)
    return round(float(max((L-hi).max(),(lo-U).max())),6)
# Inspect remaining box overlaps at both frozen poses with actual triangle intersections.
repo=Path(sys.argv[1])
native=repo/'mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py'
crossing=runpy.run_path(str(native))['crossing']
def triangles(part):
    faces=[]
    for row in m['files'][part].splitlines():
        t=row.split()
        if not t:continue
        if t[0]=='1':
            tr=triangles(' '.join(t[14:]).lower())
            faces.extend(tr @ np.array(t[5:14],float).reshape(3,3).T+np.array(t[2:5],float))
        elif t[0] in ('3','4'):
            vv=np.array(t[2:],float).reshape(-1,3)
            faces.append(vv[:3])
            if t[0]=='4':faces.append(vv[[0,2,3]])
    return np.array(faces).reshape(-1,3,3)
B=triangles('32523.dat')*.4
report=[]
for hand in (-1,1):
    for front in (-1,1):
        S=[a*[hand,1,front] for a in stack]
        expected={'z-guide-1--1','z-guide-1-1',f'bottom-shell-rim0-h{-hand}'}
        state=[]
        for index,sk in enumerate(S):
            moving=(B[:,:,[2,1,0]]+base+[0,-8*index,0])*[hand,1,front]
            near=sorted((v,k) for k,g in p.items() if (v:=sign_clear(sk,g))<=1e-8)
            qcols=sorted((v,k) for k,g in q.items() if (v:=sign_clear(sk,g))<=1e-8)
            witnesses={}
            for name,pairs,vertices in [('closed',near,p),('withdrawn',qcols,q)]:
                out=[]
                for v,k in pairs:
                    if v>=0 or k in expected:continue
                    pt=crossing(moving,vertices[k].reshape(-1,3,3))
                    if pt is not None: out.append(dict(part=k,point_mm=np.round(pt,6).tolist()))
                witnesses[name]=out
            state.append(dict(bounds_mm=np.round([sk.min(0),sk.max(0)],6).tolist(),
                closed_frozen=[(k,v) for v,k in near],four_side_cups_withdrawn_48=[(k,v) for v,k in qcols],
                native_strict_intersections=witnesses, unexpected_strict_box_overlap=sorted({k for v,k in near+qcols if v<0 and k not in expected})))
        report.append(dict(hand=hand,front=front,stack=state))
shaft=geom('3705.dat')*.4;assert round(np.ptp(shaft[:,0]),6)==32
# Outer ends of nearest adjacent 16 mm stacks:
# each receiving pair can be attached independently, but two ties with a common hole in their
# middle at Z40 need a third seam and actual clip seats (not claimed by this bound).
print(json.dumps(dict(scope='Installed native non-corner 3L beams from the original OEM mesh; lower reaction cup and four columns unmodified. AABB negative is only a suspect pair; named native triangle intersections are separately recorded.',
                       intervals_Y_mm=bounds, layouts=report,axial_side_load_or_latch_verified=False),indent=2))
