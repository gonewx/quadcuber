import sys,contextlib,io,runpy,math,ctypes as C,re,json
from pathlib import Path
here=Path(__file__).resolve().parent
assert len(sys.argv)==2
base=str(Path(sys.argv[1]).resolve())
import numpy as np
sys.argv=['x',base]
with contextlib.redirect_stdout(io.StringIO()): d=runpy.run_path(str(here.parent/'palm-stock-parallel-94925-offaxis'/'audit.py'))
g=d['g']@d['A'];E=d['E']; M=E[[1,2,0]]; cap=d['mk']('43857.dat')*.4@d['A']
L=C.CDLL('libgeos_c.so.1')
def bind(k,arg,ret):
 f=getattr(L,k);f.argtypes=arg;f.restype=ret;return f
P=C.c_void_p; S=C.c_char_p; D=C.c_double; I=C.c_int
cx=bind('GEOS_init_r',[],P)()
rd=bind('GEOSWKTReader_create_r',[P],P)(cx)
writer=bind('GEOSWKTWriter_create_r',[P],P)(cx)
bind('GEOSWKTWriter_setRoundingPrecision_r',[P,P,I],None)(cx,writer,10)
gr=bind('GEOSWKTReader_read_r',[P,P,S],P);wr=bind('GEOSWKTWriter_write_r',[P,P,P],P)
uni=bind('GEOSUnaryUnion_r',[P,P],P)
its=bind('GEOSIntersection_r',[P,P,P],P)
area=bind('GEOSArea_r',[P,P,C.POINTER(D)],I)
def wkt(s):
 return gr(cx,rd,s.encode())
def dump(p):
 o=wr(cx,writer,p)
 v=C.string_at(o)
 bind('GEOSFree_r',[P,P],None)(cx,o)
 return v.decode()
def ar(p):
 a=D();assert area(cx,p,C.byref(a))==1;return a.value
def pu(T,x):
 W=T[np.max(np.abs(T[:,:,0]-x),axis=1)<1e-8]
 def ring(t):
  u=np.round(t[:,1:],10)
  if abs(np.linalg.det((u[1:]-u[:1])))<1e-10:return None
  return '(('+','.join(f'{p[0]} {p[1]}' for p in list(u)+[u[0]])+'))'
 v=[r for t in W if (r:=ring(t))]
 return uni(cx,wkt('MULTIPOLYGON ('+','.join(v)+')'))


K=runpy.run_path(base+'/mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py')['crossing']
Fix=d['mk']('64179.dat')*.4@d['A']@np.array([E[1],-E[0],E[2]])
XH=d['mk']('14720.dat')*.4@d['A']@np.array([E[1],E[2],E[0]])
LP=d['mk']('6558.dat')*.4@d['A']@np.array([E[2],-E[0],-E[1]])
SE={}
for s in (-1.,1.):
 ix=((s*LP[:,:,2]).min(axis=1)>=11.18-1e-8)&((s*LP[:,:,2]).max(axis=1)<=12.000001)
 SE[s]=LP[ix]
 print('NATIVE distal end lip own mesh',s,len(SE[s]),
       SE[s].min(axis=(0,1)).tolist(),SE[s].max(axis=(0,1)).tolist(),flush=True)
for z,sg in ((0.,-1),(16.,1)):
 h=XH+[88.,-72.,z+32.*sg]
 for x in (72.,104.):
  c=np.array([x,-72.,z+24.*sg])
  ff=Fix+[x,-72.,8.]
  o=SE[sg]+c;i=SE[-sg]+c
  print('CATCHER native separate lip mating pull',z,x, 'park',
        K(o,h),K(i,ff),'relative pull to inside/outside .025',
        K(o-sg*.025*E[2],h),K(i+sg*.025*E[2],ff),
        'other shift .025',K(o+sg*.025*E[2],h),K(i-sg*.025*E[2],ff),flush=True)
