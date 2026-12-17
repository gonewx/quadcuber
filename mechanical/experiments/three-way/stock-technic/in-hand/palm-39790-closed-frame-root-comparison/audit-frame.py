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
# One existing OEM frame; compare front closed frame replacing four upper
# floating bars while keeping all original roots, moving groups and posts.
F=stock('39790')@np.array([E[1],E[2],E[0]])+[8.,4.,56.]
floaters={k for k in G if k.startswith(('x-guide1-','z-guide1-'))}
assert len(floaters)==4 and pts(H(F))==[[-52.,-40.,52.],[68.,48.,60.]]
assert all(P[k]['part']=='32278.dat' and H(G[k])[0,1]==44. for k in floaters)
def rayZ(g,x,y,a,b):
 w=rayY(g@np.array([E[0],E[2],E[1]]),x,y,a,b)
 return [w[0],w[2],w[1]] if w else None
def cr(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-8 else None
def hit(a,O):
 return {k:w for k,b in O.items() if (w:=cr(a,b))}
roots={}
for x in (-48.,48.):
 k='wrist-column'+str(int(x))+'-48'; y=-36.
 assert P[k]['part']=='32278.dat' and P[k]['group']=='original_palm_static'
 assert rayZ(F,x,y,52.,60.) is None and rayZ(G[k],x,y,44.,52.) is None
 a=rayZ(G[k],x+3.4,y,44.,52.);b=rayZ(F,x+3.4,y,52.,60.);u=rayZ(F-8*E[0],x,y,52.,60.)
 assert a and b and u
 pin=stock('6558')@np.array([E[2],E[1],-E[0]])+[x,y,52.]
 assert pts(H(pin)[:,2])==[40.,64.]
 roots[str(x)]={'true_parent_32278':k,'aligned_Z_axis_local_join_at':[x,y,52.],
  'original_wrist_wall':a,'new_frame_wall':b,'centred_frame_same_Z_line_hits_solid':u,
  'Z_facing_original_part_to_frame_nominal_contact':[float(H(G[k])[1,2]),float(H(F)[0,2])],
  'native_6558_centre_but_no_certified_retention':'true stock bridge to both open bores; mesh-only, not claimed installed',
  'new_pin_vs_true_old_bore_raw_mesh_diagnostic':cr(pin,G[k]),'pin_vs_true_frame_raw_mesh_diagnostic':cr(pin,F)}
X={k:g for k,g in G.items() if k.startswith(('x-p-','x-n-'))}
def stat(k):return k.endswith(('turntable-base','motor','pinion'))
radius=max((float(np.linalg.norm(g[...,1:3],axis=-1).max()),k) for k,g in X.items() if not stat(k))
static=max((float(H(g)[1,2]),k) for k,g in X.items() if stat(k))
cx=52.-max(radius[0],static[0]);assert cx>0.
C={k:g for k,g in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k in C if k.startswith('center-cap-') and H(C[k])[1,1]==-28.])==4
assert max(H(g)[1,2] for g in C.values())==28.
upper={str(x):{'abandoned_upper_Y_axis':[x,48.,48.],'X_separation_to_new_frame': min(abs(x+52),abs(x-68))} for x in (-104,-88,88,104)}
def rotZ(g,a):
 c=math.cos(math.radians(a));s=math.sin(math.radians(a))
 return g@np.array([[c,s,0],[-s,c,0],[0,0,1]])
Z={k:g for k,g in G.items() if k.startswith(('z-p-','z-n-'))}
tests={}
for q in (48.,47.5,44.,40.,32.,24.,16.,8.,0.):
 for a in ((0.,-45.,45.) if q in (48.,0.) else (0.,)):
  pts0={}
  for k,g in Z.items():
   s=1. if k.startswith('z-p-') else -1.
   if not stat(k):g=rotZ(g,a)
   pts0[k]=g+[0.,0.,s*(q-48.)]
  tests[str((q,a))]=hit(F,pts0)
assert all(tests[str((q,0.))] for q in (48.,47.5,44.,40.,32.,24.,16.))
assert not any(tests[str((q,a))] for q,a in ((8.,0.),(0.,0.),(0.,-45.),(0.,45.)))
assert tests['(48.0, -45.0)'] and tests['(48.0, 45.0)']
assert tests['(48.0, 0.0)']['z-p-shell-corner-1--1']==[31.2,-33.6566,52.8]
insert={str(t):hit(F+t*E[2],Z) for t in (48.,32.,24.,16.,12.,8.,4.,0.)}
assert not insert['48.0'] and insert['32.0']['z-p-shell-corner-1--1']==[31.2,-33.6566,84.8]
other={}
for u,l in ((64.,-64.),(0.,0.)):
 setup={}
 for k,g in G.items():
  if k in floaters or k in X or k in Z:continue
  if P[k]['group'] in ('U_station','U_dial'):g=g+u*E[1]
  if P[k]['group']=='lower_candidate_slider_not_reaction_mount':g=g+l*E[1]
  setup[k]=g
 other[str((u,l))]=hit(F,setup)
print(json.dumps({'status':'HOLD_ONE_OEM_FRAME_TRUE_TWO_LOCAL_ROOTS_BUT_BLOCKS_Z_AND_NO_NEW_UPPER_BEARINGS',
 'same_palm_reference_hashes':pins,'source_198_stock_parts':len(G),'one_39790_inventory_stock_frame_bounds_mm':pts(H(F)),
 'candidate_origin_world':[8.,4.,56.],'positive_Z_frame_cyclic_orientation_local_axes_to_world':['Y','Z','X'],
 'four_no_longer_used_floaters_in_this_comparison':sorted(floaters),'two_separate_true_wrist_roots_nominal_only':roots,
 'fixed_center_all_parts_Z_max':28.,'original_four_caps_fixed_Y_top':-28.,
 'full_original_X_stock_sweep_continuous_Z_necessary_gap_mm':round(cx,8),
 'full_original_X_rotor_radius_mm':[round(radius[0],8),radius[1]],
 'nonrotating_original_X_max_positive_Z_mm':[round(static[0],8),static[1]],
 'old_upper_Y_bearing_axes_are_unreachable_by_new_frame_alone':upper,
 'intact_Z_cup_axis_linear_and_signed_roll_strict_native_samples':tests,
 'front_plane_frame_axial_placement_probe_with_original_Z_parked':insert,
 'other_old_frame_and_U_L_reference_pose_scan':other,'new_actuators':0,'layer_commits':0,
 'not_hardware_or_general_impossibility':'A real two-root stock-frame comparison only. No installed load-bearing root, strength, closed grip, insertion flexibility, timing or force inferred. Other possible frames/paths not screened.'},sort_keys=True,indent=2))
