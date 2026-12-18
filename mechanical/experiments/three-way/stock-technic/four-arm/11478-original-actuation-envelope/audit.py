#!/usr/bin/env python3
"""Original R servo/output vs proposed planar-jaw carrier, no machine action."""
import argparse,json,math
from pathlib import Path
import numpy as np
import geometry as G
import preload as P
import keeper as K
import flat as F

def old(m,s):
    return {i:p for i,p in enumerate(m.state_parts({'R':(s,0.)}),1)if p.arm=='R'}
def loc(p):return p.pos*.4
def turn(m,s,d=0.):
    A,B=K.keys(m,d);Q={**A,**B};C=old(m,0.);T=old(m,s)
    paths={}
    for sign,pivot,wheel,anchor in [(1,122,143,137),(-1,130,152,146)]:
        fixed=loc(C[pivot]);J=T[anchor].rot@C[anchor].rot.T
        assert np.allclose(loc(T[pivot]),fixed)and np.linalg.det(J)>.999999
        assert np.allclose(J@np.array([0.,0.,1.]),[0.,0.,1.])
        v=np.mean(Q[f'{sign:+d}:contact']['tri'],axis=(0,1))
        paths[str(sign)]=dict(
           true_old_pivot_instance=pivot, pivot_coords_mm=fixed.tolist(),
           original_wheel_axle_center_path_for_direction_not_tyre_effect=loc(T[wheel]).tolist(),
           original_wheel_axle_delta_xyz_MM=(loc(T[wheel])-loc(C[wheel])).tolist(),
           moving_OEM_rocker_mount_substitute_assumed_for_counterfactual=anchor,
           rigid_rotation_of_new_pad_about_original_old_hinge_deg=math.degrees(math.atan2(J[1,0],J[0,0])),
           new_pad_native_mesh_centroid_delta_under_counterfactual_mm=((v-fixed)@J.T+fixed-v).tolist())
        for i,z in Q.items():
            if i.startswith(f'{sign:+d}:'):
                z['tri']=(z['tri']-fixed)@J.T+fixed
                z['origin']=(z['origin']-fixed)@J.T+fixed
                z['rotation']=J@z['rotation']
    return T,Q,paths

def stator_hit(m,A,N):
    # Old, non-head R components are unchanged; retain actual actuating/fixed components.
    # A failure here doesn't reject a redesigned base or a separately built actuator fixture.
    near={i:(p,m.world(p))for i,p in A.items()if not p.head}
    out=[]
    for k,Q in N.items():
        for n,(p,T) in near.items():
            z=P.strict(Q['tri'],T)
            if z:
                out.append(dict(new_id=k,new_oem=Q['name'],original_R_id=n,
                    original_oem=p.name,original_note=p.note,**z))
                if len(out)>=12:return out
    return out

def planar_eval(m):
    nominal=m.m.OPEN_S
    prev=None;roads={}
    for q in (0.,.25,.40,.45,.50,.75,1.):
        s=nominal*q; theta,_=m.m.servo_theta_for(s)
        O,N,J=turn(m,s,0.)
        assert O[156].name=='3705.dat'and O[163].name=='3708.dat'
        out=dict(old_actuator_servo_angle_deg=math.degrees(theta),old_rocker_beta_deg=math.degrees(m.m.jaw_beta(s)),
            old_push_out_physical_world_UVW_direction_coordinate_mm=loc(O[156]).tolist(),
            native_actuating_12L_3708_midline_point_mm=loc(O[163]).tolist(),
            old_rocker_counterfactual_J=J)
        if q in (0.,.4,.45,.5,1.):
             out['original_retained_non_head_vs_new_complete_pressure_geometry_first_pairs']=stator_hit(m,O,N)
        if q in (.25,.5,.75,1.):
             out['counterfactual_nominal_mesh_static_cube_hard_witness']=F.touch_witness(N,0.)
        roads[str(q)]=out
    h={}
    for d in (-.75,0.,1.):
        _,Q,J=turn(m,nominal,d)
        h[str(d)]={'sufficient_full_box':F.box_true_bounds(Q),'nominal_strict_own_cube_samples':{str(a):F.touch_witness(Q,a)for a in (-60.,-50.,-45.,-40.,-30.,30.,40.,45.,50.,60.)}}
    return roads,h

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path);a=p.parse_args()
    m,D=P.load(a.base,a.stock)
    pbook,h=planar_eval(m)
    U0=pbook['0.0']['old_push_out_physical_world_UVW_direction_coordinate_mm'][0]
    U1=pbook['1.0']['old_push_out_physical_world_UVW_direction_coordinate_mm'][0]
    length=U0-U1; limit=m.natural_stroke()*.4
    assert length>12.9 and length<13.25
    key='original_retained_non_head_vs_new_complete_pressure_geometry_first_pairs'
    assert not pbook['0.4'][key] and pbook['0.45'][key][0]['original_R_id']==3
    out=dict(status='HOLD: old servo pushes along U toward cube and rocks old jaws; no built straight V gross opening carrier or independent whole-head axial retreat',
         fixed_inputs=[G.BASE,P.T0], OEM_libraries=D,
         actuator_input_span={
             'native_R156_cross_pin_U_world_start_stop_mm':[U0,U1],
             'true_nominal_stroke_about_crosshead_from_frozen_CAD_mm':length,
             'forward_open_direction_world_axis_R_tip':'-U (toward cube), not outward +U',
             'calculated_original_crank_extent_to_forward_dead_center_mm_not_approved_travel':limit,
             'actual_current_PWM_to_travel_and_loaded_observation_not_given':True},
         one_to_one_and_coupled_requirements={
             'candidate_gross_PURE_V_travel_mm':13.25,
             'requires_displacement_gain_for_each_equal_and_opposite_V_output':13.25/length,
             'one_to_one_pure_V_shortcode_deficit_mm':13.25-length,
             'minimum_energy_output_input_transverse_effort_ratio_surrogate_for_equal_loads':'if lossless equal jaw forces F and constant V gain g, required total 1D input force >=2*g*F; existing torque not reported',
             'static_13p25_mm_note':'redirection/ratio and fully retained balanced carrier needed; dead center cannot be counted as spare mechanical stroke',
             'candidate_gross_normal_then_axial_mm':[8.75,10.],
             'one_to_one_sequential_shortage_mm':18.75-length,
             'axial_sign_must_reverse_and_move_guide_stator_as_a_whole_module':True,
             'one_DOF_with_sequential_coupling_not_generally_refuted_but_no_OEM_stage_or_dwell_interlock_exists_here':True},
         replay_old_actuator_points_and_new_rigid_attachment_counterfactual=pbook,
         theoretical_isolated_new_shoe_at_old_arc_open_only_does_not_certify_entire_motion=h,
         no_motors_or_repository_changes=True)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
