"""Check physical clip-ridge stations for three stock connector pins in a spaced stack."""
from contextlib import redirect_stdout
import io,runpy,json
import sys
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
geom=m['geom']; files=m['files']
# Pull lathe section landmarks from original primitives instead of assuming 3L clips at ends.
def transforms(part):
    for l in files[part].splitlines():
        a=l.split()
        if a and a[0]=='1':
            yield np.array(a[2:5],float),np.array(a[5:14],float).reshape(3,3),a[-1].lower()
assert any(n=='4-4cyli.dat' and np.allclose(v,[0,0,0]) and M[1,1]==2 and M[0,0]==8 for v,M,n in transforms('peghole.dat'))
# 6.5 LDU end-ridge cylinders. Find their axial bands after exact native part transforms.
spec=['2780.dat','6558.dat','32054.dat']
ridge={}
for name in spec:
    sections=[]
    for v,M,n in transforms(name):
        if not n.startswith('confric'):continue
        for c,N,s in transforms(n):
            rad=np.linalg.norm(N[:,0]); span=np.linalg.norm(N[:,1])
            if s=='3-8cyli.dat' and abs(rad-6.5)<.001 and abs(span-2)<.001 and abs(c[1]+20)<1e-6:
                sections.append(tuple(sorted(((v+M@c)[0]*.4,(v+M@(c+N[:,1]))[0]*.4))))
    rr=sorted(set((round(a,5),round(b,5)) for a,b in sections))
    assert len(rr)==(1 if name=='32054.dat' else 2),(name,rr)
    ridge[name]=rr
assert ridge['2780.dat']==[(-8.,-7.2),(7.2,8.)]
assert ridge['6558.dat']==[(-12.,-11.2),(11.2,12.)]
assert ridge['32054.dat']==[(11.2,12.)]
# This part instead uses a bush shoulder with radius 9 LDU: larger than R8 recess.
assert any(np.allclose(v,[-10,0,0]) and np.linalg.norm(M[:,0])==9 and n=='4-4edge.dat' for v,M,n in transforms('32054.dat'))
# Clip ring fits inside an original R8 recess, nominal 0.8 mm deep.
def recesses(st):
    # outer faces of guide and 6536 block, with +Y pointing out of guide
    return [(-52.,-51.2), (st+12-.8,st+12)]
def pos(w,r):
    return (w[0]-r[0],w[1]-r[1])
result=[]
for y in (-46.,-45.9):
    seat=recesses(y)
    span=round(seat[1][1]-seat[0][0],6)
    row=dict(gear_axis_Y=y,outer_face_separation_mm=span,outer_recesses_mm=seat,candidates=[])
    for name in spec:
        native=ridge[name]
        if name=='32054.dat':
            a,b=native[0]
            for flip in [False,True]:
                # With shoulder flush on near face the terminal ring span remains 16 mm.
                # Sliding to seat the far ring would require shifting the shoulder past the blocking face.
                row['candidates'].append(dict(part=name,reversed=flip,shoulder_to_end_ridge_outer_mm=12-(-4),
                    remaining_reach_mm=round(16-span,6),simultaneous_full_ring_seat=False))
            continue
        for flip in [False,True]:
            a,b=tuple(((-v,-u) for u,v in native[::-1])) if flip else native
            u,v=pos(seat[0],a),pos(seat[1],b)
            l,h=max(u[0],v[0]),min(u[1],v[1])
            row['candidates'].append(dict(part=name,reversed=flip,end_ridges_local_mm=[a,b],
                ridge_outer_span_mm=round(b[1]-a[0],6),
                symmetric_position_mismatch_mm=round(max(0,l-h)/2,6),
                simultaneous_full_ring_seat=bool(l<=h+1e-8)))
    assert not any(x['simultaneous_full_ring_seat'] for x in row['candidates'])
    result.append(row)
print(json.dumps(dict(scope='Necessary positive two-end clip seat only. No friction/force assumption; interior ribs/collars may impose extra constraints.',
  cross_pin_gap_result=result),indent=2))
