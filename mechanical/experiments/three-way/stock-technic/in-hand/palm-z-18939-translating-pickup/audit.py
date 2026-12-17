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
def cr(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1.e-9 else None
def bb(b,c):
 d=np.maximum(0.,np.maximum(b[0]-c[1],c[0]-b[1]))
 return float(np.linalg.norm(d)),d
def rotz(g,deg,zc=104.):
 c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
 a=np.array([0.,0.,zc])
 return (g-a)@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])+a
part='z-p-turntable-base'
assert P[part]['part']=='18939.dat' and pts(P[part]['center'])==[0.,0.,104.]
m=(root/(BAS+'in-hand/model.js')).read_text()
assert "part(id+'-turntable-base',id+'-slide','18939.dat'" in m
assert "part(id+'-turntable-ring',id+'-dial','18938.dat'" in m
assert "group(id+'-dial',id+'-slide')" in m
g=G[part]
assert pts(H(g))==[[-26.8,-26.8,92.],[26.8,26.8,106.]]
static={k:g for k,g in G.items() if P[k]['group']=='original_palm_static'}
centre={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([g for k,g in centre.items() if k.startswith('center-cap-') and abs(H(g)[1,1]+28.)<1.e-8])==4
rightz={k:g for k,g in G.items() if k.startswith('z-p-')}
roll={k:g for k,g in rightz.items() if not k.endswith(('turntable-base','motor','pinion'))}
notroll={k:g for k,g in rightz.items() if k.endswith(('motor','pinion'))}
right_cap=stock('87083');v=right_cap.reshape(-1,3)
head=v[np.linalg.norm(v[:,1:],axis=1)>2.55]
head_radius=float(np.linalg.norm(head[:,1:],axis=1).max())
rawsrc=BAS+'stock-technic/in-hand/five-x-level-shoe-stock-outboard-inspection.mpd'
hsrc='a6d1c48f4e273eed109c7f57319421d3135f63bf4588e37d19d999a000c2a3db'
assert hashlib.sha256((root/rawsrc).read_bytes()).hexdigest()==hsrc
assert '0 Technic Axle  4 with Stop' in (root/rawsrc).read_text()
assert pts(H(right_cap)[:,0])==[-15.8,16.]
assert pts([head[:,0].min(),head[:,0].max()])==[15.2,16.]
assert 3.199<head_radius<3.201
park=48.
advance=14.4
xs=(-8.,0.,8.)
swept_axes=(81.6,96.)
mount_front={k:g for k,g in G.items() if P[k]['group']=='original_palm_static' and H(g)[1,2]>=78.39}
assert set(mount_front)=={'z-guide-1-1','z-guide1-1'}
assert min(float(H(b)[0,0]) for b in mount_front.values())>44.39
other={}
for k,a in G.items():
 if k in rightz:continue
 if k.startswith(('x-p-','x-n-')):a=a+[-48. if k[2]=='p' else 48.,0.,0.]
 elif k.startswith('z-n-'):a=a+[0.,0.,advance/2.]
 elif P[k]['group']=='lower_candidate_slider_not_reaction_mount':a=a-64.*E[1]
 elif P[k]['group'] in ('U_station','U_dial'):a=a+64.*E[1]
 b=H(a)
 if k.startswith('z-n-'):b[:,2]+=[-advance/2.,advance/2.] # complete opposing motion swept bound
 other[k]=b
def relative_a(x,s,off=0.,clock=0.):
 # Positive stock axle X maps to the outside signed Y. Keep the cap
 # integral and its outer rim up against the original Y +/-20 face.
 a=right_cap@np.array([s*E[1],-s*E[0],E[2]])
 if abs(clock)>1.e-8:
  t=math.radians(clock);c=math.cos(t);z=math.sin(t)
  a=a@np.array([[c,0.,-z],[0.,1.,0.],[z,0.,c]])
 return a+[x,s*(4.8+off),96.]
bboxs={}
swept_bbox=lambda a: np.array([H(a)[0]-advance*E[2],H(a)[1]])
rotated={ang:{k:rotz(a,ang) for k,a in roll.items()} for ang in (-90.,-45.,-15.,-.125,0.,.125,15.,45.,90.)}
stat_probe={'upper':{},'lower':{}}
for s,label in [(1,'upper'),(-1,'lower')]:
 for x in xs:
  row={}
  bounds=[12.,20.] if s==1 else [-20.,-12.]
  row['axis_ray_is_empty_not_stock_fit']=rayY(g,x,96.,*bounds) is None
  wall=rayY(g,x+3.1,96.,*bounds)
  assert row['axis_ray_is_empty_not_stock_fit'] and wall
  row['near_bore_native_surface_witness_mm']=wall
  surfaces=[v for r in (2.8,3.,3.15) for t in np.arange(0.,360.,45.)
               if (v:=rayY(g,x+r*math.cos(math.radians(t)),96.+r*math.sin(math.radians(t)),20.*s-.0001,20.*s+.0001))]
  row['nominal_outer_18939_face_land_queries_inside_native_head_radial_extent']=surfaces
  rec=[v for r in (2.8,3.,3.15) for t in np.arange(0.,360.,45.)
               if (v:=rayY(g,x+r*math.cos(math.radians(t)),96.+r*math.sin(math.radians(t)),19.2*s-.0001,19.2*s+.0001))]
  row['native_recess_18939_Y19p2_candidate_land_points_inside_head_radial_extent']=rec
  row['stock_shifted_to_native_recess_has_strict_own_or_rotor_insertion_block_at_zero_roll']={
    k:c for k,z in {part:g,'z-p-cup-core':G['z-p-cup-core']}.items()
      if (c:=cr(relative_a(x,s,-.8),z))}
  a=relative_a(x,s)
  assert abs(H(a)[1,1]-20.8)<1.e-8 if s==1 else abs(H(a)[0,1]+20.8)<1.e-8
  assert abs(np.ptp(H(a)[:,1])-31.8)<1.e-8
  row['assembled_nominal_true_OEM_extent_mm_at_q48']=pts(H(a))
  row['axis_path_q48_to_q33p6_signed_world_centres']=[[x,16.*s,96.],[x,16.*s,81.6]]
  body=swept_bbox(a)
  entry=body.copy();entry[1 if s==1 else 0,1]+=s*32.
  row['continuous_outside_old_18939_stack_only_AABB_separations_all_q']={}
  for k,box in [('parked_through_full_seated_sweep_mm',body),('outside_world_insertion_ray_segment_32mm_and_Z_sweep',entry)]:
   q=min((bb(box,v)[0],j,bb(box,v)[1]) for j,v in other.items())
   row['continuous_outside_old_18939_stack_only_AABB_separations_all_q'][k]=[round(q[0],8),q[1],pts(q[2])]
  # Compare the exact shoulder/stem finite squeeze. Same moving group
  # translates with the proposed probe, so the q dependence cancels.
  trace={}
  for off in np.arange(32.,-0.01,-.25):
   b=relative_a(x,s,off)
   w={}
   for k,z in ({part:g}|notroll|roll).items():
    if (r:=cr(b,z)):w[k]=r
   if w:
    trace={'first_strict_query_remaining_seat_mm':float(off),
           'first_strict_hits_at_q48_world_mm':w,
           'same_pair_points_at_q33p6_mm':{k:pts(np.array(t)-advance*E[2]) for k,t in w.items()}}
    break
  row['carry_without_attachment_insertion_from_outside_zero_roll']=trace
  row['nominal_seated_signed_roll_strict_witnesses_at_q48']={
    str(ang):{k:c for k,d in scene.items() if (c:=cr(a,d))}
    for ang,scene in rotated.items()}
  row['own_18939_nominal_seat_strict_witness_at_selected_axle_clock']=cr(a,g)
  row['own_18939_nominal_seat_strict_witness_different_axle_clock_45_diagnostic_only']=cr(relative_a(x,s,0.,45.),g)
  front_x_gap=min(H(b)[0,0] for b in mount_front.values())-H(a)[1,0]
  assert front_x_gap>0
  row['positive_X_transverse_gap_to_any_original_fixed_solid_in_actual_probe_Z_slab']=round(front_x_gap,8)
  stat_probe[label][str(x)]=row
# Opposed on the same hole-line, the uncut factory shafts have co-located
# axially extruded core on [-11,+11]. Verify a common real positive-radius
# section of their native longitudinal face intersection at y=0.
ax_top=relative_a(8.,1);ax_lower=relative_a(8.,-1)
t0=max(H(ax_top)[0,1],H(ax_lower)[0,1]);t1=min(H(ax_top)[1,1],H(ax_lower)[1,1])
assert abs(t0+11.)<1.e-8 and abs(t1-11.)<1.e-8
# Core radius certificate in the true longitudinal faces: perpendicular
# projection of any native side triangle intersecting local axle stations
# [-5,+5] lies outside a closed disk >1 mm about the actual shaft axis.
def segment_radius(a,b):
 l=b-a;u=np.divide(-(a*l).sum(axis=-1),(l*l).sum(axis=-1),out=np.zeros(len(a)),where=(l*l).sum(axis=-1)>1.e-12).clip(0,1)
 return np.linalg.norm(a+u[:,None]*l,axis=-1)
middle=right_cap[(right_cap[:,:,0].min(1)<=5.)&(right_cap[:,:,0].max(1)>=-5.)]
assert np.max(np.abs(np.cross(middle[:,1]-middle[:,0],middle[:,2]-middle[:,0])[:,0]))<1.e-9
s0=middle[:,:,1:].reshape(-1,2);s1=np.roll(middle[:,:,1:],-1,axis=1).reshape(-1,2)
strand_radius=float(segment_radius(s0,s1).min());assert strand_radius>1.
for p in (ax_top,ax_lower):
 q=p@np.array([E[0],E[2],E[1]])
 assert rayY(q,8.,0.,96.,101.) and rayY(q,8.,0.,91.,96.)
# Distinct static Y roots exist on their original line (X48) at old
# q48 port z96, but do not share either of the moving body's XY lines.
# At q33.6 the Z coordinate 81.6 is off-grid. Its bare center ray may
# still be inside the adjacent nominal Z80 hole; don't call it a new hole.
known_fixed_ports={}
for label,key in [('upper','z-guide1-1'),('lower','z-guide-1-1')]:
 b=static[key];Y=P[key]['center'][1];assert abs(Y)==48.
 known_fixed_ports[label]={}
 for z in (80.,81.6,88.,96.):
  known_fixed_ports[label][str(z)]=rayY(b,48.,z,Y-4.,Y+4.)
translated_stock_into_fixed_guides={}
for label,k,s in [('upper','z-guide1-1',1),('lower','z-guide-1-1',-1)]:
 assert known_fixed_ports[label]['96.0'] is None and known_fixed_ports[label]['80.0'] is None
 b=static[k]
 a=relative_a(48.,s)+28.*s*E[1]
 translated_stock_into_fixed_guides[label]={'park_z96_same_x48_hypothetical':cr(a,b),
    'true_z80_axis_same_x48_hypothetical':cr(a-16.*E[2],b),
    'off_grid_z81p6_same_x48_hypothetical':cr(a-advance*E[2],b)}
 assert translated_stock_into_fixed_guides[label]['off_grid_z81p6_same_x48_hypothetical']
alternative_90=[]
for off in np.arange(32.,-0.01,-.25):
 q=relative_a(8.,1,off)
 hits={k:c for k,z in ({part:g}|notroll|rotated[90.]).items() if (c:=cr(q,z))}
 if hits:alternative_90=[float(off),hits];break
out={'status':'HOLD_TRUE_18939_TRANSLATING_PORTS_NO_PAIRED_HARD_RETENTION_OR_STATIC_REACTION','source_hashes':pins|{rawsrc:hsrc},
 'tested_native_87083_pickup_4L_on_old_18939_not_the_prior_15462':True,
 'original_static_source_different_from_nonrotating_but_sliding_18939':True,
 'original_Z_q48_to_q33p6':{'range_mm':[33.6,48.],
  'nominal_original_X_q0_zero_roll_not_validated_support':True,'original_U_L_retired_mm':[64.,-64.],
  'delta_in_world_from_q48_to_q33p6_mm':[0.,0.,-advance],
  'mesh_crossing_of_same_translating_assembly_is_invariant_to_q':True},
 'swept_original_static_Z_slab_only_member_ids':list(mount_front),
 'original_tower_Yminus60_not_used_replaced_or_moved':True,'original_four_caps_fixed':True,
 'native_87083_integral_head_max_radial_radius_mm':round(head_radius,8),
 'native_87083_probe_of_true_18939_round_ports_each_direction':stat_probe,
 'positive_X8_upper_87083_diagnostic_90deg_rotor_only_first_queried_insertion_hit':alternative_90,
 'true_static_bare_Y_ports_at_X48_empty_center_ray_not_mount_assembly':known_fixed_ports,
 'optional_fixed_guide_same_X48_nominal_shoulder_probe_not_connected_to_moving_port':translated_stock_into_fixed_guides,
 'simple_double_ended_same_18939_port_straight_87083':{
  'coincident_Y_axis_extent_overlap_mm':[round(t0,8),round(t1,8)],
  'certifiable_same_volume_central_Y_subspan_mm':[-.2,.2],
  'native_long_stem_core_boundary_distance_lower_mm_probe':round(strand_radius,8),
  'distinct_port_axes_would_still_need_real_return_to_fixed_palm':True,
  'separate_pre_entry_and_post_gear_positive_capture_verified':[False,False]},
 'no_added_motor_or_old_bearing_redesign':True,'no_hardware_operation':True,'layer_commits':0}
print(json.dumps(out,indent=2,sort_keys=True))
