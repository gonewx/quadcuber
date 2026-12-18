#!/usr/bin/env python3
"""Fixed U at one shorter motor datum, physical geometry and bounded reaction root screening."""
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
O2={**O,'U_input_32269':G['pinion_32269']}
# Exactly one changed motor mount datum. Old 204 positions and 24316 remain,
# no replacement bottom holder; endpoints are only virtual test inputs.
case_home={n:{k:v for k,h in O2.items() if (v:=c(g,h)) is not None}
           for n,g in [('housing',G['motor_shell']),('hub',G['motor_hub'])]}
qs=np.arange(-90.,90.001,15.)
samp={};bias={}
for q in qs:
 x=pose(q)
 fields={}
 for s in (-1.2,0.):
  z=x['shaft_24316']+[0,s,0]
  fields[str(s)]={'motor_hub':c(z,x['motor_hub']),'motor_body':c(z,x['motor_shell']),
                  'old_32269_key_nominal_strict':c(z,x['pinion_32269']),
                  'U_ring':c(z,x['rotating_ring_18938'])}
 samp[str(q)]={'two_virtual_shaft_limits':fields,
               'nominal_motor_shell_rotating_18938':c(x['motor_shell'],x['rotating_ring_18938']),
               'nominal_motor_hub_rotating_18938':c(x['motor_hub'],x['rotating_ring_18938'])}
 for s in (-.5,0.,.5):
  t={n:c(x[n]+[0,s,0],x['rotating_ring_18938']) for n in ('motor_hub','motor_shell')}
  if any(t.values()):bias.setdefault(str(s),{'q':float(q),'strict':t})
# Traced true native flat key faces in the prime fixed assembly. A plane
# section won't classify physical tolerance, material or actual contact force.
def section(g,y):
 f=[]
 for src,dst in ((0,1),(1,2),(2,0)):
  a=g[:,src];b=g[:,dst]
  d=(a[:,1]-y)*(b[:,1]-y)<0
  ix=np.where(d)[0];ptt=(y-a[ix,1])/(b[ix,1]-a[ix,1])
  f.extend((int(i),p[[0,2]]-np.array([0.,-40.])) for i,p in zip(ix,a[ix]+ptt[:,None]*(b[ix]-a[ix])))
 f.sort(key=lambda x:x[0])
 assert len(f)%2==0 and all(f[i][0]==f[i+1][0] for i in range(0,len(f),2))
 return np.array([x[1] for x in f]).reshape(-1,2,2)
def intercept(seg,d):
 a=seg[:,0];e=seg[:,1]-a
 cr=lambda x,y:x[...,0]*y[...,1]-x[...,1]*y[...,0]
 div=cr(d,e);on=abs(div)>1e-11
 rt=np.divide(cr(a,e),div,out=np.zeros_like(div),where=on)
 u=np.divide(cr(a,d),div,out=np.zeros_like(div),where=on)
 v=rt[on&(rt>1e-8)&(u>=-1e-8)&(u<1+1e-8)]
 return float(v.min()) if len(v) else None
profile={}
for t in [-1.2,0.]:
  slices={}
  for y0 in [44.137,45.137,46.137,48.137,50.137,51.137,51.837]:
   g1=section(G['shaft_24316']+[0,t,0],y0)
   g2=section(G['pinion_32269'],y0)
   rows=[]
   for a in np.arange(0.,360.,.25):
    d=np.array([math.cos(math.radians(a)),math.sin(math.radians(a))])
    d1,d2=intercept(g1,d),intercept(g2,d)
    if d1 is not None and d2 is not None:rows.append([round(d2-d1,8),float(a),round(d1,8),round(d2,8)])
   slices[str(y0)]={'count':len(rows),'min_and_max_radial_nominal_mm_angle_deg_and_two_radii':[min(rows),max(rows)]}
  profile[str(t)]=slices
# Non-rotating loads do not automatically leave via ring 18939. Check all
# surviving fixed 32278 wrist/guide true holes (the original provenance),
# not empty space or nominal co-moving ring axes. A same-axis direct joint
# is necessary, not sufficient, for transferring motor housing reaction.
checked={}
origins=[]
for k,v in P.items():
 if v['part']!='32278.dat' or not k.startswith(('x-guide','z-guide','wrist-')):
  continue
 n=A@v['raw_matrix']@A
 axial=n@E[1]
 for u in np.arange(-56.,56.001,8.):
  centre=v['center_mm']+n@np.array([0,0,float(u)])
  origins.append((k,centre,axial))
holes=[]
for row in table['ev3']['99535.dat']:
 a=row.split()
 if len(a)>14 and a[0]=='1' and a[-1]=='peghole.dat':
  firm=h0@np.array(a[2:5],float)*.4+m0
  direct=h0@np.array(a[5:14],float).reshape(3,3)[:,1]
  holes.append((firm,direct))
assert len(holes)==12 and len(origins)>100
rows=[]
for j,(h,v) in enumerate(holes):
 for k,o,w in origins:
  if abs(np.dot(v,w))>1.-1e-8:
   t=h-o;e=t-np.dot(t,v)*v
   rows.append([round(float(np.linalg.norm(e)),8),j,k,pt(h),pt(o),pt(v)])
rows.sort(key=lambda x:(x[0],x[1],x[2]))
near={}
for dn,j,k,h,o,v in rows:
 n=str(v)
 if n not in near:
  # Native centre-line proof over the actual source 32278 thickness.
  of=np.array(o);dr=np.array(v)
  ray=Rays({'old_fixed_guide_real':P[k]})
  rr=ray.hit(of-6*dr,of+6*dr)
  near[n]={'parallel_transverse_axis_separation_mm':dn,'case_origin_UVW':h,'case_axis':v,
           'old_fixed_original_id':k,'old_fixed_axis_center':o,'old_true_center_axis_unobstructed':rr is None}
far=next(r for r in rows if r[0]<1e-9)
# Slender sight line is not a shaft or a load path. Use currently retained
# stock parts only, and do not use the opposite pinned hole as obstruction.
diry=np.array([0.,1.,0.])
O_liner={k:v for k,v in P.items() if k not in ('layer-motor',far[2])}
rays=Rays(O_liner)
held20={**{k:v for k,v in O_liner.items() if k!='layer-pinion'},'new_20T_32269':{'mesh':G['pinion_32269']}}
ray20=Rays(held20)
trace={};trace20={}
for dx,dz in [(0.,0.),(1.,0.),(-1.,0.),(0.,1.),(0.,-1.)]:
 a=np.array(far[3])+[dx,-.1,dz]
 b=np.array(far[4])+[dx,4.1,dz]
 trace[str((dx,dz))]=rays.hit(a,b)
 trace20[str((dx,dz))]=ray20.hit(a,b)
second=next(r for r in rows if r[0]>1e-9)
R={'physicalAcceptance':False,'four_caps_unchanged':cap,'old_204_sha256':sha204,'only_case_height_changed_Y_mm':[64.,60.],
   'static_fixed_U_station_not_regrip':True,'same_short_donor_24316_preserved':True,'pinned_inputs':files,
   'actual_hub_blind_bottom_Y_from_original_72p8_minus_4':68.8,'shaft_two_virtual_stop_positions':[-1.2,0.],
   'prismatic_projection_at_both_endpoints_mm':{'minus_1p2':5.,'zero':6.2},
   'total_projection_at_both_endpoints_mm':{'minus_1p2':5.8,'zero':7.0},
   'shaft_tip_to_bottom_both_endpoints_mm':{'minus_1p2':3.,'zero':1.8},
   'same_old_pinion_true_radial_gap_to_24316_model_at_limits':profile,
   'known_stationary_case_housing_hub_first_strict_at_home':case_home,
   'rotating_old_18938_centered_motor_and_shaft_13_samples':samp,
   'first_nominal_or_signed_relative_height_bias_intersections_old_18938':bias,
   'same_case_mouths_12_original_true_mount_features_axes':[{'origin':pt(h),'axis':pt(v)} for h,v in holes],
   'old_stationary_32278_ports_enumerated':len(origins),'nearest_native_parallel_real_frame_features':near,
   'coaxial_direct_fixed_frame_interfaces_in_scope':sum(row[0]<=1e-8 for row in rows),
   'one_parallel_far_native_axis_is_not_reaction_reach':{'fixed_case_to_frame_mouth_gap_necessary_mm':152.,
      'low_probe_full_old_204_hardware_ray_along_that_far_axis':trace,
      'same_axis_after_installing_candidate_20T':trace20,
      'next_best_distinct_parallel_transverse_mouth':second},
   'signed_loaded_reaction_to_static_palm_and_full_axial_retention_verified':False,'hardware_actions':0}
assert not R['physicalAcceptance'] and R['coaxial_direct_fixed_frame_interfaces_in_scope']==1
assert len(origins)==300 and not any(case_home.values()) and not bias
assert all(all(x['motor_hub'] is None and x['motor_body'] is None for x in v['two_virtual_shaft_limits'].values()) for v in samp.values())
assert all(data['50.137']['min_and_max_radial_nominal_mm_angle_deg_and_two_radii'][0][0]==-0.00022234 for data in profile.values())
print(json.dumps(R,indent=2,sort_keys=True,default=lambda x:x.item()))
