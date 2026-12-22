"""Historical c5835d X-layer screening, not physical release.
Usage: python -B screen-historical-x-layer.py /historical/mechanical /directory/containing/geometry.py
Arm vs ideal cube only; detects strict crossings, not containment/coplanarity.
Turned layer moving in phase is an assumption, not a claim about force/grip.
"""
import sys, hashlib
from pathlib import Path
import numpy as np
assert len(sys.argv)==3, __doc__
root=Path(sys.argv[1])
for f,sha in [('candidate.py','8d8afb59e15e700b29d38a89e32537cba37298ad'),
              ('inputs/baseline_model.py','aae1f20d27b32b565268c822996623e05d6a838f')]:
 data=(root/f).read_bytes()
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha, f
sys.path[:0]=sys.argv[1:]
import candidate as C,geometry as G
D=np.diag([1.,-1.,-1.]); origin=[0,140,0]
def box(lo,hi):
 v=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
 return v[np.array([(a,b,c) for i,j,k,l in [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)] for a,b,c in ((i,j,k),(i,k,l))])]
layers=[box([lo,-28,-28],[hi,28,28]) for lo,hi in [(-28,-28/3),(-28/3,28/3),(28/3,28)]]
V0={a:[(p.name,p.head,C.world(p)@(D@C.m.ARM_ROT[a]).T) for p in C.module(0,90 if a in 'RL' else 0)] for a in C.m.ARMS}
for d in [0,10,20,30,40,50,60,70,80,90]:
 for k in (-1,1):
  xrot=C.m.rot_x(k*d); ll=layers[:2]+[layers[2]@xrot.T]
  P=D@C.m.ARM_ROT['R']
  reference=C.module(0,90-k*d)
  assert len(reference)==len(V0['R'])==167
  assert all(np.allclose((mesh@xrot.T if h else mesh),C.world(q)@P.T)
             for (_,h,mesh),q in zip(V0['R'],reference))
  hits=[]
  for a in C.m.ARMS:
   for name,head,p in V0[a]:
    z=p@xrot.T if a=='R' and head else p
    for i,b in enumerate(ll):
     if name=='50945_nominal.dat' and i=={'L':0,'B':1,'F':1,'R':2}[a]:continue
     hit=G.strict(z,b)
     if hit:hits.append((a,name,i,(np.array(hit['world_mm'])+origin).tolist()))
  print(d,k,len(hits),hits[:2],flush=True)
