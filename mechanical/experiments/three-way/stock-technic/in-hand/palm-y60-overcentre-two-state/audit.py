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
def rayZ(g,x,y,a,b):
 w=rayY(g@np.array([E[0],E[2],E[1]]),x,y,a,b)
 return pts([w[0],w[2],w[1]]) if w is not None else None
def Q(deg):
 c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
 return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
def turn(g,o,a):
 return (g-o)@Q(a)+o
def bb(a,b):return float(np.linalg.norm(np.maximum(0.,np.maximum(a[0]-b[1],b[0]-a[1]))))
def cr(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-7 else None
B=BAS+'stock-technic/in-hand/five-x-level-shoe-stock-band-x96-notes.md'
band=(root/B).read_bytes()
assert all(q in band.decode() for q in ('85543','15mm','1.6mm','3.4/4.6mm'))
sha=hashlib.sha256(band).hexdigest()
m=(root/(BAS+'in-hand/model.js')).read_text()
assert 'X对爪、Z对爪、竖直上下套口各一反向联动；中心四柱独立为第四舵机' in m
assert all('geek' not in p['part'].lower() for p in P.values())
C={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k,g in C.items() if k.startswith('center-cap-') and abs(H(g)[1,1]+28.)<1.e-8])==4
F={k:g for k,g in G.items() if P[k]['group']=='original_palm_static'}
X={k:g for k,g in G.items() if k.startswith(('x-p-','x-n-'))}
# Reconstruct the same OEM subset used for Y-60 second root (not an
# assumption that its real connectors are approved under load).
T=stock('32278')@np.array([E[0],E[2],-E[1]])+[72.,-4.,64.]
q32316=np.array([E[1],E[2],E[0]])
shorts={}
for y in (-60.,-36.):
 shorts[str(y)]=stock('32316')@q32316+[64.,y,56.]
 assert rayZ(F['wrist-column48-48'],48.,y,44.,52.) is None
 assert rayZ(shorts[str(y)],48.,y,52.,60.) is None
 assert rayZ(shorts[str(y)],72.,y,52.,60.) is None
for y in (-60.,-52.,-36.):
 assert rayZ(T,72.,y,60.,68.) is None and rayZ(T,75.4,y,60.,68.) is not None
F=F|{'previous_nominal_tower_32278':T}|{'previous_32316_at_Y'+k:v for k,v in shorts.items()}
# In front of the tower, the plate is one actual 32523 with genuine
# holes X64/72/80. It has one round mounting pin at [72,-36], not a
# keyed axis. Round mounting pin fit is not a physical latch.
pivotbar=np.array([72.,-36.,72.])
rockpivot=np.array([72.,-52.,80.])
bar=stock('32523')@np.array([E[1],E[2],E[0]])+pivotbar
rr=stock('32523')@np.array([E[0],-E[2],E[1]])+[72.,-44.,80.]
for x in (64.,72.,80.):
 assert rayZ(bar,x,-36.,68.,76.) is None
 assert rayZ(bar,x,-32.6,68.,76.) is not None
for y in (-52.,-44.,-36.):
 assert rayZ(rr,72.,y,76.,84.) is None
 assert rayZ(rr,75.4,y,76.,84.) is not None
raw_ax=stock('87083')@np.array([E[2],E[1],-E[0]])
long_probe={str(x):raw_ax+[x,-36.,68.8] for x in (64.,80.)}
long_tail_hits={x:p for x,a in long_probe.items() if (p:=cr(a,shorts['-36.0']))}
assert len(long_tail_hits)==2
# Use the genuine shorter 32054 stock stop-with-bush, preserving exactly
# the same stop axes; no change to old 32316, both old wrist roots or
# the height of the arm. The original longer hardware refusal remains.
stem={str(x):stock('32054')@np.array([E[2],E[1],-E[0]])+[x,-36.,76.] for x in (64.,80.)}
axle=stock('32073')@np.array([E[2],E[1],-E[0]])
fixed_bush=stock('3713')+[72.,-60.,88.]
fixed_bush_axis=vecF=np.array([72.,-60.,88.])
moving_rim=stock('42610')+[72.,-44.,88.]
vecM=np.array([72.,-44.,88.])
bandaxis=np.array([72.,-52.,88.])
extaxles={'pinned_fixed_pulley_shaft_true_32073':axle+[72.,-60.,72.],
   'pinned_rocker_pivot_true_32073':axle+[72.,-52.,72.],
   'moving_rim_stub_axis_nominal_only':stock('3705')@np.array([E[2],E[1],-E[0]])+[72.,-44.,84.]}
unmoved={'bar_32523_grounded_only_by_its_center_2780':bar}|{f'stock_32054_stop_at_X{x}':g for x,g in stem.items()}
old_y60_bridge_tower_pin=stock('6558')@np.array([E[2],E[1],-E[0]])+[72.,-60.,60.]
proposed_fixed_spring_axle=extaxles['pinned_fixed_pulley_shaft_true_32073']
old_new_axis_overlap=pts([max(H(old_y60_bridge_tower_pin)[0,2],H(proposed_fixed_spring_axle)[0,2]),
                         min(H(old_y60_bridge_tower_pin)[1,2],H(proposed_fixed_spring_axle)[1,2])])
assert old_new_axis_overlap==[52.,72.]
y60_shared=cr(old_y60_bridge_tower_pin,proposed_fixed_spring_axle)
assert y60_shared
ground_without_hidden_used_round_joint=F|{k:g for k,g in extaxles.items() if not k.startswith('moving')}
def movable(t):
 return {'main_32523_rocker':turn(rr,rockpivot,t), '42610_moving_pulley':turn(moving_rim,rockpivot,t)}
def blockers(t,phi):
 bar_assembly={k:turn(g,pivotbar,phi) for k,g in unmoved.items()}
 return {f'{u} vs {k}':r for u,g in movable(t).items() for k,h in bar_assembly.items() if (r:=cr(g,h)) is not None}
gnd0={f'{k} vs {j}':r for k,g in unmoved.items() for j,b in ground_without_hidden_used_round_joint.items() if (r:=cr(g,b)) is not None}
assert not gnd0,gnd0
steps=([float(v) for v in np.arange(0.,40.001,.125)])
first={}
states={}
for sign in [-1,1]:
 row={}
 for a in steps:
  t=a*sign
  p=blockers(t,0.)
  row[str(t)]=p
  if p:
   first[str(sign)]={'signed_sample_deg':t,'signed_previous_queried_deg':(a-.125)*sign,'strict_hits':p}
   break
 states[str(sign)]=row
assert first.keys()=={'-1','1'}
# The crossbar and its two stops occupy a plane in front of its stock
# tower. Check whether they can rotate around the *actual* mounting pin
# without obstruction from other original or added static geometry.
bar_sweep={}
for a in np.r_[np.arange(0.,-15.001,-.25),np.arange(.25,15.001,.25)]:
 r={f'{u} vs {k}':p for u,g in unmoved.items() for k,z in ground_without_hidden_used_round_joint.items()
       if (p:=cr(turn(g,pivotbar,a),z)) is not None}
 bar_sweep[str(round(float(a),4))]=r
assert all(not v for v in bar_sweep.values())
# Look for an explicit extreme-angle escape even though the centered
# round pin has not been removed. These are *diagnostic* disconnected
# sample poses, not a proof of an executable coupled release.
extra={}
finite_escape={}
for sg in [-1,1]:
 t=first[str(sg)]['signed_sample_deg']
 for a in [sg*4.,-sg*4.,sg*8.,-sg*8.,sg*12.,-sg*12.,sg*15.,-sg*15.]:
  key=str((t,a))
  extra[key]=blockers(t,a)
  if not extra[key]:
   prior=t-sg*.125
   route=[(prior,float(v)) for v in np.linspace(0.,a,33)]+[(float(v),a) for v in np.linspace(prior,t,9)]
   bad=[(r,d,hit) for r,d in route if (hit:=blockers(r,d))]
   finite_escape[str(sg)]={'target_stop_bar_turn_deg':a,'rocker_angles_range_deg':[prior,t],
     'no_strict_overlap_queried_steps':len(route)-len(bad),'total_queries':len(route),'dependence_on_saved_contact_does_not_test_physical_motion':True}
   break
# Ideal open-belt centre geometry. Its free reference is historical,
# not a material calibration and not actual fit or elasticity.
small,big=3.4,4.6
def bd(a):
 d=np.linalg.norm(turn(vecM,bandaxis,a)-vecF)
 D=big-small;l=2.*math.sqrt(d*d-D*D)+math.pi*(big+small)+2.*D*math.asin(D/d)
 dur=-8.*math.sin(math.radians(a)/2.)
 dld=2.*math.sqrt(d*d-D*D)/d
 return {'signed_theta_deg':a,'native_centres_span_mm':round(float(d),8),'ideal_belt_length_mm':round(l,8),
         'minus_free_85543_nominal_mm':round(l-math.pi*15.,8),
         'per_unit_tension_signed_moment_map_mm_not_force':round(-dld*dur,8)}
assert bd(-10)['per_unit_tension_signed_moment_map_mm_not_force']<0<bd(10)['per_unit_tension_signed_moment_map_mm_not_force']
# Actual original X carriage only translates in X along the proposed X
# channel. None of the zero-roll carriage meshes can directly touch these
# external root parts in their inspected reserve.
old_high=max((float(H(a)[1,2]),k) for k,a in X.items())
package_stack=min(float(H(u)[0,2]) for k,u in movable(0.).items() if k=='main_32523_rocker')
gap=package_stack-old_high[0]
assert abs(gap-40.4)<1.e-7
out={'status':'HOLD_TRUE_OVER_CENTER_SIGN_CAN_BE_MODELED_BUT_HARD_STOP_PLATE_ESCAPES_AND_EXISTING_INPUT_NOT_DEFINED',
 'source_hashes':pins|{B:sha},'reference_y_minus_60_fixed_root_xyz':[72.,-60.,64.],
 'first_root_retained_at_Yminus36':True,'known_prior_true_Yminus60_local_frame_not_loaded_qualification':True,
 'given_original_four_Geekservo_roles':['X bilateral lateral clamp','Z bilateral lateral clamp','U/L opposed travel','independent central four posts'],
 'no_real_remaining_Geekservo_stroke_measured_for_this_palm_or_native_actuator_mount':True,
 'existing_X_slide_only_camera_model_not_assembled':True,
 'original_X_zero_roll_highest_world_Z_mm':old_high,
 'current_OEM_rocker_no_direct_contact_to_original_X_whole_stage_signed_gap_mm':round(gap,8),
 'new_native_parts_stock_form_not_spares_confirmed':{'32523':2,'3713':1,'42610':1,'32054':2,'85543':'only previously documented nominal geometry'},
 'true_pivot_and_outer_port_geometry':{'rocker_z_axis':[72.,-52.,80.],
     'stop_crossbar_only_round_Z_root':[72.,-36.,68.],
     'moving_elastic_pulley_at_neutral':pts(vecM),'fixed_elastic_pulley':pts(vecF),'stock_belt_pitch_geometry_no_force_test':[small,big]},
 'ideal_overcentre_signed_map_only':[bd(t) for t in (-15.,-10.,-5.,0.,5.,10.,15.)],
 'nominal_two_end_stops_if_plate_artificially_fixed':first,'park_true_native_mesh_input_null_until_observed_pickup':True,
 'end_registered_plate_static_hits_excluding_own_joint':gnd0,
 'excluded_original_longer_same_axis_87083_tails_vs_preserved_Yminus36_32316':long_tail_hits,
 'fixed_elastic_anchor_32073_would_share_existing_6558_force_path_for_Yminus60_root':{
   'used_6558_Z_extent_mm':pts(H(old_y60_bridge_tower_pin)[:,2]),'same_axis_intersection_span_mm':old_new_axis_overlap,
   'strict_contact_world_point_on_native_mesh':y60_shared,'original_6558_never_removed_or_replaced':True},
 'rotation_diagnostic_stop_plate_retains_single_actual_mounting_pin_and_one_round_DOF':{
   'separate_bar_assembly_tested_angles_deg':[-15.,15.],'q_step_deg':.25,
   'strict_sampled_hits_to_real_fixed_structural_members':sum(bool(x) for x in bar_sweep.values()),
   'fixed_endpoint_not_independent_reaction':True,'unloaded_held_single_pin_not_second_support':True,
   'unchanged_real_pinned_plate_can_rotate_diagnostic_static_phases_beyond_fixed_stop':extra,
   'same_axis_sampled_escape_phases':finite_escape,
   'does_not_prove_full_coupled_release_path':True},
 'phase_and_force_path':{
  'S0_original_centres_continuous_premise_no_actual_load_measured':'four caps stay fixed; leave existing X/Z/U stages untouched',
  'S1_ahead_of_original_X_motion_required':'servo or other action cannot replace captive sign support. Original X not known to reach this latch, measured safe reserve absent.',
  'S2_lock_before_handoff_required':'candidate hard face reacts to a stop plate that is free around its one round pin. Band tension and servo torque are not hardware locks.',
  'S3_return_before_release_required':'needs distinct, sign-verified holder as original channel moves, plus physical actor/unload order; none is authorized.'},
 'keep_all_old_centre_caps':True,'old_Z_not_used_as_actuation':True,'powered_tests':0,'layer_commits':0,'remotes_changed':False}
print(json.dumps(out,indent=2,sort_keys=True))
