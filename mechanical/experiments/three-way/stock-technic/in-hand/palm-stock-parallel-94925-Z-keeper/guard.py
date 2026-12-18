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


# Certify face overlap against Z translation for every angular interval in the prior +/-5.125 step range.
# This is not a coupled pivot/float stop derivation. All faces are selected from OEM triangles.
buffer=bind('GEOSBuffer_r',[P,P,D,I],P)
boundary=bind('GEOSBoundary_r',[P,P],P)
ptons=bind('GEOSPointOnSurface_r',[P,P],P)
dist=bind('GEOSDistance_r',[P,P,P,C.POINTER(D)],I)
def geo_xy_at_z(mesh,z):return pu(mesh[:,:,[2,0,1]],z)
unit=d['mk']('14720.dat')*.4@d['A']@np.array([E[0],E[2],-E[1]])
shield=d['mk']('14720.dat')*.4@d['A']@np.array([E[1],E[2],E[0]])+[0.,16.,0.]
inner=d['mk']('15100.dat')*.4@d['A']@np.array([-E[1],E[2],-E[0]])
for sg in (-1,1):
 for kind,mov_x,fix_mesh,fix_x in (('outside',sg*4.,shield,-sg*3.6),
                                ('inside',-sg*3.6,inner,sg*4.)):
  g0=unit[np.max(np.abs(unit[:,:,2]-mov_x),axis=1)<1e-8]
  fx=geo_xy_at_z(fix_mesh,fix_x)
  edge=boundary(cx,fx)
  reduced=buffer(cx,fx,-.10,16)
  step=.25
  amax=5.125
  R=float(np.max(np.linalg.norm(g0[:,:,:2],axis=2)))
  motion=2*R*math.sin(math.radians(step/2.)/2.)
  mins=[float('inf'),float('inf')];fail=[]
  for angle in np.arange(-5.125,5.125+.001,step):
   a=math.radians(float(angle));rot=np.array([[math.cos(a),-math.sin(a),0.],
              [math.sin(a),math.cos(a),0.],[0.,0.,1.]])
   gp=geo_xy_at_z(g0@rot.T,mov_x)
   overlap=its(cx,gp,reduced)
   f=ar(overlap)
   v=D()
   if f<1e-8:
    fail.append((float(angle),'area',f));continue
   hit=ptons(cx,overlap)
   assert dist(cx,hit,edge,C.byref(v))==1
   if v.value<=motion:
    fail.append((float(angle),'distance',v.value));continue
   mins[0]=min(mins[0],f);mins[1]=min(mins[1],v.value)
  assert not fail
  print('Z angular true planar margin',sg,kind,ar(fx),mins, 'motion bound',motion,'failed',fail,flush=True)
