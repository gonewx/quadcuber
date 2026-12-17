#!/usr/bin/env python3
"""Preserve both true wheel axes and both pressure meshes. Contrast full stock load-path foils."""
import argparse,hashlib,json,math,subprocess,sys
from pathlib import Path
import numpy as np
import geometry as g

STOCK='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
DAT='mechanical/experiments/three-way/stock-technic/four-arm/b2/ldraw/24316.dat'
SHA='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
UPDOWN=((137,138,143),(146,147,152))
MAT=('50945_nominal.dat','42610.dat')
BOXCASES=((-1,-2,1),(1,2,1),(-1,2,-1),(1,-2,-1))
def load(b,s):
 M=g.load(b)
 B=subprocess.check_output(['git','-C',str(s),'show',f'{STOCK}:{DAT}'])
 assert hashlib.sha256(B).hexdigest()==SHA
 M.files['24316.dat']=B.decode().splitlines()
 return M
def pmesh(M,n,x,r):
 assert np.linalg.det(r)>.999999
 return n,M.mesh(n)@r.T*.4+x
def ready(A):return {i:(n,T,np.zeros(3))for i,(n,T) in A.items()}
def state(M,q=0.):
 P=dict(enumerate(M.state_parts({'R':(q,0.)}),1))
 A={i:(p.name,M.world(p))for i,p in P.items() if p.arm=='R'and p.head}
 assert len(A)==73 and [A[i][0] for i in (137,138,143,144,145)]==['32449.dat','32449.dat','32062.dat','42610.dat','50945_nominal.dat']
 return P,A
def shaped(M,P,A,sg,h=.8):
 O=dict(A); roots=[]
 for ip,im,i in UPDOWN:
  k=ip if sg>0 else im
  p=P[k];w=P[i];J=np.array([0.,0.,float(sg)])
  rr=w.rot
  if rr[:,0]@J<0:rr=rr@np.diag([-1.,1.,-1.])
  assert np.allclose(rr[:,0],J)
  O[k]=(p.name,A[k][1]-8*p.rot[:,2])
  rootIDs=[i-1,i-4]
  centres=np.array([P[rrr].pos*.4 for rrr in rootIDs]);centres[:,2]=p.pos[2]*.4
  # Native 32449 uses axle holes at z=-30,+30 and ordinary circular holes at z=-10,+10.
  old= np.array([p.pos*.4+p.rot[:,2]*x*.4 for x in (-10.,-30.)])
  new= np.array([p.pos*.4+p.rot[:,2]*x*.4-8*p.rot[:,2] for x in (10.,-10.)])
  assert np.allclose(old,centres)and np.allclose(new,centres)
  O[i]=pmesh(M,'24316.dat',w.pos*.4+(-7.2-h)*J,rr)
  roots.append(dict(wheel_axle_id=i,removed_radial_support_cheek_id=k,supported_only_on_remaining_32449_id=(im if sg>0 else ip),
   world_axis_centre_unchanged_mm=(w.pos*.4).tolist(),new_axle_world_extents_W_mm=[float(O[i][1][...,2].min()),float(O[i][1][...,2].max())],
   original_two_back_mount_axis_ids=rootIDs,original_and_reindexed_axis_centre_points_mm=centres.tolist(),
   old_housing_hole_style=["round","cross"],new_housing_hole_style=["round","round"],
   original_axis_support_centres_W_mm=[-6,6],new_one_support_CAD_usable_span_W_mm=sorted([-4*sg,-8*sg]),
   axle_plus_or_minus_stem_end_capture_not_added=True))
 return O,roots
def split(M,P,A):
 O=dict(A);rootinfo=[]
 for ip,im,i in UPDOWN:
  w=P[i]
  for j in (ip,im):
   p=P[j];r=p.rot@np.diag([-1.,1.,-1.]);u=r[:,2]
   side=np.sign(p.pos[2]);x=w.pos*.4+[0.,0.,6*side]
   for lab,base in (('front',x),('rear',x+16*u),('bridge',x+8*u+[0.,0.,4*side])):
    O[f'{j}.{lab}']=pmesh(M,'41677.dat',base,r)
   O.pop(j)
   rootinfo.append(dict(old_fixed_to_parent_root_centres_mm=[[float(v) for v in x+16*u],[float(v) for v in x+24*u]],
    stock_new_two_holes_each_short_cheek=True,installed_true_load_path_unverified=True))
  oldpin=P[i-1];O.pop(i-1)
  for x in (8,16):
   O[f'{i}.cross{x}']=pmesh(M,'4519.dat',w.pos*.4+x*(-P[ip].rot[:,2]),oldpin.rot)
 return O,rootinfo

def face_area(A,B,W):
 def cross(a,b): return float(a[0]*b[1]-a[1]*b[0])
 def sarea(P):return sum(cross(a,b)for a,b in zip(P,P[1:]+P[:1]))/2. if len(P)>2 else 0.
 def clip(P,Q):
  Q=Q if sarea(Q)>0 else Q[::-1]
  for a,b in zip(Q,Q[1:]+Q[:1]):
   m=[]
   for x,y in zip(P,P[1:]+P[:1]):
    d,e=cross(b-a,x-a),cross(b-a,y-a)
    if d>=0.:m.append(x)
    if d*e<0.:m.append(x+(y-x)*(d/(d-e)))
   P=m
   if not P:break
  return P
 i,j=(np.flatnonzero(np.all(abs(T[...,2]-W)<1e-8,axis=1)) for T in (A,B))
 inside=[]
 for k in i:
  for l in j:
   u=abs(sarea(clip(list(A[k,:,:2]),list(B[l,:,:2]))))
   if u>1e-7: inside.append([u,int(k),int(l)])
 return dict(axial_W_face_plane_mm=W,triangle_patch_area_sum_mm2=sum(a[0]for a in inside),
             largest_patch_and_ids=max(inside)if inside else None)
def sweep(M,A):
 D=ready(A)
 return dict(certified_bounds_full_same_box_neighbor_rotates_W_positive_and_negative_quarter_or_half=g.full_box(D,0),
   cases=[dict(slab_W_sign=s,angle_sign=t,relative_roll_U_deg=r,
            exact_sample_first_and_prior_clear=g.first(g.projCandidates(D,0,-.12,s*1.25,r,s),s,t))for s,r,t in BOXCASES])
def static_q(M,sg):
 z=[]
 for u in (0.,.5*M.m.OPEN_S,M.m.OPEN_S):
  P,A=state(M,u);O,_=shaped(M,P,A,sg)
  ids=[143,152]+[(i if sg>0 else j) for i,j,k in UPDOWN]
  hits=[]
  for i in ids:
   for j in range(155,168):
    r=g.strict(O[i][1],A[j][1])
    if r:hits.append(dict(changed_id=i,original_linkage_id=j,original_oem=A[j][0],native=r))
  assert not hits
  z.append(dict(original_q_units=float(u),negative_nominal_strict_witnesses_with_original_155_to_167=hits))
 return z
def escape(A,B,i,sg):
 # Conditional directional withdrawal: compare true moving axle swept AABB with unrelated parts.
 # Coaxial hub/retained keyed hole are intended geometric ports and excluded from unrelated test.
 ip,im=(137,138)if i==143 else (146,147)
 kee=(im if sg>0 else ip)
 X=B[i][1];D=np.array([0.,0.,16.*sg])
 l=np.minimum(X.min((0,1)),(X+D).min((0,1)));h=np.maximum(X.max((0,1)),(X+D).max((0,1)))
 unrelated={k:(n,T)for k,(n,T)in B.items()if k not in (i,i+1,i+2,kee)}
 z=[]
 for k,(n,T) in unrelated.items():
  sep=float(np.max(np.maximum(l-T.max((0,1)),T.min((0,1))-h)))
  z.append([sep,k,n])
 s=min(z)
 return dict(geometry_direction="toward the attached mold head (away from hub)",moved_16_mm_signed_W=16*sg,
       retained_support_signed_W_inside_edge_mm=4.,opposite_free_tip_in_kept_cheek_axis_sign_after_escape_mm=float(np.max(-sg*(X+D)[...,2])),
       cannot_infer_force_or_friction=True,unrelated_AABB_continuous_separation_mm=s,
       no_second_fixed_cap_present=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True);v=p.parse_args()
 M=load(v.base.resolve(),v.stock.resolve());P,A=state(M)
 assert sum(p.name=='39790.dat'for p in M.retained_base())==4
 H=M.mesh('24316.dat')*.4;assert np.allclose([H[...,0].min(),H[...,0].max()],[-11.8,12.])
 S,roots=split(M,P,A)
 B,roots1=shaped(M,P,A,-1);Bp,roots2=shaped(M,P,A,1)
 hb,_=shaped(M,P,A,-1,0.)
 o={}
 for k,T in [('original',A),('single_radial_bearing_negative_W_flange',B),
        ('single_radial_bearing_positive_W_flange',Bp),('short_two_sided_cheeks_shell',S)]:
  for i in (144,145,153,154):assert np.array_equal(A[i][1],T[i][1])
  o[k]=sweep(M,T)
 x=o['original']['cases'][0]['exact_sample_first_and_prior_clear']['native_witness']
 y=o['short_two_sided_cheeks_shell']['cases'][0]['exact_sample_first_and_prior_clear']['native_witness']
 assert x['id']==138 and y['id']=='138.front' and np.allclose(x['world_point_mm'],y['world_point_mm'],atol=1e-10)
 assert o['single_radial_bearing_negative_W_flange']['certified_bounds_full_same_box_neighbor_rotates_W_positive_and_negative_quarter_or_half']['-1:hard']['sufficient_lower_bound_mm']>0
 assert o['single_radial_bearing_negative_W_flange']['cases'][1]['exact_sample_first_and_prior_clear']['native_witness']['id']==137
 face=[]
 for i in (143,152):
  f=face_area(hb[i][1],A[i+1][1],-4.)
  e=face_area(B[i][1],A[i+1][1],-3.2)
  assert f['triangle_patch_area_sum_mm2']==0. and e['triangle_patch_area_sum_mm2']>13.7
  r=[]
  for j in UPDOWN[(i==152)] [:2]:
   n,Q=S[f'{j}.front'];sg=np.sign(P[j].pos[2])
   # Inboard placement is on unchanged W axle: test attempting to steal the rim recess.
   hit=g.strict(Q-[0.,0.,.8*sg],A[i+1][1])
   assert hit
   r.append(dict(cheek=j,part=n,actual_strict_if_stealing_point8_mm_recess=hit))
  face.append(dict(axle=i,nominal_outer_rim_face_is_not_a_shoulder=f,seated_in_original_rim_recess_only=e,
     original_opposed_wheel_side_face_areas=[
        face_area(A[UPDOWN[(i==152)][0]][1],A[i+1][1],4.),
        face_area(A[UPDOWN[(i==152)][1]][1],A[i+1][1],-4.)],
     axle_around_moving_recess_not_proven_free_fit=True,if_try_inset_both_true_4mm_short_cheeks=r))
 assert all(abs(A[i+1][1][...,2].max()-4.)<1e-9 for i in (143,152))
 assert all(abs(np.max(abs(S[f'{j}.front'][1][...,2]))-8.)<1e-9 for j in(137,138,146,147))
 out=dict(status="HOLD stationary R head, unmodified pressure: one-sided geometric clearance not a two-direction drive or axial lock",
   base=g.BASE, OEM_axle_asset_commit=STOCK,asset_path=DAT,asset_native_SHA256=SHA,
   model_box_absolute_V_W_Uroll_tire_Wwalk=list(g.TOL),target_ideal_cube_mm=56.,
   original_32062_wheel_axes_position_plus_stroke_never_relocated=True,
   assets_all_original_head_no_custom_no_tray_no_R_actuation_hardware_command=True,
   ori_39790_count=4,new_39790_count=4,
   split_geometry_BOM_R_only={"remove":{"32449":4,"32054":2},"add":{"41677":12,"4519":4},
      "retained_wheel_and_32062":True,"new_cross_shafts_not_physically_captured":True},
   one_sided_geometry_BOM_R_only={"replace_two_32062_with_two_24316":True,"reindex_existing_two_32449":True},
   real_support_interfaces=dict(original_8mm_rim_axial_geometry_mm=[-4,4],two_true_front_41677_W_intervals_mm=[[-8,-4],[4,8]],
        lower_bound_width_mm=16.,residual_centered_distance_per_side_to_nominal_seam_mm=28/3-8,
        sufficient_half_width_if_certifying_by_W_clearance_only_mm=(28/3-1.25-38.27191071*math.sin(math.radians(2)))/math.cos(math.radians(2)),
        notes="Lower bound only for rim kept, non-inset full bearings. Axial-only target is sufficient and not a universal radial law.",
        split_root_map=roots,negative_W_flange_root_map=roots1,positive_W_flange_root_map=roots2),
   shoulder_faces=face,withdrawal_16mm_negative_W_solo_axle_only=[escape(A,B,i,-1)for i in(143,152)],
   unchanged_jaw_linkage_R155_to167_mechanical_return_samples_at_roll0=static_q(M,-1), sweep=o)
 print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()

