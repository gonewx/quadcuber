#!/usr/bin/env python3
"""Isolated stock 42610 dual axial faces around an OEM 15462 head; no station integration."""
import argparse,hashlib,importlib.util,itertools,json,math,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('geometry',H.parent/'dock/stock-endpoint-audit.py')
G=importlib.util.module_from_spec(S);S.loader.exec_module(G)

def main(a):
 path=a.root/'mechanical/experiments/three-way/stock-technic/in-hand/five-x-level-shoe-band-install-path.py'
 l=importlib.util.spec_from_file_location('oldclear',path);m=importlib.util.module_from_spec(l);l.loader.exec_module(m)
 cross=m.B.a.g.collides
 origin=G.read(a.raw)
 assert origin['standMotionMm']==origin['layerCommits']==0 and origin['dy_mm']==-.4
 parts=G.read(a.native)
 assert parts['requestCount']==0
 shaft=np.asarray(parts['parts']['15462']).reshape(-1,3,3)
 L=np.asarray(parts['parts']['32526']).reshape(-1,3,3)
 assert np.allclose(G.bb(shaft),[[-19.8,-3.2,-3.2],[20.,3.2,3.2]])
 # 15462 official source defines shaft and integral axial shoulder as
 # separate mesh primitives. No modeled rubber or generated replacement.
 h=shaft[:,:,0].min(1)>=19.2-1e-8
 assert h.sum()>24
 side_report={}
 for arm,s in [('x-p',1),('x-n',-1)]:
  n=next(o for o in origin['parts'] if o['id']==arm+'-level-moving-stock-groove-wheel')
  assert n['part']=='42610.dat'
  local_w=np.asarray(n['positions']).reshape(-1,3,3)-np.asarray(n['center'])
  assert np.allclose(G.bb(local_w),[[-4.,-5.6,-5.6],[4.,5.6,5.6]])
  yh,zh=-80.,-8.*s
  def shaft_pose(delta=0.,y=0.,z=0.,turn=0.,subset=shaft,id=None):
   mat=np.diag([s,1.,s])@G.R_x(turn)
   t=subset@mat.T+np.array([s*(96.8+delta),yh+y,zh+z])
   return G.make_native(t,'15462',id or arm+'-single-15462-stem-and-head',s)
  def wheel(loc,radial=0.,tangent=0.,axial=0.,theta=0.,groove=False):
   c=(np.array([(120.4+axial)*s,yh+tangent,zh+loc*s*(8.+radial)]) if groove else np.array([(122.+axial)*s,yh+loc*(8.+radial),zh+tangent]))
   t=local_w@G.R_x(theta).T+c
   return G.make_native(t,'42610',arm+'-independent-flange-only-'+str(loc),s)
  def runloc(loc,radial,tangent,axial,turn):
   w=wheel(loc,radial,tangent,axial,theta=turn/2.)
   r=[]
   # One actual opposing piece is deliberately absent in every case here.
   # Rigid true shoulder intersection vs this particular 42610, not a
   # result of two surfaces jointly squeezing a shaft or a plastic fit.
   for d in [0.,1.2,1.4,1.6,1.8,2.,2.2,2.4,2.6,2.8,3.,3.2,3.4,3.6,4.,4.5,5.,6.,7.2,8.,12.,24.]:
    p=shaft_pose(delta=d,turn=turn)
    pr=shaft_pose(delta=d,turn=turn,subset=shaft[h],id=arm+'-integral-15462-head-faces-only')
    v=G.collect(cross,p,[w]);vh=G.collect(cross,pr,[w])
    if v or vh:r.append({'shaft_drift_signed_X_mm':d,'full_part_first_intersection':v,'actual_head_submesh_intersection':vh})
   return {'only_one_42610_installed_y_side':loc,'relative_radial_offset_mm':radial,
    'relative_tangent_offset_mm':tangent,'relative_axial_flange_offset_mm':axial,
    'relative_15462_X_phase_deg':turn,'true_head_first_sample':next((x for x in r if x['actual_head_submesh_intersection']),None),
    'first_strict_sample_any_shaft_triangle':r[0] if r else None,
    'all_sampled_nonzero_contacts':len(r),'world_wheel_bounding_mm':G.coords(w['bbox'])}
  table=[runloc(k,r,t,x,phi) for k,r,t,x,phi in itertools.product(
    [-1,1],[0.], [0.], [0.], [0.])]
  # There is no other stopper in any row. Each 42610 must present both
  # flanks of its true groove to the same shoulder independently. The +4
  # shaft position is an isolated comparison, NOT relocation authorization.
  def groove_at(loc,radial,tan,axial,phase):
   q=wheel(loc,radial,tan,axial,phase/2.,True)
   g=[]
   for d in [-1.5,-1.2,-1.,-.8,-.7,-.6,-.5,-.4,-.3,-.25,-.2,-.1,0.,.1,.2,.25,.3,.4,.5,.6,.7,.8,1.,1.2,1.5]:
    p=shaft_pose(delta=4.+d,turn=phase)
    head=shaft_pose(delta=4.+d,turn=phase,subset=shaft[h],id=arm+'-15462-molded-head-shape-only')
    hit=G.collect(cross,p,[q]) if d==0. else []
    tr=G.collect(cross,head,[q])
    g.append({'shaft_signed_relative_to_groove_X_mm':d,'whole_shaft':hit,'molded_head_only':tr})
   static=next(z for z in g if z['shaft_signed_relative_to_groove_X_mm']==0.)
   status=[]
   for dsgn in [-1,1]:
    trials=[z for z in g if dsgn*z['shaft_signed_relative_to_groove_X_mm']>0. and z['molded_head_only']]
    status.append(min(trials,key=lambda x:abs(x['shaft_signed_relative_to_groove_X_mm'])) if trials else None)
   return {'surviving_wheel_on_stock_radial_Z_side':loc,'assumed_relative_radial_error_mm':radial,
    'assumed_relative_tangential_error_mm':tan,'assumed_relative_axial_error_mm':axial,
    'relative_15462_roll_deg':phase,'clear_at_exact_neutral':not bool(static['whole_shaft']),
    'both_molded_head_walls_sampled_with_neutral_clear':not bool(static['whole_shaft']) and all(status),
    'negative_X_first_sample':status[0],'positive_X_first_sample':status[1],
    'neutral_molded_parts':static,
    'separately_counted_total_true_head_strict_samples':sum(bool(z['molded_head_only']) for z in g)}
  groove_tests=[groove_at(k,r,t,x,phi) for k,r,t,x,phi in (
      list(itertools.product([-1,1],[0.],[-.5,0.,.5],[-.25,0.,.25],[0.,45.]))+
      list(itertools.product([-1,1],[-.5,.5],[-.5,.5],[-.25,.25],[0.,45.]))+
      list(itertools.product([-1,1],[-.5,-.25,.25,.5],[0.],[0.],[0.,45.]))) ]
  groove_entry=[]
  for k,dx,d,requested_g in itertools.product([-1,1],[-.25,0.,.25],[-.5,-.25,0.,.25,.5],[0.]):
   p=shaft_pose(delta=4.+d)
   motion=[]
   for retreat in [16.,12.,8.,4.,2.,1.,.5,.25,.1,0.]:
    q=wheel(k,retreat+requested_g,0.,dx,0.,True)
    motion.append({'side_entry_radial_return_remaining_mm':retreat,'native_strict_hit':G.collect(cross,p,[q])})
   groove_entry.append({'which_groove_side_kept':k,'old_spindle_set_shift_4_mm_axially_reference':True,
    'shaft_relative_axial_phase_mm':d,'target_flange_axial_error_mm':dx,
    'radial_insertion_possible_at_every_discrete_sample':not any(n['native_strict_hit'] for n in motion),
    'side_entry_samples':motion})
  slip=[]
  for k,dx in itertools.product([-1,1],[-12.,-4.,-2.,0.,2.,4.,12.]):
   q=wheel(k,0.,0.,dx,0.,True);p=shaft_pose(delta=4.+dx)
   slip.append({'only_surviving_wheel':k,
      'unsecured_axial_motion_of_whole_42610_and_spindle_equal_signed_X_mm':dx,
      'rigid_collisions':G.collect(cross,p,[q])})
  lost=[runloc(k,r,t,0.,phi) for k,r,t,phi in itertools.product(
    [-1,1],[.8,1.],[0.],[0.])]
  service=[]
  for k,d,dx in itertools.product([-1,1],[0.,1.,1.2,1.4,2.,2.4,3.2,4.,6.],[-.25,0.,.25]):
   p=shaft_pose(delta=d);q=wheel(k,0.,0.,dx)
   qlo=G.signed(q['bbox'],s)[0];ps=G.signed(p['bbox'],s)[1]
   hits=[]
   for outward in [12.,8.,4.,2.,1.,.5,.25,0.]:
    this=wheel(k,outward,0.,dx)
    k1=G.collect(cross,p,[this])
    hits.append({'radial_side_travel_mm_from_full_seat':outward,'strict_intersections':k1})
   service.append({'shaft_drift_signed_X_mm':d,'signed_axial_wheel_pos_offset_mm':dx,'which_side':k,
    'separation_analytic_for_entire_radial_path_mm':round(qlo-ps,7),
    'samples_not_seconds_or_measured_installation_speed':hits})
  # Explicitly model BOTH floating blockers retreating further out as the
  # shaft moves. The geometry screen does not provide a fixed axial seat.
  no_mount=[]
  for r in [0.,3.2,8.,12.,24.]:
   p=shaft_pose(delta=r)
   hit=G.collect(cross,p,[wheel(k,0.,0.,r) for k in [-1,1]])
   no_mount.append({'independent_seats_or_anchorage_not_installed_shaft_drift_mm':r,
   'both_wheels_also_translated_same_X_mm':r,'strict_intersections':hit})
  # A single isolated rear support attempt, reusing original 32526
  # journal SHAPES and keeping it independent of the old arm station.
  Q=np.array([[0,s,0],[0,0,-1],[-s,0,0]])
  donor=[G.make_native(L@Q.T+np.array([sx*s,-112.,0.]),'32526',
    arm+'-isolated-round-sided-seat-donor-'+str(sx),s) for sx in [104.,112.]]
  seat=[]
  for loc in [-1,1]:
   q=wheel(loc,0.,0.,0.,0.,True)
   t=shaft@np.diag([s,1,s]).T+np.array([105.2*s,yh,zh+loc*s*8.])
   spindle=G.make_native(t,'15462',arm+'-separate-42610-OEM-15462-wheel-spindle'+str(loc),s)
   cases=[]
   for d in [-1.2,-.8,-.41,-.4,-.25,0.,.25,.4,.8,1.2,2.,4.,6.,8.,12.,24.]:
    move=np.asarray([s*d,0.,0.]);z=G.translated(spindle,move);p=G.translated(q,move)
    mm=G.signed(z['bbox'],s)
    over=[round(max(0.,min(G.signed(a['bbox'],s)[1],mm[1])-max(G.signed(a['bbox'],s)[0],mm[0])),7)
         for a in donor]
    cases.append({'co_motion_true_own_wheel_plus_own_shoulder_spindle_axial_mm':d,
      'single_remaining_wheel_static_32526_hardware_intersections':G.collect(cross,p,donor),
      'single_remaining_spindle_static_32526_hardware_intersections':G.collect(cross,z,donor),
      'same_spindle_own_wheel_interfaces':G.collect(cross,z,[p]),
      'axial_overlap_each_ordinary_through_bearing_not_force':over})
   seat.append({'candidate_lateral_z_side':loc,
    'own_OEM_15462_wheel_spindle_bounds_mm':G.coords(spindle['bbox']),
    'through_bearing_candidate_not_independently_axial_captured':True,
    'signed_reverse_and_forward_load_direction_geometry_only':cases})
  side_report[arm]={'genuine_independent_blocker_shape_and_ranges':{'part':'42610.dat',
      'duplicate_not_taken_from_original_464':'Local borrowed native triangles; stock original copies stay untouched.',
      'laboratory_proposed_bore_support_separate_from_head_position_not_real_fixed_support':True,
      'loose_42610_stock_dimensions_mm':G.coords(G.bb(local_w)[1]-G.bb(local_w)[0]),
      'genuine_OEM_15462_shoulder_image_bounds_local_mm':G.coords(G.bb(shaft[h])),
      'imposed_axis_coordinates':{'shaft_yz_mm':[yh,zh],'centers_each_y_separation_mm':8.,
         'wheel_center_signed_X_mm':122.,'shaft_tip_in_initial_state_signed_X_mm':116.8}},
    'side_placed_outward_single_flange_reference_not_bidirectional':table,
    'independent_each_groove_two_axial_walls_no_other_blocker_and_synthetic_tolerances':groove_tests,
    'real_grooved_wheel_side_entry_synchronized_position_without_stator_hold_or_elastic_fit':groove_entry,
    'single_remaining_if_its_own_bilateral_fixed_support_absent_co_translation_loss':slip,
    'groove_centers_signed_X_120p4_start_116p4beyond_previous_15_part_axial_boundary':True,
    'one_isolated_stock_mid_journal_dual_spindle_seat_rejection':seat,
    'wider_non_guaranteed_tolerance_loss_cases':lost,
    'true_shape_side_entry_order_no_anchorage_or_installation_force':service,
    'free_two_wheel_failure_case_without_stationary_independent_reaction_members':no_mount}
 return {'status':'HOLD_DUAL_SEAT_ISOLATED_NO_LOAD_OR_MOUNT','old_centre_stand_motion_mm':0,
      'layer_commits':0,'enable_power':False,'enable_deliberate_shaft_release':False,
      'unmodified_original_15_near_face_module_not_touched':True,
      'formal_scope':'Precisely two original 42610 opposed flanges next to an original 15462. Only the shapes are stationed; no axle supports, no axial abutments, no retainers, no cage, no new integrated CAD. No unrestricted full roll envelope, no elastic or measured fit. Quantitative offsets are synthetic sensitivity, not measured tolerances. A strict intersection is a possible blocking collision, not a load capacity.',
      'shaft_source_sha256':G.sha(a.native),'wheel_source_464_sha256':G.sha(a.raw),'x_arms':side_report}

if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['root','raw','native','output']:p.add_argument(n,type=Path)
 a=p.parse_args();J=main(a);a.output.write_text(json.dumps(J,indent=2)+'\n')
 for k,L in J['x_arms'].items():
  rr=L['independent_each_groove_two_axial_walls_no_other_blocker_and_synthetic_tolerances']
  print(k,'independent clear-neutral and BILATERAL sampled',sum(bool(r['both_molded_head_walls_sampled_with_neutral_clear']) for r in rr),'/',len(rr),
    'neutral interferes',sum(not r['clear_at_exact_neutral'] for r in rr))
  print(k,'successful radial insertion samples all phases separately',sum(bool(r['radial_insertion_possible_at_every_discrete_sample']) for r in
   L['real_grooved_wheel_side_entry_synchronized_position_without_stator_hold_or_elastic_fit']))
  print(k,'initial shoulder side entry min nominal axial margin',min(r['separation_analytic_for_entire_radial_path_mm'] for r in L['true_shape_side_entry_order_no_anchorage_or_installation_force'] if r['shaft_drift_signed_X_mm']==0.))
