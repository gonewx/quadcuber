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
def rayY(g,x,z,yl,yh):
 A=g[:,:,[0,2]];u=A[:,1]-A[:,0];v=A[:,2]-A[:,0];w=np.array([x,z])-A[:,0]
 cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
 d=cross(u,v);ok=np.abs(d)>1.e-10
 a=np.divide(cross(w,v),d,out=np.zeros_like(d),where=ok)
 b=np.divide(cross(u,w),d,out=np.zeros_like(d),where=ok)
 h=g[:,0,1]+a*(g[:,1,1]-g[:,0,1])+b*(g[:,2,1]-g[:,0,1])
 hits=ok&(a>=-1e-8)&(b>=-1e-8)&(a+b<=1.+1e-8)&(h>=yl-1.e-8)&(h<=yh+1e-8)
 return pts([x,h[hits].min(),z]) if hits.any() else None
oldsrc='generated/mechanical/models/FB0-held.mpd'
newsrc=BAS+'stock-technic/turntable/correction/turntable-stock-integrated-study.mpd'
srcs={oldsrc:'ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e',newsrc:'1664a50d7c2fcc087fef35ca7e1b8ab701066da1fd55c682afbb9cf020b371b6'}
for n,h in srcs.items():assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
def head(src,num,count=None):
 lines=(root/src).read_text().splitlines();i=lines.index('0 FILE '+str(num)+'.dat')
 name=lines[i+1]
 if count is not None:assert f'{count} Tooth' in name
 return name
notes={'18938':head(oldsrc,18938,60),'3648b':head(oldsrc,'3648b',24),
 '32269':head(newsrc,32269,20),'87761':head(newsrc,87761)}
def cr(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1.e-8 else None
def hit(a,Y):return {k:w for k,b in Y.items() if (w:=cr(a,b))}
def rotX(g,a,center=(0.,0.,0.)):
 c=np.asarray(center);x=math.radians(a);co,si=math.cos(x),math.sin(x)
 return (g-c)@np.array([[1,0,0.],[0,co,si],[0,-si,co]])+c
rings={}
for s in (-1,1):
 tag='x-n-' if s<0 else 'x-p-'
 R=G[tag+'turntable-ring']
 xyz=[]
 for y in (-16.,16.):
  for z in (-8.,0.,8.):
   x=112.*s
   assert rayY(R,x,z,y-4.,y+4.) is None
   w=rayY(R,x+2.7,z,y-4.,y+4.)
   assert w
   b=rayY(R,104.*s,z,y-4.,y+4.)
   assert b
   xyz.append({'rotating_native_Y_mount_centre_q48':[x,y,z],
     'actual_native_bore_wall':w,'original_X104_line_at_same_Y_Z_has_real_surface':b})
 rings[str(s)]={'real_signed_R_18938_bore_rows':xyz,
    'row_pitch_between_Y_centres_mm':32.,'round_Y_holes_pitch_along_Z_mm':8.,
    'all_ports_rotate_with_18938_not_fixed_support_eyes':True,
    'projected_original_ring_X_material_q48':pts(H(R)[:,0])}
R=G['x-p-turntable-ring'];P0=G['x-p-pinion']
assert pts(P['x-p-pinion']['center'])==[104.,0.,-40.] and P['x-p-pinion']['part']=='3648b.dat'
assert 'x-n-pinion' not in G and 'x-n-motor' not in G
assert pts(P['x-p-turntable-ring']['center'])==[104.,0.,0.]
old=[]
for a in (-3.,0.,3.):
 L=rotX(R,a)
 K=rotX(P0,-a*2.5,(104.,0.,-40.))
 old.append({'original_displayed_clock_relation_probe_ring_deg':a,'kinematic_24T_proposed_phase_sign_deg':-2.5*a,
    'actual_native_strict_ring_pinion_contact_or_interference_none_not_mesh_pass':cr(L,K)})
# One fixed +Z take-off spur and one true rack centred on new carrier Z72.
gear=stock('32269')@np.array([E[1],E[2],E[0]])
rack=stock('87761')@np.array([E[1],E[2],E[0]])
Rmax=float(np.linalg.norm(R[...,1:3],axis=-1).max())
rmax=float(np.linalg.norm(gear[...,1:3],axis=-1).max())
assert np.isclose(Rmax,30.70180796,rtol=0,atol=1e-8)
assert np.isclose(rmax,10.8040249,rtol=0,atol=1e-8)
pax=np.array([72.,0.,40.]);stockGear=gear+pax
assert pts(H(stockGear)[:,0])==[68.,76.]
noOneGear={}
for rail in (72.,64.):
 actual=H(rack+[72.,0.,rail])
 tooth_lower=actual[0,2]
 max_z=Rmax+rmax;min_z=tooth_lower-rmax
 assert min_z>max_z
 noOneGear[str(rail)]={'real_rack_Z_extent':pts(actual[:,2]),'min_pinion_axis_Z_to_reach_any_true_rack_material':round(float(min_z),8),
  'max_pinion_axis_Z_to_reach_actual_ring_material':round(max_z,8),
  'forbidden_gap_between_necessary_axis_intervals_mm':round(float(min_z-max_z),8),
  'direct_20T_at_Z40_min_definite_gap_to_rack_mm':round(float(min_z-40.),8)}
# Axial overlap of whole 18938 vs gear; this necessity is independent of
# tooth phase and does not even promise any tooth-flank engagement.
win={}
for q in (48.,32.,28.,24.,23.5,16.,8.,0.):
 v=H(R)[:,0]+(q-48.);w=H(stockGear)[:,0]
 win[str(q)]={'moving_18938_X_whole':pts(v),'positive_width_of_potential_axial_overlap_mm':max(0.,float(min(v[1],w[1])-max(v[0],w[0])))}
assert win['24.0']['positive_width_of_potential_axial_overlap_mm']==0.
assert win['0.0']['positive_width_of_potential_axial_overlap_mm']==0.
assert win['16.0']['positive_width_of_potential_axial_overlap_mm']==8.
S={k:g for k,g in G.items() if k.startswith('x-p-')}
probe={}
for q in (48.,32.,24.,23.5,16.,8.,0.):
 for a in ((0.,-3.,3.) if q in (48.,16.) else (0.,)):
  dx=(q-48.)*E[0]
  test={k:(g if k.endswith(('turntable-base','motor','pinion')) else rotX(g,a))+dx for k,g in S.items()}
  out=rotX(stockGear,-3.*a,pax)
  probe[str((q,a))]={'kinematic_phase_of_test_32269_deg':-3.*a,'strict_native_intersections':hit(out,test)}
assert probe['(48.0, 0.0)']['strict_native_intersections']['x-p-shell-rim0-v1']==[68.,5.9017,35.6]
assert 'x-p-shell-rim1-v1' in probe['(32.0, 0.0)']['strict_native_intersections']
assert probe['(16.0, 0.0)']['strict_native_intersections']['x-p-turntable-ring']==[68.7981,3.2134,30.1149]
assert noOneGear['72.0']['forbidden_gap_between_necessary_axis_intervals_mm']==15.69014224
assert noOneGear['64.0']['forbidden_gap_between_necessary_axis_intervals_mm']==7.69014224
# Conservative retreat if the fixed takeoff gear remains in the old X
# cup's full axial corridor: move completely outside the all-angle XY
# radius projected on Y/Z, not simply out of tooth contact. This is
# sufficient, not a necessary retreat or an actuator claim.
maxRold=max(np.linalg.norm(g[...,1:3],axis=-1).max() for k,g in S.items() if not k.endswith(('turntable-base','motor','pinion')))
post={k:G[k] for k in G if k.startswith('center-cap-')};assert len(post)==4 and all(H(g)[1,1]==-28. for g in post.values())
print(json.dumps({'status':'HOLD_ONE_STOCK_TAKEOFF_AT_NEW_CARRIER_CANNOT_LINK_RING_TO_RACK_AND_PARKED_CUP',
 'original_source_hashes':pins|srcs,'native_primary_gear_names':notes,'original_four_posts_immutable':True,
 'actuator_count_increase':0,'real_motions_or_layer_commits':0,'tested_source_original_part_count':len(G),
 'actual_radial_Y_mount_data_of_rotating_18938_both_signs':rings,
 'current_one_powered_side_is_original_positive_X':{
   'q48_ring_origin':P['x-p-turntable-ring']['center'],
   'q48_existing_3648b_centre':P['x-p-pinion']['center'],
   'nominal_existing_axes_offset_40mm_toward_negative_Z':40.,
   'true_old_pinions_X_bounds_mm':pts(H(P0)[:,0]),
   'potential_original_Z_tooth_body_projection_intersection_mm':[-30.699,-27.044],
   'runtime_old_mesh_not_claimed_by_tooth_count_or_samples':old,
   'negative_X_has_no_separate_old_motor_or_pinion':True},
 'upper_new_fixed_Y_support_plane_not_assigned_to_drive':{
   'old_second_root_kept_Y':-60.,'new_Y_support_axis_X_abs':72.,'new_Y_support_Z':72.,
   'new_trial_20T_sits_on_positive_X_at':[72.,0.,40.],
   'original_X_travel_q_0_to_48_mm':48.,
   'upper_fixture_centre_X_difference_to_old_ring_at_q48_and_q0':[32.,-16.],
   'necessary_tooth_overlap_interval_in_qX_strictly_0_lt_q_lt_24':True,
   'actual_stock_AXIAL_bounds_by_q':win},
 'strict_old_running_body_vs_stationary_takeoff_mesh_samples':probe,
 'one_pinion_radial_bridge_impossible_even_with_rack_one_hole_inward':noOneGear,
 'sufficient_conservative_takeoff_axis_Z_retreat_for_complete_old_rotor_radial_disjoint_mm':round(float(maxRold+rmax-40.),8),
 'not_measured_power_or_positive_axial_retention':True,
 'candidate_local_stock_only_32269_87761_each_one_no_spare_claim':True,
 'scope':'One bounded candidate. Exact axial group bounds, conservative radial exclusion and sparse true mesh witnesses, not verified mesh kinematics, powered advance, torque, phase synchronization, no N-1 load pathway. No claim Z/Y are decoupled by software timing.'},sort_keys=True,indent=2))
