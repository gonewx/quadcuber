#!/usr/bin/env python3
"""Stock gear/rack phasing in a named local drive section; no invented shaft or fixture."""
import functools,hashlib,json,math,pathlib,runpy,sys,zipfile
import numpy as np
p=pathlib.Path(sys.argv[1]);b='mechanical/experiments/three-way/stock-technic/'
lib=b+'four-arm/axial/ldraw/'
files={'generated/mechanical/models/FB0-held.mpd':'ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e',
 b+'turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 b+'turntable/correction/build_geekservo_drive_coupon.py':'0aa9b9fca395ee98dd5fd4bee609eba01029d4b1c96b32e71ebf9e776ce02782',
 lib+'32269.zip':'41372529073fbab9eb2443bafec0f2c6483d2491d2f6c91edcd8ae2caaa884d9', 
 lib+'32270.zip':'eb66012fe72bcb63d4eb10889ff42b2786c0a69fc105a60bd64443783f17b6ad',
 lib+'64781.zip':'26dd0f05a5b9a4336833ec6796740137a5e3095da12435e9722889c7abec0ff7',
 lib+'94925.zip':'6ef499040006252e8bfdf2359143be3d9a44d7d2d0e833803abb2eecef544e70'}
for f,h in files.items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
N=runpy.run_path(str(p/list(files)[1]))
doc=(p/list(files)[2]).read_text()
assert "'shaft_Cross_nominal_male_length_mm':5.6" in doc
nm=lambda s:s.strip().replace('\\','/').lower()
tab={};k=None
for l in (p/next(iter(files))).read_text().splitlines():
 if l.startswith('0 FILE '):k=nm(l[7:]);tab[k]=[]
 elif l.startswith('0 NOFILE'):k=None
 elif k:tab[k].append(l)
raw={'base':tab}
for id in ('32269','32270','64781','94925'):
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
A=part('32269','32269')
B=part('32270','32270')
C=part('3648b')
K=part('64781','64781')
D=part('94925','94925')
assert raw['94925']['94925.dat'][0]=='0 Technic Gear 16 Tooth Reinforced'
assert len(A)>900 and len(B)>900 and len(C)>900 and len(K)>1000
E=np.eye(3)
pts=lambda a:np.asarray(a).round(8).tolist()
def bb(a):return np.array(N['bounds'](a))
def cross(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1.e-9 else None
def RAngle(a):
 t=math.radians(a);c,s=math.cos(t),math.sin(t)
 return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
vc=16.
base_A=np.array([0.,0.,4.])
base_B=np.array([0.,vc,4.])
base_C=np.array([0.,vc,24.])
rack_v_relative=-14.4
assert pts(bb(A)[:,2])==[-4.,4.] and pts(bb(B)[:,2])==[-4.,4.]
assert pts(bb(C)[:,2])==[-3.85,3.85]
module=sorted((float(v.split()[2])-4.)*.4 for v in raw['64781']['64781.dat'] if v.startswith('1 ') and '64781s02.dat' in v)
assert len(module)==22 and pts([module[0],module[-1]])==[-33.6,33.6] and all(abs(x-3.2)<1e-8 for x in np.diff(module))
assert raw['base']['3648b.dat'][0]=='0 Technic Gear 24 Tooth with Single Axle Hole'
assert sum('tooth24.dat' in l and l.startswith('1 ') for l in raw['base']['s/3648s01.dat'])==24
# Independent local axial bands. In the prototype, motor gear A is W0..8,
# follower B shares that gear plane; long rack stage is on the same
# driven axis B at W24, not another powered joint.
srcpos=lambda i,a:(A@RAngle(a)+base_A) if i==0 else (B@RAngle(a)+base_B)
def gears(t,phase):return srcpos(0,t),srcpos(1,phase-(20./12.)*t)
def teeth_at(t,phase):return cross(*gears(t,phase))
# Frozen 16mm centres; use the actual gear surfaces, signs, 30deg
# follower pitch and repeat over one 18deg input pitch. Scanned phases
# are a finite diagnostic, not optimization of center distance.
H={}
for bph in np.arange(0.,30.,.5):
 w=teeth_at(0.,float(bph))
 H[str(float(bph))]=w
home_clear=[float(a) for a,w in H.items() if not w]
assert home_clear
passes={}
window={}
for ph in home_clear:
 d={}
 for a in np.r_[np.arange(0.,18.001,1.),np.arange(-1.,-18.001,-1.)]:
  w=teeth_at(float(a),ph)
  if w:d[str(float(a))]=w;break
 window[str(ph)]=d
 if not d:passes[str(ph)]=True
best=float(next(iter(passes))) if passes else min(home_clear,key=lambda s:-abs(float(next(iter(window[str(s)])))))
def rk(q,c_phase,datum_shift=0.):
 s=q-24.
 # Positive s in +U; the driver gear spins positive at its lower flank.
 cp=base_C+(0.,0.,0.)
 b=K+[s+datum_shift,vc+rack_v_relative,24.]
 g=C@RAngle(c_phase+s*360/(24*3.2))+cp
 return cross(g,b)
rack_trials={}
for ph in np.arange(0.,15.,.25):
 w=rk(24.,float(ph))
 rack_trials[str(float(ph))]=w
rack_home_clear=[float(a) for a,w in rack_trials.items() if not w]
cnt={}
for ph in rack_home_clear:
 d={}
 for s in np.r_[np.arange(24.,48.001,.25),np.arange(23.75,-.001,-.25)]:
  w=rk(float(s),ph)
  if w:d[str(float(s))]=w;break
 cnt[str(ph)]=d
# The two gear clocks share a stock keyed follower shaft (possible
# clock shifts reserved to integer 90°); do not claim separate phase knobs.
# 90 is an integer number of teeth for a 24T stage. So absolute phase of
# rack-head 24T cannot be arbitrarily independent of the follower clock.
# Positive sign in rk is corrected to the chosen +U advancing flank; the
# physical servo must move opposite sign through the external stage.
local_stack={'A20T_center_UVW_mm':pts(base_A),'B12T_center_UVW_mm':pts(base_B),
             'B_same_axle_3648b_24T_center_UVW_mm':pts(base_C),'native_actual_gear_bands_W':{'A':pts(bb(A+base_A)[:,2]),
             'B':pts(bb(B+base_B)[:,2]),'rack_24T':pts(bb(C+base_C)[:,2]),'rack':pts(bb(K+[0.,1.6,24.])[:,2])}}

# Same physical axle centres, but two identical true reinforced spur
# 16T gears. No 1:1 transfer claim without a separate real flank check.
assert pts(bb(D)[:,2])==[-4.,4.]
def g16(t,a,b):
 return D@RAngle(a+t)+base_A,D@RAngle(b-t)+base_B
fit={}
for bp16 in np.arange(0.,22.501,.25):
 w=cross(*g16(0.,0.,float(bp16)))
 fit[str(float(bp16))]=w
end16={};clear16=[]
for bp16,w in fit.items():
 if w:continue
 bad=None
 for t in np.r_[np.arange(0.,22.501,.5),np.arange(-.5,-22.501,-.5)]:
  if (wit:=cross(*g16(float(t),0.,float(bp16)))):
   bad=[round(float(t),8),wit];break
 end16[bp16]=bad
 if not bad:clear16.append(float(bp16))
common16={}
maxperiod=24*3.2/360
for phase in clear16:
 # Allow a genuine longitudinal rack registration offset (grid-free rack
 # pitch, not a movement of the two rotor bearing axes). Match one open
 # tooth space at a true datum. 90-degree shaft rotation is six C teeth
 # and four B teeth; it cannot fix a wrong gear-to-rack key phase.
 de=float(((phase+7.5)%15.-7.5)*maxperiod)
 rows={}
 for q in np.arange(0.,48.001,.25):
  theta=(24.-q)/maxperiod
  main,slave=g16(theta,0.,phase)
  found=cross(main,slave)
  if found:rows[str(q)]={'16_16':found};break
  found=rk(float(q),phase,de)
  if found:rows[str(q)]={'24T_to_64781':found};break
 common16[str(phase)]={'long_rack_zero_datum_shift_U_mm':round(de,8),'signed_193_whole_range_first_strict_if_any':rows}
 if not rows:break
chosen16=next((float(k) for k,v in common16.items() if not v['signed_193_whole_range_first_strict_if_any']),None)
# Genuine stock facing clock contacts in both signs; separate a mere
# clearance from transmitted shape. Independent signed offsets are not
# gear-ratio motion.
flanks16={}
if chosen16 is not None:
 t=g16(0.,0.,chosen16)[0]
 for sign in [-1.,1.]:
  for d1 in np.arange(.125,10.001,.125):
   v=cross(t,g16(0.,0.,chosen16+sign*float(d1))[1])
   if v:flanks16[str(sign)]=[float(sign*d1),v];break
result_16={'same_nominal_axis_centres_mm':16.,'home_phase_clear_null_samples':fit,
 'one_pitch_span_clockwise_and_counter_samples_first_strict':end16,'integrated_16_16_and_shared_24T_axis_with_48mm_rack_sweep':common16,
 'candidate_16_16_shared_follower_with_rack_clock_if_any':chosen16,'signed_shape_drive_counter_phase_first_strict_at_hold':flanks16}

# Physical stock section assembly evidence for the selected 1:1 offset
# with a true 7L keyed shaft. Axes follow the same tooth branch; never
# invent the real servo mounting/cage. Fixture plates are a local
# bearing pattern only, not a complete palm/frame or retention install.
def extruded_eye(g,u,v,w0,w1):
 a=g[:,:,:2];x=a[:,1]-a[:,0];y=a[:,2]-a[:,0];z=np.array([u,v])-a[:,0]
 cr2=lambda D,G:D[:,0]*G[:,1]-D[:,1]*G[:,0]
 d=cr2(x,y);ok=abs(d)>1.e-10
 i=np.divide(cr2(z,y),d,out=np.zeros_like(d),where=ok)
 j=np.divide(cr2(x,z),d,out=np.zeros_like(d),where=ok)
 w=g[:,0,2]+i*(g[:,1,2]-g[:,0,2])+j*(g[:,2,2]-g[:,0,2])
 t=ok&(i>=-1.e-8)&(j>=-1.e-8)&(i+j<=1.+1.e-8)&(w>=w0-1.e-8)&(w<=w1+1.e-8)
 return None if not t.any() else pts([u,v,w[t].min()])
assembly={}
if chosen16 is not None:
 ph=chosen16
 rack_shift=common16[str(ph)]['long_rack_zero_datum_shift_U_mm']
 rack0=K+[rack_shift,vc+rack_v_relative,24.]
 a0,b0=g16(0.,0.,ph)
 c0=C@RAngle(ph)+base_C
 # 43857 rear plate and front plate locate the lateral slave line, not
 # the servo ears. The true plate shape is below/above side taken from
 # the same MPD. Do not assume a real tie connecting both plates.
 eye_raw=part('43857')@np.array([E[0],-E[2],E[1]])
 eyes={'rear_43857_only':eye_raw+[0.,20.,-4.],'front_43857_only':eye_raw+[0.,20.,36.]}
 e_info={}
 for n,g in eyes.items():
  interval=bb(g)[:,2]
  assert extruded_eye(g,0.,16.,*interval) is None
  assert extruded_eye(g,3.4,16.,*interval)
  e_info[n]={'true_hole_axis_UV_mm':[0.,16.],'native_port_radial_wall':extruded_eye(g,3.4,16.,*interval),'true_body_W_extent_mm':pts(interval)}
 shaft=part('44294')@np.array([E[2],E[1],-E[0]])
 shaft=shaft@RAngle(ph)+[0.,16.,16.]
 assert pts(bb(shaft)[:,2])==[-12.,44.]
 samples_gear={}
 def insertion(stages,shape,ax,offsets,label):
  rows={}
  for o in offsets:
   part_=shape+float(o)*ax
   x={k:w for k,g in stages.items() if (w:=cross(part_,g))}
   if x:rows[str(round(float(o),8))]=x;break
  samples_gear[label]={'first_queried_strict_by_mm_offset_in_test':rows,'sites_queried_if_clear':len(offsets)}
 insertion({'already_keyed_16T_A':a0,'rear_plate':eyes['rear_43857_only']},b0,E[2],np.arange(24.,-.001,-.125),'B_16T_axial_entry_positive_W_before_C_or_front_plate')
 insertion({'A':a0,'B':b0,'rear_plate':eyes['rear_43857_only']},c0,E[2],np.arange(24.,-.001,-.125),'C_24T_axial_entry_positive_W_before_front_plate')
 insertion({'A':a0,'B':b0,'C':c0,'rear_plate':eyes['rear_43857_only']},rack0,-E[1],np.arange(8.,-.001,-.125),'rack_radial_feed_8mm_with_both_key_clock_marks_frozen')
 # Insertion of the actual axle is checked against both keys and the
 # two round bearing parts. Native intentionally mating bore contact
 # remains separate, never declare force or finish through a clash.
 insertion({'A':a0,'B_real_key':b0,'C_real_key':c0}|eyes,shaft,E[2],np.arange(52.,-.001,-.125),'common_7L_shaft_slid_back_after_front_plate_key_clock_fixed')
 # Wrong service order: later A might be pushed through existing C's
 # gear plane; preserve a true obstruction if it exists.
 insertion({'existing_C_24T':c0,'already_keyed_16T_B':b0},a0,E[2],np.arange(32.,-.001,-.125),'negative_install_A_after_C_no_front_plate')

 # Keep the identical gear tooth phase sum while moving the clock mark
 # to the servo gear. This permits the stock axle's own zero-clock
 # profile to pass through the original bearings without part edits.
 new_a,new_b=g16(0.,ph,0.)
 new_c=C+base_C
 new_r=K+[0.,vc+rack_v_relative,24.]
 new_axle=part('44294')@np.array([E[2],E[1],-E[0]])+[0.,16.,16.]
 service_new={}
 for n,scene,shape,axis,o in (
  ('zero_B_key_shaft_axial_install',{'A':new_a,'B_key':new_b,'C_key':new_c}|eyes,new_axle,E[2],np.arange(52.,-.001,-.125)),
  ('B_axial_before_C_and_front_eye',{'A':new_a,'rear':eyes['rear_43857_only']},new_b,E[2],np.arange(24.,-.001,-.125)),
  ('C_axial_after_B',{'A':new_a,'B':new_b,'rear':eyes['rear_43857_only']},new_c,E[2],np.arange(24.,-.001,-.125)),
  ('rack_radial_after_gears',{'A':new_a,'B':new_b,'C':new_c,'rear':eyes['rear_43857_only']},new_r,-E[1],np.arange(8.,-.001,-.125))):
  row={}
  for j,x in enumerate(o):
   q=shape+x*axis
   w={k:w for k,g in scene.items() if (w:=cross(q,g))}
   if w:row[str(round(float(x),8))]=w;break
  service_new[n]={'axial_native_examples_count':j+1,'first_queried_strict_mm':row}
 mesh_new={}
 bearing_warning=None
 for qi in np.arange(0.,48.001,.25):
  theta=(24.-qi)/maxperiod
  pA,pB=g16(theta,ph,0.)
  w0=cross(pA,pB);w1=rk(float(qi),0.,0.)
  if w0 or w1:
   mesh_new[str(qi)]={'gear_pair':w0,'gear_rack':w1}
   break
  # Keep initial sampled contact between rotating axle and fixed
  # nominal circular bore distinct from the rotating gear meshes.
  if bearing_warning is None:
   shaft_turned=(new_axle-[0.,16.,16.])@RAngle(-theta)+[0.,16.,16.]
   t0={k:w for k,g in eyes.items() if (w:=cross(shaft_turned,g))}
   if t0:bearing_warning=[float(qi),round(-theta,8),t0]
 assembly={'named_local_mount_spacing_and_service_evidence':e_info,'actual_both_slave_16T_and_24T_axle_unmodified_44294_native_W_span_mm':pts(bb(shaft)[:,2]),
   'five_true_native_directional_assembly_paths_when_B_clock9p75':samples_gear,
   'same_teeth_phase_sum_9p75_on_A_mark_B_clock_zero_stock_assembly_candidates':{
      'actual_A_angle_deg':ph,'actual_B_key_setup_angle_deg':0.,'rack_datum_U_mm':0.,
      'native_ordered_service':service_new,'193_mesh_points_operating_48mm_first_strict_if_any':mesh_new,
      'first_separate_turning_shaft_against_real_round_43857_warning_if_any':bearing_warning},
   'a_plane_being_a_genuine_round_bore_does_not_make_its_mesh_a_certified_operational_bearing':True,
   'only_isolated_drive_parts_bearings_not_a_fully_braced_or_integrated_motor_frame':True,
   'positive_axial_retention_and_oem_shell_input_still_missing':True}

# Independent primary-gear escape, using true uncut 3705 standard
# profile with triangulation clipped as an analysis window only.
primary_hold={}
if chosen16 is not None:
 def cz(poly,w,sg):
  t=[]
  for i,a in enumerate(poly):
   b=poly[(i+1)%len(poly)]
   in_a=sg*(a[2]-w)>=-1.e-10;in_b=sg*(b[2]-w)>=-1.e-10
   if in_a:t.append(a)
   if in_a!=in_b:t.append(a+((w-a[2])/(b[2]-a[2]))*(b-a))
  return t
 seed=part('3705')@np.array([E[2],E[1],-E[0]])
 seg=[]
 for row in seed@RAngle(chosen16):
  t=cz(cz(row,0.,1),5.6,-1)
  for i in range(1,len(t)-1):
   w=np.array([t[0],t[i],t[i+1]])
   if np.linalg.norm(np.cross(w[1]-w[0],w[2]-w[0]))>1.e-9:seg.append(w)
 gauge=np.array(seg)
 assert pts(bb(gauge)[:,2])==[0.,5.6]
 a,b0=g16(0.,chosen16,0.)
 stable={'nominal_standard_3705_instead_of_unknown_OEM_output':gauge,
         'successor_16T_already_in_mate':b0,'later_24T_in_output_layer':C+base_C,
         'long_rack_at_home':K+[0.,vc+rack_v_relative,24.]}
 wire={}
 for d in np.r_[np.arange(0.,5.6,.025),5.6,6.]:
  k=a+d*E[2]
  n={k0:w for k0,g in stable.items() if (w:=cross(k,g))}
  if n:wire[str(round(float(d),8))]=n
 axial_360_walls=[]
 Nrm=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
 H0=(np.linalg.norm(a[...,:2],axis=-1).max(axis=1)<2.55)&(np.ptp(a[...,2],axis=1)>7.99)
 axis_norm=float(abs(Nrm[H0,2]).max()) if H0.any() else None
 assert not wire and axis_norm is not None and axis_norm<1.e-8
 primary_hold={'actual_A16T_CAD_fully_engaged_key_walls_full_axial_depth_count':int(H0.sum()),
   'their_axis_N_unscaled_abs_max':axis_norm,'same_native_gear_pair_angle_in_static_48mm_reference_home':chosen16,
   'actual_only_standard_3705_gauge_used_in_axial_query':True,'real_device_OEM_profile_or_shoulder_not_measured':True,
   'native_aligned_stations_0_to_5p6_step0p025_and_one_extra6mm_count':int(len(np.r_[np.arange(0.,5.6,.025),5.6,6.])),
   'pull_primary_gear_plus_W_even_with_slave_and_rack_in_place_strict_samples_if_any':wire,
   'nominal_male_key_overlap_after_5p6mm_full_pull':0.,
   'requires_direct_independent_stop_to_shell_hard_root_in_both_axial_signs_before_any_operation':True,
   'cannot_use_successor_gear_as_positive_axial_keeper_or_operate_even_when_meshed':True}
comparison={'coax_59443':{'from_prior_only_nominal_male_and_far_overlap_mm':[5.6,7.6],
   'advantage':'one fewer gear mesh and less lateral width',
   'Oem_hard_shell_stop_and_actual_service_path_missing_on_this_same_palm':True},
 'offset_16_16':{'spacing_mm':16.,'rack_position_stroke_mm':48.,'justifying_motion':'true stock tooth and local removable order, not axle retention',
   'Oem_hard_shell_stop_and_shaft_loaded_bearing_missing_on_this_same_palm':True}}
print(json.dumps({'status':'HOLD_LOCAL_GEAR_LAYOUT_ONLY_NOT_INSTALLED','alternate_identical_16T_shared_axle_same_centres':result_16,
 'source_hashes':files,'coax_vs_offset_scope':comparison,'direct_A_gear_axial_hold_checked_separately':primary_hold,'named_local_layout':local_stack,'alternative_16T_stock_bearing_and_insertion_custody':assembly,
 'gear_pair_q0_swept_follower_initial_clocks_deg':H,'same_follower_clocks_first_signed_rotating_cross_sample':window,
 'follower_clocks_all_signed_1deg_samples_over_one_pitch_without_strict_crossing':passes,
 'nameplated_A_input_has_only_nominal_5p6_stubs_not_geometric_mount_or_load':True,
 'gear_test_favored_follower_phase_deg':best,
 'rack_first_queried_pair_at_24mm_midpoint_for_each_clock':rack_trials,
 'rack_same_axis_separate_test_clear_home_clocks_first_signed_sample_in_full48mm':cnt,
 'pitch_native_Z64781_duplicate_module_axial_span':{'mid_teeth':len(module),'mid_crown_centres_mm':pts([module[0],module[-1]]),
             'pitch_mm':3.2,'rack_world_shift_at_48mm_endpoints':[-24.,24.],'unused_tooth_crown_centre_per_end_mm':9.6},
 'input_output_necessary_nominal_stroke_math_not_hardware':{'direct20T_formula':'48/(20*3.2)*360','same16T_ratio_and_24T_48mm_input_turn_deg':225.,
  'direct20T_48mm_turn_deg':270.,'via20to12_and_24T_48mm_input_turn_deg':135.,
  'stepped_axial_59443_control_prior_nominal_insert_geekservo_mm':5.6,'prior_conditional_far_axle_insert_mm':7.6,
  'all_proposed_torque_rotations_no_power':True},
 'four_posts_and_drive_count_unchanged':True,'unrelated_fixed_stop_frame_unmodified':True,'hardware_operated':False,'remote_written':False},sort_keys=True,indent=2))
