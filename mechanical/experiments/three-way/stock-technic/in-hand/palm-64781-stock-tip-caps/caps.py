"""First closed axle-tip stops on the original 8 mm lattice."""
from contextlib import redirect_stdout
import io,json,itertools,runpy,sys
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
v=m['geom']('32316.dat')[:,[1,0,2]]*.4
test=m['test']; rr=np.array(m['rack'])
assert np.allclose([max(v[:,1]),min(v[:,1])],[3.6,-3.6])
def geom(y,z,part='32316.dat'):
    W=m['geom'](part)[:,[1,0,2]]*.4
    assert np.allclose([max(W[:,1]),min(W[:,1])],[3.6,-3.6])
    X=W+[48,y,z]
    L=X.min(0);H=X.max(0)
    o,g=test(L,H)
    rg=float(max((L-rr[1]).max(),(rr[0]-H).max()))
    return dict(Z=z,nearest=o,inherited_gap=round(g,6),rack_gap=round(rg,6),minY=round(float(L[1]),6),maxY=round(float(H[1]),6))
c=[]
for gy,lo,hi in itertools.product((-46.,-45.9),(-72,-64),(-24,-16,-8)):
    # Axle can slide until it hits a horizontal load-bearing cap. With collars removed
    # in this alternative model, the test requires >=6 mm engagement in each hole
    # at both hard end positions; it does not prove a convenient amount of axial play.
    p0=lo+3.6; p1=hi-3.6
    faces=[(-52.,-44.),(gy+4,gy+12)]
    free=round(p1-p0-32,6)
    engaged=[]
    for a,b in faces:
        witness=[]
        for l,h in ((p0,p0+32),(p1-32,p1)):
            witness.append(max(0,min(b,h)-max(a,l)))
        engaged.append(round(min(witness),6))
    for z0,z1,top_part in itertools.product((88,96,104),(88,96,104),('32316.dat','32449.dat')):
        floor=geom(lo,z0); ceiling=geom(hi,z1,top_part)
        geom_ok=all(min(q['inherited_gap'],q['rack_gap'])>0 for q in [floor,ceiling])
        c.append(dict(gear_y=gy,bottom_y=lo,top_y=hi,bottom=floor,top=ceiling,top_part=top_part,
                      axial_travel_mm=free,minimum_host_hole_overlap_mm=engaged,
                      nominal_geom_and_6mm_hold=bool(geom_ok and free>=0 and min(engaged)>=6)))
win=[x for x in c if x['nominal_geom_and_6mm_hold']]
assert len(c)==216 and len(win)==12
assert all(row["top_part"]=="32449.dat" for row in win)
print(json.dumps(dict(part='32316 / 32449 rotated so holes run across X',
   trial_count=len(c),nominal_geom_and_overlap_count=len(win),passing=win,trial=c,
   scope='Installed axial-tip containment screen, using beam-face extremes and no collar friction, not bolt-on, no assembly or force validation.'),indent=2))
