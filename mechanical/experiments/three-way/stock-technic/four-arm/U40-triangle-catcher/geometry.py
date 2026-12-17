"""Native local geometry, reused pure triangle tests from the original fixed-media review."""

import math, hashlib, importlib.util, sys

from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

BASE = "dd9887f89cb694b91a218a5c93368be3f4a5aa34"

EPS=1e-6

H=28.; SEAM=H/3.; DISK=H*math.sqrt(2)

TOL=(.12,1.25,2.,.4)

def load(base):
 rows=[line.split('  ',1) for line in (HERE/'SOURCE-SHA256SUMS').read_text().splitlines()]
 for sh,rel in rows: assert hashlib.sha256((base/rel).read_bytes()).hexdigest()==sh,rel
 assert {p.name for p in (base/'mechanical/parts').glob('*.dat')}=={Path(q).name for _,q in rows if q.startswith('mechanical/parts/')}
 s=importlib.util.spec_from_file_location("reposition_native",base/'mechanical/candidate.py')
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 assert m.LDU_MM==.4 if hasattr(m,'LDU_MM') else True
 return m

def clip(poly,k,level,s):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  u,v=s*(a[k]-level),s*(b[k]-level)
  if u>=0:out.append(a)
  if u*v<0:out.append(a+(b-a)*(u/(u-v)))
 return out

def recthit(T,l,h,strict=True):
 eps=EPS if strict else 0.
 lo,hi=l+eps,h-eps
 ix=np.flatnonzero(np.all(T.max(axis=1)>=lo,axis=1)&np.all(T.min(axis=1)<=hi,axis=1))
 best=None
 for i in ix:
  s=list(T[i])
  for k in range(3):
   s=clip(clip(s,k,lo[k],1),k,hi[k],-1)
   if not s:break
  if s:
   v=np.mean(s,axis=0)
   if not strict:return(int(i),v.tolist())
   gap=float(np.minimum(v-l,h-v).min())
   if best is None or gap>best[0]:best=(gap,int(i),v.tolist())
 return best

def rU(a):
 c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
 return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def into_layer_T(T,a):
 c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
 return T@np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def moveN(T,dv,dw,phi,walk=0.):
 return T@rU(phi).T+[0.,dv,dw+walk]

def full_box(A,q):
 # For every true triangle, conservative sup displacement for every error in the independent box.
 # If a triangle can reach |W|>=seam, prove separation from the exact quarter-turn union disk.
 dv,dw,phi,walk=TOL;a=math.radians(phi);s=math.sin(a);c=1.-math.cos(a)
 out={}
 for i,(name,T0,d) in A.items():
  T=T0+q*d
  soft=name=='50945_nominal.dat'
  Y=np.abs(T[...,1]);Z=np.abs(T[...,2])
  bw=dw+(walk if soft else 0.)+Z*c+Y*s
  bv=dv+Y*c+Z*s
  lo=np.column_stack((T[...,0].min(1),(T[...,1]-bv).min(1)))
  hi=np.column_stack((T[...,0].max(1),(T[...,1]+bv).max(1)))
  rho0=np.linalg.norm(np.maximum(0.,np.maximum(lo,-hi)),axis=1)
  for side in (-1,1):
   zgap=SEAM-(side*T[...,2]+bw).max(1)
   rgap=rho0-DISK
   # Either a strict W-separation or a radial separation is sufficient; use the larger lower bound.
   value=np.maximum(zgap,rgap); j=int(np.argmin(value)); k=f'{side}:{("soft" if soft else "hard")}'
   if k not in out or out[k]['sufficient_lower_bound_mm']>value[j]:
    out[k]=dict(sufficient_lower_bound_mm=float(value[j]),id=i,oem=name,triangle=j,
         axial_bound_mm=float(zgap[j]),radial_bound_mm=float(rgap[j]),
         all_parameter_domain_and_full_signed_quarter_half_union_clear=bool(value[j]>0))
 return out

def layer_bounds(side,h=H):
 lo=np.array([-h,-h,SEAM if side==1 else -H]);hi=np.array([h,h,H if side==1 else -SEAM])
 return lo,hi

def projCandidates(A,q,dv,dw,phi,side):
 d={}
 lo,hi=layer_bounds(side)
 for i,(name,T,x) in A.items():
  soft=name=='50945_nominal.dat';z=np.sign(dw)*TOL[3] if soft else 0.
  T=moveN(T+q*x,dv,dw,phi,z)
  keep=(T[...,2].max(1)>lo[2])&(T[...,2].min(1)<hi[2])
  G=T[keep]; ix=np.flatnonzero(keep)
  if not len(G):continue
  r=np.linalg.norm(np.maximum(0.,np.maximum(G[...,:2].min(1),-G[...,:2].max(1))),axis=1)
  d[i]=(name,G[r<=DISK+1e-10],ix[r<=DISK+1e-10])
 return {i:x for i,x in d.items() if len(x[1])}

def occ(A,side,angle,extra=0.,strict=True):
 l,h=layer_bounds(side,H+extra)
 # Extra is rotation bound in radial plane only, not W.
 for i,(n,T,j) in A.items():
  G=into_layer_T(T,angle)
  w=recthit(G,l,h,strict)
  if w:
   ix=w[-2];p=w[-1];world=into_layer_T(np.array(p),-angle)
   return dict(id=i,part=n,triangle=int(j[ix]),world_point_mm=world.tolist(),layer_point_mm=p,
               cube_angle_deg=angle,angle_applied_about_W=True,minimum_strict_interior_depth_mm=w[0] if strict else None)
 return None

def first(A,side,sign):
 # Four-fold square permits reducing quarter and half signed sweeps to first 90 degrees.
 if not A:return dict(state='NO_TRIANGLE_POTENTIALLY_IN_DISK_AND_W_SLAB')
 ang=np.arange(0.,90.+.125,.25)
 checked=[]
 def interval(l,h,depth=0):
  mid=(l+h)/2; ext=2*DISK*math.sin(math.radians((h-l)/4))
  if occ(A,side,sign*mid,ext,False) is None:return None
  if depth==10:return [l,h]
  return interval(l,mid,depth+1) or interval(mid,h,depth+1)
 for i,t in enumerate(ang):
  val=occ(A,side,sign*t)
  if val:
   early=0. if not checked else checked[0][0]
   if not checked and i:
    early=float(ang[i-1])
   return dict(first_strict_sample_deg=sign*float(t),continuous_true_clear_before_abs_deg=early,
     sampled_interval_deg=.25,native_witness=val,range_scope="same sequence for first signed 90 and 180 due to the ideal solid square")
  if i+1<len(ang) and not checked:
   w=interval(t,ang[i+1])
   if w:checked.append(w)
 return dict(state='NO_STRICT_SAMPLE_AT_0p25_DEG',may_touch_start_interval_abs_deg=checked[0] if checked else None)

def prep(T):
 return (T,T.min(1),T.max(1),T[:,1]-T[:,0],T[:,2]-T[:,0])

def line_hit(T,Q):
 P,l,h,e1,e2=Q
 for i,f in enumerate(T):
  cand=np.flatnonzero(np.all((l<=f.max(0)+EPS)&(h>=f.min(0)-EPS),axis=1))
  if not len(cand):continue
  for j,a in enumerate(f):
   d=f[(j+1)%3]-a
   c=np.cross(d,e2[cand]);det=np.einsum('ij,ij->i',e1[cand],c); div=np.where(abs(det)>EPS,det,1.)
   sd=a-P[cand,0];u=np.einsum('ij,ij->i',sd,c)/div
   group=np.flatnonzero((abs(det)>EPS)&(u>EPS)&(u<1-EPS))
   if not len(group):continue
   g=np.cross(sd[group],e1[cand[group]]);v=g@d/div[group]
   t=np.einsum('ij,ij->i',e2[cand[group]],g)/div[group]
   sel=np.flatnonzero((v>EPS)&(u[group]+v<1-EPS)&(t>EPS)&(t<1-EPS))
   if len(sel):
    ix=int(sel[0])
    return int(i),int(cand[group[ix]]),(a+t[ix]*d).tolist()
 return None

def strict(A,B):
 if np.any(np.minimum(A.max((0,1)),B.max((0,1)))-np.maximum(A.min((0,1)),B.min((0,1)))<=EPS):return None
 q=line_hit(A,prep(B))
 if not q:
  r=line_hit(B,prep(A))
  if r:q=(r[1],r[0],r[2])
 return q if q is None else dict(new_triangle=q[0],old_triangle=q[1],world_mm=q[2])
