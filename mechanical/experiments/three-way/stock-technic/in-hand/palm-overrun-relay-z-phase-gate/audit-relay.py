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
table={};name=None
for line in (root/src).read_text().splitlines():
 if line.startswith('0 FILE '):name=norm(line[7:]);table[name]=[]
 elif line.startswith('0 NOFILE'):name=None
 elif name:table[name].append(line)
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
def rotX(g,deg,h=0.):
 a=math.radians(deg);s=math.sin(a);c=math.cos(a)
 return g@np.array([[1,0,0],[0,c,s],[0,-s,c]])+h*E[1]
def collision(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-8 else None
def findhits(a,gs):
 return {k:w for k,b in gs.items() if (w:=collision(a,b)) is not None}
assert table['15462.dat'][0]=='0 Technic Axle  5 with Stop'
def rayZ(g,x,y,a,b):
 w=rayY(g@np.array([E[0],E[2],E[1]]),x,y,a,b)
 return [w[0],w[2],w[1]] if w else None
def cr(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-8 else None
def sg(k):return 1 if k[2]=='p' else -1
X={k:g for k,g in G.items() if k.startswith(('x-p-','x-n-'))}
Z={k:g for k,g in G.items() if k.startswith(('z-p-','z-n-'))}
V={k:g+[-48.*sg(k),0.,0.] for k,g in X.items()}
C={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k,g in C.items() if k.startswith('center-cap-') and H(g)[1,1]==-28.])==4
min_z_tips={}
# Preserve true X return timing while old angle is zero. Fixed support is
# the screened 32278 tower already at X72/Z64, bore Y-36. One genuine
# 32140 rocker plane touches in front at Z68, with actual reversal sign.
tower=stock('32278')@np.array([E[0],E[2],-E[1]])+[72.,-4.,64.]
arm=stock('32140')@np.array([E[0],E[2],-E[1]])+[72.,-44.,72.]
assert pts(H(arm)[:,2])==[68.,76.]
assert rayZ(tower,72.,-36.,60.,68.) is None
assert rayZ(tower,75.4,-36.,60.,68.) is not None
for x,y in ((72.,-36.),(72.,-44.),(80.,-20.)):
 assert rayZ(arm,x,y,68.,76.) is None
 assert rayZ(arm,x+3.4,y,68.,76.) is not None
# Same real OEM external shoulder prevents grabbing extra reach by pressing
# it through the hole: 15462 mesh raw diameter cap occurs at X>=19.2 LDraw mm
# after native LDU->mm, mapped to +Z. Tail of seated pin stays outboard.
raw=mpd_part('15462.dat')*[.4,-.4,-.4]
assert pts(H(raw)[:,0])==[-19.8,20.]
v=raw.reshape(-1,3)
shoulder=v[np.linalg.norm(v[:,1:3],axis=-1)>2.55]
assert pts([shoulder[:,0].min(),shoulder[:,0].max()])==[19.2,20.]
p=raw@np.array([E[2],E[1],-E[0]])+[72.,-44.,56.8]
pbox=H(p)
assert pts(pbox[:,2])==[37.,76.8]
# A round 32140 hole cannot pass the flange at this shoulder. Nominal
# half-bush seating Y/Z from other side is not an axial shoulder on stem.
rim_raw=rayY(arm@np.array([E[1],E[0],E[2]]),-44.,72.,72.,76.)
assert rim_raw
rim=[rim_raw[1],rim_raw[0],rim_raw[2]]
assert abs(rim[0]-74.4)<1.e-6
armhole=rim[0]-72.
headmax=float(np.linalg.norm(shoulder[:,1:3],axis=-1).max())
assert headmax>armhole
old_max_z=max((float(H(g)[1,2]),k) for k,g in X.items())
gap=float(pbox[0,2]-old_max_z[0])
assert abs(gap-1.4)<1e-7
rI=np.array([0.,-8.]);rO=np.array([8.,16.])
# +theta rotates [x,y] CCW, so dx/dtheta=-y. When driven toward -X
# through a real contact, both signs would reverse correctly. The point is
# that no old X shape can contact the input in either sign in this plane.
kin=[-rI[1],-rO[1]]
assert kin==[8.,-16.]
# Lower half-bush when placed has no true positive shoulder to brace it.
# Evaluate shaft portion underlying its supposed Z64..68 opposing seat.
local_rng=[64.-56.8,68.-56.8]
strips=raw[(raw[...,0].min(1)<=local_rng[1]+1.e-8)&(raw[...,0].max(1)>=local_rng[0]-1.e-8)]
n=np.cross(strips[:,1]-strips[:,0],strips[:,2]-strips[:,0])
d=np.linalg.norm(n,axis=-1);n=n[d>1.e-8];d=d[d>1.e-8]
assert len(d) and np.all(abs(n[:,0])<1.e-9)
# Fallback precheck original Z motion, without installing this rocker.
# Existing paired X at q0 regarded as an optimistic frozen pose, NOT an
# accepted contact/capture stage or physical operating instruction.
fixtures=dict(V)
fixtures.update(C)
for k,g in G.items():
 if P[k]['group']=='lower_candidate_slider_not_reaction_mount':fixtures[k]=g-64.*E[1]
 elif P[k]['group'] in ('U_station','U_dial'):fixtures[k]=g+64.*E[1]
def moved(q,k,g):return g+[0.,0.,sg(k)*(q-48.)]
def matches(q,space):
 hits=[]
 sp_bounds={j:H(bb) for j,bb in space.items()}
 for k,g in Z.items():
  t=moved(q,k,g); ga=H(t)
  for j,b in space.items():
   gb=sp_bounds[j]
   if np.max(np.maximum(ga[0]-gb[1],gb[0]-ga[1]))>1.e-8:continue
   if (w:=N['crossing'](t,b)):hits.append([k,j,w])
 return hits
# Conservative continuous swept boxes of the simultaneous Z pair from
# parking to proposed amount - delta, against older fixed X and caps.
VB={k:H(g) for k,g in fixtures.items()};ZB={k:H(g) for k,g in Z.items()}
def conservative(d):
 poss=[]
 for k,g in ZB.items():
  L=g.copy();shift=-sg(k)*d
  L[:,2]+=[min(0.,shift),max(0.,shift)]
  for j,b in VB.items():
   if np.max(np.maximum(L[0]-b[1],b[0]-L[1]))<=1e-9:
    poss.append([k,j])
 return poss
a=0.;b=48.
for i in range(20):
 m=(a+b)*.5
 if conservative(m):b=m
 else:a=m
# Report first geometry, not only AABB. Boundary bracket cannot substitute
# for CCD of the original solids; opposite Z stage does not appear in VB.
states={}
qs=(48.,47.5,47.2,44.,42.,40.,38.,36.,34.,32.,31.6,31.5,31.,30.)
first=None
for q in qs:
 v=matches(q,fixtures)
 states[str(q)]={'strict_old_Z_vs_old_X_centres_and_retired_sleeves':v}
 if v:
  first={'qZ':q,'signed_Z_travel_from_park_mm':48.-q,'first_queried_native_sample_strict_pairs':v}
  break
assert first and 16.39<a<16.401 and first['signed_Z_travel_from_park_mm']>=a-1.e-6
print(json.dumps({'status':'HOLD_REAL_X_REVERSING_RELAY_INPUT_CANNOT_BE_REACHED_Z_PHASE_ONLY_PRECHECK',
 'source_hashes':pins|{src:source_hash},'198_orig_stock_inherited':len(G),
 'no_center_motion':True,'Yminus60_prior_root_kept':True,
 'candidate_named_parts_inventory_untested':{'32140':1,'15462':1,'half_bush_32123a_optional_not_held':1},
 'native_32140_reversing_mechanism_only_best_case_mount_at_real_32278_bore':{
   'positive_Z_tower_mount_line':[72.,-36.,64.],
   'real_R_32140_bore_Z_axis_pivot':[72.,-36.,72.],
   'input_hole_on_shorter_arm':[72.,-44.,72.],'output_hole_at_offset_on_other_side':[80.,-20.,72.],
   'local_signed_dx_dtheta_mm_per_rad_input_and_output':kin,
   'real_input_shoulder_face_and_axial_stop_span_mm':[76.,76.8],
   'native_bearing_middle_plane_radial_port_ray':rim,'one_way_head_diameter_max_radius_mm':round(headmax,8),
   'native_reach_stock_axle_spans_Z':pts(pbox[:,2]),
   'main_32140_axial_Z_span':pts(H(arm)[:,2]),
   'strict_proven_Z_gap_from_nearest_possible_seated_input_to_original_zero_roll_X_over_full_q_range_mm':round(gap,8),
   'original_X_highest_positive_Z_native_body':old_max_z,
   'inner_bush_bears_on_straight_stem_local_range':pts(local_rng),
   'axial_shoulder_in_that_stem_interval_absent_even_if_own_bush_touch':True,
   'true_dedicated_closed_holding_fixture_OR_output_carriage_stops_not_installed_or_claimed':True,
   'with_seated_axle_Z_is_invariant_for_all_about_Z_rocker_angles':True},
 'original_Z_alternate_phase_nominal_only_with_X_unverified_end_held_due_to_ideal_pose':{
    'current_4_servo_input_allocation_not_modified':True,'old_X_both_at_q0_real_capture_not_proven':True,
    'old_upper_and_lower_retired':[64.,-64.],'old_Z_still_bilateral':True,'old_Z_true_range_0_to_48':True,
    'existing_Z_translation_pure_force_parallel_to_this_rocker_axis_no_moment':True,
    'conservative_AXIAL_SWEEP_interval_from_q48_first_possible_OLD_X_Z_AABB_bracket_delta_mm':[round(a,8),round(b,8)],
    'first_discrete_native_sample_not_CCD':first,'native_states':states,
    'not_checked_deeper_than_first_true_interference_state':True,
    'input_Z_torque_detaches_away_from_use_of_X_gear_held_only_by_distinct_future_hard_stops':False,
    'nominal_clear_sweep_distance_greater_than_strict_12_mm_need_only_if_true_other_stage_1to1_exists':16.39<a,
    'cannot_apply_prior_0p8_local_Z_rack_proof_to_claim_full_owned_physical_input_or_interlock':True,
    'must_verify_dedicated_nonparallel_axis_coupling_and_independent_hard_stops_first':True},
 'layer_commits':0,'new_motors':0,'hardware_running':False,
 'scope':'One finite offset relay with true one-piece shoulder. X and Z static-safe or intrusive samples are CAD in specific frozen poses. Do not use theoretical lever derivative, a reversible rack, a half-bush or servo holding current as verified force, shaft retention, output release or unit operation.'},sort_keys=True,indent=2))
