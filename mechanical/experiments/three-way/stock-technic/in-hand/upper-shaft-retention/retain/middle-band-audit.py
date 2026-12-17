#!/usr/bin/env python3
"""Static 56 mm middle-band capture: real OEM CAD; no physical force or operation."""
import argparse,hashlib,importlib.util,itertools,json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
from native_palm_geometry import SHA,REL,Rays,name,open_palm

SOURCE='generated/mechanical/models/FB0-held.mpd'
FBSHA='ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e'
EPS=1.e-6
LAYER=28/3
def rounded(a):return np.round(a,8).tolist()
def box(t):return np.array([t.min((0,1)),t.max((0,1))])
def make(t,p,i):
 return {'mesh':t,'bbox':box(t),'id':i,'part':p,'side':1 if t[:,:,0].mean()>=0 else -1}
def addpose(p,m,d):
 return p@np.asarray(m,float).T+np.asarray(d,float)
def rel(a,b):
 return np.max(np.maximum(a['bbox'][0]-b['bbox'][1],b['bbox'][0]-a['bbox'][1]))
def strict_rows(c,p,parts):
 out=[]
 for q in parts:
  if p['id']!=q['id'] and rel(p,q)<-EPS:
   w=c(p,q)
   if w:out.append(w)
 return out

def local_oem(palm,whole,keys):
 tables={}
 for fn in [whole,palm]:
  section=None
  for line in fn.read_text().splitlines():
   if line.startswith('0 FILE '):
    section=name(line[7:]);st=[];tables[section]=st
   elif line.startswith('0 NOFILE'):section=None
   elif section is not None:st.append(line.strip())
 @lru_cache(None)
 def ff(n):
  s=[]
  for line in tables[n]:
   a=line.split()
   if a and a[0]=='1':
    s.extend(addpose(ff(name(' '.join(a[14:]))),np.array(a[5:14],float).reshape(3,3),np.array(a[2:5],float)))
   if a and a[0] in ('3','4'):
    u=np.array(a[2:],float).reshape(-1,3)
    s.append(u[[0,1,2]])
    if a[0]=='4':s.append(u[[0,2,3]])
  return np.array(s).reshape(-1,3,3)
 # Work in millimetres; keep authored LDraw axis arrangement to pose below.
 return {k:.4*ff(k) for k in keys}

def move(p,d):
 return make(p['mesh']+np.asarray(d),p['part'],p['id'])

def section(pol,k,x,side):
 out=[]
 for a,b in zip(pol,pol[1:]+pol[:1]):
  u=side*(a[k]-x);v=side*(b[k]-x)
  if u>=-1.e-10:out.append(a)
  if (u>1.e-10 and v<-1.e-10) or (u<-1.e-10 and v>1.e-10):out.append(a+(b-a)*u/(u-v))
 return out
def cube_surface_hits(parts,angle,ylimits,dx=0,dz=0):
 # Only native surface points strictly inside an ideal slab are witnesses;
 # no point is interpreted as force or continuous clearance outside samples.
 a=math.radians(angle);c,s=math.cos(a),math.sin(a)
 inv=np.array([[c,0,-s],[0,1,0],[s,0,c]])
 bounds=([-28,ylimits[0],-28],[28,ylimits[1],28]);pad=1.e-5
 out=[]
 for p in parts:
  t=p['mesh']
  if t[:,:,1].max()<ylimits[0] or t[:,:,1].min()>ylimits[1]:continue
  q=(t-[dx,0,dz])@inv.T
  scan=np.flatnonzero(np.all(q.max(axis=1)>np.asarray(bounds[0])+pad,axis=1)&
                      np.all(q.min(axis=1)<np.asarray(bounds[1])-pad,axis=1))
  for k in scan:
   u=list(q[k])
   for axis in range(3):
    u=section(u,axis,bounds[0][axis]+pad,1)
    if not u:break
    u=section(u,axis,bounds[1][axis]-pad,-1)
    if not u:break
   if u:
    h=np.mean(u,axis=0);world=h@inv+[dx,0,dz];clear=min(np.min(h-bounds[0]),np.min(bounds[1]-h))
    assert clear>=pad-1.e-8
    out.append({'instance':p['id'],'part':p['part'],'point_mm':rounded(world),
        'point_cube_coordinates_mm':rounded(h),'min_inset_into_ideal_test_slab_mm':round(float(clear),8)})
    break
 return out

def face_points(t,axis,position):
 return t[np.all(abs(t[:,:,axis]-position)<1.e-7,axis=1)][:,:,[j for j in range(3) if j!=axis]]
def area(p):
 p=np.asarray(p)
 if len(p)<3:return 0.
 return .5*float(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))
def overlap(t,u):
 def cross(a,b):return float(a[0]*b[1]-a[1]*b[0])
 ans=0.0
 for a in t:
  for b0 in u:
   if np.any(a.max(axis=0)<b0.min(axis=0)-1.e-8) or np.any(b0.max(axis=0)<a.min(axis=0)-1.e-8):continue
   b=b0 if area(b0)>0 else b0[::-1]
   if abs(area(b))<1.e-10:continue
   v=list(a)
   for i in range(3):
    m,n=b[i],b[(i+1)%3];w=[];edge=n-m
    for a0,a1 in zip(v,v[1:]+v[:1]):
     d=cross(edge,a0-m);e=cross(edge,a1-m)
     if d>=-1.e-10:w.append(a0)
     if d*e < -1.e-20:w.append(a0+(a1-a0)*d/(d-e))
    v=w
    if not v:break
   ans+=abs(area(v))
 return round(ans,8)

def analyse(root):
 models=open_palm(root/REL)
 old={i:make(v['mesh'],v['part'],i) for i,v in models.items()}
 assert hashlib.sha256((root/SOURCE).read_bytes()).hexdigest()==FBSHA
 lib=local_oem(root/REL,root/SOURCE,['32123a.dat','32062.dat'])
 source=root/Path(REL).parent/'five-x-level-shoe-band-install-path.py'
 spec=importlib.util.spec_from_file_location('collider',source)
 cd=importlib.util.module_from_spec(spec);spec.loader.exec_module(cd)
 C=cd.B.a.g.collides
 tests={}
 def t(k,b):
  tests[k]=bool(b);assert b,k
 native_stops=[p for i,p in old.items() if 'v5-thin-captured-x-stop' in i]
 t('four allowed OEM 11478 with true axle holes at both ends',len(native_stops)==4 and all(p['part']=='11478.dat' for p in native_stops))
 t('all four inward 11478 faces sit at signed X 32, not cube X 28',
   all(np.isclose(min(abs(p['bbox'][:,0])),32.) for p in native_stops))
 fixedposts=[i for i in old if i.startswith('center-') and ('cap-' in i or ('rod-' in i and 'retainer' not in i))]
 t('four original caps and four original posts retained by identity',len(fixedposts)==8)
 # X-carried four matching study sites. Axle direction local +X rotated by
 # 180 about world Y for left; halfbush authored on local Z, rotate to X.
 new={};site_details=[]
 for sx in [-1,1]:
  arm='p' if sx==1 else 'n'
  for z in [-24,24]:
   side='1' if z*sx>0 else '-1'
   i=f'x-{arm}-v5-thin-captured-x-stop-{side}'
   oldstop=old[i]
   assert np.allclose(models[i]['center_mm'],[sx*34,0,z])
   route=[]
   ident=f'x{sx:+d}-z{z:+d}'
   M=[[0,0,sx],[0,-1,0],[sx,0,0]]
   R=np.diag([sx,1,sx])
   for n,part,x,A in [('shoe','32123a.dat',30,M),('outer','32123a.dat',38,M),('stud','32062.dat',36,R)]:
    j=ident+'-'+n;new[j]=make(addpose(lib[part],A,[sx*x,0,z]),part,j)
   inner=new[ident+'-shoe'];outer=new[ident+'-outer'];axle=new[ident+'-stud']
   a0=round(float(np.min(abs(inner['bbox'][:,0]))),8);b0=round(float(np.max(abs(axle['bbox'][:,0]))),8)
   t(ident+' actual face X28 and stock axle from X28 to X44',a0==28. and b0==44.)
   native_interfaces=[]
   def f(w,y,b,j=None):
    return {'axial_plane_x_mm':sx*y,'area_mm2':overlap(face_points(w['mesh'],0,sx*y),face_points(b['mesh'],0,sx*y)),
       'inside':w['id'],'outside':b['id'],'note':j}
   native_interfaces.append(f(inner,32,oldstop,'inner half-bush presses toward actual 11478 plate'))
   h=1 if z*sx>0 else -1
   for y in [-16,16]:
    q0=old[f'x-{arm}-native-cup-link-core-stop-38-{y}-{h}']
    q1=old[f'x-{arm}-native-cup-link-core-stop-42-{y}-{h}']
    native_interfaces.extend([f(oldstop,36,q0,'hard stack at keyed end'),f(q0,40,q1),f(q1,44,old[f'x-{arm}-cup-core'])])
   t(ident+' half-bush has nonzero real planar support back to 11478 and both end stacks',
     native_interfaces[0]['area_mm2']>1. and all(v['area_mm2']>0.1 for v in native_interfaces[1:]))
   j0=strict_rows(C,move(inner,[.01*sx,0,0]),[oldstop]);j1=strict_rows(C,move(inner,[-.01*sx,0,0]),[oldstop,axle])
   t(ident+' outward push meets real plate; inward tiny pull breaks plate face contact',len(j0)>0 and all(w['b'] != i for w in j1))
   neighbors=list(old.values())+[inner,outer,axle]
   crossings=[]
   for u in [inner,outer,axle]:crossings+=strict_rows(C,u,neighbors)
   # Inboard insertion before the collar is considered separately from
   # choosing whether the opposite shell can open. Old parts remain present
   # for every placement sampled. There is intentionally no release approval.
   tracks={}
   for label,deltas in [('inside',[-16,-8,-4,-2,0]),('outside',[16,8,4,2,0])]:
    tracks[label]=[]
    for dx in deltas:
     s0=strict_rows(C,move(axle,[sx*dx,0,0]),list(old.values()))
     tracks[label].append({'signed_axle_offset_mm':dx,'strict_crossings':s0})
   site_details.append({'site':ident,'stock_toe_xyz_mm':[sx*28.,0,z],
      'unchanged_old_stop':i,'zero_pose_stock_mesh_crossings':crossings,'unsigned_end_extent_mm':[28.,44.],
      'positive_compression_planes':native_interfaces,
      'pure_axial_hand_service_sample_stud_without_new_collars':tracks,
      'outward_0p01_geometric_probe':j0,'inward_0p01_pull_probe':j1,
      'independent_inboard_toe_pullout_barrier_found':False})
 toe=[p for j,p in new.items() if j.endswith('-shoe')]
 t('middle-only OEM toe parts end well inside Y band',
   all(p['bbox'][0,1]>=-3.600001 and p['bbox'][1,1]<=3.600001 for p in toe))
 scans={}
 for label, parts, yr in [('old_middle',list(old.values()),(-LAYER,LAYER)),
                            ('new_toes_middle',toe,(-LAYER,LAYER)),
                            ('old_upper',list(old.values()),(LAYER,28.)),
                            ('old_lower',list(old.values()),(-28.,-LAYER))]:
  angles=[0,.125,-.125,.25,-.25,.5,-.5,1,-1,2,-2,5,-5,10,-10,45,-45]
  scans[label]=[{'degrees':d,'native_surface_strictly_inside_ideal_layer':cube_surface_hits(parts,d,yr)} for d in angles]
 t('nominal old middle not geometrically caught by centric tilt of ±0.25 degrees',
   all(not r['native_surface_strictly_inside_ideal_layer'] for r in scans['old_middle'] if abs(r['degrees'])<=.25))
 t('both directions ±.125 show four toe arrangement blocks ideal middle yaw at opposite sites',
   all(len(r['native_surface_strictly_inside_ideal_layer'])==2 for r in scans['new_toes_middle'] if abs(r['degrees'])==.125))
 offsets=[]
 for x,z in itertools.product([-.5,0,.5],repeat=2):
  t0=cube_surface_hits(toe,0,(-LAYER,LAYER),x,z)
  offsets.append({'cube_xz_offset_mm':[x,z],'strict_intersections':t0})
 t('both nonzero cube X offset signs hit stock nominal toes without any yaw',
   all(len(x['strict_intersections'])==2 for x in offsets if x['cube_xz_offset_mm'][0]!=0.))
 t('symmetric rigid point-toes left fixed do not finish a permitted tolerance-resilient clamp',
   all(not x['strict_intersections'] for x in offsets if x['cube_xz_offset_mm'][0]==0.))
 # Match only native faces in exactly the side plane; moving structure at
 # lower Y is a real face but not an independent, fixed reference.
 same_plane={}
 for sx in [-1,1]:
  same_plane[str(sx)]=[{'id':i,'bbox_yz_mm':rounded(np.array([a.min((0,1)),a.max((0,1))]))}
                      for i,v in old.items() if len(a:=face_points(v['mesh'],0,sx*28))]
 t('no verified independent fixed side-plane datum in original model',
   all(all('-moving-' in q['id'] for q in S) for S in same_plane.values()))
 return {'status':'HOLD_NO_ACTUAL_CLAMP_OR_LAYER_OPERATION','source':{'palm_ref':REL,'palm_sha256':SHA,'stock_defs_ref':SOURCE,'stock_defs_sha256':FBSHA},
  'scope':'native static closed X-index only; whole 435 instance context left untouched, plus independent removable toe/stud hypotheses; ideal rigid full 56 mm cube split at Y=±28/3',
  'scene_coordinates':'RH Y-up in mm, X arm axis; positive Y upper layer',
  'restrained_target':'Y-middle slab in principle, opposed X normals make a ±Y moment with diagonally opposite toe sites; no friction is assumed for that geometric screen',
  'not_restrained_by_toes':'bottom D layer: existing four columns constrain gravity vertically only; they add no horizontal/yaw restraint in frictionless model',
  'old_x_lock_pin_geometry_named_but_not_physical_qualification':[i for i in old if i.endswith('locked-pin')],
  'fixed_original_post_parts':[{'id':i,'bounds_mm':rounded(old[i]['bbox'])} for i in fixedposts],
  'new_stock_nose_and_reaction':site_details,'middle_and_adjacent_slab_sampled_tests':scans,
  'nominal_fixed_toes_offset_falsifiers':offsets,
  'old_faces_exactly_in_x_28_or_x_minus_28_side_planes':same_plane,
  'upper_lower_geometric_y_nominal_margin_to_toe_only_mm':round(LAYER-3.6,8),
  'fixed_reference_scope':'original four coplanar 3713 top caps remain a top-view XZ registration check, not a side-plane shoe/contact measurement; fixed OEM reference on X=±28 unproven, so mark NA',
  'power_allowed':False,'stand_movement_mm':0,'complete_turns_committed':0,'actual_force_measured':False,'no_outside_support':True,
  'tests':tests}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('root',type=Path);a.add_argument('--output',type=Path,required=True);q=a.parse_args()
 r=analyse(q.root)
 q.output.write_text(json.dumps(r,indent=2)+'\n')
 print(len(r['tests']),'native/contact counterexample checks; qualification remains HOLD.')
 for k,p in r['middle_and_adjacent_slab_sampled_tests'].items():
  print(k,[(b['degrees'],len(b['native_surface_strictly_inside_ideal_layer'])) for b in p])
