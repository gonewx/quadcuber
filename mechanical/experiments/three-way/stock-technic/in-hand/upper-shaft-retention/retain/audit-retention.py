#!/usr/bin/env python3
"""Independent roles of signed reaction and axial retention; local CAD only."""
import contextlib, hashlib, io, json, math, os, pathlib, runpy, sys
import numpy as np

D=pathlib.Path(__file__).resolve().parent
S=pathlib.Path(sys.argv[1])
L=pathlib.Path(os.environ['PALM_LOCATOR_MPD'])
root='mechanical/experiments/three-way/stock-technic'
wing=S/root/'four-arm/wing-r8/front-reviews/mpd/R8-bare-24316-rear-stop.mpd'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(wing)=='4d62e8c61e4f7c123fa5a669db68ec4100f3c0a2f60bbe188d1cfcbfca76306f'
section=wing.read_text().split('0 FILE 24316.dat\n',1)[1].split('0 FILE ',1)[0]
sec_sha=hashlib.sha256(section.rstrip().encode()).hexdigest()
assert sec_sha=='4df707c7efab05e5aec8ef64f9cc87f254bcf8ff8f20261cf75fd5c08ceec7d8'
assert '0 Author: Owen Burgoyne' in section and 'CC BY 4.0' in section
with contextlib.redirect_stdout(io.StringIO()):
 m=runpy.run_path(str(D/'audit-oem-pad.py'))
E=np.eye(3);B=m['B'];N=m['N'];R=m['R'];M=m['M'];reg=m['reg'];J=m['J']
def b(g):return B(g).round(8).tolist()
toe,rear,pad,front=[m[k] for k in ('toe','rear','pad','front')]
upper=m['installed']['existing_upper_4519']
raw=M.local_oem(wing,wing,['24316.dat'])['24316.dat']@m['A']
# Right-handed orientation, authored +X (molded head) points world -Z.
ax24316=raw@np.array([-E[2],E[1],E[0]])+[56,-80,47.2]
assert b(upper)==[[53.6,-82.4,36.],[58.4,-77.6,60.]]
assert b(ax24316)==[[52.8,-83.2,35.2],[59.2,-76.8,59.]]
assert b(front)[1][2]==35.6 and b(toe)[0][2]==36.
assert np.allclose(B(raw)[:,0],[-11.8,12])
front_hit=N.crossing(ax24316,front)
assert front_hit and 35.2<=front_hit[2]<=35.6
old_negative=N.crossing(upper-E[2],front)
assert old_negative and not N.crossing(upper,front)
def model(label):
 Q={}
 for k,p in m['P'].items():
  if k in m['rem']:continue
  if k not in reg:
   Q[k]=p['mesh']
   continue
  v=p['mesh']-(p['center_mm']-reg[k]['worldRestOriginMm'])
  for j in reg[k]['jointsInnerFirst']:
   if J[j]['type']=='prismatic':v=v+m['st'][label]['pose'][j]*np.array(J[j]['worldZeroAxis'])
   else:assert not m['st'][label]['pose'][j]
  Q[k]=v
 assert len(m['m']['caps'])==4 and all(np.isclose(Q[k][:,:,1].max(),-28.) for k in m['m']['caps'])
 Q|=m['installed']|{'new_39793':pad,'front_6558':m['p1'],'front_2780':m['p2']}
 return Q

def collisions(Q,g):
 a,c=B(g);r={}
 for k,v in Q.items():
  lo,hi=B(v)
  if np.any(np.maximum(lo-c,a-hi)>1.e-8):continue
  p=N.crossing(g,v)
  if p is not None:r[k]=p
 return r

# No candidate added behind the existing shaft; only independent viewing/
# approach line samples, nominal unrelated shoulders, and full old shaft tests.
data={}
for label in ('U_work','X_handoff'):
 Q=model(label)
 Q.pop('existing_upper_4519')
 old=[{'positive_Z_withdrawal_mm':i,'approx_bore_overlaps_mm':{
  'forward_round_bore':max(0,8-i),'rear_cross_bore':max(0,min(60,60+i)-max(52,36+i))},'strict':collisions(Q,upper+i*E[2])}
  for i in [0,.01,1,2,4,8,12,16,20,24]]
 assert not any(v['strict'] for v in old)
 trial={str(i):collisions(Q,ax24316+i*E[2]) for i in [-40,-32,-24,-16,-12,-8,-4,-2,-1,-.5,0]}
 assert not trial['-40'] and trial['0']['existing_front_32140']==front_hit
 assert 'existing_front_32140' in trial['-24']
 # An unobstructed narrow ray from +Z is only sight/reach along that line,
 # not a mount point, tool cylinder, proof of removal access, or new part.
 rays=R({k:{'mesh':g} for k,g in Q.items()})
 sense={str(i):[rays.hit([56+dx,-80+dy,i+32],[56+dx,-80+dy,i])
  for dx,dy in [(0,0),(3.4,0),(-3.4,0),(0,3.4),(0,-3.4)]] for i in [60,62,64,68]}
 assert all(x[0] is None for x in sense.values()),sense
 assert all(w['part_id']=='existing_6536' and w['before_target_mm']==0 for w in sense['60'][1:])
 assert all(not any(sense[str(i)]) for i in (62,64,68))
 tool=rays.hit([56,-80,4],[56,-80,36])
 assert tool['part_id']=='existing_front_32140' and tool['point_mm']==[56.,-80.,28.4]
 data[label]={'original_slides_mm':m['st'][label]['pose'],'4519_plus_Z_full_old_shaft_discrete':old,
  '24316_along_Z_from_inner_side_discrete':trial,'from_minus_Z_centerline':tool,
  'positive_Z_32mm_segment_axis_and_4_offsets_3p4mm_measure_only':sense}

# Separate shear/reaction geometry from the above unsupported axial capture.
pivot=np.array([56.,-92,48.]);pusher=m['installed']['existing_rear_2780'];yaw={}
for angle in [-90,-60,-45,-8,-2,-1,-.125,-.025,-.01,.01,.025,.125,1,2,8,45,60,90]:
 a=math.radians(angle);c,s=math.cos(a),math.sin(a)
 g=(rear-pivot)@np.array([[c,0,s],[0,1,0],[-s,0,c]]).T+pivot
 hit=N.crossing(g,toe); engaged=N.crossing(g,pusher)
 if abs(angle)<90:assert hit
 else:assert not hit and engaged
 yaw[str(angle)]={'15100_rotated_about_existing_Y_male_pin_vs_toe':hit,'vs_present_transverse_2780':engaged}
pins=[('forward_39793_z24',pad,[48,-72,24]),('forward_39793_z32',pad,[56,-72,32]),
 ('forward_32140_z24',front,[48,-80,24]),('forward_32140_z32',front,[56,-80,32]),
 ('ground_32278_z24',m['Q']['wrist-z-beam1'],[48,-88,24]),('ground_32278_z32',m['Q']['wrist-z-beam1'],[48,-88,32])]
radial={}
for k,g,p in pins:
 p=np.array(p,float);rq=R({k:{'mesh':g}})
 radial[k]={f'{axis}{sign:+d}':rq.hit(p,p+sign*3.7*E[axis]) for axis in [0,2] for sign in [-1,1]}
 assert all(radial[k].values()),(k,radial[k])
 for val in radial[k].values():assert abs(val['before_target_mm']-1.3)<.08,(k,val)
Q=model('U_work')
module=[*m['installed'].values(),pad,m['p1'],m['p2']]
top=max(B(g)[1,1] for g in module)
low_X=min(B(g)[0,0] for g in module)
sweep={}
for axis in ('x','z'):
 candidates=[k for k in Q if k in reg and axis+'-roll' in reg[k]['jointsInnerFirst']]
 if not candidates:
  candidates=[k for k in Q if k in reg and any(v.startswith(axis+'-') and 'roll' in v for v in reg[k]['jointsInnerFirst'])]
 assert len(candidates)==23,candidates
 safe=max(float(np.linalg.norm(Q[k][:,:,[0,1] if axis=='z' else [1,2]],axis=2).max()) for k in candidates)
 assert abs(safe-48.8547994717735)<1e-8
 sweep[axis]={'native_part_ids':candidates,'max_radial_coordinate_mm':safe,'full_revolution_Y_separation_mm':-safe-top}
uc=[k for k in Q if k in reg and 'layer-roll' in reg[k]['jointsInnerFirst']]
assert uc
ulow=min(B(Q[k])[0,1] for k in uc)
lo=[k for k in Q if k in reg and 'lower-slide' in reg[k]['jointsInnerFirst']]
assert lo
xhigh=max(B(Q[k])[1,0] for k in lo)
assert np.allclose([top,low_X,ulow,xhigh],[-68,44.4,8,35.6])
print(json.dumps({
'status':'HOLD_UPPER_OEM_SHAFT_AXIAL_ESCAPE_AND_24316_INTERFERENCE_REJECTED',
'baseline_commit':m['m']['result']['source']['baseline_commit'],
'source_SHA256':{'native_dependencies_output':digest(L),'OEM_24316_donor_MPD':digest(wing),'exact_OEM_24316_section_UTF8_no_trailing_whitespace':sec_sha},
'OEM_24316_author_license':'Owen Burgoyne [C3POwen], CC BY 4.0, LDraw Official Update 2025-09; exact native section pinned; no geometry redistributed',
'unchanged_four_caps_top_Y_mm':m['m']['caps'],
'old_4519_x_y_center_mm':[56,-80],'old_axial_bounds_Z_mm':[36,60],
'old_4519_negative_Z_1mm_hits_existing_32140':old_negative,
'old_4519_nominal_toe_round_bore_Z_mm':[36,44],
'old_4519_nominal_rear_6536_cross_bore_Z_mm':[52,60],
'candidate_24316_replaces_upper_4519_only':{
 'world_bounds_mm':b(ax24316),'integral_front_flange_Z_mm':[35.2,36.0],
 'nominal_32140_max_Z_mm':35.6,'projected_overlap_Z_mm_not_penetration_depth_or_tolerance':.4,
 'strict_nominal_native_pair_24316_vs_existing_32140_mm':front_hit,
 'actual_beveled_tip_Z_mm':59.,'cross_bore_envelope_overlap_mm_including_bevel':7.,
 'full_section_overlap_mm_not_claimed':True},
'original_source_station_checks':data,
'independent_reaction_geometry':{
 'forward_39793_nominal_toe_contact_area_mm2_not_preload':m['pArea'],
 'forward_toe_positive_0p01_deg_CAD_contact_mm':m['virtual']['0.01']['rotary_foot_enter_new_fixed_front_shoulder'],
 'rear_toe_negative_0p01_deg_CAD_contact_mm':m['virtual']['-0.01']['old_separate_rear_shoulder'],
 'two_front_ground_Y_pins_signed_radial_wall_rays':radial,
 'normalized_only_unit_front_contact_N_and_required_secondary_X_shear_N_per_front_N':(58.5427-48)/8.,
 'rear_service_yaw_is_not_free_with_transverse_2780_in_place':yaw,
 'rear_transverse_2780_molded_retention_not_measured':True,
 'nominal_rotor_isolation_only':{
  'module_top_Y_mm':top,'X_and_Z_true_roll_groups_continuous_Y_projection':sweep,
  'upper_roll_Y_at_zero_mm':ulow,'upper_additive_slide_Y_mm':[0,64],
  'lower_only_Y_slide_separation_X_mm':low_X-xhigh}},
'candidate_behind_original_axle_was_not_installed_or_screened_as_a_mount':True,
'actual_torque_preload_anti_drop_power_loss_and_loaded_support_not_tested':True,
'no_cube_release_no_motor_change_no_external_cube_contact':True,'layer_commits':0},ensure_ascii=False,sort_keys=True,indent=2))
