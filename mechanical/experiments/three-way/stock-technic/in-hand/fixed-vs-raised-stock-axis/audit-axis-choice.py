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
# Old roll is the world Y=Z=0 line. With a raised but eccentric cube
# P_local = Rx(-a)*P_world - [0,h,0]. Choose sin=24/25 and cos=7/25;
# a strict interior witness works for the whole 16 mm old lifting interval.
cap={}
for s in (-1,1):
 n='center-cap--4-'+str(4*s)
 point=np.array([-4.,-28.,.4*s])
 assert P[n]['part']=='3713.dat' and H(G[n])[1,1]==-28.
 ids=np.flatnonzero(np.any(np.linalg.norm(G[n]-point,axis=2)<1e-8,axis=1))
 assert len(ids),n
 c=7./25.;a=s*24./25.
 u=np.array([point[0],c*point[1]+a*point[2],-a*point[1]+c*point[2]])
 extremes=[u,u-16.*E[1]]
 margin=28.-float(np.max(np.abs(extremes)))
 assert margin>1.
 cap[str(s)]={'existing_hat':n,'its_native_triangle':int(ids[0]),'its_true_world_point_mm':pts(point),
    'roll_on_old_active_axis_degrees':s*math.degrees(math.atan2(24,7)),
    'cube_local_for_start_h_0_and_16_mm':[pts(e) for e in extremes],
    'minimum_distance_to_ideal_cube_faces_over_all_h_0_to_16_at_this_angle_mm':margin}
assert cap['-1']['minimum_distance_to_ideal_cube_faces_over_all_h_0_to_16_at_this_angle_mm']==cap['1']['minimum_distance_to_ideal_cube_faces_over_all_h_0_to_16_at_this_angle_mm']
# True Y-directed through bores on the original guides and on the moving
# 18939 base. A centreline/rim query checks actual native surface, not diameter fit.
def rayY(g,x,z,yl,yh):
 A=g[:,:,[0,2]];u=A[:,1]-A[:,0];v=A[:,2]-A[:,0];w=np.array([x,z])-A[:,0]
 cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
 d=cross(u,v);ok=np.abs(d)>1.e-10
 a=np.divide(cross(w,v),d,out=np.zeros_like(d),where=ok)
 b=np.divide(cross(u,w),d,out=np.zeros_like(d),where=ok)
 h=g[:,0,1]+a*(g[:,1,1]-g[:,0,1])+b*(g[:,2,1]-g[:,0,1])
 hits=ok&(a>=-1e-8)&(b>=-1e-8)&(a+b<=1.+1e-8)&(h>=yl-1.e-8)&(h<=yh+1e-8)
 return pts([x,h[hits].min(),z]) if hits.any() else None
norm=lambda s:s.strip().replace('\\','/').lower()
table={};name=None
for line in (root/list(pins)[1]).read_text().splitlines():
 if line.startswith('0 FILE '):name=norm(line[7:]);table[name]=[]
 elif line.startswith('0 NOFILE'):name=None
 elif name:table[name].append(line)
assert table['50451.dat'][0]=='0 Technic Axle 16'
@functools.lru_cache(None)
def mpd_part(n):
 out=[]
 for line in table[n]:
  q=line.split()
  if not q:continue
  if q[0]=='1':
   out.extend(mpd_part(norm(' '.join(q[14:])))@np.array(q[5:14],float).reshape(3,3).T+np.array(q[2:5],float))
  elif q[0] in ('3','4'):
   t=np.array(q[2:],float).reshape(-1,3)
   out.append(t[[0,1,2]])
   if q[0]=='4':out.append(t[[0,2,3]])
 return np.asarray(out).reshape(-1,3,3)
shaft=mpd_part('50451.dat')*[.4,-.4,-.4]@np.array([E[1],E[2],E[0]])
assert pts(H(shaft))==[[-2.4,-63.8,-2.4],[2.4,63.8,2.4]]
def rotX(g,deg,h=0.):
 a=math.radians(deg);s=math.sin(a);c=math.cos(a)
 return g@np.array([[1,0,0],[0,c,s],[0,-s,c]])+h*E[1]
def collision(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-8 else None
def findhits(a,gs):
 return {k:w for k,b in gs.items() if (w:=collision(a,b)) is not None}
baseB={}
for s in (-1,1):
 tag='p' if s==1 else 'n'
 label='x-'+tag
 fixed={}
 bore={}
 trialbeam={}
 bridge=stock('40490')
 for sy in (-1,1):
  n='x-guide'+str(sy)+'-'+str(s)
  x=96.*s;z=48.
  g=G[n];b=H(g)
  assert P[n]['part']=='32278.dat' and P[n]['group']=='original_palm_static'
  assert pts(b[:,1])==[48*sy-4,48*sy+4]
  assert rayY(g,x,z,*b[:,1]) is None
  fixed[n]={'native_axis_world':[x,48*sy,z],'rim':rayY(g,x+.0,z+3.4,*b[:,1])}
  assert fixed[n]['rim'] is not None
  ring=G[label+'-turntable-base']
  assert P[label+'-turntable-base']['part']=='18939.dat'
  for zz in (0.,8.):
   assert rayY(ring,x,zz,16*sy-4.,16*sy+4.) is None
   w=rayY(ring,x+2.7,zz,16*sy-4.,16*sy+4.)
   assert w is not None,(s,sy,zz)
   bore[str([x,16*sy,zz])]=w
  g=bridge+[x,24.*sy,24.]
  for zz in (0.,8.,48.):
   assert rayY(g,x,zz,24*sy-4.,24*sy+4.) is None
   assert rayY(g,x+3.4,zz,24*sy-4.,24*sy+4.) is not None
  trialbeam[sy]=g
 # At q=48 the reused old 18939 pin grid is aligned; once attached to
 # the fixed Y shaft with a 40490 hole, rigid parallel Y carriage prohibits X.
 # At even q=44, both beam lines moved 4 mm: the shaft centre is outside its
 # entire native X material envelope; at q=0 the two bounding solids separate.
 ox=96*s
 rod=shaft+[ox,0.,48.]
 checks={}
 for q in (48.,47.5,44.,0.):
  dx=s*(q-48.)
  gb=trialbeam[1]+dx*E[0]; b=H(gb)[:,0]
  checks[str(q)]={'side_axis_X_mm':ox+dx,'guide_rod_X_mm':ox,
      'moving_arm_outer_X_span_mm':pts(b),
      'fixed_guide_axis_outside_entire_moving_arm_X_extent':not b[0]-1e-8<=ox<=b[1]+1e-8,
      'actual_rod_to_arm_strict_surface_crossing_at_rebuilt_nominal_pose':collision(gb,rod)}
 assert not checks['48.0']['fixed_guide_axis_outside_entire_moving_arm_X_extent']
 assert checks['44.0']['fixed_guide_axis_outside_entire_moving_arm_X_extent']
 assert N['gap'](trialbeam[1]-48*s*E[0],rod)>41.9
 # Same CAD height for 18939, cup core and fitted rigid beam. Evaluate
 # relative roll at use of the selected mount, still nominal parked q=48.
 # We are not assembling any pins or asserting hardware retention.
 ext={}
 for deg in (0.,-.125,.125,-1.,1.,-5.,5.,-15.,15.,-45.,45.):
  cu=rotX(G[label+'-cup-core'],deg,16.)
  ext[str(deg)]={str(sy):collision(arm+16.*E[1],cu) for sy,arm in trialbeam.items()}
 assert not any(ext['0.0'].values())
 first={}
 for sign in (-1,1):
  for r in (.125,1.,5.,15.,45.):
   if any(ext[str(r*sign)].values()):
    first[str(sign)]={'sample_deg':r*sign,'strict_meets':ext[str(r*sign)]}
    break
 assert set(first)=={'-1','1'} and all(abs(e['sample_deg'])==.125 for e in first.values())
 # Check only this direct stock riser. 0 mm = nominal planes meet at raised
 # parked station; above it a virtual 0.01 displacement gives native collision.
 n='x-guide1-'+str(s)
 end={}
 for h in (0.,16.,16.01):
  pal=trialbeam[1]+h*E[1]
  end[str(h)]={'riser_top_Y_mm':float(H(pal)[1,1]),
     'true_guide_bottom_Y_mm':float(H(G[n])[0,1]),
     'upper_stock_guide_strict_collision':collision(pal,G[n])}
 assert end['16.0']['riser_top_Y_mm']==end['16.0']['true_guide_bottom_Y_mm']==44.
 assert not end['16.0']['upper_stock_guide_strict_collision']
 assert end['16.01']['upper_stock_guide_strict_collision']
 baseB[str(s)]={'fixed_original_root_native_Y_bores':fixed,'original_moving_18939_mounts_native_Y_rims':bore,
    'vertical_guide_axle_50451_bounds_only_not_an_installed_held_axle':pts(H(rod)),
    'real_40490_test_arm_bounds_at_two_Y_positions_q48':[pts(H(trialbeam[-1])),pts(H(trialbeam[1]))],
    'real_closed_Y_bore_departure_if_tied_to_18939_through_two_existing_port_positions':checks,
    'scope_new_hypothetical_direct_riser_against_original_stock_parts_only_not_coupled_to_servo':True,
    'original_64179_cup_core_local_roll_collision_first_sample_by_sign':first,
    'roll_native_overlap_samples_high_y16_q48':ext,
    'rise_contact_at_existing_32278_upper_stop_q48':end}
print(json.dumps({'status':'HOLD_BOTH_SAME_PALM_ARCHITECTURES_AT_NECESSARY_GEOMETRY_GATES',
 'pinned_local_inputs':pins,'parts':len(G),'mesh_dictionary':ctx['count'],'original_center_caps_never_moved':True,
 'external_cube_support':False,'added_actuator':False,'layer_commits':0,
 'original_scene_axis_contract':R0,
 'A_existing_X_axis_fixed_eccentric_lift':{'real_X_axis_defined_by_world_Y_and_Z_zero_and_opposite_X_sliders':[0.,0.],
     'box_is_ideal56_and_zero_start_Z_offset_not_a_claim_about_cube_shape_or_other_trajectories':True,
     'cap_strict_witness_over_whole_old_lower_stage_lift_interval_mm':[0.,16.],
     'inherited_16mm_upper_bound_only_for_unchanged_dual_tongue_path_after_contact':True,
     'signed_exact_sine_24_over_25_and_cosine_7_over_25':cap},
 'B_true_higher_roll_axis_compare_same_stock_on_grounded_guide_spike_only':{
     'principle':'retain opposed 18938/18939 and motors; instead of artificially translating the cube, require both real bearings to share a raised X line',
     'chosen_existing_8mm_grid_high_y_mm':16.,
     'all_static_support_retention_pin_assemblies_loose_friction_not_assumed':True,
     'closed_Y_beam_cannot_supply_both_required_X_slide_and_its_vertical_motion':True,
     'confront_same_18939_hole_x_96_parked_to_x_48_working_true_duct_in_both_signs':True,
     'variants_by_signed_palm_side':baseB},
 'necessary_next_component_if_this_high_branch_is_reopened':
     'Load-bearing coaxial two-axis carriage or mechanically dockable X slide after both Y guide blocks, with captive opposed bearings, axial reaction/anti-pull hard stops, positive stand transfer and a real phase linkage to an existing channel; fixed columns are not that linkage.',
 'scope':'A is an exact pointwise exclusion over its bounded family. B is a finite original-stock direct-connection exclusion, not an impossibility of every redesigned palm. No movement certificate, CAD interference sample not first continuous impact, no tolerances or material compliance measured.'},sort_keys=True,indent=2))
