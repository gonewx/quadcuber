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
def intersect(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1e-8 else None
def hits(a,O):
 return {k:w for k,b in O.items() if (w:=intersect(a,b))}
def radial_this(g):
 # Exact minimum projected surface radius: closest point on each
 # projected triangle edge, or zero if origin is inside a nondegenerate
 # projected triangle. Keeping axial projection never treats a vertex
 # minimum as a conservative bound.
 v=g[...,1:3];w=np.roll(v,-1,axis=1);d=w-v
 denom=(d*d).sum(-1)
 tt=np.clip(np.divide(-(v*d).sum(-1),denom,out=np.zeros_like(denom),where=denom>1e-20),0.,1.)
 pp=v+tt[...,None]*d;n=np.linalg.norm(pp,axis=-1)
 tx=(d[:,:,0]*(-v[:,:,1])-d[:,:,1]*(-v[:,:,0]))
 tri=v[:,1]-v[:,0];dr=v[:,2]-v[:,0]
 area=tri[:,0]*dr[:,1]-tri[:,1]*dr[:,0]
 m=(abs(area)>1e-10)&(np.all(tx>=-1e-9,axis=1)|np.all(tx<=1e-9,axis=1))
 if m.any():
  a=np.flatnonzero(m)[0];witness=np.linalg.solve(np.vstack((v[a].T,np.ones(3))),np.array([0.,0.,1.]))@g[a]
  return 0.,pts(witness),int(a)
 i,j=map(int,np.unravel_index(np.argmin(n),n.shape))
 hit=g[i,j]+tt[i,j]*(g[i,(j+1)%3]-g[i,j])
 return float(n[i,j]),pts(hit),i
def radial_max(g):
 return float(np.linalg.norm(g[...,1:3],axis=-1).max())
def rotX(g,a):
 r=math.radians(a);c,s=math.cos(r),math.sin(r)
 return g@np.array([[1,0,0],[0,c,s],[0,-s,c]])
C={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k in C if k.startswith('center-cap-') and H(C[k])[1,1]==-28.])==4
# Real stock meshes, no surrogate cylinders. Generic longitudinal dimensions
# set an exact explicit test pose, not a CAD change to any old rotor.
parts0={
 '62462_stationary_relative_to_roll_only':stock('62462')+[128.,0.,0.],
 '87083_shaft_head_outboard':stock('87083')+[120.8,0.,0.],
 '59443_rotating_keyed_axle_joiner':stock('59443')@np.array([E[1],E[2],E[0]])+[104.,0.,0.],
 '32123a_tail_bush_candidate_not_hard_locked':stock('32123a')@np.array([E[1],E[2],E[0]])+[118.,0.,0.]}
kS,kA,kH,kB=tuple(parts0)
def axialX(g,y,z,l,h):
 w=rayY(g@np.array([E[1],E[0],E[2]]),y,z,l,h)
 return [w[1],w[0],w[2]] if w else None
assert axialX(parts0[kS],0.,0.,120.,136.) is None
assert axialX(parts0[kS],2.8,0.,120.,136.) is not None
# 59443 has real crosses in its ends. Its web and central stop cannot
# connect to the native ring, which has a far larger empty middle.
assert axialX(parts0[kH],0.,0.,105.,111.) is None
assert rayY(parts0[kH],110.,0.,0.,4.)==[110.,2.4,0.]
assert rayY(parts0[kH],110.,1.6,0.,4.)==[110.,1.06414747,1.6]
stop0=parts0[kA]
gr=stop0.reshape(-1,3)
large=gr[np.any(abs(gr[:,1:3])>2.45,axis=1)]
assert pts([large[:,0].min(),large[:,0].max()])==[136.,136.8]
head=stop0[(stop0[...,0]>=135.999999).all(1)&(np.linalg.norm(stop0[...,1:3],axis=-1)>2.45).any(1)]
assert len(head)>0
# Cap axial engagement can be tested distinctly from potentially normal
# acetal profile overlap of the running shaft. Axial positive is outward.
headcases={str(a):intersect(head+a*E[0],parts0[kS]) for a in (8.,4.,1.,0.,-.1,-.5,-.8,-1.,-2.,-4.)}
# If friction at the lower collar is not allowed, it cannot function as an
# independent fixed stop. Treat either as removed/ejected or sliding with
# the shaft separately, not as a magically fixed wall.
stages={}
for off in (0.,.5,1.,4.,7.,7.25,8.,12.):
 ax=parts0[kA]+off*E[0]
 st={'tail_X':float(H(ax)[0,0]),'potential_axial_overlap_with_real_59443_interval':max(0.,H(parts0[kH])[1,0]-H(ax)[0,0]),
     'head_hits_true_62462':intersect(head+off*E[0],parts0[kS]),'shaft_surfaces_vs_62462':intersect(ax,parts0[kS]),
     'shaft_surfaces_vs_59443':intersect(ax,parts0[kH]),
     'assuming_inner_bush_follows_shaft_would_it_hit_sleeve':intersect(parts0[kB]+off*E[0],parts0[kS])}
 stages[str(off)]=st
assert stages['8.0']['potential_axial_overlap_with_real_59443_interval']==0.
assert all(not v['head_hits_true_62462'] for v in stages.values())
assert headcases['-1.0'] and not headcases['-0.8']
# If the loose bush stays against the inner sleeve face while the shaft
# slides outward, its occupied X 116..120 encounters native shaft-local
# X -12.8..-0.8 over the whole 0..+8 motion. Real shaft facets spanning
# that interval have no axial normal; no hidden hard shoulder there.
shaft_local=stock('87083')
tri=shaft_local[(shaft_local[...,0].min(1)<=-.8)&(shaft_local[...,0].max(1)>=-12.8)]
normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
normals=normals[np.linalg.norm(normals,axis=-1)>1e-9]
assert len(normals)==32 and np.all(abs(normals[:,0])<1.e-10)
slip_proof={'bush_may_stop_against_sleeve_not_assumed_to_follow_axle':
     bool(stages['0.5']['assuming_inner_bush_follows_shaft_would_it_hit_sleeve']),
   'fixed_bush_X_mm_when_shaft_slips':[116.,120.],
   'union_shaft_local_X_beneath_bush_over_positive8_mm_outward_escape':[-12.8,-.8],
   'native_triangles_regular_stem_no_axial_surface':len(normals),
   'max_absolute_normal_component_along_axle':float((abs(normals[:,0])/np.linalg.norm(normals,axis=-1)).max()),
   'no_positive_stop_without_actual_axial_anchor_for_bush_itself':True}
# Assembly from X-outboard as a direction, not an assumption the final
# outer collar can be snapped over a closed bore.
cams={}
for a in (0.,-.125,.125,-15.,15.,-45.,45.,-90.,90.):
 shaft0=rotX(parts0[kA],a)
 hub=rotX(parts0[kH],a)
 bush=rotX(parts0[kB],a)
 cams[str(a)]={'running_true_axle_vs_fixed_62462':intersect(shaft0,parts0[kS]),
   'keyed_59443_vs_its_corotating_axle':intersect(hub,shaft0),
   'named_collar_vs_fixed_62462':intersect(bush,parts0[kS])}
sites={}
for s in (-1,1):
 tag='x-p-' if s==1 else 'x-n-'
 orig={k:g for k,g in G.items() if k.startswith(tag)}
 native={}
 for k,g in orig.items():
  r,w,i=radial_this(g)
  native[k]={'true_minimum_YZ_radial_projection_about_X':round(r,8),'strict_native_closest_surface_point':w,
    'triangle':i,'axial_q48_X_bounds':pts(H(g)[:,0]),'axis_centreline_has_space':r>0.}
 radii={k:radial_max(g) for k,g in parts0.items()}
 # Exact radius can prove both no collision and, importantly, no physical
 # positive contact/torque path from the original cup to a co-rotating
 # inserted port. All old and new move together in q, independent of θ;
 # only own housing matters for this local stock probe.
 rotating={k:v for k,v in native.items() if not k.endswith(('turntable-base','motor','pinion'))}
 drv_min=min((p['true_minimum_YZ_radial_projection_about_X'],k) for k,p in rotating.items())
 st_min=min((p['true_minimum_YZ_radial_projection_about_X'],k) for k,p in native.items())
 # For the actual drive pair a fixed motor may overlap X but stay outside
 # the centre. Reconcile each local signed part, not only ring geometric.
 maxR=max(radii.values())
 assert st_min[0]>maxR
 assert drv_min[0]>max(radii[kA],radii[kH])
 Q=np.diag([float(s),1.,float(s)])
 cand={k:g@Q for k,g in parts0.items()}
 rb=H(orig[tag+'turntable-ring']);cb=H(orig[tag+'cup-core']);sb=H(cand[kS])
 cupgap=sb[0,0]-cb[1,0] if s>0 else cb[0,0]-sb[1,0]
 ringgap=sb[0,0]-rb[1,0] if s>0 else rb[0,0]-sb[1,0]
 assert round(cupgap,8)==20. and round(ringgap,8)==4.
 entered={}
 for q in (48.,24.,0.):
  v=s*(q-48.)*E[0]
  old={k:g+v for k,g in orig.items()}
  entered[str(q)]={}
  for mm in (40.,24.,16.,12.,8.,4.,0.):
   probe={k:hits(g+v+s*mm*E[0],old) for k,g in cand.items()}
   assert not any(probe.values())
   entered[str(q)][str(mm)]=probe
 # The buildable true output would require a shaped positive receiver at
 # the rotating face outside the native open centre. The original keyed
 # driven end is absent within this bounded candidate radius/axis channel.
 sites[str(s)]={'native_original_X_part_surfaces_real_radial_minima':native,
   'all_old_X_parts_radial_gap_min_to_stock_probe_mm':round(st_min[0]-maxR,8),
   'old_driven_X_minimum_reachable_native_radius_and_owner':drv_min,
   'minimum_gap_to_old_drive_using_actual_inner_key_and_axle_radii_mm':round(drv_min[0]-max(radii[kA],radii[kH]),8),
   'true_old_64179_to_new_stationary_sleeve_axial_sep_mm':round(cupgap,8),
   'true_old_18938_to_new_stationary_sleeve_axial_sep_mm':round(ringgap,8),
   'whole_outboard_signed_axial_assembly_checks_from_old_X_component_only':entered,
   'X_polarity_signed_escape_outward_when_second_stop_unverified':s*8.,
   'native_trial_local_pose_bounds_q48':{k:pts(H(g)) for k,g in cand.items()}}
print(json.dumps({'status':'HOLD_REAL_COAXIAL_CORRIDOR_BUT_NO_NATIVE_DRIVEN_CENTRAL_KEY_AND_NO_POSITIVE_DOUBLE_STOP',
 'native_pins':pins,'Yminus60_prior_second_root_retained':True,'same_palm_capture_not_measured':True,
 'real_stock_scope_one_62462_87083_59443_32123a_per_side_all_stock_availability_unverified':True,
 'old_four_center_posts_fixed':True,'same_4_servo_channels_no_extra':True,'hardware_touched':False,'layer_commits':0,
 'data_by_palm_signed_X_side':sites,
 'named_real_upper_head_native_x136_to_136p8':[136.,136.8],
 'central_shaft_62462_axial_antiwithdrawal_probe_named_head_sign_positive_out':headcases,
 'actual_true_axial_shaft_escape_retract_59443_with_no_verified_second_stop':stages,
 'unlocked_32123a_sliding_straight_stem_no_positive_outward_stop':slip_proof,
 'stock_both_sides_list_for_probe_only':{'62462':2,'87083':2,'59443':2,'32123a':2},
 'actual_stock_consumption':0,
 'actual_corotating_keyed_end_and_stationary_native_sleeve_fit_samples':cams,
 'scope':'Only stock coax probe of the original X bore as it exists, not a fixed load-bearing carrier or a new positive-drive flange. Sign outward is world X+ for R and X- for L. Positive radial gap proves no contact for tested internal envelope, not universal pullout safety. Stationary sleeve is stationary only with respect to roll, travels with proposed X carriage. No crosshead, external support or new drive is appended.'},sort_keys=True,indent=2))
