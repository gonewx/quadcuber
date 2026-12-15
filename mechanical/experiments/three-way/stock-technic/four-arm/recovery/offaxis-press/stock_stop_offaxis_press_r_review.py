"""Single native unpowered station gauge: one real off-axis heel, no built holding latch."""
import argparse,math
from pathlib import Path
import numpy as np
import stock_split_radial_input_fork_r as R
from bare_s1_full import save_atomic
from s1_g24_r2_b5_envelope import best_radius
D=R.D;G=D.G;Q=D.Q;J=D.J;H=D.H
Q_LOCAL=np.array([56.,-24.,-16.])
HOLE=np.array([56.,-24.,-24.])
HEEL_BORE=np.array([56.,-24.,-16.])
U64_HEEL=np.array([64.,-24.,-16.])
PARK_TIP_V=-46.

def orthogonal_options():
    b=8.; h=56./6.; r=28.*math.sqrt(2)
    results=[]
    for e,t in ((0.,0.),(.8,1.),(1.,2.)):
        p=math.radians(t)
        allow=(h-e-r*math.sin(p))/math.cos(p)
        results.append(dict(scenario_e_abs_mm=e,starting_roll_abs_deg=t,
           remaining_one_side_mm=h-(e+b*math.cos(p)+r*math.sin(p)),
           full_rigid_width_upper_budget_mm=allow*2.,
           full_rigid_width_leaving_half_mm_reserve=2.*(allow-.5/math.cos(p))))
    return dict(nominal_cube_56mm_layer_half_width_mm=h,legacy_fork_width_mm=16.,
       relative_layer_axis_offset_roll_width_sufficient_not_necessary=True,
       lever_sensitivity_mm=r,scenario_is_not_manufacturing_tolerance=True,tests=results)

def build(base,pub):
    Q.setup(base,pub);D.statrot.cache_clear()
    s,rr,lock,t,_=R.dock()
    heel=D.add('real-60483-off-axis-contact-heel','60483',U64_HEEL,np.array([[0,0,-1],[-1,0,0],[0,1,0]],float),14)
    pin=D.add('real-2780-heel-W-pivot','2780',[56.,-24.,-20.],D.RW,8)
    pad=D.add('24316-off-axis-press-gauge','24316',[64.,-58.,-16.],np.array([[0,1,0],[1,0,0],[0,0,-1]],float),14)
    pusher=D.pose(pad,[0.,PARK_TIP_V-float(pad['triangles_mm'][...,1].max()),0.])
    anchor=next(x for x in rr if x['id']=='rotor-side-64179--1')
    # 60483 has round eye at z+8 after rotation. Its other keyed eye is
    # not a second joint. Neither round pivot shares the real U56/V+8 lock.
    fit={frozenset((pin['id'],x['id']))for x in [anchor,heel]}
    env=s+rr+[lock,t]
    z=D.near([heel,pin],env+[heel,pin])
    out=dict(scope=__doc__,state='PRESS_GAUGE_ONLY_CLAMP_REMAINS_HOLD',source=G.REF,
       platform_or_old_lock_models_unchanged=True,unpowered_unloaded_no_shoe_no_reaction_certificate=True,
       existing_rotor_side_id=anchor['id'],existing_bore_center_UVW_mm=HOLE.tolist(),
       actual_rotor_bore_radial_profile_mm=D.zone(anchor['id'],anchor['triangles_mm'],2,HOLE),
       separate_heel_round_bore_center_UVW_mm=HEEL_BORE.tolist(),
       actual_heel_bore_radial_profile_mm=D.zone(heel['id'],heel['triangles_mm'],2,HEEL_BORE),
       old_true_crossbolt_location_U56_Vpositive8_is_distinct=True,
       real_interface_pieces={x['id']:dict(native_id=x['part_id'],origin_UVW_mm=x['origin_mm'].tolist())
                             for x in (heel,pin,pusher)},
       nominal_hard_unmatched=[y for y in z if frozenset(y['ids'])not in fit],
       positive_oem_diagnostics_contact=[y for y in z if frozenset(y['ids'])in fit],
       bench_gauge_pusher_no_modeled_fixed_actuator_guide_or_automatic_lock=True,
       original_fixed_phi0_contact_seek=D.exact_along([pusher],env+[heel,pin],1,1.,22.,[]))
    out['strict_first_contact_bracket_not_permitted_overtravel']=[
       dict(UVW_plus_V_pressed_mm=x,strict=D.strict(D.pose(pusher,[0.,x,0.])['triangles_mm'],heel['triangles_mm']))
       for x in (18.39,18.4,18.41,18.5)]
    radius=min(best_radius(list(v),0)[0] for v in pusher['triangles_mm'])
    old_radius=max(float(np.linalg.norm(a['triangles_mm'][...,[1,2]],axis=-1).max())for a in rr+[lock,t,pin])
    pivot_ball_bound=np.linalg.norm(Q_LOCAL[1:])+float(np.linalg.norm(heel['triangles_mm']-Q_LOCAL,axis=-1).max())
    out['separation_at_reached_park_excludes_guide_and_motor']=dict(
        genuine_parked_24316_native_minimum_radius_mm=radius,
        old_native_rotor_lock_pin_max_radius_mm=old_radius,
        added_heel_any_cant_angle_bound_from_real_pivot_mm=float(pivot_ball_bound),
        continuous_any_phi_separation_lower_bound_for_gauge_only_mm=radius-max(old_radius,pivot_ball_bound))
    parked,_=R.fork(-64.)
    out['old_fork_unmodified_diagnostic_if_both_concepts_shown_simultaneously_not_an_installation']={
       'strict_against_parked_fork':D.near([pusher],parked),
       'old_fork_not_removed_to_achieve_any_certified_mechanism_pose':True}
    local_angles=[]
    for theta in (0.,2.,5.,8.):
        a=math.radians(theta);C=np.array([[math.cos(a),-math.sin(a),0.],[math.sin(a),math.cos(a),0.],[0.,0.,1.]])
        def turn(x):return (x-Q_LOCAL)@C.T+Q_LOCAL
        hc=dict(heel,triangles_mm=turn(heel['triangles_mm']))
        h=D.near([hc],env)
        pc=D.exact_along([pusher],env+[hc,pin],1,1.,22.,[])
        local_angles.append(dict(local_about_W_deg=theta,scope='sample, not linked toggle',unexpected=h,
              first_fully_rigid_pusher_native_contact=pc['exact_surface_encounters_including_touch'][:1]))
    out['local_heel_angular_snapshots_no_hold_no_continuous_proof']=local_angles
    out['same_legacy_fixture_layer_only_geometric_budget']=orthogonal_options()
    out['existing_geekservo_8mm_crank_theoretical_max_before_any_link_angle_or_lost_motion_mm']=16.
    out['sixteen_mm_crank_minimum_ideal_deflection_deg_for_first_touch']=math.degrees(2.*math.asin(18.4/32.))
    out['whole_arm_phi_anti_torque_needs_positive_index_or_drivetrain_not_this_gauge']=True
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-stop-offaxis-press-r-review.json')
    a=p.parse_args();j=build(a.base,a.published_b5);save_atomic(a.output,j)
    for k in ('nominal_hard_unmatched','original_fixed_phi0_contact_seek','separation_at_reached_park_excludes_guide_and_motor','old_fork_unmodified_diagnostic_if_both_concepts_shown_simultaneously_not_an_installation','local_heel_angular_snapshots_no_hold_no_continuous_proof','same_legacy_fixture_layer_only_geometric_budget'):
       print(k,j[k])
