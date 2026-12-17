"""Original four-arm head change interface and non-running two-key mounting coupon."""
import importlib.util,sys,numpy as np
from pathlib import Path
from hashlib import sha256
here=Path(__file__).resolve().parent
prior=Path(sys.argv[4]).resolve() if len(sys.argv)>4 else here.parent/'B65-F141-return/audit.py'
prior_sha='af2fe8ccb87e724e7071b491b3ba4ca1dfaa156aac742d9604c8adcf51a7dd6f'
assert sha256(prior.read_bytes()).hexdigest()==prior_sha
s=importlib.util.spec_from_file_location('returnprobe',prior);u=importlib.util.module_from_spec(s);s.loader.exec_module(u)

C,B,M=u.C,u.u.B,u.M

import numpy as np, math, json
O=M.OPEN_S
def fit_parts(q,phi):
 F=u.u.module('F',q,0)
 rear=F[138].pos*.4; fore=F[141].pos*.4;fore[0]=0.
 a=F[137].rot;b=F[141].rot
 assert abs(np.linalg.norm(fore-rear)-8.)<1e-8
 assert np.allclose(a[:,1],[1.,0,0])
 # Use the original jaw-local axis orientation for the new short keyed shaft.
 # This attaches a service coupon only; it has no wheel support.
 T=(C.mesh('41677.dat')*.4)@a.T
 P=(C.mesh('32062.dat')*.4)@b.T+fore
 R=u.roll(phi)
 rows=[]
 for side in [-1,1]:
  rows.append((f'coupon_tab_{side}', '41677.dat', 'paired cross eyes', (T+rear+side*6*np.array([1.,0.,0.]))@R.T))
 rows.append(('coupon_cross','32062.dat','stock short key in old round 7L bore',P@R.T))
 return rows
def static_for_pr(q,phi):
 R=u.roll(phi); O=[]
 for i,r in enumerate(u.u.arm('F',q,0)):
  if i in (136,137,139,140,141):continue
  if i in (142,143,144):continue # the nose is not present in the prototype
  f=u.u.module('F',q,0)[i]
  O.append(r[:3]+(r[3]@R.T if f.head else r[3],))
 return O+list(u.base)
def screen(q,phi):
 CAND=fit_parts(q,phi);old=static_for_pr(q,phi)
 fit=[];entry=[]
 hold=u.roll(phi)@np.array([1.,0.,0.])
 for i,r in enumerate(CAND):
  P=r[3];d=16*hold*((-1 if i==0 else 1))
  orig=u.u.box(P);L=orig[0]+np.minimum(0,d);H=orig[1]+np.maximum(0,d)
  for tgt in old+[k for k in CAND if k[0]!=r[0]]:
   Q=tgt[3];x,y=u.u.box(Q)
   if u.u.dist(L,H,x,y)>1e-9:continue
   w=u.u.native(P,Q)
   k=u.u.swept_strict(P+d,Q,-d)
   if w:fit.append([r[:3],tgt[:3],w])
   if k:entry.append([r[:3],tgt[:3],k])
 return [fit,entry]

def mt(a,q,rows):
 return {str(i):dict(part=p.name,meaning=p.note,center_xyz_mm=(p.pos*.4).tolist())
          for i in rows for p in [u.u.module(a,q,0)[i]]}

def interfaces():
 a={}
 old=u.u.module('L',0.,0.)
 expected={114:'18938.dat',115:'39793.dat',120:'32524.dat',121:'3707.dat',128:'32524.dat',129:'3707.dat',138:'4519.dat',
  141:'32054.dat',142:'32062.dat',143:'42610.dat',147:'4519.dat',150:'32054.dat',151:'32062.dat',152:'42610.dat',
  154:'32013.dat',155:'3705.dat',162:'3708.dat'}
 assert all(old[i].name==n for i,n in expected.items())
 for arm in 'RLFB':
  p=u.u.module(arm,0.,0.)
  def point(i):
   v=p[i].pos*.4
   if i in [141,150]:
    j={141:138,150:147}[i]
    xx=p[j].rot[:,0]
    v+=np.dot(p[j].pos*.4-v,xx)*xx
   return v
  links=[]
  for b,(root,back,front,wheel) in enumerate([(121,138,141,142),(129,147,150,151)]):
   t=point(back);s=point(front);h=(t+point(wheel))*.5+(point(wheel)-t)/6.
   assert np.isclose(np.linalg.norm(s-t),8.,atol=1e-8) and np.isclose(np.linalg.norm(h-t),16.,atol=1e-8)
   links.append(dict(jaw='Y positive'if b==0 else 'Y negative',original_7L_root_axis_part_id=root,
     legacy_7L_hinge_axis_XYZ=p[root].rot[:,0].tolist(),holes_8mm_apart_by_center_on_main_plane_mm=[t.tolist(),s.tolist()],
     native_third_hole_center_16mm_from_first_xyz_mm=h.tolist(),
     native_wheel_axle_24mm_from_first_xyz_mm=point(wheel).tolist(),
     fixture_tip_output_center_xyz_mm=point(wheel).tolist(),
     old_axial_stock_stack_across_each_attachment_mm=[4.,8.,4.]))
  M0=M.ARM_ROT[arm];central=M0[:,0]
  link=np.asarray(mt(arm,O,[162])['162']['center_xyz_mm'])-np.asarray(mt(arm,0.,[162])['162']['center_xyz_mm'])
  d=float(np.dot(link,central));assert abs(d-O*.4)<1e-9
  assert np.allclose(link,d*central)
  data=[86,92,95,114,115,120,121,128,129,138,141,142,143,147,150,151,152,154,155,158,160,162,163,164,165,166]
  a[arm]=dict(cad_outward_face_normal_minus_local_X_xyz=(-central).tolist(),signed_actual_roll_axis_xyz=central.tolist(),
   jaw_opening_positive_pushrod_stroke_axis_xyz=central.tolist(),jaw_opening_full_stroke_mm=d,
   opening_angles_beta_deg=[math.degrees(M.jaw_beta(0)),math.degrees(M.jaw_beta(O))],
   allowed_interface_note='nominal independent roll output and jaw linear input. Two real unilateral pads and wheel retention require separate verification.',
   original_arm_basis_to_cad_world=M0.tolist(),lower_and_upper_jaw_native_interfaces=links,original_closed_key_components=mt(arm,0.,data),original_fully_open_key_components=mt(arm,O,data))
 root=list(range(136))+list(range(154,167))
 return dict(per_arm_nominal_original_piece_count=len(old),keep_every_original_index_in_this_interface_exchange_scope=root,
  preserve_exact_static_base_and_mounting_rail=True,
  group_136_to_153_watchlist={str(i):dict(name=old[i].name,local_role=old[i].note,
    disposition=('keep as same-reference wheels/shafts for comparison; mechanically retain only after candidate assembly proof'if i in [142,143,144,151,152,153]
                else 'front removable exchange group; no inventory or physical modification implied'))for i in range(136,154)},
  native_wheel_actual_50951_used_unscaled_instead_of_historical_50945_nominal_DAT=True,
  CAD_layout='LDraw +Y down; named F sits +Z. Viewer is Y up and labels direct initial logical F on physical B; do not use logical move labels for drilling.',
  matrix_by_arm=a,
  legacy_four_motor_is_same_nominal_interface_but_not_fixed_B65_runtime_release=True)

def final_windows():
 results={}
 for a in 'RLFB':
  parts=u.u.module(a,0.,0.)
  m=M.ARM_ROT[a]
  mask=np.abs(m[:,0])<.5
  raw=u.u.arm(a,0.,0.)
  GEOM=[i for i in range(136,154)]
  rad=max(float(np.linalg.norm(raw[j][3][...,mask],axis=-1).max())for j in GEOM)
  rs=2*rad*math.sin(math.radians(15.)/2.)
  o=2*rad*math.sin(math.radians(1.)/2.)
  half=[]
  for phi in [90.,-90.,180.,-180.]:
   sign=1 if phi>0 else -1
   lo=phi-sign*15
   seg={}
   for i,p0 in [(i,parts[i])for i in [138,141,142,147,150,151]]:
    poses=[float(lo),float(phi)]
    pts=[u.u.module(a,0.,t)[i].pos*.4 for t in poses]
    for t,p in zip(poses,pts):
     R=m@M.rot_x(t)@m.T
     assert np.allclose(p,R@(p0.pos*.4),atol=1e-9)
    seg[str(i)]={'start':pts[0].tolist(),'end':pts[1].tolist()}
   half.append(dict(range_same_signed_actual_axis_deg=[lo,phi],measured_not_synthetic=False,
        active_legacy_planner_emits_this_sign=(phi!=-180.),
        old_native_output_ports=seg))
  results[a]=dict(theta_windows=half,front_18_items_true_max_radial_reach_mm=rad,
                  max_continuous_part_point_arc_chord_change_over_each_last15deg_mm=rs,
                  true_CAD_motion_bound_for_hypothetical_1deg_roll_error_mm=o)
 return results

def fixture():
 states={}
 for label,q,phi in [('closed0',0.,0.),('open0',O,0.),('open65_counterexample',O,65.)]:
  fit,slide=screen(q,phi)
  ext=[v for v in slide if not(v[0][0].startswith('coupon')and v[1][0].startswith('coupon'))]
  assert not fit
  if label.endswith('0'):
   assert not ext and len(slide)==4
  else:
   assert any(v[1][0]=='R:150'for v in ext)
  states[label]=dict(static_native_strict_intersections=fit,all_name_identified_linear_side_path_intersections=slide,
     same_pose_positive_local_assembly_candidate_only=(label in ('open0','closed0')))
 q=0.; A=fit_parts(q,0.); F=u.u.module('F',q,0); c=F[138].pos*.4
 angles=[]
 for r in A[:2]:
  for φ in (-.5,.5):
   t=u.u.native((r[3]-c)@M.rot_x(φ).T+c,A[2][3])
   assert t is not None
   angles.append([r[0],φ,t])
 axial=[]
 for z in static_for_pr(0.,0.)+A[:2]:
  e=u.u.swept_strict(A[2][3],z[3],np.array([16.,0.,0.]))
  if e:axial.append([z[0],e])
 assert {x[0]for x in axial}=={'coupon_tab_1','coupon_tab_-1'}
 return dict(stock='2x plain OEM 41677, 1x 32062 (no 32054 at coupon port), existing lower 4519 and original 7L remain',
    removed_only_from_coupon_geometry_not_machine_ids=['F:136','F:137','F:139','F:140','F:141','F:142','F:143','F:144'],
    both_side_linear_16mm_possibilities=states,small_hypothetical_signed_YZ_tab_rotation_around_first_key_stopped_by_second_key_native=angles,
    extracted_front_32062_after_plus16_only_original_named_key_overlaps=axial,independent_axis_capture=False,
    mount_service_fixture_only=True,carries_original_wheel_or_shoe=False,original_station_load_verified=False)

def uncertainty():
 R=u.u.arm('R',0.,0.)
 exemplar_nominal={}
 for i in [144,153]:
  g=R[i][3]
  sg=1. if i==144 else -1.
  n=float((g[...,1]*sg).min()-28.)
  shifted=n+sg*1.
  exemplar_nominal[R[i][0]]=dict(nominal_signed_surface_mm=n,after_hypothetical_positive_relative_V_1mm_signed_plane_gap_mm=shifted)
 assert exemplar_nominal['R:144']['after_hypothetical_positive_relative_V_1mm_signed_plane_gap_mm']>0.
 assert exemplar_nominal['R:153']['after_hypothetical_positive_relative_V_1mm_signed_plane_gap_mm']<0.
 T=R[136][3].reshape(-1,3)
 rr=np.linalg.norm(T[:,:2],axis=1)
 margin=28./3.-float(T[:,2].max())
 I=np.flatnonzero((T[:,2]+1.34>28/3+1.e-8)&(T[:,2]+1.34<28.)&(rr<28.*math.sqrt(2.)-1.e-8))
 assert abs(margin-1.3333333333)<1.e-9 and len(I)
 v=T[I[0]].copy();w=v+np.array([0.,0.,1.34])
 angle=(math.degrees(math.atan2(w[1],w[0]))-45.)%90.
 s=M.rot_z(math.radians(-angle))@w
 assert (np.abs(s[:2])<28.).all() and 28./3.<s[2]<28.
 return dict(observed_hardware_fact='User observed R/L misregistration at layer boundary; no new observed motion, force, clearance or tolerance.',
   classifies_native_OEM_tire_and_hard_fork_separately=True,
   purely_hypothetical_relative_Y_plus1mm_loss_example=exemplar_nominal,
   independently_falsifiable_hard_fork_on_an_adjacent_nominal_Z_turn=dict(original_nominal_axial_margin_mm=margin,
    fixed_R136_native_point_xyz_mm=v.tolist(),hypothetical_holder_offset_Z_mm=1.34,after_shift_xyz_mm=w.tolist(),
    one_interior_witness_adjacent_positive_Z_rotation_about_world_plus_Z_deg=angle,inside_ideal_turning_cubie_slice_in_its_own_coordinates_xyz_mm=s.tolist(),
    not_the_first_contact_angle_or_real_tolerance=True),
   independent_required_physical_inputs=['local face seam vs same-plane calibrated rigid landmarks','output head true angle/backlash vs input position, verified at the end of each signed trajectory independently','bilateral contact and actual loaded reaction of the holding pair; real A/B/cup data are not inferred from servo endpoints','relative sag V, lateral W, output roll, mounting play and separate signed loaded tilt; measured ranges, no RSS cancellation absent evidence'],
   executive_rule='HOLD when data absent, occluded, uncalibrated, stale or not on same face/run. A settled-looking graph, software boolean or q/angle/readout alone cannot certify load or release.',
   allowed_loaded_joint_angle_error_measured=None,allowed_loaded_axial_slop_measured=None)

def main():
 out=dict(version_bound_return_script_sha256=prior_sha,interface=interfaces(),last_segment_original_joint_geometry_only=final_windows(),
   two_key_fixture_positive_fragment_and_runtime_limits=fixture(),physical_vs_synthetic_gate=uncertainty(),
   full_new_head_not_comparable_yet=True,
   reason='This is a positive attachment fragment with no retained wheel/shoe and no evidence of axial capture. Do not combine with U40 face-pressure design or three-motor B65 by assumption.',
   operation='offline; no controlled mechanism, messages or network use',physical_writes=0,controller_writes=0,remote_writes=0)
 print(json.dumps(out,separators=(',',':'),allow_nan=False))
if __name__=='__main__':main()
