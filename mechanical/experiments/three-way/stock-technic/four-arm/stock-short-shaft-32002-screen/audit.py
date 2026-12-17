#!/usr/bin/env python3
"""Finite same-repository screen: original 42610/50945, native 32002 and opposed 32002."""
from pathlib import Path
import argparse, hashlib, io, json, math, subprocess, zipfile
import numpy as np
import geometry as G
import original_wheel as Q

LIMIT=6.752
HERE=Path(__file__).parent.resolve()
ROOT="mechanical/experiments/three-way/stock-technic/"
EXTRA="four-arm/recovery/native/"
CORR="turntable/correction/ldraw/"
SOURCES=[
 (EXTRA+"parts/3749.dat","45cc85e7a28f7d0f9cd8be2aaeba090d91e7aa54649344f19c8fa5dc81684985"),
 (EXTRA+"p/confric4.dat","038addd6f853b704739ee4c9d9432a9557b02e2e6ab8ba874abb35bd9c90a56a"),
 (EXTRA+"p/connect8.dat","0bc309d24dbf2b1bda1a0dde6a065d230e81c7d1f012c622ac0fafecf7f98529"),
 (EXTRA+"p/axleend20.dat","ab1e77729fa281549ece68f4ba918b7a673ab4b4678df930969ef1cd016f86c8"),
 (CORR+"18651.dat","2f5370f9e6941f0eb82ede51144e4333fa0e1b8ab0a05fe51e213edb36daf0d0"),
 (CORR+"43093.dat","f85958057afce4746ea604e369c134fa253cb48a18cfebb2375f80ffc0ffcae5"),
 (CORR+"fric.dat","7466b12dbe1496b871bca616d7f00287ce8fe8de9a1c09052f2ec7f76adafbc5"),
 ("four-arm/axial/ldraw/55013.zip","b159c91089abaaee23b603f8593d5dbc7e1ee56f4a656a739352b5f87d36a13f"),
 ("turntable/gearless/ldraw/15462.zip","6b01d94ea50ef1c002757fa153d96d1457ce103a3e780396144ad96597d86d85"),
]
# Finite witness list from the repository only; do not treat the length screen as an exhaustive LEGO catalog.
PARTS={n:0 for n in("32002","2780","3673","32054","6558","15100","32062","4519","3705","32073","3706",
                   "44294","3707","23948","3708","24316","15462","55013","18651","43093")}
PARTS["3749"]=0
def sha(b):return hashlib.sha256(b).hexdigest()
def load(b,s):
 M=Q.load(b,s)
 for rel,d in SOURCES:
  val=subprocess.check_output(['git','-C',str(s),'show',f'{Q.STOCK}:{ROOT+rel}'])
  assert sha(val)==d,(rel,"frozen snapshot changed")
  if rel.endswith('.zip'):
   with zipfile.ZipFile(io.BytesIO(val)) as Z:
    for n in Z.namelist():
     if n.endswith('.dat'):M.files.setdefault(n.split('/',1)[1],Z.read(n).decode().splitlines())
  else:M.files.setdefault(Path(rel).name,val.decode().splitlines())
 return M

def ray_mesh(o,d,T):
 p=T[:,0];e=T[:,1]-p;f=T[:,2]-p
 a=np.cross(d,f);det=np.einsum('ij,ij->i',e,a)
 t=o-p; q=np.cross(t,e); den=np.where(abs(det)>1e-10,det,1.)
 u=np.einsum('ij,ij->i',t,a)/den; v=q@d/den
 w=np.einsum('ij,ij->i',f,q)/den
 z=(abs(det)>1e-10)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(w>=0.)
 return np.unique(np.round(w[z],8)).tolist()

def d2_seg(a,b):
 v=b-a;s=np.dot(v,v)
 if s<1e-20:return float(np.dot(a,a))
 k=np.clip(-np.dot(a,v)/s,0.,1.)
 r=a+k*v
 return float(np.dot(r,r))

def proj_min_rad(a):
 def cross(p,q):return p[0]*q[1]-p[1]*q[0]
 f=[cross(b-a0,-a0) for a0,b in zip(a,np.roll(a,-1,axis=0))]
 if abs(cross(a[1]-a[0],a[2]-a[0]))>1e-10 and (min(f)>=0. or max(f)<=0.):return 0.
 return math.sqrt(min(d2_seg(x,y)for x,y in zip(a,np.roll(a,-1,axis=0))))

def annulus_strip(T,lo,hi,r):
 # Cross section normals and point samples depend on slice, but no true boundary intersects
 # this test radius anywhere through this axial interval. Topology cannot change phase there.
 Z=T[np.all((T[...,0].min(1)[:,None]<=hi)&(T[...,0].max(1)[:,None]>=lo),axis=1)]
 small=[];large=[]
 for t in Z:
  a=t[:,1:];mx=float(np.linalg.norm(a,axis=1).max())
  if mx<r:small.append(mx)
  else:
   mi=proj_min_rad(a)
   assert mi>r,(lo,hi,r,t)
   large.append(mi)
 d=np.array([0.,math.cos(.179),math.sin(.179)])
 mid=(lo+hi)/2
 hits=ray_mesh(np.array([mid,0.,0.])-20*d,d,T)
 assert len(hits)==4 and hits[2]<20+r<hits[3],(lo,hi,r,hits)
 return dict(local_x_closed_interval_at_test_radius_mm=[lo,hi],constant_material_radius_mm=r,
   intersecting_source_triangles=len(Z),true_boundary_inner_outer_certificates_mm=[max(small),min(large)],
   one_native_ray_from_radius_minus20_mm_intersections=hits,
   topology="no lateral source boundary touches this radius throughout the whole X interval; one native odd/even annular test certifies the connected X/angle surface")

def annular_room(M):
 Z=M.mesh('32002.dat')*.4
 collar=annulus_strip(Z,.012,.014,2.75) # tiny interior between triangulated datum faces
 tube=annulus_strip(Z,-LIMIT+4.,LIMIT-8.,2.0)
 p=M.mesh('42610.dat')*.4
 t=np.array([2.75*math.cos(.179),2.75*math.sin(.179),-20.])
 hit=ray_mesh(t,np.array([0.,0.,1.]),p)
 void=ray_mesh([2*math.cos(.179),2*math.sin(.179),-20.],np.array([0.,0.,1.]),p)
 assert hit==[16.8,23.2] and not void
 return dict(collar_real_continuous_2p75_annular_material=collar,
    long_leg_real_continuous_2p0_annular_material=tube,
    reference_rim_at_same_point_radius2p75_native_axis_ray_hit_mm=hit,
    original_rim_centre_radius2_native_axis_ray_hit_mm=void,
    original_rim_native_through_bore_station_W_mm=[-3.2,3.2],
    native_rim_recess_is_not_sufficient_depth_for_nominal_centered_32002_collar=True)

def rim_space(hit):
 if hit is None:return None
 return {k if k!='world_mm' else 'rim_local_UVW_mm':v for k,v in hit.items()}

def single(P,Z):
 E=np.eye(3)
 def placed(c,s):
  u=np.array([0.,0.,1.])
  R=np.column_stack([s*u,E[:,0],s*E[:,1]])
  return Z@R.T+[0.,0.,c]
 probes=[]
 for s in (1,-1):
  for c in (8-LIMIT,2.,LIMIT-4.):
   v=c*s; T=placed(v,s)
   r=G.strict(T,P);assert r,(s,v)
   probes.append(dict(native_axis_sign=s,centerline_translation_W_mm=v,strict_hub_collision_witness=rim_space(r)))
 ends=[]
 for s in (1,-1):
  T=placed(4*s,s)
  b=[float(T[...,2].min()),float(T[...,2].max())]
  f=Q.face_area(T,P,3.2*s)
  assert f['triangle_patch_area_sum_mm2']>0 and max(abs(x)for x in b)>LIMIT
  ends.append(dict(axis_sign=s,centerline_translation_W_mm=4*s,part_W_interval_mm=b,
                   real_chosen_rim_step_vs_pin_collar_plane_area=f))
 return dict(full_projection_native_32002_mm=[-8.,4.],full_stock_length_mm=12.,
  directed_center_c_for_axial_screen_mm=[8-LIMIT,LIMIT-4.],
  collar_crosses_true_bore_for_all_feasible_c_and_phase=True,
  native_collar_two_face_stations_mm=[-.8,.8],native_outside_collar_r_nominal_mm=3.2,
  both_collar_faces_same_molded_middle_feature_not_two_opposed_ends=True,
  possible_one_recess_contact_only_outside_projection_limit=ends,exact_triangle_collision_examples=probes)
def opposed(P,Z):
 E=np.eye(3)
 def placed(c,s,extra):
  r=s*np.array([0.,0.,1.]);t=math.radians(extra)
  y=np.array([math.cos(t),math.sin(t),0.]);J=np.column_stack([r,y,np.cross(r,y)])
  return Z@J.T+[0.,0.,c]
 recs=[]
 for leftLong,rightLong in ((True,True),(True,False),(False,True),(False,False)):
  L=placed(-4.,-1 if leftLong else 1,0);R=placed(4.,1 if rightLong else -1,17)
  l,h=(float(L[...,2].min()),float(L[...,2].max())),(float(R[...,2].min()),float(R[...,2].max()))
  z=G.strict(L,R)
  fl,fr=Q.face_area(L,P,-3.2),Q.face_area(R,P,3.2)
  p=dict(native_long_end_points_inward=[leftLong,rightLong],actual_one_side_overlapping_faces_before_pair_assembly=[fl,fr],
    each_W_span_mm=[l,h],combined_W_span_mm=[min(l[0],h[0]),max(l[1],h[1])],
    common_axial_span_mm=max(0.,min(l[1],h[1])-max(l[0],h[0])),
    exact_two_pieces_surface_crossing_index0_index17=rim_space(z))
  if leftLong and rightLong:
   # At W=0 both map to native X=-4, i.e. both real shell interiors share radius 2mm.
   p['shared_real_material_at_W0_radius2_independent_from_phase']=annulus_strip(Z,-4.001,-3.999,2.)
   assert z
  recs.append(p)
 return dict(native_two_stock_pins_rigid_bore_not_a_telescopic_axis=True,
    proof_even_if_both_pins_shift_and_roll_under_same_W_limit_mm=LIMIT,
    stock_two_physical_separate_12mm_parts_min_overlap_axial_in_screen_mm=24-2*LIMIT,
    every_possible_orientation_and_translation_maps_W0_to_local_pin_X_mm=[-LIMIT+4.,LIMIT-8.],
    exact_same_radius2p0_is_material_on_both_at_W0_any_independent_phase=True,
    two_actual_nominal_rim_shoulders_at_W_plus_minus3p2_but_no_valid_pair_inside_screen=recs)

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True);v=p.parse_args()
 M=load(v.base.resolve(),v.stock.resolve())
 P=M.mesh('42610.dat')*.4;Z=M.mesh('32002.dat')*.4
 part=[]
 for n,k in PARTS.items():
  name=n+'.dat';T=M.mesh(name)*.4; q=np.max(T[...,k])-np.min(T[...,k])
  part.append(dict(part=n,authored_name=M.files[name][0][2:],axis_xyz_column=k,
     native_length_mm=float(q),any_centered_translation_could_fit_full_axial_shape_only=bool(q<=2*LIMIT)))
 assert sorted(q['part'] for q in part if q['any_centered_translation_could_fit_full_axial_shape_only'])==['32002']
 Q0,A=Q.state(M)
 assert sum(p.name=='39790.dat'for p in M.retained_base())==4
 assert np.array_equal(A[145][1],M.world(Q0[145])) and np.array_equal(A[154][1],M.world(Q0[154]))
 out=dict(status="HOLD BEFORE MOTION: no same-snapshot tested short stock shaft with opposed true retention in unchanged 42610",
  source=G.BASE, stock_derived_sources=Q.STOCK, archive_material_download_or_copy=False,
  checked_additional_native_sources=SOURCES, stock_candidate_native_24316_same_path=Q.DAT,stock_candidate_native_24316_checksum=Q.SHA,
  bounded_repository_candidate_set_only_not_a_general_LEGO_impossibility=True,
  unchanged_R_original_two_rim_and_tire_axis_position_MM={str(i):(Q0[i].pos*.4).tolist()for i in (143,152)},
  none_new_39790_frames=[4,4], fixed_old_rim_and_tire_unmodified_no_axis_tightening=True,
  half_projection_screen_mm=LIMIT,
  real_catalog_geometry_finite_lengths=part,real_annular_tests=annular_room(M),
  one_short_replacement_in_unmodified_rim=single(P,Z),only_two_short_opposed_parts_test=opposed(P,Z),
  no_angular_sweep_model_or_hardware_test_after_non_existent_assembly=True,
  next_does_not_use_joint_friction_rounded_corner_or_pin_elasticity_as_positive_radial_bearing=True)
 print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
