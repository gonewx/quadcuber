#!/usr/bin/env python3
import os,pathlib,numpy as np,runpy,contextlib,io,json,subprocess,sys,math,hashlib
D=pathlib.Path(__file__).resolve().parent;S=pathlib.Path(sys.argv[1])
with contextlib.redirect_stdout(io.StringIO()):m=runpy.run_path(str(D/'audit.py'))
P=m['palm'];N=m['N'];R=m['Rays'];B=m['bound'];A=m['A'];E=np.eye(3);M=m['M']
F=S/'generated/mechanical/models/FB0-held.mpd';FB=hashlib.sha256(F.read_bytes()).hexdigest()
assert FB==M.FBSHA
reg={v['id']:v for v in m['reg']['members']};J={v['id']:v for v in m['reg']['joints']}
st=json.loads(subprocess.check_output(['node',str(D/'read-u-two-stations.cjs'),sys.argv[1]]))
def T(k,i):
 q=m['s435'][k];assert q['part']==i
 return (q['mesh']-q['center_mm'])@(A@q['raw_matrix']@A)
Y=np.array([E[1],E[2],E[0]]);Z=np.array([E[2],E[1],-E[0]])
raw=T('x-n-shelf-angle-pin-1','2780.dat')
toe=T('x-n-moving-lock-tongue','32523.dat')@np.array([E[0],-E[2],E[1]])+[56,-80,40]
rear=T('x-n-moving-eye--1','15100.dat')@np.array([-E[1],E[2],-E[0]])+[56,-88,48]
front=T('stock-key-l-link-32140','32140.dat')@np.diag([1,-1,-1])+[48,-80,8]
installed={'existing_6536':T('x-p-level-perpendicular-anchor-key-40','6536.dat')@np.array([E[1],-E[0],E[2]])+[48,-80,56],
 'existing_shifted_32523':toe,'existing_upper_4519':T('x-n-native-cup-link-core-axle--16--1','4519.dat')@Z+[56,-80,48],
 'existing_first_2780':raw@Y+[48,-84,56],'existing_second_15100':rear,'existing_rear_2780':raw@Z+[56,-88,44],
 'existing_front_32140':front,'existing_front_Yz32_pin_kept':raw@Y+[48,-84,32]}
pad=M.local_oem(pathlib.Path(os.environ['PALM_LOCATOR_MPD']),F,['39793.dat'])['39793.dat']@A@np.array([-E[2],E[1],E[0]])+[56,-72,24]
p1=T('x-n-fixed-lock-anchor--96','6558.dat')@Y+[48,-80,24];p2=raw@Y+[56,-76,32]
def bore(label,g,xyz):
 r=R({label:{'mesh':g}});w=np.array(xyz,dtype=float)
 assert r.hit(w-18*E[1],w+18*E[1]) is None
 h=r.hit(w-18*E[1]+3.4*E[0],w+18*E[1]+3.4*E[0]);assert h
 return {'native_center_mm':w.tolist(),'actual_bore_edge_witness':h}
ports=[bore('stock_39793',pad,[48,-72,24]),bore('stock_39793',pad,[56,-72,32]),
 bore('stock_32140',front,[48,-80,24]),bore('stock_32140',front,[56,-80,32])]
assert B(p1)[:,1].round(8).tolist()==[-92.,-68.] and B(p2)[:,1].round(8).tolist()==[-84.,-68.]
assert B(pad)[1,2]==B(toe)[0,2]==36.
pArea=M.overlap(M.face_points(pad,2,36.),M.face_points(toe,2,36.))
assert pArea==6.47297921
pivot=np.array([48.,-84,56.])
def swing(x):
 t=math.radians(x);c,s=math.cos(t),math.sin(t)
 return (toe-pivot)@np.array([[c,0,s],[0,1,0],[-s,0,c]]).T+pivot
virtual={}
for t in [-.825,-.125,-.01,0,.01,.125,.25,.824,.825]:
 v=swing(t);f=N.crossing(v,pad);g=N.crossing(v,rear);j=N.crossing(v,front)
 if t==0:assert f is g is j is None
 elif t>0:assert f and not g and not j
 else:assert g and not f
 virtual[str(t)]={'rotary_foot_enter_new_fixed_front_shoulder':f,'old_separate_rear_shoulder':g,'original_front_blade_gap_control':j}
assert virtual['0.01']['rotary_foot_enter_new_fixed_front_shoulder']==[58.5427,-74.5447,35.9982]
rem={'wrist-foot48-48','foot-pin-upper48-48','foot-pin-lower48-48'}
poses={}
for label in ['U_work','X_handoff']:
 d=st[label]['pose'];Q={}
 for k,p in P.items():
  if k in rem:continue
  if k not in reg:Q[k]=p['mesh'];continue
  v=p['mesh']-(p['center_mm']-reg[k]['worldRestOriginMm'])
  for j in reg[k]['jointsInnerFirst']:
   if J[j]['type']=='prismatic':v=v+d[j]*np.array(J[j]['worldZeroAxis'])
   else:assert not d[j]
  Q[k]=v
 assert all(np.isclose(Q[k][:,:,1].max(),-28.) for k in m['caps'])
 Q|=installed
 def hit(g):
  e,f=B(g);s=[]
  for k,v in Q.items():
   a,b=B(v)
   if not np.any(np.maximum(e-b,a-f)>1.e-8) and (w:=N.crossing(g,v)):s.append([k,w])
  return s
 from_above=[]
 for dy in [16,12,8,4,2,1,.5,0]:
  g=hit(pad+[0,dy,0]);assert not g
  from_above.append({'pad_Y_before_final_mm':dy,'strict':g})
 Q['new_39793']=pad
 assert any(q[0]=='z-guide-1-1' for q in hit(p1+[0,24,0]))
 seqs={}
 for k,g,ts,accept in [
  ('6558_from_below_replaces_local_short_2780_before_any_top_pin',p1,[-48,-36,-24,-16,-12,-8,-4,-2,-1,-.5,0],
   {'wrist-z-beam1','existing_front_32140','new_39793'}),
  ('2780_from_above_into_existing_blade_free_leg',p2,[32,24,16,8,4,2,1,.5,0],
   {'existing_front_32140','new_39793'})]:
  seq=[]
  for dy in ts:
   h=hit(g+[0,dy,0]);assert set(q[0] for q in h)<=accept
   seq.append({'fixture_pin_Y_before_final_mm':dy,'only_designated_elastic_bore_interfaces':h})
  seqs[k]=seq
  Q[k]=g
 Q.pop('6558_from_below_replaces_local_short_2780_before_any_top_pin')
 Q.pop('2780_from_above_into_existing_blade_free_leg')
 r=R({k:{'mesh':g} for k,g in Q.items()});service={}
 for xyz in [[48,-68,24],[48,-92,24],[56,-68,32],[56,-84,32]]:
  p=np.array(xyz,dtype=float);q=[r.hit(p+e*24*E[1],p) for e in [-1,1]]
  assert q==[None,None]
  service[str(xyz)]=q
 poses[label]={'source':st[label],'real_preset_foot_and_base_installed_first':True,
    'staged_pad':from_above,'staged_pin_mates':seqs,'centreline_only_reverse_service_access':service}
t=math.radians(2.725);deltaout=28*(math.cos(t)+math.sin(t)-1);deltaaway=28*(1-math.cos(t)+math.sin(t))
theta=math.pi/4-math.acos((1+.4/28)/math.sqrt(2))
print(json.dumps({'status':'NOMINAL_CAD_GEOMETRY_ONLY_TWO_HARD_FACES_WITH_SHORTER_SIGNED_STOP_NO_PHYSICAL_PRELOAD_OR_HOLD',
 'source_commit':m['result']['source']['baseline_commit'],'native_216_mpd_SHA256':m['mpd'],'native_39793_reference_fb_sha256':FB,
 'original_caps_Y_mm':m['caps'],'existing_X_and_lower_cup_rods_never_removed':True,
 'true_integer_pitch_pad_nominal_xyz_mm':[56,-72,24],'pad_mesh_bounds_mm':B(pad).round(8).tolist(),
 'OEM_two_matched_existing_anchoring_ports':ports,
 'prior_old_blade_0p4_nominal_gap_2p725deg_free_travel_counterexample':{
  'conditional_if_relative_world_cube_yaw_equals_foot_probe_not_actual_assembly':True,
  'cube_nominal_side_mm':56,'exact_geometric_outward_corner_delta_mm':round(deltaout,8),
  'exact_maximum_inward_normal_withdrawal_mm':round(deltaaway,8),
  '0p4_mm_modeled_ideal_aperture_not_measured':True,'turn_exhausting_idealized_uniform_aperture_gap_deg':round(math.degrees(theta),8)},
 'nominal_true_front_contact_area_mm2_not_material_preload_or_acceptable_tolerance':pArea,
 'first_selected_virtual_contacts_both_hard_face_signs_not_torque':virtual,
 'original_source_static_assembly_service_checks':poses,
 'upper_connection_4519_hard_axial_capture_and_both_loaded_reactions_still_UNVERIFIED':True,
 'no_actuator_or_external_cube_carrier_or_actual_load_or_git_write':True,'layer_commits':0},ensure_ascii=False,indent=2))
