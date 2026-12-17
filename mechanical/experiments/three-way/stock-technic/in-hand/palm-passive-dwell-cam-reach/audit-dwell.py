#!/usr/bin/env python3
"""Strict necessary geometric gates; no pose added to the robot or its controls."""
import functools,hashlib,json,math,pathlib,runpy,subprocess,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
BAS='mechanical/experiments/three-way/'
pins={
 BAS+'stock-technic/turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 BAS+'stock-technic/four-arm/phase-spring/16mm-keeper-charged.mpd':'98452857922508686cc7ba0cf9af4b7f919ceea421c24dc2f95e60acb1a3baae',
 BAS+'in-hand/model.js':'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86',
 BAS+'viewer/meshes.js':'26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063'}
for f,k in pins.items():assert hashlib.sha256((root/f).read_bytes()).hexdigest()==k,f
N=runpy.run_path(str(root/next(iter(pins))))
ctx=json.loads(subprocess.check_output(['node',str(D/'extract-palm-stock.cjs'),str(root)]))
assert ctx['count']==54 and len(ctx['inherited'])==198 and ctx['pose']['center-palm-slide']==0
P={p['id']:p for p in ctx['inherited']}
G={k:np.array(p['positions']).reshape(-1,3,3) for k,p in P.items()}
M=root/(BAS+'viewer/meshes.js')
cache=json.loads(M.read_text().split('=',1)[1].strip().rstrip(';'))
def stock(k):return np.array(cache[k]['positions']).reshape(-1,3,3)
def pts(a):return np.asarray(a).round(8).tolist()
E=np.eye(3)
H=lambda a:np.array(N['bounds'](a))
m=(root/(BAS+'in-hand/model.js')).read_text()
assert "const pos=axis==='x'?[52*side,0,0]:[0,0,52*side];" in m
assert "group(id+'-dial',id+'-slide');" in m
assert "hinge(id+'-slide',id+'-slide',X,0,48" in m
assert "group('lower','palm',[0,0,0],qz(90));" in m
assert "group('upper','palm',[0,0,0],qz(90));" in m
J={j['id']:j for j in ctx['joints']}
R0={}
for j in ('x-n-slide','x-p-slide','x-roll','x-passive','z-n-slide','z-p-slide','lower-slide','upper-slide','center-palm-slide'):
 a=J[j];R0[j]={'type':a['type'],'local_axis':a['axis'],'range':[a['min'],a['max']]}
for j in ('x-n-slide','x-p-slide'):
 assert (J[j]['min'],J[j]['max'],J[j]['axis'])==(0,48,[1,0,0])
cam_hash='6170d9b26908656874fc4cc2baf312cb3a082bc8378a3a6ad658c0ed00cafb11'
cam_src=D/'prior-native-4158-4159-measurements.json'
assert hashlib.sha256(cam_src.read_bytes()).hexdigest()==cam_hash
cam=json.loads(cam_src.read_text())
assert cam['actual_native_closed_deps']==48 and cam['network_calls_during_parse']==0
assert cam['original_4158_4159_unchanged_triangle_SHA256']=='fe3614eaa7f55b9eff0da4aadc516c6d130a6513603e75634a1d899a9da0c1e5'
X={k:g for k,g in G.items() if k.startswith('x-p-')}
R=X['x-p-turntable-ring']
assert P['x-p-turntable-ring']['part']=='18938.dat'
assert all(H(g)[1,1]==-28. for k,g in G.items() if k.startswith('center-cap-'))
def cr(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1e-8 else None
def hit(a,M):return {k:w for k,b in M.items() if (w:=cr(a,b))}
def stat(k):return k.endswith(('turntable-base','motor','pinion'))
gear=stock('32269')@np.array([E[1],E[2],E[0]])
width=H(gear)[:,0]
assert pts(width)==[-4.,4.]
def intersect_plane_triangles(G,k,t):
 # All triangles crossing strictly through plane; used for the gear section
 # where this value is different from any native vertex. Old flat wall
 # planes are handled separately; no collapsed crossing is treated as solid.
 out=[]
 for v in G:
  if not v[:,k].min()<t<v[:,k].max():continue
  a=[]
  for x,y in zip(v,np.roll(v,-1,axis=0)):
   if min(x[k],y[k])<t<max(x[k],y[k]):
    a.append((x+(y-x)*(t-x[k])/(y[k]-x[k])))
  if len(a)==2 and np.linalg.norm(a[0]-a[1])>1e-8:out.append(np.array(a))
 return out
xlocal=-1.9
assert min(abs(gear[...,0]-xlocal).reshape(-1))>1e-10
segs=[e[:,1:] for e in intersect_plane_triangles(gear,0,xlocal)]
def radii(e):
 p,q=e;d=q-p;b=p+np.clip(-p@d/(d@d),0.,1.)*d
 return np.linalg.norm(b),max(np.linalg.norm(p),np.linalg.norm(q))
r=math.hypot(6.,35.6-40.)
U=[radii(e) for e in segs]
assert all(not lo-1e-8<=r<=hi+1e-8 for lo,hi in U)
ri=max(hi for _,hi in U if hi<r);ro=min(lo for lo,_ in U if lo>r)
zz=math.pi/100.; yy=math.sqrt(r*r-zz*zz)
cross=[]
for p,v in segs:
 if (p[1]>zz)==(v[1]>zz):continue
 h=p[0]+(v[0]-p[0])*(zz-p[1])/(v[1]-p[1])
 if h>yy:cross.append(round(float(h),8))
assert len(set(cross))==1
# Old +Z side wall is true OEM 40490 material on Z35.6 at Y6.
# Intersect only its original coplanar surface triangles, union X segments.
def wall_X_interval(o):
 g=o[np.all(abs(o[...,2]-35.6)<1e-8,axis=1)]
 p=intersect_plane_triangles(g,1,6.)
 raw=sorted((float(np.min(e[:,0])),float(np.max(e[:,0]))) for e in p)
 ans=[]
 for a,b in raw:
  if ans and a<=ans[-1][1]+1e-8:ans[-1][1]=max(ans[-1][1],b)
  else:ans.append([a,b])
 return pts(ans)
walls={}
bands=[]
for k in ('x-p-shell-rim0-v1','x-p-shell-rim1-v1'):
 assert P[k]['part']=='40490.dat'
 v=wall_X_interval(X[k])
 assert len(v)==1
 rel=pts(np.array(v[0])-48.-xlocal)
 walls[k]={'true_outer_surface_world_YZ_at_zero_old_roll':[6.,35.6],
    'real_X_segments_at_old_full_park_q48':v,
    'takeoff_centre_forbidden_interval_for_each_q_relative_d_equal_x_minus_q':rel,
    'all_phases_of_actual_20T_hit_old_wall_in_this_interval':True}
 bands.append(rel)
assert bands==[[17.9,25.9],[33.9,41.9]]
# A necessary gear overlap window should not be called an actually usable
# phase or gear mesh. A weak separating band cannot prove full interface.
qposes={}
for q in (48.,20.,18.,16.,14.,12.,0.):
 rc=H(R)[:,0]+(q-48.)
 open_ring=[float(rc[0]-4.),float(rc[1]+4.)]
 fixed_second=[64.,80.]
 qposes[str(q)]={'if_two_stages_simultaneously_need_positive_axial_overlap_centres_open_interval':
  [max(open_ring[0],64.),min(open_ring[1],80.)] if max(open_ring[0],64.)<min(open_ring[1],80.) else [],
  'takeoff_centres_strictly_outboard_of_full_old_ring_material_can_use_threshold_above':open_ring[1],
  'takeoff_centres_outboard_axially_disjoint_from_both_above':max(open_ring[1],80.),
  'forbidden_takeoff_centre_for_old_wall_for_all_takeoff_angles':pts(np.array(bands)+q)}
ps={}
for q,x in ((48.,136.),(16.,72.),(0.,88.)):
 a=gear+[x,0.,40.]
 orig={k:g+(q-48.)*E[0] for k,g in X.items()}
 maxrot=max(H(g)[1,0] for k,g in orig.items() if not stat(k))
 ps[str(q)]={'centre_x':x,'native_part_hits_in_own_old_X_group_zero_roll':hit(a,orig),
   'exact_outboard_axial_gap_to_whole_old_rotor':float(H(a)[0,0]-maxrot),
   'first_gear_X_box':pts(H(a)[:,0])}
assert ps['48.0']['exact_outboard_axial_gap_to_whole_old_rotor']==16.
assert not ps['48.0']['native_part_hits_in_own_old_X_group_zero_roll']
assert not ps['0.0']['native_part_hits_in_own_old_X_group_zero_roll']
# Do not infer cam travel from the groove midline. Even if one lets every
# portion of the fork and drum touch, entirely captured opening requires
# overlapping 3D axial projections, i.e. centre offset limited by these
# native part envelopes regardless of input gear ratio/angle count.
bounds=cam['native_mesh_shape_mm']
assert bounds['4158']==[[-12.,-12.,-8.],[12.,12.,8.]]
assert [w[2] for w in bounds['4159']]==[-4.,4.]
zl=bounds['4158'][0][2]-bounds['4159'][1][2]
zh=bounds['4158'][1][2]-bounds['4159'][0][2]
assert [zl,zh]==[-12.,12.]
cam_span=zh-zl
assert cam_span==24.
open_axial_window_high=80.
current_native_park=136.
optimisticpark=120.
assert current_native_park-open_axial_window_high>cam_span
assert optimisticpark-open_axial_window_high>cam_span
profile=cam['shell_triangle_follower_depth_closed_intervals_not_full_shape_force']
mins=min(v[0] for x in profile for v in x['surface_clear_candidate_windows_mm_not_strength'])
maxs=max(v[1] for x in profile for v in x['surface_clear_candidate_windows_mm_not_strength'])
# Independently compute the reach of the *same captured true fork prong*
# where it can contact the cam. The entire drum fits XY ±12. Clipping
# the original fork surfaces to this larger square is a conservative
# substitute for r <= 12, not assuming a tiny triangle contact location.
mesh_path=pathlib.Path(sys.argv[2])
mesh_hash='fe3614eaa7f55b9eff0da4aadc516c6d130a6513603e75634a1d899a9da0c1e5'
assert hashlib.sha256(mesh_path.read_bytes()).hexdigest()==mesh_hash
Mcam=json.loads(mesh_path.read_text())
assert Mcam['requestCount']==0 and len(Mcam['dependencyIDs'])==48
real_drum=np.asarray(Mcam['parts']['4158']).reshape(-1,3,3)
real_fork=np.asarray(Mcam['parts']['4159']).reshape(-1,3,3)+[8.,-24.,0.]
assert pts(H(real_drum))==bounds['4158']
assert np.max(np.abs(real_drum[...,0:2]))==12.
def clip(P,k,b,sign):
 out=[]
 for a,c in zip(P,P[1:]+P[:1]):
  h=sign*(a[k]-b);j=sign*(c[k]-b)
  if (h>=-1e-10)!=(j>=-1e-10):out.append(a+(c-a)*h/(h-j))
  if j>=-1e-10:out.append(c)
 return out
portions=[]
for t in real_fork:
 q=list(t)
 for k in (0,1):
  q=clip(q,k,-12.,1.) if q else []
  q=clip(q,k,12.,-1.) if q else []
 portions.extend(q)
contact_z=[float(v) for v in (np.min(portions,axis=0)[2],np.max(portions,axis=0)[2])]
assert contact_z==[-2.,2.]
reach_contact_z=[bounds['4158'][0][2]-contact_z[1],bounds['4158'][1][2]-contact_z[0]]
assert reach_contact_z==[-10.,10.]
contact_span=reach_contact_z[1]-reach_contact_z[0]
# If drum is fixed to old translating stage instead of the stator, peak
# carriage motion is not ignored: use d=x-q. At q in [12,20], x<80
# implies d<68 strictly; existing 16mm park uses d=136-48=88.
moving_need=(136.-48.)-(80.-12.)
assert contact_span==moving_need==20.
# This depends only on the whole genuine follower and drum sizes, not
# on open-space slot samples or unconfirmed rack gear angle.
print(json.dumps({'status':'HOLD_DIRECT_4158_4159_CAPTURED_CAM_SHORTER_THAN_NOMINAL_OUTBOUND_PARK_WORK_STROKE',
 'source_palm_and_native_hashes':pins,'input_old_cam_own_numeric_artifact_sha':cam_hash,
 'retained_positive_2to1_park_result_without_reviving_fixed_ratio':True,
 'Yminus60_second_root_retained':True,'fixed_original_four_caps_measured_top_Y':-28.,
 'original_4_actuators_no_extra':True,'operation_and_layer_commits':0,
 'definite_native_old_wall_intervals_over_entire_q_0_to_48_old_roll_zero':walls,
 'all_phase_material_radius_about_takeoff_axis_at_native_axial_slice_mm':{'Xlocal':xlocal,
  'filled_interval_without_cross_section_boundary':[round(float(ri),8),round(float(ro),8)],
  'old_wall_native_surface_target_radius':round(r,8),'ray_crosses_outside_boundary_once':True},
 'exact_necessary_axial_placement_intervals_q_samples':qposes,
 'position_checks_not_execution_or_proved_drive_contact':ps,
 'continuous_path_constraints_analytic':{'q_mm':[0.,48.],'d':'takeoff_X_minus_qX',
    'working_window_kept_at_q12_to_20_needed_both_teeth_axial_overlap':
        'strict max(64,q+48) < takeoff X < 80',
    'fixed_old_40490_wall_separates_inner_from_outer_candidate_component_for_all_q_and_any_takeoff_angle':bands,
    'starting_d_at_retained_park':88.,
    'working_d_above_upper_wall_band_for_entire_selected_q_window':True,
    'any_retraction_via_d_below_41p9_crosses_true_wall_for_old_roll_zero':True,
    'positive_axially_clear_end_q0_outboard_can_be_X88_like_checked_not_new_coupler':True,
    'working_X_lt80_requires_change_of_sign_of_X_travel_between_park_136_and_end_X88':True,
    'safe_bound_outside_window_if_disjoint_from_entire_native_gear_use_outboard_max80_q_plus72_not_needed_for_every_possible_tooth_phase':True},
 'captured_OEM_4158_4159_direct_1_to_1_output_no_lever_or_second_coupler':{
   'native_4158_4159_axial_bounds_mm':[[-8.,8.],[-4.,4.]],
   'contact_overestimate_even_if_the_entire_axial_profiles_are_free_to_touch':{'allowed_relative_fork_centres_mm':[zl,zh],'absolute_span_mm':cam_span},
   'older_ordinary_follower_registration_grid_145_angle_reported_axial_range_not_full_continuous_bound':[mins,maxs],
   'strictly_required_follower_stroke_lower_bound_from_current_park136_mm':current_native_park-open_axial_window_high,
   'remaining_shortfall_even_if_24mm_optimistically_usable':current_native_park-open_axial_window_high-cam_span,
   'alternative_current_envelope_clear_park_at120_boundary_requires_larger_than_mm':optimisticpark-open_axial_window_high,
   'remaining_shortfall_using_that_axial_separation_bound_mm':optimisticpark-open_axial_window_high-cam_span,
   'same_raw_cam_mesh_payload_verified':mesh_hash,
   'real_fork_in_current_native_registration_XY': [8.,-24.],
   'actual_fork_facing_portion_clipped_to_the_drum_containing_square_axial_bound_mm':contact_z,
   'contact_upper_offset_even_if_any_covered_surfaces_can_touch':reach_contact_z,
   'maximum_full_direct_held_travel_mm':contact_span,
   'required_travel_for_fixed_drum_strictly_over_mm':current_native_park-open_axial_window_high,
   'co_moving_drum_must_shift_relative_d_by_strictly_more_than_mm':moving_need,
   'co_moving_direct_stroke_equal_to_optimistic_limit_is_still_insufficient_open_window':True,
   'other_park_choice_when_drum_comoves_is_not_proved_rejected':True,
   'no_load_or_absolute_endpoint_lock_proof':True},
 'roles_not_implemented': 'A direct stock captured cam may provide angularly sequenced motion, but no attachment to the X slide, longer armed combination, powered amplifier, OEM hard retention or force-proof whole move is added. Park and outboard return accessibility cannot by itself certify the arbitrary intervening path. Limited scope one direct fork topology; other fundamentally mechanical output combinations not screened.'},sort_keys=True,indent=2))
