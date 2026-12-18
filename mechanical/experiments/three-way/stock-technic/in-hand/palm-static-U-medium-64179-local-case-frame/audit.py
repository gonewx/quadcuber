#!/usr/bin/env python3
"""One near-stock closed frame replacing the missing Y60 servo case reaction arm."""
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
m0=np.array([0.,60.,-40.]);hx=np.array([0.,55.2,-40.])
evbody=make('99535c01.dat','ev3')*.4@h0.T+m0
evhub=make('99543.dat','ev3')*.4@h0.T
a0=make('24316.dat','short')*.4@A
assert any('1 16 -27.5 0 0 0 55.5 0 1 0 0 0 0 1 axlehol8.dat' in x for x in table['short']['24316.dat'])
body_A=a0@np.array([-E[1],E[0],E[2]])+hx
fl=a0[np.min(a0[:,:,0],axis=1)>11.19999]@np.array([-E[1],E[0],E[2]])+hx
assert np.allclose(bounds(body_A)[:,1],[43.2,67.0])
assert np.allclose(bounds(fl)[:,1],[43.2,44.0])
assert np.allclose(bounds(evhub+m0)[:,1],[60.,72.4])
assert np.allclose(bounds(gear+gx)[:,1],[44.,52.])
O={k:x['mesh'] for k,x in P.items() if k not in ('layer-pinion','layer-motor','layer-turntable-ring')}
def pose(q):
 q=float(q);r=yrot(9.-3.*q)
 return {'motor_hub':evhub@r.T+m0,'motor_shell':evbody,
   'pinion_32269':gear@r.T+gx,'rotating_ring_18938':oldring@yrot(q).T+rv,
   'shaft_24316':(body_A-hx)@r.T+hx,'head_only_24316':(fl-hx)@r.T+hx}
G=pose(0.)
# Long axis X. This is one OEM 7x5 mono-loop, intended to cover two
# non-collinear origins on the actual medium casing and two old fixed holes.
# Never credit 18939 or the old 156 mm non-local coax line as stator support.
F=make('64179.dat','stop')*.4@A@np.array([E[2],-E[1],E[0]])+[24.,56.,-40.]
assert np.allclose(bounds(F),[[-4.,52.,-60.],[52.,60.,-20.]])
finger=make('2780.dat','stop')*.4@A@np.array([E[1],-E[0],E[2]])
assert np.allclose(bounds(finger)[:,1],[-8.,8.])
want={}
for y,x,cls in [(52.,48.,'old_guide'),(60.,0.,'motor_case')]:
 for z in (-32.,-48.):
  want[(x,z)]={'overlap_plane_Y':y,'role':cls,'pin':finger+[x,y,z]}
assert P['z-guide1--1']['part']=='32278.dat'
lg=P['z-guide1--1']['mesh']
# Five centre/rim traces + eight radius rays per requested vertical
# aperture; a ray missing a surface is not a proof of a load-bearing bore.
og=Rays({'true_64179_mono_frame':{'mesh':F}})
rg=Rays({'root_guide32278':{'mesh':lg}})
geom={}
for (x,z),v in want.items():
 out={}
 for dx,dz in [(0.,0.),(1.,0.),(-1.,0.),(0.,1.),(0.,-1.),
                 (2.4,0.),(-2.4,0.),(0.,2.4),(0.,-2.4),
                 (3.4,0.),(-3.4,0.),(0.,3.4),(0.,-3.4)]:
  a=[x+dx,51.,z+dz];b=[x+dx,61.,z+dz]
  out[str((dx,dz))]=og.hit(a,b)
 extra=None if v['role']=='motor_case' else rg.hit([x,43.,z],[x,53.,z])
 geom[str(x)+'/'+str(z)]={'role':v['role'],'native_frame_aperture_Y_rays':out,
     'old_guide_original_center_ray':extra,
     'same_64179_x_direction_ray_in_contrast':og.hit([x-5,56.,z],[x+5,56.,z]),
     'pin_into_frame':c(v['pin'],F),
     'pin_to_actual_case_or_fixed_guide_joint_own_native_mating':c(v['pin'],G['motor_shell'] if x==0 else lg)}
# Static assembly cannot be called possible from a CAD set-down when
# cell rails intrude the original ring or the motor output.
hits={'q0_frame_vs_all_old_static_other_than_standalone_motor_rotation':{k:x for k,v in O.items() if (x:=c(F,v)) is not None}}
sweep={}
for q in np.arange(-90.,90.001,15.):
 Z=pose(q)
 bad={n:v for n,g in Z.items() if not n.startswith('head') and (v:=c(F,g))}
 if bad:sweep[str(q)]=bad
routes={}
for sg in (-1.,1.):
 allobs=O|{k:v for k,v in G.items() if k in ('motor_shell','motor_hub','pinion_32269','rotating_ring_18938','shaft_24316')}
 for d0 in np.arange(24.,-.001,-.125):
  p0=F+[0,sg*float(d0),0.]
  w={k:b for k,g in allobs.items() if (b:=c(p0,g)) is not None}
  if w:routes[str(sg)]={'offset_Y_mm':sg*float(d0),'actual_old_or_motor_solid':w};break
R={'physicalAcceptance':False,'new_candidate_BOM':{'64179':1,'2780':4},
 'fixed_motor_99455_origin_Y60_unchanged':True,'legacy_204_sha':sha204,'original_four_cols':cap,'pinned_repo_files':files,
 'true_motor_mouths_used':[[0.,60.,-32.],[0.,60.,-48.]],'real_old_static_guide_holes_asked':[[48.,52.,-32.],[48.,52.,-48.]],
 'all_four_same_axis_alignment_through_the_actual_64179_necessary_for_this_two_branch_support':geom,
 'in_plane_yaw_requires_positive_real_pins_both_distinct_z_and_two_real_backing_mounts_not_external':True,
 'existing_geometry_strict_at_home':hits,'old_rotating_group_supplied_at_13_fixed_U_angles_and_housing_engagement':sweep,
 'from_above_and_below_while_old_assembly_remains_full_first_strict':routes,
 'no_aux_external_stand_vise_or_table_claim':True,'actual_static_palm_reaction_oem_mount_assembled':False}
assert not R['physicalAcceptance']
assert all(x['native_frame_aperture_Y_rays']['(0.0, 0.0)']['point_mm'][1]==52.4 and x['pin_into_frame'] is not None for x in geom.values())
assert np.allclose(sweep['0.0']['shaft_24316'],[-0.5684,59.6,-38.4748])
assert 'motor_shell' in routes['1.0']['actual_old_or_motor_solid'] and 'layer-inner-paddle' in routes['-1.0']['actual_old_or_motor_solid']
print(json.dumps(R,indent=2,sort_keys=True,default=lambda x:x.item()))
