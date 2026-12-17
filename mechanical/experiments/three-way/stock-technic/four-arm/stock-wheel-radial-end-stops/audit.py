#!/usr/bin/env python3
"""Real two-direction radial stops near stock 42610, without a fictitious radial bearing."""
import argparse, json, math
from pathlib import Path
import numpy as np
import original_wheel as Q
import geometry as G

def check(M):
 P,A=Q.state(M)
 headed,_=Q.shaped(M,P,A,-1)
 old=ax_only(A);big=ax_only(headed)
 fixed=A.copy()
 for i in (137,138,139,140,141,142,146,147,148,149,150,151):
  fixed.pop(i)
 fixed.update(big)
 rails={}; ends=[]; profiles=[]
 for ip,im,i in Q.UPDOWN:
  o=P[i].pos*.4; u=-P[ip].rot[:,2]
  v=np.array([-u[1],u[0],0.]);out=v if i==143 else -v
  r=np.column_stack([u,-out,np.cross(u,-out)])
  rspace=np.column_stack([out,np.cross(u,out),u])
  for s in (-1,1):
   vW=np.array([0.,0.,8.*s])
   C=o+vW+8*out
   rdata=dict(id=i,side_W=s,native_wheel_axis_point_mm=o.tolist(),root_data=[],faces=[],moving_only_one_contact_at_a_time=[])
   interface=A[i+1][1] if s>0 else big[i][1]
   for x in (4.,5.,6.,7.):
    cap=Q.pmesh(M,'6536.dat',C+u*x,r)
    Ptest={j:Q.pmesh(M,'6536.dat',C+u*j,r)for j in(16,24)}
    f=Q.face_area(cap[1],interface,4.*s)
    c=G.strict(cap[1],big[i][1])
    room=G.full_box(Q.ready({0:cap}),0)[f'{s}:hard']
    rdata['faces'].append(dict(outward_along_stock_jaw_u_mm=x,native_face=f,
       cylindrical_hole_centre_offset_u_from_shaft_mm=x,
       exact_static_cap_vs_current_24316_shaft=c,cap_only_continuous_neighbor=room))
    if x==4 and s>0:
     assert c
    if x!=6:continue
    assert f['triangle_patch_area_sum_mm2']>0. and c is None and room['sufficient_lower_bound_mm']>1.37
    for k,ent in [('cap6',cap),('root16',Ptest[16]),('root24',Ptest[24]),('axis3705',Q.pmesh(M,'3705.dat',C+16*u,r))]:
     assert all(not G.strict(ent[1],T)for j,(n,T) in fixed.items()if j not in (i,i+1)),(i,s,k)
     rails[f'{i}.{s}.{k}']=ent
    bush=Q.pmesh(M,'32123a.dat',C+11*u,rspace)
    z=[G.strict(bush[1],q[1])for q in(cap,Ptest[16])]
    assert all(z)
    rdata['exact_middle_2_mm_gap_in_tested_stock_root_occupied_if_insert_real_4mm_32123a']=dict(shoulder_u_mm=[10.,12.],
     washer_u_mm=[9.,13.],true_intersections_on_both_ends=z,
     not_general_impossibility_and_no_self_lock_by_friction=True)
    for d in (-.05,0,.05):
     e=G.strict(interface+[0.,0.,d],cap[1])
     assert bool(e)==bool(s*d>0)
     rdata['moving_only_one_contact_at_a_time'].append(dict(signed_W_mm=d,
       unchanged_axle_or_rim_native_object= '24316 shoulder' if s<0 else '42610 rim',
       true_signed_containment_boundary_witness=e))
    for j,aa in ((16,i-1),(24,i-4)):
     p=P[aa];c=p.pos*.4;c[2]=8.*s
     assert np.allclose(o+u*j+vW,c)
     n,t=A[aa]
     rdata['root_data'].append(dict(jaw_u_station_mm=j,registered_axis_mm=c.tolist(),retained_original_cross_axis_id=aa,
          original_W_axis_part=n,native_W_extent_mm=[float(t[...,2].min()),float(t[...,2].max())],
          intended_centered_W8_block_W_extent_mm=sorted([4.*s,12.*s]),
          actual_pins_and_stops_for_common_frame_not_closed=True))
   ends.append(rdata)
 complete=G.full_box(Q.ready(fixed|rails),0)
 cap_only=G.full_box(Q.ready({k:v for k,v in rails.items()if k.endswith('.cap6')}),0)
 assert min(p['sufficient_lower_bound_mm'] for p in cap_only.values())>1.37
 for ang in range(0,91,5):
  h=make_phase(A,P,big,ang)
  here=[]
  for sv,pv in ((1,2),(-1,-2)): # two signed rotations of the same +W neighbor
   ss=G.projCandidates(Q.ready(h),0,-.12,1.25,pv,1)
   here.append(G.first(ss,1,sv))
  # Exact sampled collision on at least one signed path for each selected axle indexing.
  assert any('native_witness' in p for p in here),(ang,here)
  profiles.append(dict(shaft_index_deg_around_unchanged_W=ang,exact_signed_sweeps=here))
 plain=[]
 for s,p,a in ((-1,-2,1),(1,2,1)):
  z=G.first(G.projCandidates(Q.ready(old),0,-.12,s*1.25,p,s),s,a)
  assert z['native_witness']['part']=='32062.dat'
  plain.append(dict(neighbor_slab_sign=s,prior_original_naked_shaft=z))
 limits=[]
 for w in (4.,6.752,7.,8.,12.,19.8):
  t={i:(n,trim(T,w))for i,(n,T) in big.items()}
  b=G.full_box(Q.ready(t),0)['1:hard']
  limits.append(dict(virtual_tail_surface_cutoff_W_mm=w,continuous_lower_bound_face_geometry=b,
             do_not_cut_or_deem_this_an_available_axle=True))
 return dict(status="HOLD actual radial axial-stop faces clear locally, but the naked headed shaft hits and no positive fork support yet",
  base=G.BASE,stock_commit=Q.STOCK,stock_asset=Q.DAT,asset_SHA256=Q.SHA,
  same_axes_and_original_tire_rim_world_meshes=True,
  model_error_box_abs_V_W_Uroll_tire_axis_walk=list(G.TOL),
  complete_nominal_fixture_plus_wheel_single_priority_not_physically_assembled=complete,
  radial_stop_bodies_only_joint_clear=cap_only, 
  same_fixture_other_parts_only_for_collision_attribution=G.full_box(Q.ready({i:t for i,t in fixed.items()if i not in(143,152)}|rails),0),
  candidate=ends,
  original_plain_32062_comparator_still_has_concrete_hits_and_no_headed_capture=plain,
  original_24316_nominal_phase_and_sensitivity_exact_5deg_phase_samples=profiles,
  virtual_cutoffs_diagnostic_only_unmodified_assets_required=limits,
  missing=list(("fixed U-index 2mm travel eliminator using actual shoulders",
    "back-facing 32054 extent and half-spacer stack cannot be assumed seated",
    "a concentric real radial bearing and its stiffness/anti-torque path; W contact normals cannot supply it by themselves",
    "actual shorter headed axle suitable and two-way retained; no shaft cut, foam, friction-only sleeve or sacrifice of wheel spin")),
  stock39790_unchanged_before_after=[4,4],no_hardware_no_tray_no_real_threshold=True)
def ax_only(A):return {j:A[j]for j in(143,152)}
def trim(T,w):
 z=[]
 for d in T:
  a=G.clip(list(d),2,w,-1)
  for j in range(1,len(a)-1):z.append([a[0],a[j],a[j+1]])
 return np.asarray(z)
def make_phase(A,P,B,ph):
 t=math.radians(ph);c=math.cos(t);s=math.sin(t)
 r=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
 o={}
 for i,(part,T) in B.items():
  x=P[i].pos*.4;o[i]=part,(T-x)@r.T+x
 return o
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True);args=p.parse_args()
 M=Q.load(args.base.resolve(),args.stock.resolve())
 assert sum(x.name=='39790.dat'for x in M.retained_base())==4
 print(json.dumps(check(M),indent=2,sort_keys=True))
if __name__=='__main__':main()
