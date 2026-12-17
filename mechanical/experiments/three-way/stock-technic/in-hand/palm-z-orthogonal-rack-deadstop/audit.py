#!/usr/bin/env python3
"""Strict necessary geometric gates; no pose added to the robot or its controls."""
import functools,hashlib,json,math,pathlib,runpy,subprocess,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
BAS='mechanical/experiments/three-way/'
pins={
 BAS+'stock-technic/turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 BAS+'stock-technic/turntable/correction/dual-APQ-opposed-12.mpd':'23461658501f9c891edc58d8441968fe74bbb61b8205489df7af59323457d168',
 BAS+'stock-technic/turntable/correction/turntable-stock-integrated-study.mpd':'1664a50d7c2fcc087fef35ca7e1b8ab701066da1fd55c682afbb9cf020b371b6',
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
src=BAS+'stock-technic/in-hand/five-x-level-shoe-stock-outboard-inspection.mpd'
source_hash='a6d1c48f4e273eed109c7f57319421d3135f63bf4588e37d19d999a000c2a3db'
assert hashlib.sha256((root/src).read_bytes()).hexdigest()==source_hash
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
def parts_table(path):
 table={};name=None
 for line in path.read_text().splitlines():
  if line.startswith('0 FILE '):name=norm(line[7:]);table[name]=[]
  elif line.startswith('0 NOFILE'):name=None
  elif name:table[name].append(line)
 return table
table=parts_table(root/list(pins)[1])
table54=parts_table(root/src)
@functools.lru_cache(None)
def mpd_part(n,b=0):
 out=[]
 for line in (table54 if b else table)[n]:
  q=line.split()
  if not q:continue
  if q[0]=='1':
   out.extend(mpd_part(norm(' '.join(q[14:])),b)@np.array(q[5:14],float).reshape(3,3).T+np.array(q[2:5],float))
  elif q[0] in ('3','4'):
   t=np.array(q[2:],float).reshape(-1,3)
   out.append(t[[0,1,2]])
   if q[0]=='4':out.append(t[[0,2,3]])
 return np.asarray(out).reshape(-1,3,3)

X={k:g for k,g in G.items() if k.startswith(('x-p-','x-n-'))}
Z={k:g for k,g in G.items() if k.startswith(('z-p-','z-n-'))}
R={k:g for k,g in X.items() if k.startswith('x-p-') and not k.endswith(('turntable-base','motor','pinion'))}
C={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k,g in C.items() if k.startswith('center-cap-') and H(g)[1,1]==-28.])==4
assert len(R)==23 and len(X)==50 and len(Z)==50
def max_profile(sources,lo,hi,step):
 edges=np.arange(lo,hi+1.e-8,step)
 Names=list(sources)
 g=np.concatenate(list(sources.values()),axis=0)
 centers=np.concatenate([np.full(len(sources[k]),i) for i,k in enumerate(Names)])
 bs=g[...,0]; mn=bs.min(1);mx=bs.max(1)
 vv=[];point=[];rad=[];owner=[]
 for a,b in zip(edges[:-1],edges[1:]):
  idx=np.flatnonzero((mx>=a-1.e-10)&(mn<=b+1.e-10))
  if not len(idx):continue
  f=g[idx];x=f[...,0]
  vi,vj=np.where((x>=a-1.e-10)&(x<=b+1.e-10))
  p=[f[vi,vj]]; ids=[idx[vi]]
  ends=np.roll(f,-1,axis=1)
  tx=ends[...,0]-x
  for c in (a,b):
   m=(abs(tx)>1.e-12)&(np.minimum(x,ends[...,0])<=c+1.e-9)&(np.maximum(x,ends[...,0])>=c-1.e-9)
   i,j=np.where(m)
   p.append(f[i,j]+((c-x[i,j])/tx[i,j])[:,None]*(ends[i,j]-f[i,j]));ids.append(idx[i])
  p=np.concatenate(p);ids=np.concatenate(ids)
  if not len(p):continue
  rr=np.linalg.norm(p[:,1:3],axis=-1); ix=int(rr.argmax())
  vv.append([a,b]);rad.append(rr[ix]);point.append(p[ix]);owner.append(Names[centers[ids[ix]]])
 return np.array(vv),np.array(rad),np.array(point),owner
gear=stock('32269')@np.array([E[1],E[2],E[0]])
assert pts(H(gear)[:,0])==[-4.,4.]
# Square radial envelope condition is conservative for every pairing of
# independent original-rotor and takeoff spin angles.
def bracket(step,old_parts=R,old_lo=52.,old_hi=116.,D0=40.,baseline_z=0.):
 B,rb,gb,who=max_profile(old_parts,old_lo,old_hi,step)
 A,ra,ga,_=max_profile({'32269.dat':gear},-4.,4.,step)
 m=(rb[:,None]+ra[None,:]>=D0-1.e-10)
 upper=np.max(np.where(m,B[:,1,None]-A[:,0][None,:],-np.inf))
 # Actual surface point pairs (not bounding corner proxies) satisfying
 # the circle-intersection conditions can touch at one legal clock pair.
 mp=m&(abs(rb[:,None]-ra[None,:])<=D0+1.e-10)
 val=gb[:,0,None]-ga[:,0][None,:]
 i,j=np.unravel_index(np.argmax(np.where(mp,val,-np.inf)),val.shape)
 p,q=gb[i],ga[j];l,u=rb[i],ra[j]
 pos=float(p[0]-q[0]);proj=(l*l-u*u+D0*D0)/(2.*D0);y=math.sqrt(max(0.,l*l-proj*proj))
 angles=[];rel=[]
 for v,w in ((p,np.array([y,proj])),(q,np.array([y,proj-D0]))):
  angles.append(math.degrees(math.atan2(w[1],w[0])-math.atan2(v[2],v[1])))
  rel.append(w)
 return {'upper_outermost_possible_touch_bound':float(upper),
  'native_true_touch_lower_bound_with_two_signed_rotor_phases':pos,
  'actual_wall_owner_in_rotation':who[i],'native_source_witnesses_at_q48':[pts(p),pts(q)],
  'the_two_axis_spin_angles_at_touch_deg':pts(angles),'their_shared_world_touch_point_at_q48':pts([p[0],y,proj+baseline_z]),
  'axial_bin_pitch_mm':step},(B,rb,A,ra)

axiskey='z-guide-1-1'
baxis=G[axiskey]
assert P[axiskey]['part']=='32278.dat' and P[axiskey]['group']=='original_palm_static'
assert rayY(baxis,48.,104.,-52.,-44.) is None
shoulder_rim=rayY(baxis,51.4,104.,-52.,-44.)
assert shoulder_rim is not None
coarse,_=bracket(.025)
assert coarse['native_true_touch_lower_bound_with_two_signed_rotor_phases']>109.9
old,_=bracket(.005,old_lo=105.9)
M,_=bracket(.01,old_parts={'fixed_second_32269_at_X72_Z60':gear+[72.,0.,0.]},
 old_lo=68.,old_hi=76.,D0=20.,baseline_z=60.)
dw=float(round(old['upper_outermost_possible_touch_bound']-48.,8))
terminal=float(round(M['native_true_touch_lower_bound_with_two_signed_rotor_phases'],8))
stroke=terminal-dw
assert abs(stroke-16.99)<1e-7
# Portable independently recover the original paired Z forward envelope.
# This is a bound only against nominal qX0 zero roll, retained columns and
# the opened/retired U/L. It does not prove motion of later added parts.
fixtures={k:g+[(-48. if k[2]=='p' else 48.),0.,0.] for k,g in X.items()}
fixtures.update(C)
for k,g in G.items():
 if P[k]['group']=='lower_candidate_slider_not_reaction_mount':fixtures[k]=g-64.*E[1]
 elif P[k]['group'] in ('U_station','U_dial'):fixtures[k]=g+64.*E[1]
Vb=np.array([H(g) for g in fixtures.values()])
Zb=np.array([H(g) for g in Z.values()])
forward_bound=[]
for k,b in zip(Z,Zb):
 for j,v in zip(fixtures,Vb):
  if np.maximum(b[0,:2]-v[1,:2],v[0,:2]-b[1,:2]).max()>1.e-9:continue
  if k[2]=='p' and b[1,2]>=v[0,2]-1.e-9:forward_bound.append((max(0.,b[0,2]-v[1,2]),k,j))
  if k[2]=='n' and v[1,2]>=b[0,2]-1.e-9:forward_bound.append((max(0.,v[0,2]-b[1,2]),k,j))
limit=min(forward_bound);assert abs(limit[0]-16.4)<1.e-8
conservative=16.39997864
assert conservative<limit[0] and stroke>conservative
# Native gear names and keys. Rotation is around world Y, not parallel
# to the existing Z slider. There is no bearing allocation from the move.
rack=mpd_part('87761.dat')*[.4,-.4,-.4]
pinion=mpd_part('32270.dat')*[.4,-.4,-.4]
straight_axle=mpd_part('15462.dat',1)*[.4,-.4,-.4]
assert table54['15462.dat'][0]=='0 Technic Axle  5 with Stop'
assert len(rack)==1862 and len(pinion)==1192
psteps=sorted(float(l.split()[2]) for l in table['87761.dat'] if l.startswith('1 ') and l.endswith('64781s02.dat'))
pitch=.4*np.diff(psteps)[0]
count1=sum(l.startswith('1 ') and l.strip().endswith('toothb12.dat') for l in table['32270.dat'])
parts20=parts_table(root/list(pins)[2])
crown20='s/32269s01.dat'
count2=sum(l.startswith('1 ') and norm(l.strip().split()[-1])==crown20 for l in parts20['32269.dat'])*sum(l.startswith('1 ') and l.strip().endswith('toothb12.dat') for l in parts20[crown20])
assert count1==12 and count2==20 and abs(pitch-3.2)<1.e-9
def rot(deg):
 a=math.radians(deg);s=math.sin(a);c=math.cos(a)
 return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def cr(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1.e-9 else None
# World from gear-local coordinates (u,v,w)=(-Z,+X,-Y):
# input rack translates inward -Z; opposite 90-degree rack sends +X.
F=np.array([-E[2],E[0],-E[1]])
assert np.linalg.det(F)>0
shaft_loc=np.array([48.,-40.,104.])
lower_shaft_loc=shaft_loc-16.*E[1]
lab=lambda arr,pos=shaft_loc:arr@F+pos
# A single on-grid input. Rack goes through X40, fitted gear shaft
# through X48. Z112 is the nominal centre; align the attempted pickup
# with the existing +Z driven pinion line z104, then check the real web.
rin=lambda s:lab(rack+[-8.+s,-8.,0.])
rout_at_origin=lab((rack+[0.,-12.,0.])@rot(90.).T,lower_shaft_loc)
# Make no claim of output port fit; only its intended half-grid location.
assert pts(H(rin(0.)))==[[36.,-44.,84.],[44.,-36.,140.]]
assert pts(H(rout_at_origin))==[[20.,-60.,88.],[76.,-52.,96.]]
scan_axis={z:rayY(rin(0.),40.,float(z),-44.,-36.) for z in range(88,137,8)}
web=scan_axis[104]
assert web is not None and scan_axis[96] is None and scan_axis[128] is None
assert rayY(rin(0.),43.4,96.,-44.,-36.) is not None
input_snap=[]
for p in (0.,5.,10.,13.,15.,20.,25.):
 a=lab(pinion@rot(p).T)
 input_snap.append([p,cr(a,rin(0.))])
# One real input pickup shoulder on its actual transverse clamping axis.
# Seated cap lower face -44 and rod consequently cannot be moved up by
# jumping it through the rack bore. Pause on a native first queried hit.
S=straight_axle@np.array([-E[1],E[0],E[2]])+[40.,-24.8,104.]
assert pts(H(S)[:,1])==[-44.8,-5.]
v=straight_axle.reshape(-1,3)
rmax=float(np.linalg.norm(v[:,1:3],axis=-1).max())
head=v[np.linalg.norm(v[:,1:3],axis=-1)>2.55]
assert pts(H(head)[:,0])==[19.2,20.] and 3.2<rmax<3.201
zself={k:g for k,g in Z.items() if k.startswith('z-p-')}
fix={k:g for k,g in G.items() if P[k]['group']=='original_palm_static'}
# Capture transverse crossbolt through actual stationary guide Y hole at
# X48/Z104. Its largest head radius <4 mm; input rack never closer than
# X44, output rack lies on the other, -Z side, so this stock shoulder cannot touch either
# through the same true fixed line. Rotatable gear not reliable as latch.
gap_input=48.-rmax-H(rin(0.))[1,0]
gap_output=104.-H(rout_at_origin)[1,2]-rmax
assert gap_input>0 and gap_output>0
stator={'z-p-turntable-base':float(H(S)[0,0]-H(zself['z-p-turntable-base'])[1,0]),
        'z-p-motor':float(H(zself['z-p-motor'])[0,1]-H(S)[1,1])}
assert min(stator.values())>0 # invariant under qZ x/y-preserving translation
# Vertical insertion from below with all original +Z gear/motor in place.
# We check the candidate rod only, so even a clear local insertion would
# not validate full assembly. Snapshot gear angular zero is only one phase.
insert={}
for a in np.arange(44.,-0.01,-.25):
 rod=S-a*E[1]
 hits={k:w for k,g in (fix|zself|{'new_87761_native_input_rack':rin(0.)}).items() if (w:=cr(rod,g)) is not None}
 insert[str(round(float(a),4))]=hits
 if hits:break
entry=[(a,h) for a,h in insert.items() if h]
assert len(entry)==1 and list(entry[0][1])==['new_87761_native_input_rack']
good_rod=S-8.*E[2]
rod_park_fit=cr(good_rod,rin(0.))
hits_along_old_Z={}
initial_pin_gap=float(H(zself['z-p-pinion'])[0,2]-H(good_rod)[1,2])
assert initial_pin_gap>0.
for d1 in np.arange(0.,12.001,.125):
 g=zself['z-p-pinion']-d1*E[2]
 hit=cr(good_rod,g)
 hits_along_old_Z[str(round(float(d1),4))]=hit
 if hit:break
real_port_hit=next(((d1,p) for d1,p in hits_along_old_Z.items() if p is not None),None)
assert real_port_hit is not None
assert any(p for _,p in input_snap)
assert abs(stator['z-p-motor']-13.4)<1.e-8
target=79.
possible_ideal_capacity=5./3.*12.
assert target>M['upper_outermost_possible_touch_bound']
result={
 'status':'HOLD_ORIGINAL_Z_ORTHOGONAL_RACK_HAS_NO_REAL_INPUT_OR_INDEPENDENT_HARD_STOPS',
 'pins':pins|{src:source_hash},'unchanged_four_caps':sorted(k for k in C if k.startswith('center-cap-')),
 'original_center_slide_mm':0.,'retain_Y_minus60_prior_candidate_roots_no_new_mount_claim':True,
 'old_X_at_nominal_q0_and_zero_roll_not_a_handoff_clearance_or_operating_command':True,
 'old_X_near_park_d_based_on_x109p945_at_q48_only_as_frozen_boundary_not_mount_consent':True,
 'scope':'Real native finite geometry at the named static hole/registered racks only. No X/Z custody, force, tolerance, part fit or movement was authorized.',
 'old_outer_traces':{'old_rotating_X_bracket_q48':old,'fixed_second_20T_common_outer_contact_bracket':M,
    'upper_d_during_any_original_X_positional_gear_contact_mm':dw,
    'lower_strict_d_to_end_all_angles_outboard_at_q0_mm':terminal,
    'strict_required_d_change_gt_mm':round(stroke,8),
    'ideal_one_to_one_cannot_supply_alone_plus_relative_d_shortfall_gt_mm':round(stroke-conservative,8),
    'Z_bare_old_AABB_exact_limit_and_first_possible_pair':[round(limit[0],8),*limit[1:]],
    'borrow_bound_used_strictly_mm':conservative,
    'a_proven_separate_relative_X_holder_could_change_transfer_budget_but_none_counted':True},
 'one_actual_part_topology_1220':
  {'fixed_bore_32278_palm_id':axiskey,'named_axis_Y_crosses_X_and_Z_nonparallel':[48.,-48.,104.],
   'end_hole_native_wall_witness':shoulder_rim,
   'native_87761_tangential_tooth_pitch_mm':pitch,'native_32270_and_32269_tooth_counts':[count1,count2],
   'pinions_axial_centres_mm':[pts(shaft_loc),pts(lower_shaft_loc)],
   'input_stock_8mm_offset_gear_intersections_park_witnesses_not_a_phase_exhaustion':input_snap,
   'assume_compatibility_for_20T_to_87761_only_for_math_not_mesh_proven':True,
   'ideal_mm_per_mm':5./3.,'example_bare_borrow_mm':12.,'remaining_old_Z_q':36.,
   'ideal_output_mm':possible_ideal_capacity,
   'outboard_d_test_only_mm':target,
   'unknown_work_d_to_reach_d79_with_20mm_available_must_be_ge_mm':target-possible_ideal_capacity,
   'forward_torque_requires_actual_rack_mount_fixity_and_two_hard_latches':True},
 '15462_single_stock_pickup_from_below':{
   'intended_Y_axis_actual_87761_solid_web_world_point':web,
   'native_rack_Y_rays_at_on_grid_Z_stations_null_is_empty_axis_not_fit':scan_axis,
   'genuine_keyed_Z96_port_static_insertion_simplified_PARK_nominal_crossings_rack_only':rod_park_fit,
   'original_3648b_pin_at_q48_axial_gap_from_Z96_rod_mm':round(initial_pin_gap,8),
   'actual_Z96_fixed_rod_vs_moving_original_3648b_at_zero_roll_first_queried_delta_and_world_point':real_port_hit,
   'rod_relative_to_rack_is_held_parked_until_original_input_reaches_port':True,
   'thru_rack_axis_point_XYZ':[40.,-40.,104.], 'shoulder_plane_Y_and_rod_tip_Y_mm':[-44.,-5.],
   'original_nonrotating_Z_stator_and_motor_min_box_separations_signed_along_X_or_Y':{k:round(v,8) for k,v in stator.items()},
   'input_rod_first_queried_strict_insertion_not_CCD':entry[0],
   'earlier_no_strict_intersection_queried_pose_count':len(insert)-1,'swept_sideways_reaching_original_Z_rack_never_assumed':True},
 'hard_stop_prescreen_at_same_true_static_Y_hole':{
  'max_native_integral_flange_radius_mm':round(rmax,8),
  'gap_rack_input_to_flange_all_inward_Z_mm':round(gap_input,8),
  'gap_rack_output_to_flange_all_outward_X_mm':round(gap_output,8),
  'flat_longitudinal_stock_gears_and_axle_do_not_lock_theta':True,
  'real_pre_entry_and_post_release_independent_hard_load_path_verified':[False,False],
  'any_model_translation_with_continuous_mesh_and_no_mech_latch_is_reversible':True,
  'no_process_release_if_neither_axis_independent_hard_custody':True},
 'hardware_running':False,'remote_written':False,'new_power_channels':0,'cube_or_center_moved':False,'layer_commits':0}
print(json.dumps(result,indent=2,sort_keys=True))
