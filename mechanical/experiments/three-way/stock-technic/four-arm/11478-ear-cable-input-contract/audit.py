#!/usr/bin/env python3
"""One local empty reference for genuine ear checks, cable corridor and viewer/link join."""
import argparse, csv, hashlib, io, itertools, json, math
from pathlib import Path
import numpy as np
import common as C
import drive as D
import relocated as R
import preload as P
import geometry as G
X,Y,Z=np.eye(3)
SIX_SHA='859fb19fa8c60c48e35c1aa415dc3f902f58bb893bb4f0130af153c5ce1d957d'
DRIVE_SHA='abeca83a16dc3750cb3403868cc478c90959db158f2621f409c12d2f8dd9edc5'
SIX_MPD_SHA='6bd55b5de19a5f83251ccfc3babcbf990df5fddbd84f628104a1eb1b2d466dcc'
COMMON_SHA='e75836dab1882fd690e08aa5ca6ad78d6a5a281ba6d314ca731c90fc13c94a06'

def files(p,s=None):
    b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
    if s is not None:assert h==s,(p,h,s)
    return json.loads(b),h

def bbox(t):
    return np.array([t.min((0,1)),t.max((0,1))])

def holds(six):
    out=[]
    definitions=[
      ('zero-all-closed',0.,'[]','joint_gap_envelope_only'),
      ('R-lower-only',13.25,'R:+V','diagnostic_geometry_not_reachable_from_paired_U96_drive'),
      ('R-upper-only',13.25,'R:-V','diagnostic_geometry_not_reachable_from_paired_U96_drive'),
      ('R-both-halves',13.25,'R','paired_kinematics_if_motor_and_measured_guards_future'),
      ('both-R-and-L',13.25,'R/L','two_coupled_pairs_need_independent_inputs_and_sync_future'),
      ('both-R-and-L-mid',6.625,'R/L','display_interpolation_not_a_exact_sampled_65_grid_row')]
    for k,h,w,a in definitions:
        out.append(dict(native_state=f'new-ring-empty-V-stage-{k}.ldr',primary_h_mm=h,
          wings=w,marked_model_only=True,rotor_local_angle_deg_all_0=True,empty_only=True,
          meaning=a, exact_65_table_row=(int(round(h/.25))if abs(h/.25-round(h/.25))<1.e-9 else None)))
    assert 'first_empty_nominal_parallel_closed_to_gross_and_back_R_L_only' in six
    return out

def table(drive):
    assert len(drive['strict_finite_sample_mesh_sweep_gross_forward_or_reverse'])==65
    code=io.StringIO();w=csv.writer(code,lineterminator='\n')
    w.writerow(['i','h_mm','local_V_plus_mm','local_V_minus_mm','paired_crank_relative_deg','sampled_original_U96_local_geom','purpose','can_send_motor_command'])
    for i,h in enumerate(np.arange(0.,16.01,.25)):
        theta,_,_,j=D.kin(h);deg=math.degrees(theta-D.kin(0)[0])
        known=drive['strict_finite_sample_mesh_sweep_gross_forward_or_reverse'][str(float(h))]
        w.writerow([i,f'{h:.2f}',f'{76+h:.2f}',f'{-76-h:.2f}',f'{deg:.8f}','NO_UNEXPECTED_HARD_CROSSING_AT_SAMPLE'if not known else 'HARD_HIT',
            'target boundary'if i==53 else 'diagnostic reserve only'if i>53 else 'geometry sample','false'])
        assert j>0.
    return code.getvalue()

def cable_centers():
    o=np.array([92.,0.,102.4])
    verts=[o,o+12.*Z]
    for a in np.linspace(0,np.pi/2,10)[1:]:
        verts.append(o+[12*(1.-math.cos(a)),0.,12+12*math.sin(a)])
    verts.append(verts[-1]+8.*X)
    return np.array(verts)

def route_rects(a,rad):
    v=cable_centers()@R.ARMS[a].T
    # 12 mm radius arc, 10-deg subinterval; .05mm exceeds actual chord sag. Rear exit
    # candidate window ±4mm in U/V and ±1mm normal uncertainty, no mechanical wire spec.
    p=(np.array([4.,4.,1.])+float(rad)+.05)@np.abs(R.ARMS[a]).T
    return [(np.minimum(i,j)-p,np.maximum(i,j)+p)for i,j in zip(v,v[1:])]

def to_boxes(rows,M):
    return {k:np.vstack((z['tri'].min((0,1)),z['tri'].max((0,1)))) for k,z in rows.items()}

def joined(box,F):
    return np.array([[F@np.array([a,b,c])for a in box[:,0]for b in box[:,1]for c in box[:,2]]]).reshape(-1,3)

def make_bounds(m):
    A,K=C.model(m,0.)
    assert 'C-case-platform' in K
    groups={}
    for a,rot in R.ARMS.items():
        s={}
        for k,p in {**A,**K}.items():
            T=p['tri']; u=T@rot.T
            d=13.25*float(k[:2])*Y if p.get('group')=='carriage'else np.zeros(3)
            s[a+':'+k]=np.vstack((u.min((0,1))+np.minimum(0,d),u.max((0,1))+np.maximum(0,d)))
        groups.update(s)
    return groups

def inspect_rects(rect,mesh):
    keys=list(mesh)
    L=np.array([mesh[k][0]for k in keys]);H=np.array([mesh[k][1]for k in keys])
    best=None;poss={}
    for i,(l,h) in enumerate(rect):
        gaps=np.maximum(l-H,L-h).max(1)
        j=int(np.argmin(gaps));q=float(gaps[j])
        if best is None or q<best[0]:best=(q,i,keys[j])
        for j in np.flatnonzero(gaps<=0):
            poss.setdefault(keys[j],[]).append(i)
    return dict(sufficient_bound_mm=best[0],interval_index=best[1],nearest_native_body=best[2],overlapping_box_candidates_not_mesh_hits=poss)

def conduct(m):
    groups=make_bounds(m)
    routes={}
    # Native case file called approximate by its author. This adds a candidate box surface
    # envelope solely for separation against neighboring wires; intended cable own-exit is omitted.
    for a,Rm in R.ARMS.items():
        u=joined(np.array([[72.,-8.5,72.],[112.,12.5,102.4]]),Rm)
        groups[a+':conditional-family-body-envelope-not-native-shape']=np.vstack([u.min(0),u.max(0)])
    for r in (1.5,3.,5.):
        v={}
        for a in R.ARMS:
            mesh={k:box for k,box in groups.items()if k!=a+':conditional-family-body-envelope-not-native-shape'}
            for c in R.ARMS:
                if c!=a:
                    for i,(l,h) in enumerate(route_rects(c,r)):
                        mesh[f'{c}:other_same_parameterized_wire_cable_box-{i}']=np.vstack((l,h))
            v[a]=inspect_rects(route_rects(a,r),mesh)
        routes[str(r)]=v
    # Kinematic pin path samples, not a continuous derivative or dynamic service-loop calculation.
    a='R';r=5.;rect=route_rects(a,r); result=[]; union={}
    for i,h in enumerate(np.arange(0.,16.01,.25)):
        _,K=D.made(m,float(h))
        F=to_boxes(K,np.eye(3)); z=inspect_rects(rect,F)
        for name,b in F.items():
            if name not in union:union[name]=b
            else:union[name]=np.vstack([np.minimum(union[name][0],b[0]),np.maximum(union[name][1],b[1])])
        if not result or z['sufficient_bound_mm']<result[0]['sufficient_bound_mm']:
            result=[dict(z,h=float(h),row=i)]
    all_link={}
    for arm,M in R.ARMS.items():
        for name,b in union.items():
            T=joined(b,M);all_link[arm+':'+name]=np.vstack([T.min(0),T.max(0)])
    return dict(all_four_separate_65_sample_link_box_unions_not_continuous_motion={
            a:inspect_rects(route_rects(a,r),all_link)for a in R.ARMS},
            chosen_example_centerline_contract_mm=cable_centers().tolist(),
            nominal_bend_radius_mm_illustration_not_rating=12, straight_from_exit_mm=12.,
            uncertain_source_patch_in_theoretical_escaping_route={'U_window_mm':[88,96],'V_window_mm':[-4,4],'W_window_mm':[101.4,103.4]},
            sampled_polyline_sagitta_containment_inflation_mm=.05,
            measured_wire_diameter_and_bend_limits_and_anchored_strain_relief_unknown=True,
            four_simultaneous_parked_rotor_bodies_with_main_stage_linear_swept_aabbs=routes,
            drive_nearest_sample_across_65_local_rows_r5_mm=result[0],
            no_far_cable_end_attached_or_rotating_service_loop_modeled=True,
            local_parked_clearance_does_not_approve_power_loop_or_90_180_poses=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path)
    p.add_argument('--six-proof',required=True,type=Path);p.add_argument('--drive-proof',required=True,type=Path)
    p.add_argument('--common-proof',required=True,type=Path);p.add_argument('--csv',action='store_true');a=p.parse_args()
    d,h=files(a.drive_proof,DRIVE_SHA);s,j=files(a.six_proof,SIX_SHA);c,k=files(a.common_proof,COMMON_SHA)
    assert c['inputs']==[G.BASE,P.T0] and 'case_to_new_common_datum_q0_assembly_paths'in c
    if a.csv:print(table(d),end='');return
    m,H=P.load(a.base,a.stock);D0,variant=D.gear(m,a.stock)
    native_chart={
      'true_stock_case_ear_dimensions_from_two_local_pin_assemblies': {'U_pin_centers_mm':[76,108],'V_insertion_axis_world':[0,1,0],'W_seat_location_mm':88,
         'real_plate_outer_contact_V_plane_mm':8,'staged_pin_mating_results':{z:v for z,v in c['case_to_new_common_datum_q0_assembly_paths'].items() if 'ear-long-pin' in z}},
      'manufacturer_family_datum_reference_only':variant['datasheet_name'],
      'manufacturer_nominal_cross_shaft_mm':variant['shaft_Cross_nominal_male_length_mm'],
      'registered_approximate_unit_possible_engagement_reference_mm':d['honest_original_family_motor_box_ear_seating_trial']['male_shaft_assumed_variant_only_nominal_overlap_mm'],
      'named_V16_V8_support_patches_mm2':{z:v['stock_case_flank_pressure_area']for z,v in c['real_case_support_opposite_flanks'].items()},
      'nose_unit_actual_factory_ear_and_port_still_unseen':True,
      'measured_locked_ears_axial_clip_and_box_strength_not_available':True,
      'AABB_number_actually_used_as_shell_proxy_is_not_motor_fit_done':True}
    result=dict(status='HOLD: OEM ear plate/axle datum limited to isolated empty CAD; candidate parked cable escape only; no unpowered holding or loaded motor authorization',
      native_source_record_sha={'six_nominal_empty_MPD':SIX_MPD_SHA,'six_h_proof':j,'paired_drive_65_proof':h,'common_case_base_proof':k},
      raw_same_project_archive_hashes={**H,**D0},
      held_common_coordinates={'R_origins_and_all_4_as_written_not_deployed':True,'input_W_axis_R_nominal_U_V':[96,0],
          'two_opening_signs_same_true_h_not_independent_commands':True,'rotor_angles_zero_for_joined_test':True},
      verified_ear_record_with_known_limits=native_chart,
      physical_no_power_reverse_requirements={
          'geometric_J_each_side_mm_per_rad':[D.kin(0)[3],D.kin(13.25)[3]],
          'J_nonsingular_does_not_measure_unpowered_geekservo_backdrive_or_axial_grip_force':True,
          'common_case_32140_bracing_not_a_gross_h_interlock':True,
          'require_independent_positive_load_lock_or_physically_verified_other_holder_before_transfer':True},
      wire_conditional_corridor=conduct(m),
      stable6_to65_zero_angle_join=holds(s),
      requested_support_and_fault_interfaces=['rotor actual zero', 'actual per-side h and paired same-actuator condition', 'case ears locked and strain relief anchored',
        'actuator command versus independent position','known cage or other holder verified before load transfer','physical wire service loop across both signs','no cube as this artifact only'],
      unqualified_roles_not_emitted=['no issued commands', 'no loaded or angle-step approval', 'no adjustment or powered run', 'no remembered stock quantity'],
      viewer_join_table_CSV_sha256=hashlib.sha256(table(d).encode()).hexdigest())
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
