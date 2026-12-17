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
MESH_HASH='fe3614eaa7f55b9eff0da4aadc516c6d130a6513603e75634a1d899a9da0c1e5'
assert hashlib.sha256(pathlib.Path(sys.argv[2]).read_bytes()).hexdigest()==MESH_HASH
Mc=json.loads(pathlib.Path(sys.argv[2]).read_text())
assert len(Mc['dependencyIDs'])==48 and Mc['requestCount']==0
Drum=np.array(Mc['parts']['4158']).reshape(-1,3,3)
Fork=np.array(Mc['parts']['4159']).reshape(-1,3,3)+[8.,-24.,0.]
assert pts(H(Drum)[:,2])==[-8.,8.]
# The 4159 probe is below the true radius12, inside a solid 4-mm prong.
# Measure its real top/bottom faces. For captured axial translation (no
# radial departure) this full solid column must stay between both groove
# walls at every angle; the entire groove lies in the physical drum ±8.
def rayZ(g,x,y):
 A=g[:,0];u=g[:,1]-A;v=g[:,2]-A;d=np.array([x,y])-A[:,:2]
 n=u[:,0]*v[:,1]-u[:,1]*v[:,0];good=abs(n)>1.e-11
 s=np.divide(d[:,0]*v[:,1]-d[:,1]*v[:,0],n,out=np.zeros_like(n),where=good)
 c=np.divide(u[:,0]*d[:,1]-u[:,1]*d[:,0],n,out=np.zeros_like(n),where=good)
 hits=good&(s>=-1e-8)&(c>=-1e-8)&(s+c<=1.+1e-8)
 return np.unique(np.round((A[:,2]+s*u[:,2]+c*v[:,2])[hits],8))
pro=[9.,-5.]
assert pts(rayZ(Fork,*pro))==[-2.,2.] and np.linalg.norm(pro)<12.
cam_follower=[-8.-(-2.),8.-2.]
assert cam_follower==[-6.,6.]
X={k:g for k,g in G.items() if k.startswith('x-p-')}
def stat(k):return k.endswith(('turntable-base','motor','pinion'))
R={k:g for k,g in X.items() if not stat(k)}
assert len(R)==23 and P['x-p-turntable-ring']['part']=='18938.dat'
# Exact radial envelope per thin axial interval. For each original native
# triangle intersect the two axial planes and retain its internal vertices.
# The norm in the transverse plane is convex, so extrema of the clipped
# polygon occur at these actual input/edge points. Bins do NOT sample angle.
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
coarse,_=bracket(.025)
# Any omitted source with X<=105.9mm (even at t_axis=-4mm) cannot
# exceed 109.9mm centre. The independently constructed coarse witness
# is already further out, so this is an exact search restriction.
fine_axial_cut=105.9
assert coarse['native_true_touch_lower_bound_with_two_signed_rotor_phases']>fine_axial_cut+4.
bv,d=bracket(.005,old_lo=fine_axial_cut)
M,_=bracket(.01,old_parts={'fixed_second_32269_at_X72_Z60':gear+[72.,0.,0.]},
 old_lo=68.,old_hi=76.,D0=20.,baseline_z=60.)
# For that second gear, the same physical outer contact boundary M
# governs positive work access and all-angle retreat at q0. Do not use
# the previous sufficient whole-face X80 separation as a necessary bound.
# Work x<=M and q>=12 imply d<=M-12. Connected all-angle outward release
# x>M at q0 implies d>M. M cancels from the direct cam return bound.
assert M['native_true_touch_lower_bound_with_two_signed_rotor_phases']<=M['upper_outermost_possible_touch_bound']
upper=bv['upper_outermost_possible_touch_bound'];lower=bv['native_true_touch_lower_bound_with_two_signed_rotor_phases']
assert lower<=upper+1.e-8 and upper-lower<.1
# Choose an actual q=48 parked axial position just outside the complete
# envelope. The old angle is unrestricted and the new angle unknown.
safe=round(upper+.005,8)
B,rb,A,ra=d
ax=np.maximum(0.,safe+A[:,0][None,:]-B[:,1,None])
ra0=np.maximum(0.,40.-rb[:,None]-ra[None,:])
g1=min(float(np.linalg.norm(np.stack([np.broadcast_to(ax,(len(B),len(A))),ra0],axis=-1),axis=-1).min()),safe-4.-fine_axial_cut)
g2=safe-lower
assert g1>0 and g2>=g1-1.e-9
# Richer native signed witness around the bound, not a mesh penetration
# assertion just from root algebra. The contact point itself is exact for
# one pair of clock phases; if it is a grazing hit, say so.
def rotX(g,deg):
 a=math.radians(deg);c,s=math.cos(a),math.sin(a)
 return g@np.array([[1,0,0.],[0,c,s],[0,-s,c]])
def cr(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1e-9 else None
oldangle,ga=bv['the_two_axis_spin_angles_at_touch_deg']
against=rotX(R[bv['actual_wall_owner_in_rotation']],oldangle)
strict={}
for delta in (0.,-.025,-.05,-.1,-.2):
 strict[str(delta)]=cr(rotX(gear,ga)+[lower+delta,0.,40.],against)
# Other fixed/non-own material at the target parked geometry. Exact
# all-angle gear disk radius is confined to the indicated rectangle.
rmax=float(np.linalg.norm(gear[...,1:3],axis=-1).max())
G0=np.array([[safe-4.,-rmax,40.-rmax],[safe+4.,rmax,40.+rmax]])
others={}
for k,g in G.items():
 if k in R:continue
 if P[k]['group'] in ('U_station','U_dial'):g=g+64.*E[1]
 elif P[k]['group']=='lower_candidate_slider_not_reaction_mount':g=g-64.*E[1]
 b=H(g); gap=float(np.maximum(G0[0]-b[1],b[0]-G0[1]).max())
 # Entry/retraction extends in +X; ignore separations from an object
 # on that outward side (might be approached), using its other axes.
 gap=float(max(G0[0,0]-b[1,0],G0[0,1]-b[1,1],b[0,1]-G0[1,1],G0[0,2]-b[1,2],b[0,2]-G0[1,2]))
 if not gap>0:others[k]=gap
assert not others
# Same positive-X outboard relative branch while q changes, not just at
# q48: other side stays parked, Z stays parked, U/L retired; the owned
# motor, pinion and base co-translate with q. For every other part use
# q0 (smallest candidate X) when computing axial separation to the left.
other_branch={}
for k,g in G.items():
 if k in R:continue
 if P[k]['group'] in ('U_station','U_dial'):g=g+64.*E[1]
 elif P[k]['group']=='lower_candidate_slider_not_reaction_mount':g=g-64.*E[1]
 b=H(g)
 rel=safe if k in X else safe-48.
 gaps=[rel-4.-b[1,0],-rmax-b[1,1],b[0,1]-rmax,40.-rmax-b[1,2],b[0,2]-40.-rmax]
 other_branch[k]=round(float(max(gaps)),8)
other_min=min(other_branch.values())
assert other_min>g2
# Window requires positive face overlap with second fixed gear X[68,76].
# To finish disengaged along positive X after steering around the old
# native shell, that same face must fully leave the width window.
required={'work_q_interval_given_mm':[12.,20.],
 'physical_second_gear_outermost_contact_threshold_M_bounds_not_AABB_sufficient_release':M,
 'true_work_X_le_M_and_work_q_ge_12_implies_d_le_M_minus_12':True,
 'full_angle_connected_outboard_release_q0_requires_X_gt_M_so_d_gt_M':True,
 'strict_return_change_d_larger_than_mm':12.,
 'captured_true_prong_axial_bounds_at_radial_probe_inside_4158':[-2.,2.],
 'real_4158_drums_axial_geometry_mm':[-8.,8.],
 'captured_cam_follower_centres_even_granting_full_axial_wall_interval':cam_follower,
 'direct_co_moving_cam_overgenerous_travel_mm':float(cam_follower[1]-cam_follower[0]),
 'at_new_park_relative_offset_d_mm':round(safe-48.,8),
 'return_end_stroke_alone_is_impossible_with_this_captured_cam_even_if_inward_park_solves_entry':True,
 'cannot_claim_alt_latches_or_cam_using_deliberate_follower_escape_are_installed':True}
C=[k for k in G if k.startswith('center-cap-')]
assert len(C)==4 and all(H(G[k])[1,1]==-28. for k in C)
print(json.dumps({'status':'HOLD_CLOSE_INNER_PARK_ONLY_CANNOT_FIX_TRUE_CAPTURED_FORK_EXIT_STROKE',
 'native_source_hashes':pins,'prong_native_fixture_SHA256':MESH_HASH,'scope_arm':'original active +X only',
 'unchanged_four_center_caps':C,'Yminus60_second_root_kept':True,'no_power_no_drive_added_no_layer':True,
 'closest_whole_angle_contiguous_outboard_parking_geometry_bracket_q48':bv,
 'native_strict_witness_inward_offsets_from_exact_contact_clock_case_not_operational':strict,
 'chosen_certifiable_min_inner_outboard_centre_q48':safe,
 'whole_outboard_insertion_and_withdrawal_hypothetical_parts_only_min_clearance_bounds_mm':[round(g1,8),round(g2,8)],
 'fixed_and_parked_other_original_old_components_no_AABB_overlap_along_outbound_path':True,
 'complete_path_including_middle_tooth_window_cannot_be_robustly_all_phase_clear':True,
 'full_path_all_phase_minimum_unsigned_surface_distance_is_zero_if_there_is_real_middle_drive_contact':True,
 'native_strict_zero_roll_selected_gear_window_is_not_assumed_phase_clear':True,
 'phase_selected_working_gear_mesh_still_unestablished':True,
 'coarse_independent_interval_bracket':coarse,
 'strict_native_finer_interval_ignored_old_rotor_faces_at_X_le_105p9_only_with_outer_contact_proof':True,
 'whole_supported_outward_leave_retention_stop_is_not_modeled':True,
 'all_q_on_outboard_relative_branch_gte_chosen_d_against_original_non_rotating_material_ray_bound_mm':other_min,
 'all_q_on_that_branch_other_original_station_scope':{'opposite_X_parked':48.,'Z_cups_parked':48.,'retired_upper_lower':[64.,-64.]},
 'true_oem_captured_cam_and_terminal_return_condition':required,
 'limitations':'These are geometric contact bounds; no physical hard latch at the closer parked position, axial retention, tolerances, driven path or use instructions are inferred. Other cam linkages, radial latch withdrawal and larger drive rearrangements are not screened.'},sort_keys=True,indent=2))
