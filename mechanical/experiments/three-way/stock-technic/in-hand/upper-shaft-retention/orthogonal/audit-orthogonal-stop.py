#!/usr/bin/env python3
"""Stock removably mounted axial end stop, geometrical witness only."""
import contextlib,io,json,os,pathlib,runpy,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
A=pathlib.Path(sys.argv[2])
sys.path.insert(0,str(A))
with contextlib.redirect_stdout(io.StringIO()):
 t=runpy.run_path(str(A/'audit-oem-pad.py'))
B=t['B'];N=t['N'];R=t['R'];M=t['M'];P=t['P'];REG=t['reg'];J=t['J'];E=np.eye(3)
x='z-guide-1-1';y='wrist-column48-48';z='new_39793_over_4519_end'
assert P[x]['part']==P[y]['part']=='32278.dat'
assert not REG[x]['jointsInnerFirst'] and not REG[y]['jointsInnerFirst']
H=np.array([[0,-1,0],[0,0,-1],[1,0,0]])
stock=M.local_oem(t['F'],t['F'],['39793.dat'])['39793.dat']
bridge=stock@H+[56,-68,64];sh=t['installed']['existing_upper_4519']
Y=np.array([E[1],E[2],E[0]]);Z=np.array([E[2],E[1],-E[0]])
pn=t['T']('x-n-fixed-lock-anchor--96','6558.dat')
parts={'Y':(pn@Y+[48,-52,64],E[1],x),'Z':(pn@Z+[48,-68,56],E[2],y)}
a=B(bridge).round(8).tolist()
assert a==[[44.4,-80.,60.],[67.6,-56.,68.]]
pinGap=round(float(N.gap(parts['Y'][0],parts['Z'][0])),8)
assert pinGap==.8796
def crossing(Q,g):
 l,h=B(g);c={}
 for k,(p,a,b) in Q.items():
  if np.any(np.maximum(a-h,l-b)>1.e-8):continue
  if (u:=N.crossing(g,p)) is not None:c[k]=u
 return c
def obj(g):return g,*B(g)
def model(label):
 out={}
 for k,p in P.items():
  if k in t['rem']:continue
  if k not in REG:g=p['mesh']
  else:
   r=REG[k];g=p['mesh']-(p['center_mm']-r['worldRestOriginMm'])
   for j in r['jointsInnerFirst']:
    d=t['st'][label]['pose'][j]
    if J[j]['type']=='prismatic':g=g+d*np.array(J[j]['worldZeroAxis'])
    else:assert not d
  out[k]=g
 assert len(t['m']['caps'])==4 and all(B(out[k])[1,1]==-28. for k in t['m']['caps'])
 return out|t['installed']|{'old_front39793':t['pad'],'old_front6558':t['p1'],'old_front2780':t['p2']}
native_clearance={}
phase={}
for label in ('U_work','X_handoff'):
 Q=model(label)
 c={}
 for k,u,w in [(x,1,[48,-48,64]),(y,2,[48,-68,48])]:
  p=np.array(w,float);v=E[u];L=R({k:{'mesh':Q[k]}})
  assert not L.hit(p+12*v,p-12*v)
  w=L.hit(p-12*v+3.4*E[0],p+12*v+3.4*E[0])
  S=R({j:{'mesh':g} for j,g in Q.items() if j!=k})
  c[k]={'local_center_mm':p.tolist(),'axis':'XYZ'[u],'native_rim':w,
   'from_positive_axis_zero_width_32mm_segment':S.hit(p+36*v,p+4*v),
   'from_negative_axis_zero_width_32mm_segment':S.hit(p-36*v,p-4*v)}
  assert c[k]['from_positive_axis_zero_width_32mm_segment'] is None
 assert c[y]['from_negative_axis_zero_width_32mm_segment']['part_id']=='old_front39793'
 q={k:obj(g) for k,g in Q.items()}
 approach={str(d):crossing(q,bridge+d*E[2]) for d in [40,32,24,16,8,4,2,1,.5,.25,.1,0]}
 assert not any(approach.values())
 q[z]=obj(bridge)
 stages={};ret={}
 for order in [('Y','Z'),('Z','Y')]:
  p=q.copy();entries={}
  for k in order:
   g,u,root=parts[k]
   seg={str(d):crossing(p,g+d*u) for d in [36,32,28,24,20,16,12,8,4,2,1,.5,0]}
   assert all(set(h)<={z,root} for h in seg.values())
   assert set(seg['0'])=={root,z}
   entries[k]={'strict_only_original_named_elastic_interfaces':seg}
   p[k+'_pin']=obj(g)
  stages['_then_'.join(order)]=entries
 for k,tag in [('Y','Z'),('Z','Y')]:
  g,u,root=parts[k]
  other=q|{tag+'_pin':obj(parts[tag][0])}
  b={str(d):crossing(other,g+d*u) for d in [-8.,-4.,-2.,-1.,-.5,0,.5,1.,2.,4.,8.,12.,16.,24.]}
  assert all(set(v)<={z,root} for d,v in b.items() if float(d)>=0)
  assert b['24.0']=={}
  if k=='Y':assert 'Z_pin' in b['-2.0']
  ret[k]={'strict_by_axis_offset_mm':b,
     'outward_nominal_travel_only_designated_snap_interface_no_independent_third_rigid_shoulder':True}
 phase[label]={'source_active_axes':t['st'][label],'different_original_fixed_ports':c,
     'empty_body_plus_Z_sampled_insert_removal_both_directions':approach,
     'pins_installed_one_after_the_other_true_mesh_samples':stages,'two_independent_outward_pin_escape_modes':ret}
 if label=='U_work':
  allNew=[bridge,parts['Y'][0],parts['Z'][0]]
  # AABB lower bound to roll line, rather than claiming all shapes were swept.
  for axis in ('x','z'):
   idx=[1,2] if axis=='x' else [0,1]
   old=[j for j in Q if j in REG and axis+'-roll' in REG[j]['jointsInnerFirst']]
   if not old:old=[j for j in Q if j in REG and any(f.startswith(axis+'-') and 'roll' in f for f in REG[j]['jointsInnerFirst'])]
   assert len(old)==23
   radius=max(float(np.linalg.norm(Q[j][:,:,idx],axis=2).max()) for j in old)
   lower=[]
   for g in allNew:
    L,U=B(g)[:,idx]
    lower.append(np.linalg.norm(np.maximum(np.maximum(L,-U),0)))
   gap=min(lower)-radius
   assert gap>0
   native_clearance[axis]={'original_named_23_parts_actual_radius_mm':radius,
    'minimum_new_aabb_radial_coordinate_mm':min(lower),'continuous_radial_projection_separation_mm':gap}
  up=[j for j in Q if j in REG and 'layer-roll' in REG[j]['jointsInnerFirst']]
  u0=min(B(Q[j])[0,1] for j in up); on=max(B(g)[1,1] for g in allNew)
  assert u0-on==48.
  native_clearance['U']={'named_rotor_axial_Y_above_new_parts_mm_at_original_bottom':48.}
area=M.overlap(M.face_points(bridge,2,60),M.face_points(sh,2,60))
assert area==.87577051
assert N.crossing(bridge,sh) is None
w=N.crossing(bridge,sh+.01*E[2]);assert w==[55.9847,-79.197,60.01]
print(json.dumps({'status':'HOLD_TWO_OEM_SNAP_PINS_LACK_INDEPENDENT_RIGID_AXIAL_CAPTURE',
 'baseline_commit':t['m']['result']['source']['baseline_commit'],
 'unchanged_original_4519_and_original_forward_39793':True,'caps_Y_mm':t['m']['caps'],
 'true_OEM_39793_body_mm':a,'two_6558_rigid_meshes_nominal_separation_mm_at_least':pinGap,
 'true_contact_face_4519_plus_Z_stop_plane_Z_mm':60.,'nominal_contact_area_mm2':area,
 'plus_0p01mm_virtual_shaft_stop_witness':w,'source_station_checks':phase,
 'limited_no_forces_mechanics_nominal_native_rotor_projections_only':native_clearance,
 'two_OEM_elastic_snap_latches_not_validated_under_load_or_forces':True,
 'real_force_anti_drop_and_actuators_not_tested':True,'stand_motion_mm':0,'layer_commits':0},indent=2,sort_keys=True))
