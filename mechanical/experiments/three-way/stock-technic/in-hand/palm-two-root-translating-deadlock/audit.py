#!/usr/bin/env python3
"""Strict necessary geometric gates; no pose added to the robot or its controls."""
import functools,hashlib,json,math,pathlib,runpy,subprocess,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
BAS='mechanical/experiments/three-way/'
pins={
 BAS+'stock-technic/turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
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
def rayY(g,x,z,yl,yh):
 A=g[:,:,[0,2]];u=A[:,1]-A[:,0];v=A[:,2]-A[:,0];w=np.array([x,z])-A[:,0]
 cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
 d=cross(u,v);ok=np.abs(d)>1.e-10
 a=np.divide(cross(w,v),d,out=np.zeros_like(d),where=ok)
 b=np.divide(cross(u,w),d,out=np.zeros_like(d),where=ok)
 h=g[:,0,1]+a*(g[:,1,1]-g[:,0,1])+b*(g[:,2,1]-g[:,0,1])
 hits=ok&(a>=-1e-8)&(b>=-1e-8)&(a+b<=1.+1e-8)&(h>=yl-1.e-8)&(h<=yh+1e-8)
 return pts([x,h[hits].min(),z]) if hits.any() else None
def cr(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1.e-7 else None
def rayZ(g,x,y,a,b):
 w=rayY(g@np.array([E[0],E[2],E[1]]),x,y,a,b)
 return pts([w[0],w[2],w[1]]) if w is not None else None
def rayX(g,y,z,a,b):
 w=rayY(g@np.array([E[1],E[0],E[2]]),y,z,a,b)
 return pts([w[1],w[0],w[2]]) if w is not None else None
p397='generated/mechanical/models/FB0-held.mpd'
sha397='ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e'
p870=BAS+'stock-technic/in-hand/five-x-level-shoe-stock-outboard-inspection.mpd'
sha870='a6d1c48f4e273eed109c7f57319421d3135f63bf4588e37d19d999a000c2a3db'
for p0,digest in ((p397,sha397),(p870,sha870)):
 assert hashlib.sha256((root/p0).read_bytes()).hexdigest()==digest
assert '0 Technic Connector Block  3 x  3 with  9 Perpendicular Holes' in (root/p397).read_text()
assert '0 Technic Axle  4 with Stop' in (root/p870).read_text()
M=root/(BAS+'in-hand/model.js')
m=M.read_text()
assert "hinge(id+'-slide',id+'-slide',X,0,48" in m
assert 'X对爪、Z对爪、竖直上下套口各一反向联动；中心四柱独立为第四舵机' in m
assert all('geek' not in p['part'].lower() and '87761' not in p['part'] for p in P.values())
C={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k,g in C.items() if k.startswith('center-cap-') and abs(H(g)[1,1]+28.)<1.e-8])==4
O={k:g for k,g in G.items() if P[k]['group']=='original_palm_static'}
X={k:g for k,g in G.items() if k.startswith(('x-p-','x-n-'))}
X_nonrolling={k:g for k,g in X.items() if k.endswith(('turntable-base','motor','pinion'))}
X_roll={k:g for k,g in X.items() if k not in X_nonrolling}
# Reconstruct prior verified root frame coordinates, do not take the old
# load-bearing Y−60 hole/pin or mistake X72 tower for an X slider.
tower=stock('32278')@np.array([E[0],E[2],-E[1]])+[72.,-4.,64.]
shorts={str(y):stock('32316')@np.array([E[1],E[2],E[0]])+[64.,y,56.] for y in (-60.,-36.)}
rawpin_toZ=lambda k:stock(k)@np.array([E[2],E[1],-E[0]])
root_pins={str(y):rawpin_toZ('6558')+[72.,y,60.] for y in (-60.,-36.)}
for y in (-60.,-52.,-36.):
 assert rayZ(tower,72.,y,60.,68.) is None and rayZ(tower,75.4,y,60.,68.) is not None
# True 39793 vertical ports, distinct from the perpendicular offset
# half-pocket. The closest half-pocket is only one candidate, no alternate block.
seat=stock('39793')@np.array([E[0],-E[2],E[1]])+[72.,-44.,72.]
assert pts(H(seat))==[[60.,-55.6,68.],[84.,-32.4,76.]]
true_roots={}
for y in (-52.,-36.):
 assert rayZ(seat,72.,y,68.,76.) is None
 wall=rayZ(seat,75.3,y,68.,76.)
 assert wall
 true_roots[str(y)]={'axis_world':[72.,y,72.],'fixed_ring_ray':rayZ(tower,75.3,y,60.,68.),
    'native_39793_wall':wall}
anchors={'old_Yminus60_support_6558':root_pins['-60.0'],'retained_Yminus36_6558':root_pins['-36.0'],
  'candidate_Yminus52_2780':rawpin_toZ('2780')+[72.,-52.,68.]}
support={k:g for k,g in O.items()};support.update({'same_old_support_32278_outer_tower':tower})
support.update({'previous_32316_at_Y'+k:v for k,v in shorts.items()})
seat_adj={k:w for k,a in support.items() if (w:=cr(seat,a))}
assert not seat_adj
# Same original Y−36 joint survives. Its 6558 front reach is only Z72
# while the nominal block ends Z76; partial overlap is not positive retention.
stack_overlap=pts([max(H(seat)[0,2],H(anchors['retained_Yminus36_6558'])[0,2]),
                   min(H(seat)[1,2],H(anchors['retained_Yminus36_6558'])[1,2])])
assert stack_overlap==[68.,72.]
# Orthogonal X side port at Y−48 (4 mm off the root-array centre), Z72.
# Determine the hard wall from the positive-X approach without treating
# a center ray as seated, and record a second section proving the perimeter.
pierce=[-48.,72.]
wall=rayX(seat,*pierce,72.,84.1)
edge=rayX(seat,-48.,74.6,72.,84.1)
assert wall and abs(wall[0]-75.6)<.001 and edge
shaft0=stock('87083')+[68.8,-48.,72.] # head plane X84 if it were to seat
v=stock('87083').reshape(-1,3)
head=v[np.linalg.norm(v[:,1:],axis=1)>2.55]
ht=round(float(np.ptp(head[:,0])),8)
assert ht==.8 and pts(H(shaft0)[:,0])==[53.,84.8]
# Start outside, translate along the actual orthogonal pocket line.
trace={}
for d in np.arange(40.,-.01,-.125):
 shaft=shaft0+[d,0.,0.]
 rs={k:w for k,z in (support|anchors|{'new_39793_pos_stop_block':seat}).items() if (w:=cr(shaft,z))}
 trace[str(float(d))]=rs
 if rs:break
first=next(((d,x) for d,x in trace.items() if x),None)
assert first
# Exact projected separation from any old X source face to the new
# candidate's input body, including signed original rotation. A full
# old gear-angle envelope can't solve an axial Z gap. The nonrotating
# port and X travel retain z, the rotating group only expands to radius.
old_zero=max((float(H(a)[1,2]),k) for k,a in X.items())
old_roll=max((float(np.linalg.norm(a[...,1:3],axis=-1).max()),k) for k,a in X_roll.items())
old_other=max((float(H(a)[1,2]),k) for k,a in X_nonrolling.items())
old_full=max(old_roll,old_other)
axis_stage_z72=float(H(shaft0)[0,2])
assert abs(axis_stage_z72-68.8)<1.e-8
gap72=axis_stage_z72-old_zero[0]
gap76=76.-old_zero[0]
assert abs(gap72-33.2)<1.e-8 and abs(gap76-40.4)<1.e-8
assert old_full[0]<axis_stage_z72
# Signed stage ownership. The nominal 0.8 mm of stock flange is an
# independent *necessary* travel for a hypothetical matching receiver
# trapping its entire flange axially, not a derived complete actuator
# requirement; no fabricated receiver/servo travel is claimed.
result={
 'status':'HOLD_FINAL_RETAINED_PALM_TRANSLATING_LATCH_INPUT_MISSING_ORTHOGONAL_NATIVE_POCKET_BLOCKS_STOP_SHAFT',
 'source_hashes':pins|{p397:sha397,p870:sha870},
 'keep_prior_Yminus60_load_pin_independent':True,'Yminus60_pin_orig_third_root_is_not_consumed_or_used_as_drive':True,
 'fixed_original_four_caps_mm':[-28.]*4,'old_Z_drive_not_used_or_removed':True,'no_power_no_remote':True,
 'candidate_single_native_39793_root_bore_reaches':[true_roots['-52.0'],true_roots['-36.0']],
 'old_Yminus36_6558_engagement_mm_not_retention':stack_overlap,'block_vs_other_true_static_nominal_seat':seat_adj,
 'candidate_true_orthogonal_X_pocket':{'mouth_yz_mm':pierce,'native_inner_wall_point_mm':wall,'rim_ray_world_mm':edge,
   'hole_line_not_available_beyond_web':True,'insertion_first_strict_queried_before_stop_shouldered_depth':first,
   'previous_clean_queried_positions_count':len(trace)-1,
   'manufactured_87083_integral_shoulder_axial_thickness_mm':ht,
   'positive_nonelastic_shoulder_not_reached_and_not_used_as_custody':True},
 'actual_X_nominal_cup_stage_geometry':{
   'old_X_model_slide_range_mm':[0,48],'maximum_original_X_Z_at_zero_roll':old_zero,'max_original_X_all_roll_rotating_group_transverse_extent':old_roll,
   'maximum_original_X_Z_nonrolling_or_not_co_rotating':old_other,'whole_old_X_all_angle_max_Z_upper_bound':old_full,
   'same_former_short_lever_roots_Z76_lower_to_original_zero_roll_mm':round(gap76,8),
   'nearest_plausible_Z72_slider_body_to_same_old_X_zero_roll_gap_mm':round(gap72,8),
   'nearest_plausible_Z72_slider_body_to_bound_any_old_X_rolling_gap_mm':round(axis_stage_z72-old_full[0],8),
   'nearest_plausible_Z72_slider_body_to_old_X_not_co_rolling_material_gap_mm':round(axis_stage_z72-old_other[0],8),
   'nearby_real_39793_perpendicular_port_is_not_actually_connected_to_real_X_Geekservo_output':True,
   'mounted_Geekservo_no_validated_source_geometry_or_available_travel_in_this_198_part_model':True},
 'smallest_independent_prelock_stroke_gate':{
   'positive_no_cup_travel_phase_required':True,
   'conditional_lower_bound_if_fully_capture_entire_nominal_87083_flange_and_release_axially_mm_strict_gt':ht,
   'actual_receiver_geometry_output_and_lost_motion_unknown':True,'counted_installed_independent_travel_mm':None,
   'receiver_hard_contact_before_old_action_true_measurement_required':True,'after_transfer_independent_positive_custody_required_before_reverse':True,
   'do_not_buy_or_test_existing_palm_candidate_in_this_architecture':True},
 'next_whole_frame_relayout_requirements':'Place a real mapped X input/lost-motion and slider stop on same nonrolling carriage datum, retain the two genuine non-collinear static root locations and untouched fourth support, require receive-before-release before using any original action. Do not move each same 39793 port or reuse Z drive.'}
print(json.dumps(result,indent=2,sort_keys=True))
