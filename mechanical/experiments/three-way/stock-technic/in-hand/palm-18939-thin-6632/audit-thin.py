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
src6632=BAS+'stock-technic/four-arm/wing-r8/narrow-contact/R8-stock-narrow-pad-B-s16-closed.mpd'
srcHash='7329ce6d37e5270bcd388b8e672ba1f558ead9c68da9f3ec2aaa54f1edfc55be'
assert hashlib.sha256((root/src6632).read_bytes()).hexdigest()==srcHash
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
for line in (root/src6632).read_text().splitlines():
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
assert table['6632.dat'][0]=='0 Technic Beam  3 x  0.5 Liftarm'
assert any('CC BY 2.0' in l for l in table['6632.dat'])
# Native primitive types prove middle round vs two keyed ends, not generic
# cylinders. MPD closed dependency is recursively rebuilt as stored.
raw=table['6632.dat']
assert sum(l.strip().endswith('axlehol4.dat') for l in raw)==2
assert sum(l.strip().endswith('peghole.dat') for l in raw)==2
link=mpd_part('6632.dat')*[.4,-.4,-.4]+[0.,0.,8.]
assert pts(H(link))==[[-3.6,-2.,-11.6],[3.6,2.,11.6]]
stop=stock('87083')@np.array([E[1],E[2],E[0]])
edge=stop.reshape(-1,3)[np.any(np.abs(stop.reshape(-1,3)[:,[0,2]])>2.45,axis=1)]
assert pts([edge[:,1].min(),edge[:,1].max()])==[15.2,16.]
# Lower face of the integral head faces the beam at Y24. A free half-bush
# would need first an accessible Y-axis insertion below the old bearing,
# then a separate positive way to keep that half-bush itself on the axle.
half=stock('32123a')@np.array([E[0],E[2],-E[1]])
assert pts(H(half))==[[-3.6,-2.,-3.6],[3.6,2.,3.6]]
def is_static_in_own_cup(k):
 return k.endswith(('turntable-base','motor','pinion'))
def atX(M,s,q,deg):
 d=s*(q-48.)
 return {k:(g if is_static_in_own_cup(k) else rotX(g,deg))+[d,0.,0.] for k,g in M.items()}
C={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k in C if k.startswith('center-cap-') and H(C[k])[1,1]==-28.])==4
A={}
for s in (-1,1):
 label='x-p-' if s==1 else 'x-n-'
 orig={k:g for k,g in G.items() if k.startswith(label)}
 assert len(orig)==(26 if s==1 else 24)
 x=s*96.;b=link+[x,22.,8.]
 base=G[label+'turntable-base'];ring=G[label+'turntable-ring']
 for zz in (0.,8.):
  assert rayY(base,x,zz,12.,20.) is None
  assert rayY(base,x+2.7,zz,12.,20.) is not None
 for zz in (0.,8.,16.):
  assert rayY(b,x,zz,20.,24.) is None and rayY(b,x+3.4,zz,20.,24.) is not None
 axial=(H(ring)[0,0]-H(b)[1,0]) if s>0 else (H(b)[0,0]-H(ring)[1,0])
 rad=float(np.linalg.norm(ring[...,1:3],axis=-1).max())
 center=math.hypot(22.,16.);assert round(axial,8)==.4 and center<rad
 # q passes keep the true relative placement of each stock part. Therefore
 # own-cup hit at either endpoint holds for all q at the same tested angle.
 sweep={}
 for q in (48.,24.,0.):
  dx=s*(q-48.)
  for angle in (0.,-.125,.125,-1.,1.,-5.,5.,-15.,15.,-45.,45.,-90.,90.):
   M=atX(orig,s,q,angle)
   sweep[str((q,angle))]=findhits(b+dx*E[0],M)
 for q in (48.,24.,0.):
  assert not sweep[str((q,0.))]
  assert all(label+'cup-core' in sweep[str((q,a))] for a in (-.125,.125))
  for a in (-.125,.125):
   expected=np.asarray(sweep[str((48.,a))][label+'cup-core'])+s*(q-48.)*E[0]
   assert np.allclose(sweep[str((q,a))][label+'cup-core'],expected,rtol=0,atol=1e-4)
 # All q in the nominal *linear* stage, upper and lower clear at ±64,
 # the old Z in its 48 parking station, and pillars exactly in place.
 B0=H(b);B0[:,0]+=[min(0.,-48.*s),max(0.,-48.*s)]
 linear={};unresolved={}
 for k,g in G.items():
  if k in orig:continue
  if P[k]['group'] in ('U_station','U_dial'):g=g+64.*E[1]
  elif P[k]['group']=='lower_candidate_slider_not_reaction_mount':g=g-64.*E[1]
  bb=H(g)
  if k.startswith(('x-p-','x-n-')):
   ux=48.*s
   bb[:,0]+=[min(0.,ux),max(0.,ux)]
  d=float(np.maximum(B0[0]-bb[1],bb[0]-B0[1]).max())
  linear[k]=round(d,8)
  if d<=1e-8:unresolved[k]=linear[k]
 # Slide the bare short part at final height before the through axles are
 # placed; any strict hits at this step precede pin friction and preload.
 entries={}
 for q in (48.,0.):
  dx=s*(q-48.);M=atX(orig,s,q,0.)
  entries[str(q)]={str(az):findhits(b+[dx,0.,az],M) for az in (36.,32.,28.,24.,20.,16.,12.,8.,4.,0.)}
 stops={}
 for zz in (0.,8.,16.):
  a=stop+[x,8.8,zz]
  assert pts(H(a)[:,1])==[-7.,24.8]
  ann=half+[x,10.,zz]
  assert pts(H(ann)[:,1])==[8.,12.]
  # Upper-end Y insertion (bearings and old cup still intact); position of
  # lower collar independently checked from both possible straight stations.
  m0=atX(orig,s,48.,0.)
  ia={str(d):findhits(a+d*E[1],m0) for d in (40.,32.,24.,20.,16.,12.,8.,4.,0.)}
  ib={str(y):findhits(half+[x,y,zz],m0) for y in (-12.,-10.,-8.,-4.,0.,4.,8.,10.)}
  ic={str(d):findhits(half+[x,-10.,zz+d],m0) for d in (36.,32.,28.,24.,20.,16.,12.,8.,4.,0.)}
  ip={str(y):findhits(half+[x,y,zz],m0) for y in (32.,28.,24.,22.,20.,18.,16.,14.,12.,10.)}
  if zz in (0.,8.):
   assert any(ia['24.0'].values()) and not ia['32.0']
   assert ib['-12.0'] and any(ic.values())
   assert ip['18.0']
  stops[str(zz)]={'retained_87083_axis_Y_bounds':pts(H(a)[:,1]),
    'integral_shoulder_axial_Y_min_to_max_mm':[24.,24.8],
    'opposed_32123a_final_Y_bounds_stock_geometry_only':[8.,12.],
    '87083_from_upper_onto_actual_old_parts':ia,
    '32123a_axial_route_from_below_between_bore_rows':ib,
    '32123a_radial_side_entry_before_axial_seating_y_minus10':ic,
    '32123a_comoving_preinstalled_on_axle_from_above_route_y_planes':ip,
    'opposed_32123a_retains_only_by_interference_on_stock_axle_no_independent_positive_lock':True,
    'Z16_only_future_output_does_not_have_original_18939_bore':zz==16.}
 A[str(s)]={'Z8_and_Z0_true_18939_mount_Y_axes':[[x,16.,8.],[x,16.,0.]],'Z16_new_keyed_output_centre':[x,22.,16.],
    'Z8_round_and_Z0_Z16_cruciform_stock_beam_face_Y_mm':[20.,24.],
    'new_6632_axial_bounds_at_q48':pts(H(b)[:,0]),
    '18938_gear_axial_gas_gap_to_6632_invariant_over_q_and_roll_mm':round(float(axial),8),
    'reachable_output_centre_radius_mm':round(center,8),
    'true_original_18938_outer_rolling_radius_mm':round(rad,8),
    'output_axis_is_not_radially_clear_of_full_18938_bound':True,
    'free_part_z_side_insertion_samples_old_own_cup_at_q48_and_0':entries,
    'actual_old_X_own-cup_mesh_signed_roll_samples':sweep,
    'whole_qX_0_48_bare_translator_bbox_old_other_envelope_phased':{
      'qZ_parked':48.,'U_L_retired':[64.,-64.],'all_four_caps_fixed':True,
      'bare_connector_union_axial_box':pts(B0),
      'smallest_axis_separating_bound_mm':min(linear.values()),
      'aabb_unresolved_not_hard_collision':unresolved,
      'same_own_cup_relation_constant_under_full_X_translation_noted':True},
    'ends_retention_geometry_independent_of_any_mechanical_load_claim':stops}
print(json.dumps({'status':'HOLD_6632_THIN_DIRECT_ROOT_OUTLET_NOT_A_CLOSED_MECHANISM',
 'pinned_source_inputs':pins|{src6632:srcHash},'native_6632_triangle_count':len(link),
 'native_6632_middle_is_round_and_both_ends_keyed_not_banned':True,
 'part_types_if_trial_only_inventory_unverified':{'6632':2,'87083':4,'32123a':4},
 'same_198_original_palm_parts':len(G),'Yminus60_root_retained_only_not_a_new_backbone':True,
 'old_posts_and_motor_no_change':True,'layer_commits':0,'new_actuators':0,'side_evidence':A,
 'scope':'Direct one-stud stock thin section only. Rotating each actual old X assembly at signed stations is CAD, not operating or overriding custody. Strict native crossings are not penetration depth, hardware fit or early continuous touch. Arc clearance of only one gear cannot be extended to the installed cup, root caps or externally loaded parts.'},sort_keys=True,indent=2))
