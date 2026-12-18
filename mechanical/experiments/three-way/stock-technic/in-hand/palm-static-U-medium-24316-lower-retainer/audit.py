#!/usr/bin/env python3
"""One short stopped shaft and one independently rooted lower shoulder candidate, fixed 204 U."""
import functools,hashlib,json,math,pathlib,runpy,sys,zipfile
import numpy as np
from native_palm_geometry import open_palm,Rays
p=pathlib.Path(sys.argv[1]);mpd=pathlib.Path(sys.argv[2]); b='mechanical/experiments/three-way/stock-technic/'
sha204='db04cb3231dcb973518e680ac2c977b1d1d04f1980a1229280705add250b1da9'
files={b+'turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 b+'four-arm/axial/ldraw/32269.zip':'41372529073fbab9eb2443bafec0f2c6483d2491d2f6c91edcd8ae2caaa884d9',
 b+'in-hand/five-ev3-medium-source.zip':'a95265fe5b7b2c6e6433e93280a1cfe410a6435b6ee0c789861932c27d99681d',
 b+'four-arm/wing-r8/front-reviews/mpd/R8-bare-24316-rear-stop.mpd':'4d62e8c61e4f7c123fa5a669db68ec4100f3c0a2f60bbe188d1cfcbfca76306f',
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
def mpd_db(path):
 t={};k=None
 for l in path.read_text().splitlines():
  if l.startswith("0 FILE "):k=name(l[7:]);t[k]=[]
  elif l.startswith('0 NOFILE'):k=None
  elif k:t[k].append(l)
 return t
table['stop']=mpd_db(p/fs[4])
table['short']=mpd_db(p/fs[3])
assert any("Technic Axle  3 with Stop" in x for x in table['short']['24316.dat'])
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
m0=np.array([0.,64.,-40.]);hx=np.array([0.,55.2,-40.])
evbody=make('99535c01.dat','ev3')*.4@h0.T+m0
evhub=make('99543.dat','ev3')*.4@h0.T
a0=make('24316.dat','short')*.4@A
assert any('1 16 -27.5 0 0 0 55.5 0 1 0 0 0 0 1 axlehol8.dat' in x for x in table['short']['24316.dat'])
body_A=a0@np.array([-E[1],E[0],E[2]])+hx
fl=a0[np.min(a0[:,:,0],axis=1)>11.19999]@np.array([-E[1],E[0],E[2]])+hx
assert np.allclose(bounds(body_A)[:,1],[43.2,67.0])
assert np.allclose(bounds(fl)[:,1],[43.2,44.0])
assert np.allclose(bounds(evhub+m0)[:,1],[64.,76.4])
assert np.allclose(bounds(gear+gx)[:,1],[44.,52.])
O={k:x['mesh'] for k,x in P.items() if k not in ('layer-pinion','layer-motor','layer-turntable-ring')}
def pose(q):
 q=float(q);r=yrot(9.-3.*q)
 return {'motor_hub':evhub@r.T+m0,'motor_shell':evbody,
   'pinion_32269':gear@r.T+gx,'rotating_ring_18938':oldring@yrot(q).T+rv,
   'shaft_24316':(body_A-hx)@r.T+hx,'head_only_24316':(fl-hx)@r.T+hx}
G=pose(0.)
# True lower stop is a separate fixed component. Its lower back face must
# actually return load into the old right wrist; do not credit a round pin
# in axial tension or leave a hanging CAD beam as a successful stopper.
leaf=make('11478.dat','stop')*.4@A@np.array([E[2],E[1],-E[0]])+[16.,40.,-40.]
bracket=make('32140.dat','stop')*.4@A@np.array([-E[2],-E[1],-E[0]])+[24.,34.,-40.]
# Existing right upper guide: axis is Y, Z-40 and -48 real ports.
lg=P['z-guide1--1']['mesh']
assert np.allclose(bounds(leaf)[:,1],[38.,42.])
assert np.allclose(bounds(bracket)[:,1],[30.,38.])
assert np.allclose(P['z-guide1--1']['center_mm'],[48.,48.,-48.])
assert np.allclose(bounds(lg)[:,1],[44.,52.])
def y_ray(h,x,z):
 return Rays({'p':{'mesh':h}}).hit([x,23.,z],[x,56.,z])
true={}
for z in (-40.,-48.):
 r0=y_ray(lg,48.,z);r1=y_ray(bracket,48.,z)
 rem=y_ray(lg,51.4,z);ram=y_ray(bracket,51.4,z)
 true[str(z)]={'guide_port_center_clear':r0 is None,'bracket_port_center_clear':r1 is None,
   'guide_material_edge_ray':rem,'bracket_material_edge_ray':ram}
 assert not r0 and not r1 and rem and ram,(z,r0,r1,rem,ram)
# No fastener is declared to give axial support; true bearing face load must
# cross the 6mm datum gap, and actual old wrist geometry is retained.
colliders={**O,**{k:v for k,v in G.items() if not k.startswith(('head','shaft'))}}
def exact(g,allg):return {k:v for k,h in allg.items() if (v:=c(g,h)) is not None}
best={}
for n,g in [('11478_lower_head_shoulder',leaf),('32140_case_return_adaptor',bracket)]:
 slide={}
 for t in np.arange(-24.,.001,.125):
  z=exact(g+[0,float(t),0],colliders)
  if z:slide={'rise_Y_mm':float(t),'strict':z};break
 best[n]={'complete_closed_native_contacts':exact(g,colliders),
          'strict_first_lower_vertical_approach_leaving_old_parts_in_place':slide}
lo={}
for z in np.arange(0.,3.001,.025):
 w=c(G['head_only_24316']+[0,-float(z),0],leaf)
 if w:lo={'Y_shift':round(float(-z),8),'strict':w};break
hi={}
for z in np.arange(0.,3.001,.025):
 w=c(G['head_only_24316']+[0,float(z),0],G['pinion_32269'])
 if w:hi={'Y_shift':round(float(z),8),'strict':w};break
bodyrows={}
for q in [0.,-30.,30.,-90.,90.]:
 s=pose(q)
 bodyrows[str(q)]={'shaft_pinion_mate_not_physics':c(s['shaft_24316'],s['pinion_32269']),
 'shaft_motor_hub':c(s['shaft_24316'],s['motor_hub']),'shaft_fixed_motor_body':c(s['shaft_24316'],s['motor_shell']),
 'to_real_18938':c(s['pinion_32269'],s['rotating_ring_18938'])}
# Original 320/4519 split orthogonal restraints not assumed. Current short
# shaft puts 2.2mm of constant flank before the 0.8mm bevel, not a torque fit.
r={'physicalAcceptance':False,'zero_rotation_executed':True,'central_four_caps_unchanged_upper_Y_mm':cap,
  'gearbox_has_no_48mm_axe_or_rack_dependency':True,'old204_sha256':sha204,'pinned_repo_files':files,
  'short_tip_Y_67_with_actual_blind_bottom_Y72p8_nominal_axial_separation_mm':5.8,
  'hub_full_projected_length_before_capture_mm':3.0,'hub_shaft_prismatic_overlap_before_capture_mm':2.2,
  'shaft_Y_bounds':pt(bounds(G['shaft_24316'])[:,1]),'original_Y64_front_output':True,
  'fixed_Y_nominal_shaft_mesh_matings':bodyrows,
  'actual_dependent_hard_shoulders_fixed_assumption':{'minus_Y_nominal_11478':lo,'plus_Y_from_head_to_32269':hi},
  'nominal_projected_overlap_after_isolated_stop_mm':1.8,'nominal_prismatic_overlap_after_isolated_stop_mm':1.0,
  'two_true_case_ports_a_pair_is_not_attachment':true,
  'space_gap_actual_z_guide_underface_vs_proposed_adaptor_top_mm':6.,
  'existing_static_parts_and_32140_path_strict':best,'two_independent_case_W_or_X_anti_pull_attachments_verified':False,
  'own_motor_palm_reaction_and_two_lower_layer_hold_are_separate_unverified_by_this_leaf':True}
assert not r['physicalAcceptance']
assert all(row['shaft_motor_hub'] is None and row['shaft_fixed_motor_body'] is None for row in bodyrows.values())
assert lo['Y_shift']==-1.225 and hi['Y_shift']==.025 and len(true)==2
assert np.allclose(best['32140_case_return_adaptor']['complete_closed_native_contacts']['wrist-column48--48'],[49.3777,30.8542,-44.674])
assert not best['11478_lower_head_shoulder']['complete_closed_native_contacts']
print(json.dumps(r,indent=2,sort_keys=True,default=lambda o:o.item()))
