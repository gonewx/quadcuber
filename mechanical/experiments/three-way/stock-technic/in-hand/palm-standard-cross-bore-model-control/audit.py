#!/usr/bin/env python3
"""Cross-profile control: separate nominal faceting from actual stock web interference."""
import functools,hashlib,json,math,pathlib,runpy,sys,zipfile
import numpy as np
p=pathlib.Path(sys.argv[1]);b='mechanical/experiments/three-way/stock-technic/'
lib=b+'four-arm/axial/ldraw/'
files={'generated/mechanical/models/FB0-held.mpd':'ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e',
 b+'turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb'}
for f,v in files.items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==v,f
N=runpy.run_path(str(p/list(files)[1]))
nm=lambda s:s.strip().replace('\\','/').lower()
tab={};k=None
for l in (p/next(iter(files))).read_text().splitlines():
 if l.startswith('0 FILE '):k=nm(l[7:]);tab[k]=[]
 elif l.startswith('0 NOFILE'):k=None
 elif k:tab[k].append(l)
raw={'base':tab}
@functools.lru_cache(None)
def mesh(name,db):
 out=[]
 for l in raw[db][name]:
  a=l.split()
  if not a:continue
  if a[0]=='1':
   V=np.array(a[5:14],float).reshape(3,3)
   out.extend(mesh(nm(' '.join(a[14:])),db)@V.T+np.array(a[2:5],float))
  elif a[0] in ('3','4'):
   v=np.array(a[2:],float).reshape(-1,3)
   out.append(v[[0,1,2]])
   if a[0]=='4':out.append(v[[0,2,3]])
 return np.array(out).reshape(-1,3,3)
def part(k,src='base'):return mesh(k+'.dat',src)*[.4,-.4,-.4]
E=np.eye(3);fmt=lambda g:np.asarray(g).round(8).tolist()
def bounds(g):return np.array(N['bounds'](g))
def cr(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-9 else None
def Q(a):
 x=math.radians(a);c,s=math.cos(x),math.sin(x)
 return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
document_names=('mechanical/assembly/core_assembly_steps.py','docs/single_arm.md','docs/single_arm-results.md')
doc_hash=('8dd32d429ab11895cfcb9c48c8a1da38f00f9013c2f17e31b1a527af1694fdf5',
 '3d34010baa7ed62719f796b8ed38bd5b591b0f54e660861b9fa9e6d9ccbfb06d',
 'a83be716ef589c00bf004411ea58bff1ee27814fe4a695382c96e3a39295ce1a')
for f,digest in zip(document_names,doc_hash):
 assert hashlib.sha256((p/f).read_bytes()).hexdigest()==digest
 files[f]=digest
design=(p/document_names[0]).read_text()
guide=(p/document_names[1]).read_text()
historical=(p/document_names[2]).read_text()
assert '32524七孔连杆的前端第1孔从+Z沿−Z套住三号轴' in design
assert '4519三号轴从+Z沿−Z穿过下方十字孔' in design
assert '连杆圆孔仍能自由转动' in guide
assert '中马达装机' in historical and '未安装机械臂的空载' in historical
assert tab['4519.dat'][0]=='0 Technic Axle  3'
assert tab['44294.dat'][0]=='0 Technic Axle  7'
for k in ('4519','44294'):
 s=next(l for l in tab[k+'.dat'] if l.startswith('1 16 '))
 assert s.split()[-1]=='axle.dat'
R=np.array([E[2],E[1],-E[0]])
L=np.array([E[0],-E[2],E[1]])
A3=part('4519')@R
A7=part('44294')@R
G32524=part('32524')@L+[0.,24.,0.]
G62462=part('62462')@R
G43857=part('43857')@L+[0.,4.,0.]
assert fmt(bounds(A3)[:,2])==[-12.,12.]
assert fmt(bounds(A7)[:,2])==[-28.,28.]
assert all(abs(float(np.linalg.norm(A[...,:2],axis=-1).max())-2.4)<1.e-8 for A in (A3,A7))
def section(g,w):
 out=[]
 for t in g:
  if not float(t[:,2].min())<w<float(t[:,2].max()):continue
  ends=[]
  for k in range(3):
   a,b=t[k],t[(k+1)%3]
   if (a[2]-w)*(b[2]-w)<0:
    ends.append((a+(w-a[2])/(b[2]-a[2])*(b-a))[:2])
  if len(ends)==2:out.append(ends)
 return np.asarray(out)
def ray(g,w,deg):
 seg=section(g,w);a=seg[:,0];d=seg[:,1]-a
 v=np.array([math.cos(math.radians(deg)),math.sin(math.radians(deg))])
 cross=lambda u,z:u[...,0]*z[...,1]-u[...,1]*z[...,0]
 D=cross(v,d);ok=abs(D)>1.e-10
 u=np.divide(cross(a,d),D,out=np.zeros_like(D),where=ok)
 s=np.divide(cross(a,v),D,out=np.zeros_like(D),where=ok)
 ok=ok&(u>1.e-9)&(s>=-1.e-9)&(s<=1+1.e-9)
 return float(u[ok].min()) if ok.any() else None
def zray(g,u,v):
 a=g[:,:,:2];x=a[:,1]-a[:,0];y=a[:,2]-a[:,0];z=np.array([u,v])-a[:,0]
 cc=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
 d=cc(x,y);ok=abs(d)>1.e-9;i=np.divide(cc(z,y),d,out=np.zeros_like(d),where=ok);j=np.divide(cc(x,z),d,out=np.zeros_like(d),where=ok)
 w=g[:,0,2]+i*(g[:,1,2]-g[:,0,2])+j*(g[:,2,2]-g[:,0,2])
 t=ok&(i>=-1.e-8)&(j>=-1.e-8)&(i+j<=1+1.e-8)
 return sorted(set(np.round(w[t],8).tolist()))
assert zray(G32524,0.,0.)==[]
assert zray(G32524,0.,8.)==[]
assert zray(G32524,0.,4.)==[-.8,.8]
sp={}
G={'v4_4519_to_32524_round_first_bore':(A3,G32524,1.7),
 'current_44294_to_43857_round_end_bore':(A7,G43857,1.7),
 'current_44294_to_62462_tube':(A7,G62462,4.1)}
for name,(ax,port,w) in G.items():
 z={}
 ang={}
 for i in (0.,1.171875,5.,11.25,22.5,45.,90.,111.328125,180.):
  x,y=ray(ax,w,i),ray(port,w,i)
  assert x is not None and y is not None
  z[str(i)]={'axle_r_mm':round(x,8),'bore_first_material_r_mm':round(y,8),'same_ray_signed_gap_mm':round(y-x,8)}
  ang[str(i)]={'CW':cr(ax@Q(-i),port),'CCW':cr(ax@Q(i),port)}
 sp[name]={'section_W_mm':w,'radial_tables_axle_neutral':z,'both_signed_rotational_witnesses':ang}
# Exactly where the cross-tip rotates into the midpoint between one
# pair of native round-bore facets.
for name,(ax,port,w) in G.items():
 u=ray(ax@Q(11.25),w,11.25);v=ray(port,w,11.25)
 sp[name]['specific_same_ray_at_rotated_11p25deg']={'tip_r_mm':round(u,8),'bore_r_mm':round(v,8),'signed_gap_mm':round(v-u,8)}
hard=cr(A3+[0.,4.,0.],G32524)
assert hard
print(json.dumps({'status':'MODEL_CONTACT_CLASSIFIED_NO_LOADED_FIT_PASS',
 'source_hashes':files,'old_v4_documented_joint':'#90 genuine 4519, #96 32524 round hole no.1, with 32123a half-bushes; round rotation described in historical v4 docs',
 'old_v4_physical_records_boundary':'Available measured open motor or installed older mid-motor movement does not explicitly tie a measured size and bearing load to this 4519/32524 pair. Exact pair under test not measured.',
 'comparison_native_4519_and_44294_share_exact_cross_primitives_in_same_mpd_with_length_change_only':True,
 'three_same_section_evidence_sources':sp,
 'hard_negative_same_control_stock_but_midway_between_true_v4_holes':{
  'known_open_true_bore_axis_Vs_mm':[0,8],'deliberate_wrong_midpoint_V_mm':4,
  'axial_CAD_face_hit_planes_mm':zray(G32524,0.,4.),
  'strict_native_cross_world_point_mm':hard,
  'true_ligament_on_axis_not_a_facet_baseline_artefact':True},
 'what_is_not_concluded':['No physical dimensions of the old pair are asserted','Small repeated native radius deficit is not measured manufacturing gap','Solid web obstruction is qualitatively different from facet-scale nominal fit','Need actual bore and shaft measured range or a geometrically separate real round-journal assembly, retaining the same pinned gear phase'],
 'four_posts_and_existing_actuators_unchanged':True,'housing_stop_missing_not_changed':True,
 'minimum_unpowered_existing_part_evidence_not_permission_to_test':{
  'exact_pair_identity_and_actual_both_hole_and_shaft_radial_extrema':True,
  'actual_bore_datum_axes_two_stations_relative_to_shaft_alignment':True,
  'signed_fit_clearance_from_measured_uncertainty_mm_formula':'min measured bore r - max measured cross r - max relative axis offset - expanded measurement uncertainty',
  'zero_contact_and_freedom_cannot_be_derived_from_purchased_nominal_parts':True,
  'independent_actual_axial_retention_and_unpowered_signed_rotation_still_required':True,
  'all_measurement_fields_empty':True},'hardware_started_or_remote_changed':False},sort_keys=True,indent=2))
