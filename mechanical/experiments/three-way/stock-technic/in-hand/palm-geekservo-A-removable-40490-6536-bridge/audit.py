#!/usr/bin/env python3
"""Rigid stock nose bridge for 94925 A, separate stock joints and measured-case boundary."""
import functools,hashlib,json,math,pathlib,runpy,sys,zipfile
import numpy as np
p=pathlib.Path(sys.argv[1]);b='mechanical/experiments/three-way/stock-technic/'
lib=b+'four-arm/axial/ldraw/'
files={'generated/mechanical/models/FB0-held.mpd':'ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e',
 b+'turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 b+'turntable/correction/build_geekservo_drive_coupon.py':'0aa9b9fca395ee98dd5fd4bee609eba01029d4b1c96b32e71ebf9e776ce02782',
 b+'turntable/correction/build_geekservo_slot_study.py':'c76863100e1f6f8853ca824ae958d7eec10a2b46e89d107611e2a95009f97833',
 lib+'64781.zip':'26dd0f05a5b9a4336833ec6796740137a5e3095da12435e9722889c7abec0ff7',
 lib+'55013.zip':'b159c91089abaaee23b603f8593d5dbc7e1ee56f4a656a739352b5f87d36a13f',
 lib+'94925.zip':'6ef499040006252e8bfdf2359143be3d9a44d7d2d0e833803abb2eecef544e70'}
for f,h in files.items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
N=runpy.run_path(str(p/list(files)[1]))
doc=(p/list(files)[2]).read_text()
assert "'shaft_Cross_nominal_male_length_mm':5.6" in doc
slot=(p/(b+'turntable/correction/build_geekservo_slot_study.py')).read_text()
assert "rail=put(f'GEK-support-fore-aft-{si}',32316,(x(40),72,-92),d.I)" in slot
assert "for y,z,target in ((60,-100,fore),(64,-84,f))" in slot
assert "c=np.array([0,48,-92])" in slot
nm=lambda s:s.strip().replace('\\','/').lower()
tab={};k=None
for l in (p/next(iter(files))).read_text().splitlines():
 if l.startswith('0 FILE '):k=nm(l[7:]);tab[k]=[]
 elif l.startswith('0 NOFILE'):k=None
 elif k:tab[k].append(l)
raw={'base':tab}
for id in ('64781','94925','55013'):
 with zipfile.ZipFile(p/(lib+id+'.zip')) as z:
  t={}
  for f in z.namelist():
   if f.endswith('.dat'):
    s=nm(f).split('/',1)[1]
    t[s]=z.read(f).decode('latin1').splitlines()
  raw[id]=t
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
C=part('3648b')
K=part('64781','64781')
D=part('94925','94925')
assert raw['94925']['94925.dat'][0]=='0 Technic Gear 16 Tooth Reinforced'
assert len(C)>900 and len(K)>1000
E=np.eye(3)
pts=lambda a:np.asarray(a).round(8).tolist()
def bb(a):return np.array(N['bounds'](a))
def cross(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1.e-9 else None
def RAngle(a):
 t=math.radians(a);c,s=math.cos(t),math.sin(t)
 return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
vc=16.
# Same fixed plane/clocks as the preceding freeze. No new axes/actuators.
# Face at W0 is a drawing/gauge datum, never an instantiated servo case.
S=part('44294')@np.array([E[2],E[1],-E[0]])
H=part('43857')@np.array([E[0],-E[2],E[1]])
Bbear={'B_43857_rear':H+[0,20,-4],'B_43857_front':H+[0,20,36]}
gbr=part('40490')@np.array([E[1],E[2],E[0]])+[0.,-4.,16.]
assert np.allclose(bb(gbr)[:,2],[12.,20.])
br270=[]
M6536=part('6536')
stem=part('55013','55013')@np.array([E[1],-E[0],E[2]])
assert abs(bb(stem)[1,1]-32.)<1e-9
pin=part('2780')@np.array([E[2],E[1],-E[0]])
assert np.allclose(bb(pin)[:,2],[-8.,8.])
docked_connector={}
root_pin={}
outer_rocker_ear_pin={}
for s in (-1.,1.):
 a=str(int(s))
 docked_connector[a]=M6536@np.array([-s*E[1],s*E[0],E[2]])+[s*40,-4.,24.]
 root_pin[a]=stem+[s*40,-3.2,24.]
 outer_rocker_ear_pin[a]=pin+[s*32,-4.,20.]
 assert np.allclose(bb(docked_connector[a])[:,2],[20.,28.])
 assert np.allclose(bb(root_pin[a])[:,1],[-35.,28.8])
# Existing 5L reaction-saddle rails in prior case concept, proposed 7L
# substitution preserves exact 5 old bores and adds the W24 station.
# These are two real native reaction rails in the local fixture. Their
# co-location / attachment to the same single palm is not assumed.
short_rails={s:part('32316')+[float(s)*40,24.,0.] for s in docked_connector}
long_rails={s:part('32524')+[float(s)*40,24.,0.] for s in docked_connector}
near_fittings=[(-8,12),(8,16)] # Frozen old cage support shafts W, cross connector V.
for rr in short_rails.values(): assert np.allclose(bb(rr)[0:2,2],[-19.6,19.6])
for rr in long_rails.values(): assert np.allclose(bb(rr)[0:2,2],[-27.6,27.6])
def stage(q):
 # gear and rack phase from preceding evidence (A starts at 122.25 at q0)
 t=(24-q)*360/(24*3.2)
 return {'A_94925':D@RAngle(9.75+t)+[0,0,4],
         'B_94925':D@RAngle(-t)+[0,16,4],
         'C_3648b':C@RAngle(-t)+[0,16,24],
         'K_64781':K+[q-24,1.6,24],
         'B_44294':S@RAngle(-t)+[0,16,16],**Bbear}
new={'bridge_40490':gbr, **{'6536_'+a:t for a,t in docked_connector.items()},
    **{'55013_'+a:t for a,t in root_pin.items()},
    **{'2780_'+a:t for a,t in outer_rocker_ear_pin.items()},
    **{'32524_'+a:t for a,t in long_rails.items()}}
pairs=[]
for a in docked_connector:
 pairs.extend([tuple(sorted(m)) for m in [('55013_'+a,'6536_'+a),('55013_'+a,'32524_'+a),
               ('2780_'+a,'6536_'+a),('2780_'+a,'bridge_40490')]])
def dist(g1,g2):
 z=N['gap'](g1,g2)
 return round(float(z),8)
checks={}
first_new=None
sc=[0.,24.,48.]
for q in sc:
 d=stage(float(q))
 res={i+' x '+j:w for i,g in new.items() for j,v in d.items() if (w:=cross(g,v))}
 if res and first_new is None:first_new={'qX_mm':float(q),'witness':res}
 checks[str(float(q))]=res
mating=[]
unplanned=[]
from itertools import combinations
for (i,g),(k,t) in combinations(new.items(),2):
 w=cross(g,t)
 if w:(mating if tuple(sorted((i,k))) in pairs else unplanned).append([i,k,w])
# Exact inward front-face triangle sight, using closed stationary source meshes,
# test if the nose beam face aligns with actual A stock front rim for strict W motion.
# A/OEM nominal key is the same original datum, referenced in the report only.
limit={}
for phase in np.linspace(0.,22.5,41):
 a=D@RAngle(float(phase))+[0,0,4]
 w0,a0=4.,None
 for w in [4.0001,4.025,4.05,4.1,4.2,4.4,4.8,5.2,5.6]:
  if (a0:=cross(a+[0,0,w],gbr)) is not None:
   w0=w
   break
 limit[str(float(phase))]={'if_any_first_geometry_after_W4':a0,'W_first_query_mm':(w0 if a0 is not None else None)}
# The two real 6536 flats must also bear the load if A pushes bridge in +W.
# Both starts are on common W20 plane. +.025 here is a virtual challenge.
push={str(w):{a:cross(gbr+[0,0,w],g) for a,g in docked_connector.items()}
      for w in [0.,.0001,.025,.05,.1,.2,.4,.8,1.]}
# Bridge entry through negative V requires two external ear pins to be removed.
# A stays keyed and B/C/rack stay fully assembled in both qX ends.
bridge_route={}
for q in (0.,24.,48.):
 keep={**stage(q),**{k:v for k,v in new.items() if k!='bridge_40490' and not k.startswith('2780')}}
 result={}
 for o in np.arange(-24.,.0001,.125):
  b=gbr+[0,o,0.]
  coll={k:v for k,g in keep.items() if (v:=cross(b,g)) is not None}
  if coll:
   result={'shift_V_mm':float(o),'strict':coll}
   break
 bridge_route[str(q)]={'first_if_any':result,'full_samples_if_clear_193':193}
# Axial insertion of A after removing bridge is distinct from bridge service:
# neighbors remain installed. The stock C/rack stage can limit direct axial access.
# Same poses reverse for removal, no change to other parts. Report earliest
# exact A pull-out rather than mislabelling full service possible.
service={}
for q in (0.,24.,48.):
 old=stage(q);a=old.pop('A_94925')
 for label,keep in [('bridge_removed_other_gears_retained', {**old,**{k:v for k,v in new.items() if k!='bridge_40490' and not k.startswith('2780')}}),
                    ('bridge_fixed', {**old,**new})]:
  for w in np.arange(0.,30.001,.025):
   g=a+[0,0,w]
   cc={j:v for j,x in keep.items() if (v:=cross(g,x)) is not None}
   if cc:
    service[str(q)+' '+label]={'first_W_query_mm':round(float(w),8),'strict_witness':cc,'has_already_left_nominal_male_datum':bool(w>5.6)}
    break
  else:service[str(q)+' '+label]=None
# Reverse launchers: remove a headed 55013 along +V, with article itself and
# other objects still in place. V-shaft tip leaves entire cross bore if V>=0.
# Test on the true cross mesh plus the round rail, report intended interference
# separately: no flange crosses a rigid rail in +V.
escape={}
for a in docked_connector:
 g=root_pin[a]
 s=float(a)
 full=stage(24.)
 keep={**{k:v for k,v in full.items() if k!='K_64781'},**{k:v for k,v in new.items() if k!='55013_'+a}}
 in_joints=['6536_'+a,'32524_'+a]
 first_bad=None;first_intended={}
 min_other=float('inf')
 for o in np.arange(0.,36.001,.25):
  pp0=g+[0,o,0]
  for k,t in keep.items():
   if k in in_joints:
    if k not in first_intended and (v:=cross(pp0,t)) is not None:
     first_intended[k]=[float(o),v]
    continue
   dd=dist(pp0,t);min_other=min(dd,min_other)
   if dd<=1.e-9 and first_bad is None and (v:=cross(pp0,t)) is not None:
    first_bad=[float(o),k,v]
 escape[a]={'V_insertion_or_removal_query_count':145,'tip_at_full_removal_V':float(bb(g)[0,1]+36.),
  'apart_from_own_normal_connection_first_strict_else_null':first_bad,
  'smallest_external_AABB_axis_separation_seen_signed':min_other,
  'own_connector_standard_axle_and_round_mesh_contacts_not_proof_of_physical_fit':first_intended}
# Expected standard side pin fitting stays separate from unmodeled elasticity.
# Challenge cap removal while stock flank pins remain at W20 (do not pretend
# the cap magically leaves without moving/disengaging these authored parts).
pinlock={}
for q in (0.,24.,48.):
 for ov in np.arange(-.025,-3.001,-.025):
  w={a:cross(gbr+[0,ov,0],g) for a,g in outer_rocker_ear_pin.items()}
  if any(w.values()):
   pinlock[str(q)]=[round(float(ov),8),w];break
# Each local +V loss is a service path, not a positive latch; box tests are
# based on the published body drawing, no invented exact casing. At minimum
# remaining nominal would be 5.6-W_stop; unknown dimensions/flex are mandatory.
R={'source_sha256':files,'units':'local U,V,W in mm; R rotates about W, existing A drawing shoulder W0 only',
 'physicalAcceptance':False,'components_and_bridge_attachment_points':{k:pts(bb(t)) for k,t in new.items()},
 'fore_aft_true_cage_axis_lines':[{'U':float(a)*40,'V_midplane':24,'axis':'V','new_W':24.,
      'existing_W_pitch_mm':[-16.,-8.,0.,8.,16.],'new_longer_rail_W_holes_mm':[-24.,-16.,-8.,0.,8.,16.,24.],
      'retained_source_W,V_cross_positions':near_fittings} for a in docked_connector],
 'old_short_rail_at_W24_aabb_strict_gap_necessary_mm':4.4,
 'closed_motion_stations_only_not_full_sweep':checks,'first_new_moving_stack_strict_if_any':first_new,
 'single_grid_bridge_geometric_inequality':{'root_W_exclusive_mm':[20.,25.6],'only_true_8mm_station':24.,'derived_from':'W_rear_cap = W_6536_root - 12; demand 0 < W_rear_cap - 8 < 5.6 for a running gap followed by residual nominal key'},
 'unplanned_closed_static_mesh_strict_if_any':unplanned,'expected_insertion_matings_model_face_overlap':mating,
 'closed_bridge_A_positive_W_all_samples':{'count':len(limit),'no_first_witness':sum(int(x['if_any_first_geometry_after_W4'] is None) for x in limit.values()),
     'maximum_W_first_query_in_mm':max((x['W_first_query_mm'] for x in limit.values() if x['W_first_query_mm'] is not None),default=None),
     'example_full_one_pitch':{s:limit[s] for s in ['0.0','11.25','22.5']}},
 'bridge_6536_both_contacts_virtual_positive_W_displacement':push,
 'bridge_removal_in_negative_V_with_both_front_pins_uninstalled':bridge_route,
 'bridge_retained_pins_do_not_let_gate_translate_negative_V_freely':pinlock,
 'A_axial_extraction_at_q0_q24_q48_fixed_bridge_vs_removed':service,
 'isolated_rack_removed_55013_pin_positive_V_release_diagnostic':escape,
 'end_gear_16T_main_was_not_repositioned_and_male_axle_was_not_extended':True,
 'two_reaction_rails_actually_mounted_to_same_palm':False,
 'two_root_axles_independently_antiwithdrawn_not_with_friction':False,
 'original_servo_shoulder_negative_W_positive_contact_on_actual_shape':False,
 'bridge_closed_after_removing_rack_is_only_an_isolated_diagnostic_not_assembly_authorization':True,
 'three_d_unmetered_servo_body_and_wire_omitted':True,
 'real_main_axle_engagement_mm':None, 'same_palm_four_columns_released':False,'hardware_was_powered':False}
# Fail loudly if this exact nominal positive fragment or independent rejection disappears.
assert R['first_new_moving_stack_strict_if_any']['qX_mm']==0
assert np.allclose(checks['0.0']['6536_-1 x K_64781'],[-37.8352,-1.2,21.2])
assert np.allclose(checks['48.0']['6536_1 x K_64781'],[37.8352,-1.2,21.2])
assert R['closed_bridge_A_positive_W_all_samples']['no_first_witness']==0
assert R['closed_bridge_A_positive_W_all_samples']['maximum_W_first_query_in_mm']==4.025
assert R['A_axial_extraction_at_q0_q24_q48_fixed_bridge_vs_removed']['24.0 bridge_removed_other_gears_retained']['first_W_query_mm']==12.025
assert not R['physicalAcceptance']
print(json.dumps(R,indent=2,sort_keys=True))
