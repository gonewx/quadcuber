#!/usr/bin/env python3
"""Unchanged gearbox signed wheel shaft; one alternate OEM tube only."""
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
for k,title in {'44294':'0 Technic Axle  7','62462':'0 Technic Pin Joiner Round with Slot','43857':'0 Technic Beam  2'}.items():
 assert tab[k+'.dat'][0]==title
R=np.array([E[2],E[1],-E[0]])
new=part('62462')@R
raw_shaft=part('44294')@R
A=np.array([0.,16.,16.])
assert fmt(bounds(raw_shaft+A)[:,2])==[-12.,44.]
# The longer OEM joiner is withdrawn +/-4 mm from the old bearing
# planes to avoid putting either body into the previously qualified
# W0..8 follower or W20..28 rack band. Gear centers/clock never move.
J={'rear_62462':new+[0.,16.,-8.],'front_62462':new+[0.,16.,40.]}
B={k:fmt(bounds(g)[:,2]) for k,g in J.items()}
assert B=={'rear_62462':[-16.,0.],'front_62462':[32.,48.]}
V={k:[max(s[0],-12.),min(s[1],44.)] for k,s in B.items()}
assert all(v[1]-v[0]==12. for v in V.values())
# Deterministic actual triangle-plane transverse sections; signed
# azimuth ray uses near section only, not a guessed circular radius.
def section(g,z):
 out=[]
 for t in g:
  if not t[:,2].min()<z<t[:,2].max():continue
  ends=[]
  for k in range(3):
   a,b=t[k],t[(k+1)%3]
   if (a[2]-z)*(b[2]-z)<0:
    ends.append((a+(z-a[2])/(b[2]-a[2])*(b-a))[:2])
  if len(ends)==2:out.append(ends)
 return np.asarray(out)
def ray(g,z,deg):
 seg=section(g,z);a=seg[:,0];d=seg[:,1]-a
 x=math.radians(deg);v=np.array([math.cos(x),math.sin(x)])
 cross=lambda p,q:p[...,0]*q[...,1]-p[...,1]*q[...,0]
 det=cross(v,d);ok=abs(det)>1.e-10
 t=np.divide(cross(a,d),det,out=np.zeros_like(det),where=ok)
 s=np.divide(cross(a,v),det,out=np.zeros_like(det),where=ok)
 ok=ok&(t>0)&(s>=-1.e-9)&(s<=1+1.e-9)
 return float(t[ok].min()) if ok.any() else None
zrad={}
for w in (-6.1,-4.1,-2.1,2.1,4.1,6.1):
 zrad[str(w)]={}
 for a in (0.,11.25,22.5,45.,90.,112.5,180.,270.):
  q=ray(new,w,a);zrad[str(w)][str(a)]=round(q,8) if q is not None else q
rr=float(np.linalg.norm(raw_shaft[...,:2],axis=-1).max())
assert abs(rr-2.4)<1.e-8
can_straight_remove_or_install_only={}
for d in np.arange(52.,-.001,-.125):
 shaft=raw_shaft+A+[0.,0.,d]
 h={k:w for k,g in J.items() if (w:=cr(shaft,g))}
 can_straight_remove_or_install_only[str(round(float(d),8))]=h
 if h:break
at={}
for q in (24.,0.,.25,47.75,48.):
 a=(q-24.)*360./(24.*3.2)
 shaft=raw_shaft@Q(a)+A
 at[str(q)]={'B_key_angle_deg':round(a,8),'native_strict':{k:w for k,g in J.items() if (w:=cr(shaft,g))}}
for i in range(193):
 q=i*.25;a=(q-24.)*360./(24.*3.2)
 h={k:w for k,g in J.items() if (w:=cr(raw_shaft@Q(a)+A,g))}
 if h:
  actual_first=[q,round(a,8),h]
  break
else:actual_first=None
assert actual_first or any(d['native_strict'] for d in at.values())
print(json.dumps({'status':'HOLD_DIFFERENT_62462_ROUND_TUBE_NATIVE_SHAFT_INTERFERES_ROTATING',
 'source_hashes':files,'strict_same_44294_unpolished_and_gear16_16_both_gear_marks_unchanged':True,
 'exact_same_synchronous_48mm_law':'B angle = (q-24)*360/(24*3.2) deg, A mark 9.75deg',
 'original_old_bearings_W_intervals_mm':[[-8.,0.],[32.,40.]],
 'new_true_62462_body_intervals_mm':B,'12_mm_nominal_shaft_axial_projection_overlap_not_granted_support':V,
 'follower_16T_axial_band_0_8_neither_new_tube_enters_by_axial_geometry':True,
 'rack_and_24T_actual_W20_28_bands_do_not_share_sleeve_axial_volume':True,
 'tube_is_assumed_completely_static_not_analyzed_palm_fastener':True,
 'exact_transverse_shaft_profile_outer_radial_maximum_mm':round(rr,8),
 'actual_62462_first_positive_material_radius_from_aligned_true_tube_axis_at_named_raw_sections':zrad,
 'rigid_full_insert_investigation_at_B0_number_queried':len(can_straight_remove_or_install_only),
 'native_11p25deg_min_at_representative_4p1_cross_section_minus_shaft_tip_mm':round(float(zrad['4.1']['11.25'])-rr,8),
 'rigid_full_insert_investigation_at_B0_only_first_strict_if_any':next(((d,k) for d,k in can_straight_remove_or_install_only.items() if k),None),
 'rigid_assembled_complete_reference_at_special_points':at,
 'first_positive_increasing_q_native_0_to_48_quarter_mm_query_not_thermal_or_connected_CCD':actual_first,
 'A_primary_independent_housing_hold_still_missing_not_retested':True,'signed_native_bore_material_profile_not_manufacturing_contact_or_load_allowance':True,
 'unmodified_old_four_posts_servo_assignment_and_other_groups':True,'hardware_started':False,'remote_touched':False,
 'next_different_option_needs_real_circular_journal_with_qualification_not_another_nominal_4p8_stock_tube':True},sort_keys=True,indent=2))
