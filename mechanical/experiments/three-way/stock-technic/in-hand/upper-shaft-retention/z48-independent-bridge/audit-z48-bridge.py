#!/usr/bin/env python3
"""One native bridge between different old roots. No cube, no hardware, no new actuator."""
import contextlib,io,math,json,pathlib,runpy,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
A=pathlib.Path(sys.argv[2]);sys.path.insert(0,str(A))
with contextlib.redirect_stdout(io.StringIO()):
 t=runpy.run_path(str(A/'audit-oem-pad.py'))
E=np.eye(3);B=t['B'];N=t['N'];R=t['R'];M=t['M'];P=t['P'];REG=t['reg'];J=t['J']
assert [J[k]['min'] for k in ('lower-slide','upper-slide','layer-roll','x-p-slide','x-n-slide','z-p-slide','z-n-slide')]==[-64,0,-180,0,0,0,0]
assert [J[k]['max'] for k in ('lower-slide','upper-slide','layer-roll','x-p-slide','x-n-slide','z-p-slide','z-n-slide')]==[0,64,180,48,48,48,48]
for k in ('x-roll','x-passive','z-roll','z-passive'):
 assert [J[k]['min'],J[k]['max']]==[-180,180]
 assert np.allclose(np.abs(J[k]['worldZeroAxis']),E[0 if k[0]=='x' else 2])
stock=M.local_oem(t['F'],t['F'],['32526.dat','39793.dat'])
H=np.array([[0,0,-1],[0,-1,0],[-1,0,0]])
bridge=stock['32526.dat']@H+[88,-68,48]
elbow=(t['installed']['existing_6536']-[48,-80,56])@np.diag([-1,1,-1])+[56,-60,40]
parts={'32526':bridge,'6536':elbow}
assert B(bridge).round(8).tolist()==[[52.4,-72.,28.4],[91.6,-64.,51.6]]
assert B(elbow).round(8).tolist()==[[44.4,-64.,36.],[59.6,-56.,44.]]
assert N.crossing(bridge,elbow) is None
Y=np.array([E[1],E[2],E[0]]);Z=np.array([E[2],E[1],-E[0]])
pn=t['T']('x-n-fixed-lock-anchor--96','6558.dat')
outboard={'current_new_end_39793':stock['39793.dat']@np.array([[0,-1,0],[0,0,-1],[1,0,0]])+[56,-68,64],
 'current_new_Y_6558':pn@Y+[48,-52,64],'current_new_Z_6558':pn@Z+[48,-68,56]}
def model(label):
 q={}
 for k,p in P.items():
  if k in t['rem']:continue
  if k not in REG:g=p['mesh']
  else:
   r=REG[k];g=p['mesh']-(p['center_mm']-r['worldRestOriginMm'])
   for j in r['jointsInnerFirst']:
    d=t['st'][label]['pose'][j]
    if J[j]['type']=='prismatic':g=g+d*np.array(J[j]['worldZeroAxis'])
    else:assert not d
  q[k]=g
 assert len(t['m']['caps'])==4 and all(B(q[k])[1,1]==-28. for k in t['m']['caps'])
 return q|t['installed']|{'current_front_39793':t['pad'],'current_front_6558':t['p1'],'current_front_2780':t['p2']}|outboard
def witness(label,g,p,i):
 p=np.array(p,float);a=E[i];r=R({label:{'mesh':g}})
 c=r.hit(p-10*a,p+10*a);w=r.hit(p-10*a+3.4*E[0],p+10*a+3.4*E[0])
 assert c is None and w
 return {'center_mm':p.tolist(),'signed_axis':'+'+'XYZ'[i],'centre_open_ray':c,'actual_radial_rim':w}
ports=[
 witness('original_far_x_guide',P['x-guide-1-1']['mesh'],[72,-48,48],1),
 witness('new_long_far_Y',bridge,[72,-68,48],1),
 witness('new_long_near_Y',bridge,[56,-68,40],1),
 witness('new_elbow_Y',elbow,[56,-60,40],1),
 witness('new_elbow_Z_key',elbow,[48,-60,40],2),
 witness('original_other_post_Z',P['wrist-column48-48']['mesh'],[48,-60,48],2)]
def crossing(v,Q):
 l,h=B(v);out={}
 for k,g in Q.items():
  a,b=B(g)
  if np.any(np.maximum(l-b,a-h)>1.e-8):continue
  if (w:=N.crossing(g,v)) is not None:out[k]=w
 return out
assembly={}
for label in ('U_work','X_handoff'):
 q=model(label)
 walks={}
 for n,u in [('32526',E[1]),('6536',-E[2])]:
  walks[n]={str(d):crossing(parts[n]+d*u,q) for d in [48,32,24,16,12,8,4,2,1,.25,0]}
  if n=='6536':assert not any(walks[n].values())
 h=walks['32526']
 assert h['24']['x-guide-1-1']==[52.4,-45.1114,45.4544] and h['16']['x-guide-1-1']==[52.4,-50.8886,45.4544]
 assert h['0']=={'existing_shifted_32523':[53.5041,-70.9662,36.8],
  'current_front_39793':[54.6219,-71.198,28.6742],'current_front_2780':[53.7825,-68.8,32.9179]}
 if label=='U_work':assert set(h['32'])=={'x-p-shell-rim0-h-1','x-p-shell-corner-1-1','x-p-shell-corner-1-1a'}
 else:assert not h['32']
 assembly[label]={'nominal_source_pose':t['st'][label],'native_sampled_approaches_no_mounting_pins':walks}
# Exhaust moving-role groups from the same 198-part registry and use each motion's invariant:
# pure U/lower translation leaves the required axis unchanged; roll invariants
# cover a full circle; their co-axial slides leave perpendicular radii unchanged.
q=model('U_work')
mov={}
for k,r in REG.items():
 j=r['jointsInnerFirst']
 if not j:continue
 assert k in q
 mov.setdefault(tuple(j),[]).append(k)
assert len(mov)==12 and sum(map(len,mov.values()))==154
roof=max(B(v)[1,1] for v in parts.values());inner_x=min(B(v)[0,0] for v in parts.values())
minimum_z=min(B(v)[0,2] for v in parts.values())
separation={}
for js,ks in mov.items():
 gs=[q[k] for k in ks]
 key='+'.join(js)
 if key=='center-palm-slide':
  assert t['st']['U_work']['pose']['center-palm-slide']==0
  span=float(max(B(g)[1,2] for g in gs));gap=minimum_z-span
  assert np.isclose(gap,.4)
  separation[key]={'named_native_parts':len(gs),'dimension':'Z at unchanged four columns','positive_gap_mm':round(gap,8)}
 elif key=='lower-slide':
  span=float(max(B(g)[1,0] for g in gs));gap=inner_x-span
  assert np.isclose(gap,8.8)
  separation[key]={'named_native_parts':len(gs),'dimension':'X invariant through full Y translation','positive_gap_mm':round(gap,8)}
 elif key in ('layer-roll+upper-slide','upper-slide'):
  span=float(min(B(g)[0,1] for g in gs));gap=span-roof
  assert np.isclose(gap,64. if 'roll' in key else 52.)
  separation[key]={'named_native_parts':len(gs),'dimension':'Y at lower endpoint then only increases (rotation about Y)','positive_gap_mm':round(gap,8)}
 elif len(js)==1:
  assert js[0] in ('x-p-slide','x-n-slide','z-p-slide','z-n-slide')
  span=float(min(B(g)[0,1] for g in gs));gap=span-roof
  assert np.isclose(gap,29.2)
  separation[key]={'named_native_parts':len(gs),'dimension':'Y invariant through straight X/Z slide; source legacy component CAD, not actual motor measurement','positive_gap_mm':round(gap,8)}
 else:
  coord=[1,2] if key.startswith('x') else [0,1]
  rad=float(max(np.linalg.norm(g[:,:,coord],axis=2).max() for g in gs))
  lv={}
  for part_name,v in parts.items():
   l,h=B(v)[:,coord]
   lv[part_name]=round(float(np.linalg.norm(np.maximum(np.maximum(l,-h),0))),8)
  gap=min(lv.values())-rad
  assert len(ks)==23 and abs(rad-48.8547994717735)<1.e-8 and gap>17.7
  separation[key]={'named_native_parts':len(gs),'dimension':'normal-plane radius invariant through signed 360-degree roll and co-axial 0..48 mm slide',
   'radial_AABB_lower_bound_by_candidate_mm':lv,'old_maximum_triangle_vertex_radius_mm':rad,'positive_gap_mm':round(gap,8)}
pGap=B(P['x-guide-1-1']['mesh'])[0,1]-B(bridge)[1,1]
assert pGap==12 and np.ptp(B(outboard['current_new_Y_6558'])[:,1])==24
print(json.dumps({'status':'HOLD_FINAL_BRIDGE_AND_INSERTION_CONFLICT_NO_DOUBLE_HARD_REACTION',
 'scope':'single stock 32526 + 6536 route; not a complete mechanism, no actual force, no installed end cap',
 'baseline_commit':t['m']['result']['source']['baseline_commit'],
 'exact_candidate_bounds_mm':{k:B(g).round(8).tolist() for k,g in parts.items()},
 'native_root_and_candidate_interfaces':ports,
 'separate_mounting_length_condition_mm':{'far_fixed_gap':12,'same_6558_nominal_length':24,
  'both_existing_full_8mm_windows_would_need':28,'actual_acceptable_overlap_unknown':True},
 'sweep_fixed_final_candidate_all_active_source_roles':separation,
 'actual_path_and_endpoint_are_separate_and_rejected':assembly,
 'rear_axial_fault_and_minimum_real_game_workflow':{
  'central_four_caps_remain_loaded_and_complete_unused_release':True,
  'only_face_rotation_source_joint':'layer-roll','X_Z_operations_are_not_layer_turns':True,
  'counterexample_initial_input':'U prime from solved with fixed orientation; solve needs first U',
  'why_gate_stops':'Both original upper 4519 whose axial escape can remove front journal, and added stop whose two 6558 still lack independent hard outward capture; attempted two-root transition undermines earlier true surfaces even before intended locking.',
  'minimum_held_path_refusal_before_layer_commit_count':0,
  'not_a_claim_of_observed_physical_failure_or_of_impossibility_for_other_architectures':True,
  'no_more_drives_or_supports_added':True}},indent=2,sort_keys=True))
