"""Two short OEM fork segments, same true wheel registration: finite negative CAD screen."""
import importlib.util,sys,numpy as np
import json
from pathlib import Path
from hashlib import sha256
here=Path(__file__).resolve().parent
prev=Path(sys.argv[4]).resolve() if len(sys.argv)>4 else here.parent/'B65-F141-return/audit.py'
prev_sha='af2fe8ccb87e724e7071b491b3ba4ca1dfaa156aac742d9604c8adcf51a7dd6f'
assert sha256(prev.read_bytes()).hexdigest()==prev_sha
s=importlib.util.spec_from_file_location('returnprobe',prev);u=importlib.util.module_from_spec(s);s.loader.exec_module(u)

C,B,M=u.C,u.u.B,u.M

from pathlib import Path
from hashlib import sha256
from functools import cache
import math
X=np.array([1.,0.,0.])
PN=u.u.root/'mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/p1'
hash0={'6632.dat':'a79de214f796e2cfcae6e2327e69ae0674f3a9727b64ab3d644203d18fde394a',
       '24316.dat':'9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'}
@cache
def native_mm(n):
 if n not in hash0:return C.mesh(n)*.4
 p=PN/'parts'/n
 assert sha256(p.read_bytes()).hexdigest()==hash0[n]
 out=[]
 for l in p.read_text().splitlines():
  q=l.split()
  if not len(q):continue
  if q[0]=='1':
   v=np.asarray(q[2:14],float);R=v[3:].reshape(3,3);out.extend(native_mm(q[14])@R.T+.4*v[:3])
  if q[0]=='3':out.append(.4*np.asarray(q[2:11],float).reshape(3,3))
  if q[0]=='4':
   z=.4*np.asarray(q[2:14],float).reshape(4,3);out.extend([z[[0,1,2]],z[[0,2,3]]])
 return np.asarray(out)
def station(q):
 F=u.u.module('F',q,0)
 v=F[137].rot
 rear=F[138].pos*.4;main=F[141].pos*.4;main[0]=0
 ax=F[142].pos*.4
 other=(rear+ax)*.5+4*v[:,2]
 assert np.allclose([main-rear,other-main,ax-other],np.repeat((8*v[:,2])[None],3,axis=0),atol=1e-9)
 return [rear,main,other,ax],v,F
def box(T):return u.u.box(T)
def idm(r):return u.u.idm(r)
def plates(q,outer=True):
 (rear,pivot,third,wheel),v,_=station(q)
 a=[]
 for sign in [-1,1]:
  a.append((f'short_front:{sign}','6632.dat','two holes forward from original F141',
            native_mm('6632.dat')@v.T+pivot+sign*6*X))
  b=10 if outer else 6
  a.append((f'short_rear:{sign}','41677.dat','F138 to F141',native_mm('41677.dat')@v.T+rear+sign*b*X))
 return a
def pin(n,q):
 (_,m,_,_),v,F=station(q)
 if n=='32054':
  p=F[141];R=p.rot@np.diag([-1.,-1.,1.]);return native_mm(n+'.dat')@R.T+m+4*X
 if n=='24316positive':
  p=F[141];return native_mm('24316.dat')@p.rot.T+m+.8*X
 if n=='24316negative':
  p=F[141];R=p.rot@np.diag([-1.,-1.,1.]);return native_mm('24316.dat')@R.T+m-.8*X
 raise ValueError(n)
def co_slot(q):
 (_,pivot,_,_),v,_=station(q)
 data=[]
 for s,i in [(-1,0),(1,2)]:
  A,B=plates(q,False)[i:i+2]
  for k in np.linspace(0.,2*math.pi,32,endpoint=False):
   p=pivot+3.05*(math.cos(k)*v[:,0]+math.sin(k)*v[:,2])+s*6*X
   a=u.x_sections(A[3],p[1:]);b=u.x_sections(B[3],p[1:])
   if a==b and a==[s*6-2,s*6+2]:
    data.append([s,p.tolist(),a,b]);break
 assert len(data)==2
 return data
def near_scope(q,phi):
 R=u.roll(phi)
 V=plates(q)
 bodies=list(u.base)+[('CUBE:0','ideal56','true wheel unchanged',u.u.CUBE)]
 bounds={}
 bs=[]
 for r in V:
  g=r[3]@R.T
  lo,hi=box(g);P,Q=u.u.packed(bodies)
  z=u.u.dist(lo,hi,P,Q);j=int(np.argmin(z))
  hit=[]
  for j1 in np.flatnonzero(z<1e-9):
   w=u.u.native(g,bodies[j1][3])
   if w:hit.append((idm(bodies[j1]),w))
  bs.append([idm(r),float(z[j]),idm(bodies[j]),hit])
 return bs
def native_fits(q):
 A=plates(q)
 F=u.u.arm('F',q,0)
 old=pin('32054',q)
 out={}
 for e in A:
  a=u.u.native(e[3],old)
  b=[]
  for i in (138,139,140,142,143,144):
   w=u.u.native(e[3],F[i][3])
   if w:b.append([idm(F[i]),w])
  out[e[0]]=dict(retained_F141_round_pin_mesh_strict=a,old_jaw_parts_also_intersect=b)
 return out

def headed(q):
 pos=pin('24316positive',q);neg=pin('24316negative',q)
 (_,c,_,_),_,_=station(q)
 z=float(c[2]+.1)
 a=u.x_sections(pos[..., [1,0,2]],[0.,z]);b=u.x_sections(neg[..., [1,0,2]],[0.,z])
 assert len(a)==2 and len(b)==2 and np.allclose(a,b) and a[0]<c[1]<a[-1]
 return dict(positive_head_AABB_X_mm=[box(pos)[0][0],box(pos)[1][0]],negative_head_AABB_X_mm=[box(neg)[0][0],box(neg)[1][0]],
    shared_X_and_Z_for_Y_ray_mm=[0.,z],one_common_solid_point_XYZ_mm=[0.,float(c[1]),z],
    native_positive_and_negative_shafts_enter_and_leave_Y_at_mm=[a,b],
    shared_AABB_X_span_mm=[max(box(pos)[0][0],box(neg)[0][0]),min(box(pos)[1][0],box(neg)[1][0])],
    no_two_separate_opposed_heads_on_this_same_closed_axis=True)

def external_upper():
 from scipy.spatial import cKDTree
 T=plates(0.)[1][3]
 L=next(r[3]for r in u.base if r[0]=='BASE:268')
 P=np.unique(T.reshape(-1,3),axis=0);Q=np.unique(L.reshape(-1,3),axis=0)
 d,i=cKDTree(Q).query(P);j=int(np.argmin(d));val=float(d[j])
 assert abs(val-.8841136171000605)<1.e-8
 return dict(q_command_original_goes_to_closed=True,F_roll_deg=0.0,native_target_ids=['negative_X rear 41677','BASE:268'],
    upper_distance_mm=val,native_fixed_and_moving_point_pair_in_same_pose=[P[j].tolist(),Q[i[j]].tolist()])

def rear_inner(q):
 f=plates(q,False);F=u.u.arm('F',q,0); out={}
 for i,s in [(1,1),(3,-1)]:
  c=f[i];p=c[3]+4*s*X
  w=u.u.native(p,F[120][3])
  assert w is not None
  out[c[0]]=dict(strict_intersection_own_central_7L=w,direction_inner_X=s)
 return out

def front_outer(q):
 a=plates(q);F=u.u.arm('F',q,0)
 A=F[142][3]
 lo,hi=box(A);out={}
 for i,s in [(0,-1),(2,1)]:
  c=a[i]; l,h=box(c[3]+4*s*X)
  D=max(0.,min(hi[0],h[0])-max(lo[0],l[0]))
  assert abs(D)<1e-10
  out[c[0]]=dict(native_cheek_X_mm=[l[0],h[0]],native_stock_wheel_axle_X_mm=[lo[0],hi[0]],positive_axial_bore_overlap_mm=D)
 return out

def two_side_service(q):
 out={}
 O=list(u.base)+[('CUBE:0','ideal56','old tyre',u.u.CUBE)]
 for i,f in enumerate(u.u.arm('F',q,0)):
  if i in (136,137):continue
  O.append(f[:3]+(pin('32054',q)if i==141 else f[3],))
 S,T=u.u.packed(O)
 for i,f in enumerate(plates(q)):
  d=np.array([16. if i>=2 else -16.,0.,0.])
  L,H=box(f[3])
  min0=L+np.minimum(0.,d);max0=H+np.maximum(0.,d);cand=np.flatnonzero(u.u.dist(min0,max0,S,T)<=1e-9)
  data=[]
  for j in cand:
   p=O[j]
   v=u.u.swept_strict(f[3]+d,p[3],-d)
   if v:data.append([idm(p),v])
  out[f[0]]=data
 for g in ('short_front:-1','short_front:1'):
  assert any(v[0]['id']=='F:141'for v in out[g])
 return out

def main():
 q=M.OPEN_S
 a0=co_slot(0.);aa=co_slot(q)
 b0=native_fits(0.);bb=native_fits(q)
 assert all(b[k]['retained_F141_round_pin_mesh_strict']is not None for b in (b0,bb)for k in ('short_front:-1','short_front:1'))
 assert all(b[k]['old_jaw_parts_also_intersect'] for b in (b0,bb) for k in ('short_rear:-1','short_rear:1'))
 sh=headed(q);upper=external_upper();inb=rear_inner(q);out=front_outer(q);se=two_side_service(q)
 S,v,_=station(q)
 review={
  'same_plane_budget_mm':4.0,
  'unmodified_array_candidates_only':'41677 rear spans 8 mm, 6632 front spans 16 mm; rear original station to native wheel is 24 mm. Current 6632 end eye is cross, middle eye round.',
  'round_middle_reindex_boundary':'Indexing the 6632 round middle to F141 reaches F138 and empty-third, but misses original wheel centre by exactly 8mm. Adding a rear/front overlap requires a new support, and the frozen full 2L third-hole gauge already intersects the true tire.',
  'paired_shoulder_boundary':'On the same station the tested full headed axles share real material. On separate F138/F141 stations one accessible shoulder at each is not bilateral retention of each independent piece unless a stationary mechanical coupling actually prevents each retreat. No such closed and accessible OEM coupling is identified in this fork.',
  'pass_before_run':'Any later structure must retain true two shoulders, preserve stock wheel axis and pass reversible installation from both sides before >=2mm continuous same-version closure and return; test real grip and load separately.'
 }
 print(json.dumps(dict(
   status='REJECT THIS 41677 / 6632 SPLIT FORK; NO STOCK DUAL RETENTION OR MAINTENANCE QUALIFIED',
   previous_return_audit_sha256=prev_sha,additional_assets_existing_repo_roots_sha256=hash0,
   fixed_true_tyre='unchanged true 50951, unchanged 42610 and original wheel axle.',
   true_open_centres_and_working_long_axis=dict(centre_xyz_mm=[p.tolist()for p in S],long_vector=v[:,2].tolist(),role_order=['F138','F141','third void','wheel axis']),
   same_plane_two_stock_pieces_share_solid_X_interval=dict(closed=a0,open=aa),
   outer_offset_rear_service_and_cross_port_defects=dict(closed=b0,open=bb,side_16mm_at_open_roll_zero=se),
   inward_offset_rear_also_intersects_central_7L=inb,
   outward_offset_front_loses_any_axial_wheel_support=out,
   split_two_real_24316_headed_axles_through_the_same_station=sh,
   actual_closed_distance_upper_for_outboard_rear_beam=upper,
   preliminary_external_section_samples_not_a_continuous_screen=dict(closed0=near_scope(0.,0.),open65=near_scope(q,65.)),
   architecture_boundaries=review,
   legacy_assembly_changed=False,hardware_commands=0,firmware_edits=0,remote_writes=0),indent=2,allow_nan=False))
if __name__=='__main__':main()
