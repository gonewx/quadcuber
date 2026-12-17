#!/usr/bin/env python3
"""Strict necessary geometric gates; no pose added to the robot or its controls."""
import functools,hashlib,json,math,pathlib,runpy,subprocess,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
BAS='mechanical/experiments/three-way/'
pins={
 BAS+'stock-technic/turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 BAS+'in-hand/model.js':'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86',
 BAS+'viewer/meshes.js':'26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063'}
for f,k in pins.items():assert hashlib.sha256((root/f).read_bytes()).hexdigest()==k,f
N=runpy.run_path(str(root/next(iter(pins))))
ctx=json.loads(subprocess.check_output(['node',str(D/'extract-palm-stock.cjs'),str(root)]))
assert ctx['count']==54 and len(ctx['inherited'])==198 and ctx['pose']['center-palm-slide']==0
P={p['id']:p for p in ctx['inherited']}
G={k:np.array(p['positions']).reshape(-1,3,3) for k,p in P.items()}
M=root/(BAS+'viewer/meshes.js')
cache=json.loads(M.read_text().split('=',1)[1].strip().rstrip(';'))
def stock(k):return np.array(cache[k]['positions']).reshape(-1,3,3)
def pts(a):return np.asarray(a).round(8).tolist()
E=np.eye(3)
H=lambda a:np.array(N['bounds'](a))
def rayY(g,x,z,yl,yh):
 A=g[:,:,[0,2]];u=A[:,1]-A[:,0];v=A[:,2]-A[:,0];w=np.array([x,z])-A[:,0]
 cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
 d=cross(u,v);ok=np.abs(d)>1.e-10
 a=np.divide(cross(w,v),d,out=np.zeros_like(d),where=ok)
 b=np.divide(cross(u,w),d,out=np.zeros_like(d),where=ok)
 h=g[:,0,1]+a*(g[:,1,1]-g[:,0,1])+b*(g[:,2,1]-g[:,0,1])
 hits=ok&(a>=-1e-8)&(b>=-1e-8)&(a+b<=1.+1e-8)&(h>=yl-1.e-8)&(h<=yh+1e-8)
 return pts([x,h[hits].min(),z]) if hits.any() else None
def rotz(g,deg):
 c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
 return g@np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
def cr(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-9 else None
def bb(a,b):return float(np.linalg.norm(np.maximum(0.,np.maximum(a[0]-b[1],b[0]-a[1]))))
part='z-p-turntable-base'
base=G[part]
assert P[part]['part']=='18939.dat'
srcroot=root/'generated/mechanical/models/FB0-held.mpd'
writer=(root/(BAS+'in-hand/model.js')).read_text()
assert "part(id+'-turntable-base',id+'-slide','18939.dat'" in writer
assert "part(id+'-turntable-ring',id+'-dial','18938.dat'" in writer
f=open(srcroot).read()
assert '0 Technic Beam  2 x  4 Liftarm Bent 90' in f and '0 Author: Guy Vivan [guyvivan]' in f
gsha=hashlib.sha256(srcroot.read_bytes()).hexdigest()
assert gsha=='ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e'
fixed={k:a for k,a in G.items() if P[k]['group']=='original_palm_static'}
centres={k:a for k,a in G.items() if P[k]['group']=='original_center_unchanged'}
assert len([k for k,a in centres.items() if k.startswith('center-cap-') and H(a)[1,1]==-28.])==4
down='z-guide-1-1';up='z-guide1-1'
assert pts(P[down]['center'])==[48.,-48.,48.] and pts(P[up]['center'])==[48.,48.,48.]
# One OEM thick bent 32140, beam flat in XZ with Y-pin axes. Keep the
# existing Z rail bearing; two Y sockets are exact, not mirrored from
# the known original pin or a fictitious common off-grid line.
Q=np.array([E[2],E[1],-E[0]])
assert np.linalg.det(Q)==1.
B=stock('32140')@Q+[24.,-40.,88.]
assert pts(H(B))==[[20.4,-44.,84.4],[51.6,-36.,99.6]]
pin=stock('2780')@np.array([E[1],-E[0],E[2]])
ports=[]
for z in (88.,96.):
 assert rayY(B,48.,z,-44.,-36.) is None and rayY(fixed[down],48.,z,-52.,-44.) is None
 b_wall=rayY(B,51.2,z,-44.,-36.)
 r_wall=rayY(fixed[down],51.2,z,-52.,-44.)
 assert b_wall is not None and r_wall is not None
 h=pin+[48.,-44.,z]
 checks={}
 for off in (16.,8.,4.,2.,1.,.25,0.):
  checks[str(off)]={k:c for k,a in fixed.items() if k!=down and (c:=cr(h+off*E[1],a))}
 ports.append({'centerXZ':[48.,z],'axisY_face_rejoin':-44.,'native_bent_beam_bore_wall':b_wall,'native_guide_bore_wall':r_wall,
               'optional_2780_static_excluding_own_hole_intentional_fit_not_capture':checks})
assert not any(v for pp in ports for v in pp['optional_2780_static_excluding_own_hole_intentional_fit_not_capture'].values())
# Absolute signed Y gap to the actual nonrotating 18939 is invariant in Z.
head_base_gap=float(H(base)[0,1]-H(B)[1,1])
assert abs(head_base_gap-9.2)<1.e-8
right={k:a for k,a in G.items() if k.startswith('z-p-')}
for k in ('z-p-turntable-base','z-p-motor','z-p-pinion'):assert k in right
rotor={k:a for k,a in right.items() if k not in ('z-p-turntable-base','z-p-motor','z-p-pinion')}
rot_bounds={}
static_motion={}
for k,a in right.items():
 a_box=H(a);a_box[0,2]-=14.4
 if k in rotor:
  rad=np.linalg.norm(a[...,:2],axis=-1).max()
  rot_bounds[k]={'swept_Z_mm':pts(a_box[:,2]),'exact_outer_radius_of_native_mesh_mm_AABB_only_including_all_roll':round(float(rad),8)}
 else:static_motion[k]=a_box
def pose(q,deg):
 return {k:(rotz(a,deg) if k in rotor else a)+(q-48.)*E[2] for k,a in right.items()}
R={}
for q in (48.,44.,40.,36.,33.6):
 row={}
 for a in (0.,-.125,.125,-5.,5.,-15.,15.,-30.,30.,-45.,45.,-60.,60.,-90.,90.):
  row[str(a)]={k:w for k,b in pose(q,a).items() if (w:=cr(B,b))}
 R[str(q)]=row
witness=next(((q,a,h) for q,r in R.items() for a,h in r.items() if h),None)
refine={}
for ang in np.arange(0.,-5.001,-.125):
 h={k:w for k,a in pose(48.,float(ang)).items() if (w:=cr(B,a))}
 refine[str(round(float(ang),4))]=h
 if h:break
refined_witness=next(((ang,h) for ang,h in refine.items() if h),None)
assert refined_witness
assert witness and any(0.==float(a) or abs(float(a))<90. for q,r in R.items() for a,h in r.items() if h)
# Place from the free side of the root rather than crossing already
# occupied Y[-52,-44]. No relocation is implied; only this straight
# approach is diagnosed. Keep the adjacent X at that same assumed pose.
other={}
for k,a in G.items():
 if k in right:continue
 if k.startswith(('x-n-','x-p-')):a=a+[-48. if k[2]=='p' else 48.,0.,0.]
 if P[k]['group']=='lower_candidate_slider_not_reaction_mount':a=a-64.*E[1]
 if P[k]['group'] in ('U_station','U_dial'):a=a+64.*E[1]
 other[k]=a
Qst=pose(48.,0.)
ent={}
for off in np.arange(80.,-.001,-.25):
 p=B+off*E[1]
 h={k:w for k,a in (other|Qst).items() if (w:=cr(p,a))}
 ent[str(float(off))]=h
 if h:break
first_enter=next(((off,h) for off,h in ent.items() if h),None)
# An exact geometry *input-to-feedback* separation; not the default
# 198-part mechanisms admitting geometry. 0.5 mm from q48 in bare old
# assembly, all caps present. We don't fabricate a servo-angle/PWM.
park_Z={k:a for k,a in G.items() if k.startswith(('z-p-','z-n-'))}
bare_vs={}
for k,a in park_Z.items():
 b=H(a)
 if k.startswith('z-p-'):b[0,2]-=.5
 else:b[1,2]+=.5
 for j,z in other.items():
  if j.startswith('z-n-'):continue
  if j not in centres and P[j]['group'] not in ('lower_candidate_slider_not_reaction_mount','U_station','U_dial') and not j.startswith(('x-p-','x-n-')):continue
  d=bb(b,H(z))
  bare_vs[(k,j)]=d
lo,pair=min((x,k) for k,x in bare_vs.items())
assert lo>0.
# Opposite Z pair applies the two signed sweeps jointly.
kA={k:H(a)+np.array([[0,0,-.5],[0,0,0]]) for k,a in park_Z.items() if k.startswith('z-p-')}
kB={k:H(a)+np.array([[0,0,0],[0,0,.5]]) for k,a in park_Z.items() if k.startswith('z-n-')}
psep=min((bb(a,b),i,j) for i,a in kA.items() for j,b in kB.items())
assert psep[0]>0.
print(json.dumps({
 'status':'HOLD_SINGLE_BENT_EXTERNAL_TONGUE_NO_REACH_AND_ROTATION_CONFLICT_NO_CONFIRMED_SERVO_BUFFER',
 'native_source_hashes':pins|{'generated/mechanical/models/FB0-held.mpd':gsha},
 'part_tested':'one 32140 on actual lower static root, two existing aligned ports and nominal 2780 only as registration',
 'two_axial_root_holes':ports,'old_lower_and_upper_guides_and_Yminus60_untouched':[down,up],
 'probe_bounding_box_mm':pts(H(B)),'first_fixed_tongue_nearest_positive_gap_to_true_nonrotating_18939_along_signed_Y_mm':round(head_base_gap,8),
 'old_Z_q48_to_q33p6_are_only_CAD_idle_scope_no_clamping_claim':True,
 'rotating_old_Z_parts_axial_sweep_and_true_radial_cap_for_all_independent_angles':rot_bounds,
 'fixed_old_Z_relative_to_roll_translating_parts_axial_AABBs':{k:pts(v) for k,v in static_motion.items()},
 'strict_roll_queries_no_earliest_continuous_claim':R,'one_obstructed_pose_rejects_all_angle_window':witness,
 'original_q48_first_queried_negative_roll_along_0_to_minus5_deg_not_CCD':refined_witness,
 'original_q48_queried_negative_roll_before_the_strict_witness_count':len(refine)-1,
 'straight_approach_from_lower_bay_first_queried_strict_native_not_all_paths':first_enter,
 'straight_approach_queries':ent,
 'bare_Z_preliminary_reserve_not_servo_or_loaded_motion':{'Z_q48_to_q47p5_both_cups_inward_only':True,
   'old_X_q0_and_zero_roll_nominal_not_custody_proof':True,'four_old_columns_Yminus28_kept':True,
   'U_L_retired':[64.,-64.],
   'guaranteed_named_comparison_AABB_gap_mm':round(lo,8),'controlling_pair':pair,
   'opposed_Z_pair_also_separate': [round(psep[0],8),psep[1],psep[2]],
   'set_to_reserved_starting_hold_after_early_insertion':False,'existing_real_position_feedback_evidence':False,
   'verified_ends_and_independent_supported_buffer':False},
 'original_four_columns_not_withdrawn':True,'independent_positive_holder_before_and_after_takeoff':[False,False],
 'hardware_operated':False,'actuator_count_changed':False,'layer_commits':0,
 'cannot_turn_clearance_hold_or_nominal_servo_schedule_into_a_verified_physical_buffer':True},sort_keys=True,indent=2))
