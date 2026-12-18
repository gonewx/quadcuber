#!/usr/bin/env python3
"""Same-revision genuine LEGO drive-end coupon. The motor shaft is not represented by an invented CAD mesh."""
import functools,hashlib,math,json,pathlib,runpy,sys,csv
import numpy as np
r=pathlib.Path(sys.argv[1])
core='mechanical/experiments/three-way/stock-technic/turntable/correction/'
paths={'generated/mechanical/models/FB0-held.mpd':'ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e',
       core+'native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
       core+'geekservo-fit/geekservo-interface-measurements.csv':'2ff4c9b0ed72bd3a4f06b9792c2d1020721a8921bd6ea06fd35b84c0d88a74cd',
       core+'build_geekservo_drive_coupon.py':'0aa9b9fca395ee98dd5fd4bee609eba01029d4b1c96b32e71ebf9e776ce02782'}
for f,h in paths.items():
 assert hashlib.sha256((r/f).read_bytes()).hexdigest()==h,f
for v in csv.DictReader((r/(core+'geekservo-fit/geekservo-interface-measurements.csv')).open()):
 assert v['status']=='not_measured' and not v['actual_value']
T=runpy.run_path(str(r/(core+'native_check.py')))
doc=(r/(core+'build_geekservo_drive_coupon.py')).read_text()
assert "'shaft_Cross_nominal_male_length_mm':5.6" in doc
N={}; name=None
norm=lambda v:v.strip().replace('\\','/').lower()
for line in (r/next(iter(paths))).read_text().splitlines():
 if line.startswith('0 FILE '):
  name=norm(line[7:]);N[name]=[]
 elif line.startswith('0 NOFILE'):name=None
 elif name:N[name].append(line)
@functools.lru_cache(None)
def tri(key):
 g=[]
 for l in N[key]:
  a=l.split()
  if not a:continue
  if a[0]=='1':
   b=np.array(a[5:14],float).reshape(3,3)
   g.extend(tri(norm(' '.join(a[14:])))@b.T+np.array(a[2:5],float))
  if a[0] in ('3','4'):
   q=np.array(a[2:],float).reshape(-1,3)
   g.append(q[[0,1,2]])
   if a[0]=='4':g.append(q[[0,2,3]])
 return np.asarray(g,float).reshape(-1,3,3)
assert N['60483.dat'][0]=='0 Technic Beam  2 Liftarm'
assert '1 16 0 -10 0 1 0 0 0 20 0 0 0 1 axlehol4.dat' in N['s/60483s01.dat']
assert '1 16 0 0 20 1 0 0 0 1 0 0 0 1 connhole.dat' in N['s/60483s01.dat']
E=np.eye(3);pts=lambda q:np.asarray(q).round(8).tolist()
h=lambda a:np.array(T['bounds'](a))
shape=lambda k:tri(k)*[.4,-.4,-.4]
lever=shape('60483.dat')@np.array([E[0],E[2],-E[1]])+[0.,0.,4.]
axle=shape('3705.dat')@np.array([E[2],E[1],-E[0]])
assert pts(h(lever)[:,2])==[0.,8.] and pts(h(axle)[:,2])==[-16.,16.]
assert abs(np.linalg.norm(lever[...,:2],axis=-1).max()-11.6)<1.e-8
# Analytic axial window from the factory drawing's datum. Clip actual
# standard stock gauge side triangles to that interval. The clip IS
# NOT a proposed cut piece and does not supply OEM end chamfer geometry.
def clip(t,w,sg):
 buf=[]
 for j,a in enumerate(t):
  b=t[(j+1)%len(t)]
  aa=(a[2]-w)*sg>=-1.e-10; bb=(b[2]-w)*sg>=-1.e-10
  if aa:buf.append(a)
  if aa!=bb:buf.append(a+((w-a[2])/(b[2]-a[2]))*(b-a))
 return buf
def gauge_window():
 A=[]
 for t in axle:
  p=clip(clip(t,0.,1),5.6,-1)
  for j in range(1,len(p)-1):
   q=np.array([p[0],p[j],p[j+1]])
   if np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0]))>1.e-9:A.append(q)
 return np.array(A)
probe=gauge_window()
assert pts(h(probe)[:,2])==[0.,5.6]
def R(a):
 q=math.radians(a);c=math.cos(q);s=math.sin(q)
 return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
def c(g,z):
 return T['crossing'](g,z) if T['gap'](g,z)<=1.e-9 else None
axial_geom={}
for d in np.r_[np.arange(0.,5.6,.025),5.6,6.,8.]:
 axial_geom[str(round(float(d),4))]=c(probe,lever+[0.,0.,d])
signed={}
for sign in (-1,1):
 key=str(sign);vals={}
 for a in (0.,.025,.05,.125,.25,.5,1.,2.,5.,10.,25.,45.):
  q=sign*a
  vals[str(q)]=c(probe@R(q),lever)
 signed[key]=vals
assert not any(axial_geom.values()) and signed['-1']['-0.025'] and signed['1']['0.025']
wrong_angle={}
for a in (-5.,5.):
 prev=None
 for d in np.arange(8.,-1.e-6,-.025):
  d=round(float(d),8)
  w=c(probe@R(a),lever+[0.,0.,d])
  if w:
   wrong_angle[str(a)]={'initial_gap_mm':8.,'previous_queried_nonintersecting_gap_mm':prev,'first_queried_intersecting_gap_mm':d,'strict_world_mm':w}
   break
  prev=d
assert len(wrong_angle)==2
# Look at actual bore faces internal in W, then keep projection-safe
# triangular walls by detecting near 2.4 mm radius of the stock gauge.
n=np.cross(lever[:,1]-lever[:,0],lever[:,2]-lever[:,0])
lens=np.linalg.norm(n,axis=-1)
rads=np.linalg.norm(lever[...,:2],axis=-1)
# Native cross-shaped cavity flanks run the full beam 8 mm; stock
# peripheral hole or web farther from axle axis are NOT this assertion.
bore=(rads.max(axis=1)<2.55)&(lens>1.e-7)&(np.ptp(lever[...,2],axis=1)>7.99)
assert bore.any() and abs(n[bore,2]).max()<1.e-8
def overlap(a):return max(0.,min(5.6,a+8.)-max(0.,a))
assert overlap(0.)==5.6 and overlap(5.6)==0.
ray_checks={'rotating_reference_is_stock_3705_unmodified_profile':True,'not_manufactured_servo_mesh':True}
result={
 'status':'HOLD_DIRECT_60483_SIGNED_KEY_IS_ONLY_LOCAL_NOMINAL_GAUGE_AND_HAS_NO_AXIAL_RETENTION',
 'source_hashes':paths,'matched_measurement_rows':'not_measured','mechanical_interfaces_reference_only_not_robot':True,
 'origin_and_axes':'W=Z from catalogue reference output shoulder outward; crank pin at U=0,V=8 mm, W-axis parallel to shaft',
 'candidate_60483':{'mesh_triangles':len(lever),'axial_thickness_mm':8.,'true_pin_axis_offset_mm':8.,'all_clock_rotating_full_native_radius_upper_mm':11.6,
   'crosshole_sidewall_full_width_count':int(bore.sum()),'their_normal_Z_abs_max_unscaled':float(abs(n[bore,2]).max()),
   'positive_axial_hard_walls_in_mating_full_depth_key_flanks':False},
 'drawing_range_mm_not_mesh':{'model':'JiBei DP3009-01/JM9G Rev.A, GKRD-03-JY-0905, pp3 and 5',
   'datasheet':'https://nettigo.eu/attachments/589','cross_output_axle_category_only':True,
   'mfg_shoulder_to_tip_nominal_axial_mm':[0.,5.6],'case_boss_contact_detail_unmeasured':True,'loaded_torque_not_taken_from_catalogue':True},
 'nominal_standard_shape_test':ray_checks|{'aligned_samples_first_axial_hits_if_any':{k:v for k,v in axial_geom.items() if v},
      'aligned_axial_query_count':len(axial_geom),'positive_and_negative_clock_flanges_signed_samples':signed,
      'insertion_overlap_if_axial_gap_mm':{str(k):round(overlap(k),8) for k in (0.,.4,.8,1.6,4.,5.5,5.6,6.)},
      'where_the_hub_can_withdraw_mm':5.6,
      'minimum_straight_travel_interaction_envelope_W_to_fully_expose_nominal_shaft_mm':[0.,13.6],
      'wrong_clock_insertion_native_witnesses_not_CCD':wrong_angle,'no_friction_or_clutch_as_mechanical_keeper':True},
 'sequence_reasoning':'Approach from +W with key clock and load isolated; overlap decreases symmetrically under withdrawal. No populated service/case corridor or independently grounded axial keeper has been established. Reverse assembly is a geometric path of the isolated interface, not installation instructions.',
 'refuse_calling_an_oem_servo_torque_proof_while_profile_unmeasured':True,
 'unrelated_fixed_stop_frame_or_control_not_edited':True,'four_posts_not_touched':True,'added_actuator_count':0,'hardware_operated':False,'remote_written':False}
print(json.dumps(result,indent=2,sort_keys=True))
