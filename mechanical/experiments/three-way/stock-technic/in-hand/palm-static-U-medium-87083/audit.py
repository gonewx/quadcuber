#!/usr/bin/env python3
"""Fixed 204-part U station: one medium EV3 and stock headed shaft candidate, zero real operation."""
import functools,hashlib,json,math,pathlib,runpy,sys,zipfile
import numpy as np
from native_palm_geometry import open_palm,Rays
p=pathlib.Path(sys.argv[1]);mpd=pathlib.Path(sys.argv[2]); b='mechanical/experiments/three-way/stock-technic/'
sha204='db04cb3231dcb973518e680ac2c977b1d1d04f1980a1229280705add250b1da9'
files={b+'turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 b+'four-arm/axial/ldraw/32269.zip':'41372529073fbab9eb2443bafec0f2c6483d2491d2f6c91edcd8ae2caaa884d9',
 b+'in-hand/five-ev3-medium-source.zip':'a95265fe5b7b2c6e6433e93280a1cfe410a6435b6ee0c789861932c27d99681d',
 b+'in-hand/five-x-level-shoe-stock-outboard-inspection.mpd':'a6d1c48f4e273eed109c7f57319421d3135f63bf4588e37d19d999a000c2a3db'}
for f,h in files.items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
fs=list(files);N=runpy.run_path(str(p/fs[0]))
P=open_palm(mpd,sha=sha204,scene='a_zero.ldr',count=204)
cap={k:{'centre_and_max_Y': [v['center_mm'].tolist(),float(v['mesh'][:,:,1].max())]} for k,v in P.items() if k.startswith('center-cap-')}
assert len(cap)==4 and all(v['centre_and_max_Y'][1]==-28. for v in cap.values())
A=np.diag([1.,-1.,-1.]);E=np.eye(3)
def yrot(a):
 a=math.radians(a);c=math.cos(a);s=math.sin(a)
 return np.array([[c,0,s],[0,1,0],[-s,0,c]])
name=lambda s:s.strip().replace('\\','/').lower()
table={}
for key,idx in [('pinion',1),('ev3',2)]:
 with zipfile.ZipFile(p/fs[idx]) as z:
  table[key]={name(f).split('/',1)[1]:z.read(f).decode('utf-8-sig').splitlines() for f in z.namelist() if f.endswith('.dat')}
table['stop']={};k=None
for l in (p/fs[3]).read_text().splitlines():
 if l.startswith("0 FILE "):k=name(l[7:]);table['stop'][k]=[]
 elif l.startswith('0 NOFILE'):k=None
 elif k:table['stop'][k].append(l)
@functools.lru_cache(None)
def make(k,t):
 out=[]
 for row in table[t][k]:
  a=row.split()
  if not a:continue
  if a[0]=='1':out.extend(make(name(' '.join(a[14:])),t)@np.array(a[5:14],float).reshape(3,3).T+np.array(a[2:5],float))
  if a[0] in ('3','4'):
   g=np.array(a[2:],float).reshape(-1,3);out.append(g[[0,1,2]])
   if a[0]=='4':out.append(g[[0,2,3]])
 return np.array(out,dtype=float).reshape(-1,3,3)
pt=lambda a:np.asarray(a).round(8).tolist()
def bounds(g):return np.array(N['bounds'](g))
def c(g,h):return N['crossing'](g,h) if N['gap'](g,h)<=1e-9 else None
u=P['layer-pinion'];o=P['layer-turntable-ring'];base=P['layer-ring-base']
gx=u['center_mm'];rv=o['center_mm']
assert np.allclose(gx,[0,48,-40]) and np.allclose(rv,[0,48,0])
gear=make('32269.dat','pinion')*.4@A@(A@u['raw_matrix']@A).T
oldring=o['mesh']-rv
h0=np.array([[1.,0,0],[0,0,1],[0,-1,0]])
m0=np.array([0.,64.,-40.]);hx=np.array([0.,59.2,-40.])
evbody=make('99535c01.dat','ev3')*.4@h0.T+m0
evhub=make('99543.dat','ev3')*.4@h0.T
a0=make('87083.dat','stop')*.4@A
body_A=a0@np.array([-E[1],E[0],E[2]])+hx
fl=a0[np.min(a0[:,:,0],axis=1)>15.19999]@np.array([-E[1],E[0],E[2]])+hx
assert np.allclose(bounds(body_A)[:,1],[43.2,75.0])
assert np.allclose(bounds(fl)[:,1],[43.2,44.0])
assert np.allclose(bounds(evhub+m0)[:,1],[64.,76.4])
assert np.allclose(bounds(gear+gx)[:,1],[44.,52.])
O={k:x['mesh'] for k,x in P.items() if k not in ('layer-pinion','layer-motor','layer-turntable-ring')}
def pose(q):
 q=float(q);r=yrot(9.-3.*q)
 return {'motor_hub':evhub@r.T+m0,'motor_shell':evbody,
   'pinion_32269':gear@r.T+gx,'rotating_ring_18938':oldring@yrot(q).T+rv,
   'shaft_87083':(body_A-hx)@r.T+hx,'head_only_87083':(fl-hx)@r.T+hx}
G=pose(0.)
old_nonmate_fixed={}
for i in ('motor_hub','motor_shell','pinion_32269','shaft_87083'):
 old_nonmate_fixed[i]={j:r for j,g in O.items() if (r:=c(G[i],g)) is not None}
# Fixed 204 assembly only, no old 48mm path or change to its force role.
gear_rows=[]
for q in np.arange(-90.,90.001,1.):
 U=pose(q)
 gear_rows.append({'q_world_U_deg':float(q),
    'gear_pair':c(U['pinion_32269'],U['rotating_ring_18938']),
    'shaft_given_pin_hole':c(U['shaft_87083'],U['pinion_32269']),
    'shaft_given_hub_hole':c(U['shaft_87083'],U['motor_hub']),
    'shaft_into_shell':c(U['shaft_87083'],U['motor_shell']),
    'shaft_into_18939':c(U['shaft_87083'],base['mesh']),
    'head_into_spur':c(U['head_only_87083'],U['pinion_32269'])})
S=G['shaft_87083'];h=G['head_only_87083']
# Test first contact for each signed direction and category without accepting
# the standard axle/key-hole mesh mismatch as either a physical free fit or a stopper.
reach={}
for s in (-1.,1.):
 first={}
 for d in np.arange(0.,12.001,.125):
  v=s*float(d);mv=S+[0,v,0];hd=h+[0,v,0]
  for k,obj in O.items():
   i='old_mechanism_'+k
   if i not in first and (r:=c(mv,obj)) is not None:first[i]=[v,r]
  for k in ('motor_hub','motor_shell','pinion_32269','rotating_ring_18938'):
   if ('shaft_'+k) not in first and (r:=c(mv,G[k])) is not None:first['shaft_'+k]=[v,r]
   if ('head_only_'+k) not in first and (r:=c(hd,G[k])) is not None:first['head_only_'+k]=[v,r]
 reach[str(s)]={'strict_first_by_category':first,
               'at_Y6mm_into_given_sign_hub_projection':max(0., min(75.+6*s,76.4)-max(43.2+6*s,64.)),
               'at_Y12mm_into_given_sign_hub_projection':max(0., min(75.+12*s,76.4)-max(43.2+12*s,64.))}
# Determine actual hollow key head orientation and basal axial wall in
# the factory geometry. Draw five rays with real material, no virtual cube.
ry=Rays({'medium_real_shell':{'mesh':G['motor_shell']},'medium_real_key_hub':{'mesh':G['motor_hub']}})
ray={str((x,z)):ry.hit([x,63.7,-40+z],[x,110,-40+z]) for x,z in [(0,0),(1,0),(-1,0),(0,1),(0,-1),(2.4,0),(0,2.4)]}
r={'physicalAcceptance':False,'fixed_U_only_position_qY0_no_translation_or_48mm_regrip':True,'central_four_caps_unchanged_upper_Y_mm':cap,
   'old_204_native_model_sha256':sha204,'pinned_repo_files':files,
   'new_OEM_stock_drive_part_ids':['99455','32269','87083'],'nominal_Y_intervals':{'shaft':pt(bounds(S)[:,1]),'head':pt(bounds(h)[:,1]),
      'pinion':pt(bounds(G['pinion_32269'])[:,1]),'hub':pt(bounds(G['motor_hub'])[:,1])},
   'mesh_hits_to_old_204_after_excluding_only_replaced_large_motor_and_pinion_and_currently_rotating_ring':old_nonmate_fixed,
   'signed_world_rotation_pose_sample_count':len(gear_rows),'gear_contacts_running_shapes_count':sum(x['gear_pair'] is not None for x in gear_rows),
   'q0_and_signed_boundary_cases':{str(z):gear_rows[z+90] for z in (0,-90,90)},
   'shaft_gear_nominal_mesh_contact_count':sum(x['shaft_given_pin_hole'] is not None for x in gear_rows),
   'shaft_real_medium_shell_contact_count':sum(x['shaft_into_shell'] is not None for x in gear_rows),
   'all_signed_locked_output_shaft_adjustments_with_stationary_motor_and_gear':reach,
   'native_axial_rays_into_99543_and_99535c01':ray,'real_motor_case_return_to_palm_and_lower_CAD_authority':False,
   'cube_supported_only_by_original_palm_reference_not_hardware_test':True,'hardware_and_remote_actions':0}
assert len(cap)==4 and not any(old_nonmate_fixed.values())
assert r['signed_world_rotation_pose_sample_count']==181 and r['gear_contacts_running_shapes_count']==0
assert all(ray[str(x)]['point_mm'][1]==72.8 and ray[str(x)]['part_id']=='medium_real_key_hub' for x in [(-1,0),(0,-1),(0,0),(0,1),(1,0)])
assert abs(bounds(S)[1][1]-72.8-2.2)<1e-8
assert np.allclose(gear_rows[90]['shaft_given_hub_hole'],[-1.1303,72.8,-42.0222])
assert reach['-1.0']['at_Y12mm_into_given_sign_hub_projection']==0 and 'shaft_motor_shell' not in reach['-1.0']['strict_first_by_category']
assert reach['1.0']['strict_first_by_category']['head_only_pinion_32269'][0]==.125
print(json.dumps(r,indent=2,sort_keys=True,default=lambda q:q.item()))
