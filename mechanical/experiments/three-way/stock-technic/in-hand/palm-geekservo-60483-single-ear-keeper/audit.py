#!/usr/bin/env python3
"""One native external shoulder bypass; do not invent a servo shell or stator."""
import functools,hashlib,math,json,pathlib,runpy,sys,csv
import numpy as np
r=pathlib.Path(sys.argv[1])
core='mechanical/experiments/three-way/stock-technic/turntable/correction/'
paths={'generated/mechanical/models/FB0-held.mpd':'ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e',
       core+'native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
       core+'geekservo-fit/geekservo-interface-measurements.csv':'2ff4c9b0ed72bd3a4f06b9792c2d1020721a8921bd6ea06fd35b84c0d88a74cd',
       core+'build_geekservo_drive_coupon.py':'0aa9b9fca395ee98dd5fd4bee609eba01029d4b1c96b32e71ebf9e776ce02782'}
for f,h in paths.items():
 assert hashlib.sha256((r/f).read_bytes()).hexdigest()==h,f
for v in csv.DictReader((r/(core+'geekservo-fit/geekservo-interface-measurements.csv')).open()):
 assert v['status']=='not_measured' and not v['actual_value']
T=runpy.run_path(str(r/(core+'native_check.py')))
doc=(r/(core+'build_geekservo_drive_coupon.py')).read_text()
assert "'shaft_Cross_nominal_male_length_mm':5.6" in doc
N={}; name=None
norm=lambda v:v.strip().replace('\\','/').lower()
for line in (r/next(iter(paths))).read_text().splitlines():
 if line.startswith('0 FILE '):
  name=norm(line[7:]);N[name]=[]
 elif line.startswith('0 NOFILE'):name=None
 elif name:N[name].append(line)
@functools.lru_cache(None)
def tri(key):
 g=[]
 for l in N[key]:
  a=l.split()
  if not a:continue
  if a[0]=='1':
   b=np.array(a[5:14],float).reshape(3,3)
   g.extend(tri(norm(' '.join(a[14:])))@b.T+np.array(a[2:5],float))
  if a[0] in ('3','4'):
   q=np.array(a[2:],float).reshape(-1,3)
   g.append(q[[0,1,2]])
   if a[0]=='4':g.append(q[[0,2,3]])
 return np.asarray(g,float).reshape(-1,3,3)
assert N['60483.dat'][0]=='0 Technic Beam  2 Liftarm'
assert '1 16 0 -10 0 1 0 0 0 20 0 0 0 1 axlehol4.dat' in N['s/60483s01.dat']
assert '1 16 0 0 20 1 0 0 0 1 0 0 0 1 connhole.dat' in N['s/60483s01.dat']
E=np.eye(3);pts=lambda q:np.asarray(q).round(8).tolist()
h=lambda a:np.array(T['bounds'](a))
shape=lambda k:tri(k)*[.4,-.4,-.4]
lever=shape('60483.dat')@np.array([E[0],E[2],-E[1]])+[0.,0.,4.]
axle=shape('3705.dat')@np.array([E[2],E[1],-E[0]])
assert pts(h(lever)[:,2])==[0.,8.] and pts(h(axle)[:,2])==[-16.,16.]
assert abs(np.linalg.norm(lever[...,:2],axis=-1).max()-11.6)<1.e-8
def R(a):
 v=math.radians(a);c,s=math.cos(v),math.sin(v)
 return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
def c(a,b):
 return T['crossing'](a,b) if T['gap'](a,b)<=1.e-9 else None
src='mechanical/experiments/three-way/stock-technic/in-hand/five-x-level-shoe-stock-outboard-inspection.mpd'
sha='a6d1c48f4e273eed109c7f57319421d3135f63bf4588e37d19d999a000c2a3db'
assert hashlib.sha256((r/src).read_bytes()).hexdigest()==sha
# Keep original 60483 and pinned OEM 87083 from their independent MPDs;
# do not mix duplicate primitive versions between sources.
N2={};name=None
for l in (r/src).read_text().splitlines():
 if l.startswith('0 FILE '):
  name=norm(l[7:]);N2[name]=[]
 elif l.startswith('0 NOFILE'):name=None
 elif name:N2[name].append(l)
N=N2
tri.cache_clear()
assert N['87083.dat'][0]=='0 Technic Axle  4 with Stop'
G=shape('87083.dat')
d=G.reshape(-1,3);head=d[np.linalg.norm(d[:,1:],axis=1)>2.55]
radius=float(np.linalg.norm(head[:,1:],axis=1).max())
assert abs(radius-3.2)<.001 and pts(h(head)[:,0])==[15.2,16.]
U,V=12.,4.
shaft=G@np.array([E[2],E[1],-E[0]])+[U,V,-6.8]
assert pts(h(shaft)[:,2])==[-22.6,9.2]
contact_only_head=shaft[shaft[...,2].min(1)>=8.4-1.e-9]
assert len(contact_only_head)>0
# One favorable and genuinely fixed ear axis from the OEM outline datum,
# not a CAD of the unseen case or a claim that its round hole fixes a pin.
goal=math.degrees(math.atan2(-U,V))
gapx=float(h(shaft)[0,0]-h(lever)[1,0])
assert abs(gapx-5.2)<.001
samples={}
for a in (0.,goal,-90.,90.,180.):
 q=lever@R(a)
 p={}
 for w in (0.,.375,.4,.425,.5,.8,1.6,4.,5.6,6.):
  q2=q+[0.,0.,w]
  p[str(w)]={'whole_87083_strict':c(q2,shaft),'head_only_isolated_plane_diagnostic':c(q2,contact_only_head)}
 samples[str(round(a,8))]=p
assert all(not v['whole_87083_strict'] for v in samples['0.0'].values())
assert samples[str(round(goal,8))]['0.0']['whole_87083_strict']
angles={}
for sign in (-1,1):
 for a in np.arange(0.,90.001,.25):
  d=round(float(sign*a),8)
  hit=c(lever@R(d),shaft)
  if hit:
   angles[str(sign)]={'signed_query_angle_deg':d,'last_queried_angle_deg':round(d-sign*.25,8),'strict_native_point_local_mm':hit}
   break
result={
 'status':'HOLD_SINGLE_EAR_EXTERNAL_87083_CANNOT_RETAIN_CRANK_AND_SWEEP_IT',
 'source_hashes':paths|{src:sha},'fixture_scope':'one candidate for axial retention, not original root fixed stop',
 'source_DP3009_01_Z_datum_notes':'https://nettigo.eu/attachments/589 p5; right ear to shaft 12 mm, upper row of 8 mm pattern offset +4 mm. Mounting/body/marked variant unmeasured.',
 'frame_datum':'U/V/W = catalogue shaft-relative width, height, and outward axial direction',
 'single_right_upper_ear_axis_projected_UV_mm':[U,V],
 'no_assertion_ear_bore_has_axial_capture_and_its_9p6mm_outline_is_only_reference':True,
 'real_stop_stem_W_bounding_mm':pts(h(shaft)[:,2]),'integral_shoulder_nominal_W_range_mm':[8.4,9.2],
 'integral_shoulder_max_radius_actual_stock_mesh_mm':round(radius,8),
 'selected_shoulder_plane_offset_to_crank_front_probe_mm':.4,
 'even_if_entire_keeper_axial_axis_fixed_0deg_60483_hard_separated_by_U_mm':round(gapx,8),
 'zero_degree_axial_loss_still_possible_at_5p6_nominal_engagement_no_stem_contact':True,
 'fixed_ear_keeper_raw_stock_intrudes_rotation_at_some_angles_without_any_pull':angles,
 'localized_head_only_contact_not_passing_whole_part':samples,
 'real_ear_surface_torque_or_axial_mount_path_verified':False,
 'return_mechanical_order':{'before_release_a_separate_receiving_holder_required':True,
   'native_sole_ear_input_can_not_replace_independent_crank_axial_capture':True,
   'no_existing_known_moving_holder_released_or_removed_by_model':True},
 'follow_on_signed_motion_of_direct_60483_only':{
   'using_nominal_plus_V_8mm_true_round_port':True,
   'output_projected_U_equals':'-8*sin(theta)',
   'signed_slope_wrt_radians_equals':'-8*cos(theta)',
   'slopes_at_minus10_0_and_plus10_deg_mm_per_rad':[round(-8*math.cos(math.radians(t)),8) for t in (-10.,0.,10.)],
   'no_positive_length_interval_with_zero_slope':True,
   'isolated_derivative_zero_at_90deg_is_not_hard_dwell':True,
   'not_an_actuator_stroke_reserve_or_released_holder':True},
 'fixed_stop_assembly_not_edited':True,'old_four_posts_and_actuator_count_unchanged':True,'powered_or_remote_actions':False}
print(json.dumps(result,indent=2,sort_keys=True))
