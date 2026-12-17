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
source=BAS+'stock-technic/turntable/correction/turntable-stock-integrated-study.mpd'
sh='1664a50d7c2fcc087fef35ca7e1b8ab701066da1fd55c682afbb9cf020b371b6'
assert hashlib.sha256((root/source).read_bytes()).hexdigest()==sh
# One paper topology only. Pinion centre attached to old qX, one parallel
# stock 87761 fixed to the new stator, one translating 87761 attached to
# the first gear carrier. No-slip slopes: fixed point 0=v_car-r*dtheta;
# moving point v_first=v_car+r*dtheta=2*v_car. Ideal joint is deliberately
# granted before a hard geometric falsifier; the racks/shaft and their
# grounding/restraining hardware are not claimed assembled.
X={k:g for k,g in G.items() if k.startswith('x-p-')}
R=X['x-p-turntable-ring']
assert J['x-p-slide']['min']==0 and J['x-p-slide']['max']==48
assert 'x-p-motor' in G and 'x-n-motor' not in G
assert all(H(g)[1,1]==-28. for k,g in G.items() if k.startswith('center-cap-'))
def cr(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1e-8 else None
def hit(a,M):return {k:w for k,b in M.items() if (w:=cr(a,b))}
def rt(g,a):
 t=math.radians(a);c=math.cos(t);s=math.sin(t)
 return g@np.array([[1,0,0.],[0,c,s],[0,-s,c]])
def stat(k):return k.endswith(('turntable-base','motor','pinion'))
gear=stock('32269')@np.array([E[1],E[2],E[0]])
xhi=float(H(gear)[1,0]);xlo=float(H(gear)[0,0])
assert (xlo,xhi)==(-4,4)
R20=float(np.linalg.norm(gear[...,1:3],axis=-1).max())
Rall=max(float(np.linalg.norm(g[...,1:3],axis=-1).max()) for k,g in X.items() if not stat(k))
# First 20T from Z40, sliding along X solely by the assumed mechanical law.
# The second 20T +Z60 stays in X72; only then may it face a Y rack at Z72.
def xat(q):return 40.+2.*q
a0=np.array([0.,0.,40.]);b0=np.array([72.,0.,60.])
def first(q,a):return rt(gear,-3.*a)+a0+xat(q)*E[0]
def second(a):return rt(gear,3.*a)+b0
def old(q,a):return {k:(g if stat(k) else rt(g,a))+(q-48.)*E[0] for k,g in X.items()}
assert xat(48.)==136. and xat(16.)==72. and xat(0.)==40.
park_min=H(first(48.,0.))[0,0]
park_old_max=max(H(g)[1,0] for k,g in X.items() if not stat(k))
park_gap=park_min-park_old_max
assert park_gap==16.
nextgap=60.-R20-Rall
assert nextgap>0.
rack=stock('87761')@np.array([E[1],E[2],E[0]])+[72.,0.,72.]
assert pts(H(rack)[:,2])==[68.,76.]
ns={}
for q in (48.,44.,40.,36.,34.,32.,31.5,30.,28.,26.,24.,22.,20.,18.,16.,14.,12.,10.,8.,6.,4.,2.,0.):
 for a in ((0.,-3.,3.) if q in (48.,32.,16.,8.,0.) else (0.,)):
  A=first(q,a); B=second(a);O=old(q,a)
  va=H(A)[:,0];vb=H(B)[:,0]
  fade=max(0.,min(va[1],vb[1])-max(va[0],vb[0]))
  ns[str((q,a))]={'hypothetical_2_to_1_takeoff_Q':xat(q),'first_to_second_axial_overlap_mm':fade,
   'moving_20T_vs_old_X_full_parts':hit(A,O),
   'fixed_outside_20T_vs_old_X':hit(B,O),
   'native_first20T_to_second20T_angular_phase_collision_not_mesh_proof':cr(A,B),
   'fixed20T_to_87761_native_phase_probe_not_mesh_proof':cr(B,rack)}
assert all(not site['fixed_outside_20T_vs_old_X'] for site in ns.values())
assert ns['(16.0, 0.0)']['first_to_second_axial_overlap_mm']==8.
assert ns['(12.0, 0.0)']['first_to_second_axial_overlap_mm']==0. and ns['(20.0, 0.0)']['first_to_second_axial_overlap_mm']==0.
old_first=None
outer_return=[]
for q in (48.,44.,40.,36.,34.,32.,31.5,30.,28.,26.,24.,22.,20.,18.,16.,14.,12.,10.,8.,6.,4.,2.,0.):
 Hh=ns[str((q,0.))]['moving_20T_vs_old_X_full_parts']
 if Hh and not old_first:old_first={'q':q,'discrete_actual_geometry':Hh}
 nonteeth={k:w for k,w in Hh.items() if k!='x-p-turntable-ring'}
 if nonteeth:outer_return.append({'q':q,'native_non_gear_body':nonteeth})
assert old_first and old_first['q']==20. and outer_return[0]['q']==2.
assert outer_return[-1]['native_non_gear_body']['x-p-shell-rim1-v1']==[36.,5.9017,35.6]
# Exact phase-independent q=0 counterexample. A native old 40490 wall
# point lies within a filled annulus of the true 20T transverse section.
# Equality is not claimed on a tooth or a single surface contact: exclude
# *all* section-boundary edges in this open radial interval and determine
# material parity from a ray to the outside.
def section(G,x):
 out=[]
 for t in G:
  if not min(t[:,0])<x<max(t[:,0]):continue
  pp=[]
  for a,b in zip(t,np.roll(t,-1,axis=0)):
   if min(a[0],b[0])<x<max(a[0],b[0]):pp.append((a+(b-a)*(x-a[0])/(b[0]-a[0]))[1:])
  if len(pp)==2 and np.linalg.norm(pp[0]-pp[1])>1e-8:out.append(np.array(pp))
 return out
def limits(e):
 a,b=e; d=b-a
 mid=a+np.clip(-(a@d)/(d@d),0.,1.)*d
 return float(np.linalg.norm(mid)),float(max(np.linalg.norm(a),np.linalg.norm(b)))
oldWall=old(0.,0.)['x-p-shell-rim1-v1']
wallPoint=np.array([38.1,6.,35.6])
assert np.min(abs(oldWall[...,0]-wallPoint[0]))>1e-7
assert any(np.all(abs(e[:,1]-wallPoint[2])<1e-8) and min(e[:,0])<wallPoint[1]<max(e[:,0]) for e in section(oldWall,wallPoint[0]))
gearX=wallPoint[0]-xat(0.)
assert np.min(abs(gear[...,0]-gearX))>1e-7
Sx=section(gear,gearX)
r0=math.hypot(wallPoint[1],wallPoint[2]-a0[2]);rr=[limits(e) for e in Sx]
assert all(not lo-1e-8<=r0<=hi+1e-8 for lo,hi in rr)
outerlo=max(hi for _,hi in rr if hi<r0)
innerhi=min(lo for lo,_ in rr if lo>r0)
zprobe=math.pi/100.
yp=math.sqrt(r0*r0-zprobe*zprobe)
roots=[]
for a,b in Sx:
 if (a[1]>zprobe)==(b[1]>zprobe):continue
 yy=a[0]+(b[0]-a[0])*(zprobe-a[1])/(b[1]-a[1])
 if yy>yp:roots.append(round(float(yy),8))
assert len(set(roots))==1
allphase={'original_X_q0_old_cup_not_rolling_Z_station_untouched':True,
 'true_40490_surface_point':pts(wallPoint),'stock_32269_local_axial_plane':round(float(gearX),8),
 'true_filled_annular_open_interval_without_native_section_edge':[round(outerlo,8),round(innerhi,8)],
 'old_surface_point_radius_about_proposed_first_gear':round(r0,8),
 'entire_section_circle_crosses_no_mesh_boundary_and_one_ray_is_strictly_inside':True,
 'ray_beyond_reference_point_unique_crossings':sorted(set(roots)),
 'requires_using_the_2to1_path_not_a_statement_about_other_linkages':True}
# Independent hold: the two rack ratios are mechanically reciprocal; without
# a positive hold/stop a load on the Y rack can backdrive some geared states.
# There is no distinct stocked latch or controlled input allocated in this audit.
rack_x=H(stock('87761'))[:,0]; pin=stock('32270')
print(json.dumps({'status':'HOLD_PASSIVE_2TO1_AXIAL_CLEAR_AT_PARK_BUT_CANNOT_PRESERVE_OLD_X_PATH',
 'source_hashes':pins|{source:sh},'phase_trial_gear_IDs':{'axial_translator':'32269.dat','second_fixed':'32269.dat',
  'optional_passive_rack_carrier_seed':'32270.dat','racks':'87761.dat'},
 'geometry_positive_park_at_q48':{
   'moving_20T_X_span':pts(H(first(48.,0.))[:,0]),'original_full_X_rotor_rightmost_x':float(park_old_max),
   'exact_axial_disjoint_margin_to_old_X_rotating_material':float(park_gap),
   'fixed_second_20T_global_radial_Z_gap_to_every_original_X_rotating_part_mm':round(nextgap,8)},
 'existing_X_only_phase_law_no_virtual_motor':{'existing_linear_input_range_qX_mm':[0.,48.],
   'candidate_first_20T_law_x_mm':'40+2qX','total_stock_output_X_travel_mm':96.,
   'under_exact_nominal_2to1_relationship_relative_to_single_feedback_existing_crank':True,
   'true_87761_outer_body_length_along_rack_not_proved_supported_tooth_runway_mm':float(rack_x[1]-rack_x[0]),
   'true_candidate_32270_has_native_triangles':len(pin),
   'new_Y_same_palm_static_near_old_X':{'carrier_X':72.,'carrier_Z':72.,'prior_second_root_Y':-60.},
   'relative_rack_run_each_for_full_old_q_window_mm':48.,
   'possible_first_second_gear_axial_overlap_strict_q_window_mm':[12.,20.],
   'rack_to_origin_stator_alignment_and_mount_not_verified':True,
   'exact_physical_park_and_reengage_not_passed':True},
 'first_actual_old_X_candidate_intersection_by_zero_roll_samples_not_CCD':old_first,
 'actual_old_X_stationary_cage_style_intersections_not_reliant_on_mesh_teeth_at_zero_roll':outer_return,
 'native_sparse_four_way_check':ns,
 'obstruction_independent_of_takeoff_pinion_clock_angle_in_pure_X_zero_old_cup_roll':allphase,
 'preserved_four_posts_and_prior_Yminus60':True,
 'part_spares_not_confirmed_motors_added_zero':True,'actual_layer_move_or_power':0,
 'bidirectional_positive_retention_and_loading_not_inferred_from_plain_gears':True,
 'scope':'One mechanically plausible 2:1 double rack map given as best case; joints and capture of those racks were not constructed, force/teeth backlash not evaluated, q1 cannot be stopped/reset by software mid-link. Analytic separation maintained where stated; timestamp q samples are not continuous first-contact. Local negative does not deny another true passive linkage.'},sort_keys=True,indent=2))
