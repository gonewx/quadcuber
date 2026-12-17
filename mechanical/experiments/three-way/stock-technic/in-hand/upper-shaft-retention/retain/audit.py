#!/usr/bin/env python3
from pathlib import Path
from native_palm_geometry import open_palm, Rays, REL, SHA
import numpy as np,json,sys,subprocess,hashlib,importlib.util,os
W=Path(__file__).resolve().parent; B=Path(sys.argv[1])
S='mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py'
strict_sha='85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb'
assert hashlib.sha256((B/S).read_bytes()).hexdigest()==strict_sha
def load(k,p):
 s=importlib.util.spec_from_file_location(k,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
N=load('palm_cross',B/S)
M=load('palm_section',W/'middle-band-audit.py')
mpd='c3d1361da182a6b67051773318b797b2f9d5db5cd9a172f07cb2ae53fdaa2d48'
palm=open_palm(Path(os.environ['PALM_LOCATOR_MPD']),sha=mpd,scene='05_both_centred_tangent_not_held.ldr',count=216)
reg=json.loads(subprocess.check_output(['node',str(W/'read-lift-sources.cjs'),str(B)]))
static={r['id'] for r in reg['members'] if not r['jointsInnerFirst']}&palm.keys()
up={r['id'] for r in reg['members'] if 'upper-slide' in r['jointsInnerFirst']}&palm.keys()
low={r['id'] for r in reg['members'] if 'lower-slide' in r['jointsInnerFirst']}&palm.keys()
s435=open_palm(B/REL)
source='x-p-fixed-lock-cheek--32'
mesh=s435[source];assert mesh['part']=='32316.dat'
A=np.diag([1,-1,-1]);R=np.array([[0,1,0],[0,0,1],[1,0,0]])
assert np.linalg.det(R)==1
raw=((mesh['mesh']-mesh['center_mm'])@(A@mesh['raw_matrix']@A))@R.T
panels={s:raw+[32*s,12,-16] for s in [-1,1]}
palm_meshes={i:n['mesh']+[0,64 if i in up else -64 if i in low else 0,0] for i,n in palm.items()}
parts={k:palm[k]['part'] for k in palm}
bound=lambda g:np.array(N.bounds(g))
caps={i:round(float(g[:,:,1].max()),8) for i,g in palm_meshes.items() if i.startswith('center-cap-')}
assert len(caps)==4 and set(caps.values())=={-28.}
def obstruction(g,Q,QB):
 lo,hi=bound(g);h=[]
 for k,(a,b) in QB.items():
  if np.any(np.maximum(a-hi,lo-b)>1.e-8):continue
  if sample:=N.crossing(g,Q[k]):h.append({'other':k,'part':parts.get(k,'32316.dat'),'world_mm':sample})
 return h
paths={}; radii={}
for s,g in panels.items():
 Q=palm_meshes|{'other_complete_cheek':panels[-s]};Qb={k:bound(v) for k,v in Q.items()}
 assert not obstruction(g,Q,Qb)
 def walk(axis,v):
  results=[]
  for t in v:
   h=obstruction(g+t*axis,Q,Qb)
   if h:results.append({'offset_mm':float(t),'strict':h})
  return {'samples':len(v),'first':results[0] if results else None,'last':results[-1] if results else None,'total_hit_samples':len(results)}
 lat=walk(np.array([s,0,0]),np.arange(32,-.1,-.5))
 near=walk(np.array([s,0,0]),np.arange(10,-.1,-.5))
 vert=walk(np.array([0,1,0]),np.arange(80,-.1,-.5))
 assert not near['total_hit_samples']
 assert lat['first']['offset_mm']==32 and lat['last']['offset_mm']==20.5
 assert lat['first']['strict'][0]['other'].endswith('-shell-rim0-h1')
 assert vert['first']['offset_mm']==80
 assert any(h['part']=='40490.dat' and 'layer-shell' in h['other'] for h in vert['first']['strict'])
 # A second approach was checked at X42 first, with the other side held stationary.
 g0=g;g=g+[10*s,0,0]
 outervert=walk(np.array([0,1,0]),np.arange(80,-.1,-.5))
 g=g0
 if s==1:
  assert outervert['first']['offset_mm']==59.5 and outervert['first']['strict'][0]['other']=='z-guide1--1'
 paths[str(s)]={'outer_X_entry':lat,'near_X_only':near,'direct_top_X32':vert,'outer_top_X42':outervert}
 part={str(s):{'mesh':g}}
 C=Rays(part)
 rr=[]
 for y in [4,12,20]:
  end0=[38*s,y,-16];end1=[26*s,y,-16]
  assert not C.hit(end0,end1)
  edge=C.hit([38*s,y,-12.6],[26*s,y,-12.6])
  assert edge
  w=f'wrist-column{s*48}--48'
  assert w in static
  W2=Rays({w:palm[w]})
  x=s*48
  assert not W2.hit([x,y,-54],[x,y,-42])
  edge2=W2.hit([x+3.4,y,-54],[x+3.4,y,-42])
  assert edge2
  rr.append({'cheek_x_bore_origin':[32*s,y,-16],'rim_world':edge,
             'fixed_wrist_z_bore_origin':[x,y,-48],'fixed_wrist_real_rim_world':edge2,'fixed_wrist':w,
             'same_y_infinite_axis_minimum_distance_mm':0.})
 radii[str(s)]=rr
assert all(np.allclose(bound(g)[:,1],[-7.6,31.6]) for g in panels.values())
series={}
virtual=[(0,0),(0,.25),(0,-.25),(.125,0),(-.125,0),(45,0),(-45,0),(90,0)]
for label,y0,y1 in [('D',-28,-28/3),('E',-28/3,28/3),('U',28/3,28)]:
 series[label]=[]
 for a,x in virtual:
  hits=M.cube_surface_hits([M.make(g,'32316.dat',f'narrow-{s:+d}') for s,g in panels.items()],a,(y0,y1),x,0)
  if label=='D' or (a==x==0):assert not hits
  if label!='D' and abs(a)==.125:
   assert len(hits)==1 and hits[0]['instance']==f'narrow-{(-1 if a>0 else 1):+d}'
  if label!='D' and x:assert len(hits)==1
  series[label].append({'virtual_Y_yaw_deg':a,'X_bias_mm':x,'strict':hits})
result={'status':'HOLD_UNANCHORED_NARROW_CHEEKS_FULL_NATIVE_ENTRY_REJECTED',
 'source':{'baseline_commit':'c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f','original_MPD_sha256':mpd,
           'strict_native_source_sha256':strict_sha,'native_32316_donor_sha256':SHA,'native_32316_donor_id':source},
 'axes':'RH in mm, +Y up; negative-Z same half for both candidate cheeks',
 'stand_caps_upper_Y_mm':caps,'sleeve_offsets_assumed_for_screen_only_mm':{'upper':64,'lower':-64},
 'cheeks_bounds_mm':{str(s):bound(g).round(8).tolist() for s,g in panels.items()},
 'D_separation_axial_mm':round(28/3-7.6,8),'native_assembly_sampled_with_other_cheek_already_present':paths,
 'native_clear_bore_ray_and_edge_rim_control':radii,
 'layer_penetration_as_pure_geometric_stop_unanchored':series,
 'signed_geometric_moment_if_fixed_only':{'positive_Y_yaw':'left cheek inward +X at z<0 produces negative moment',
 'negative_Y_yaw':'right cheek inward -X at z<0 produces positive moment'},
 'self_centering':False,'fixed_reaction_path_to_palm_proven':False,'positive_Z_old_nose_independent_anti_open_verified':False,
 'continuous_assembly_clearance_or_measured_load':False,'layer_commits':0}
print(json.dumps(result,ensure_ascii=False,indent=2))
