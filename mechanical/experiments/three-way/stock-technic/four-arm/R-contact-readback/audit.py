#!/usr/bin/env python3
"""Readback distinguishability with real original dry geometry and synthetic truths."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np

DIR=Path(__file__).resolve().parent
PACKAGE=DIR/'SOURCE-SHA256SUMS'
BASE="dd9887f89cb694b91a218a5c93368be3f4a5aa34"
INPUTS={}
def read_original(repo):
    names={}
    for line in PACKAGE.read_text().splitlines():
        sha,path=line.split('  ',1)
        b=(repo/path).read_bytes()
        assert hashlib.sha256(b).hexdigest()==sha,(path,'source changed')
        names[path]=sha
        if path.endswith((".md",".js",".py")):INPUTS[path]=b.decode()
    assert {x.name for x in (repo/'mechanical/parts').glob('*.dat')}=={Path(n).name for n in names if n.startswith('mechanical/parts/')},'Unexpected native part overlay'
    sys.dont_write_bytecode=True
    s=importlib.util.spec_from_file_location('contact_readback_original_C',repo/'mechanical/candidate.py')
    module=importlib.util.module_from_spec(s);s.loader.exec_module(module)
    return module

def lower_gap(T):
    return float(T[...,1].min()-28.)
def upper_gap(T):
    return float(-28.-T[...,1].max())
def clip(poly,axis,p,s):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        u,v=s*(a[axis]-p),s*(b[axis]-p)
        if u>=0.:out.append(a)
        if u*v<0.:out.append(a+(b-a)*u/(u-v))
    return out
def overlap(T):
    lo=[56./6.+1.e-7,-28.+1.e-7,-28.+1.e-7]
    hi=[28.-1.e-7,28.-1.e-7,28.-1.e-7]
    for i,t in enumerate(T):
        if np.any(t.max(0)<lo)or np.any(t.min(0)>hi):continue
        p=list(t)
        for j in range(3):
            p=clip(clip(p,j,lo[j],1),j,hi[j],-1)
            if not p:break
        if p:
            return dict(i_native_triangle_zero_based=i,strict_native_triangle_point=np.mean(p,axis=0).tolist())
    return None

def crown(T,k):
    a=T.reshape(-1,3);ix=np.flatnonzero(np.isclose(a[:,2],k*3.,atol=1e-9))
    i=int(ix[np.argmin(a[ix,1])])
    return i,a[i]
def check_native(C):
    old=dict(enumerate(C.state_parts({}),1));L=C.world(old[145]);U=C.world(old[154])
    assert old[145].name==old[154].name=='50945_nominal.dat'
    # Deliberately modify only previously unobserved contact side of the
    # mathematical crown proxy. This is a falsifier, not a tire deformation law.
    hidden=np.clip((U[...,1]+34.)/6.,0.,1.)
    Q=U.copy();Q[...,1]-=.42*hidden**2
    stock_mesh=C.mesh('50945_nominal.dat')*.4
    rotate_quarter_around_tire_local_W=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
    sig=lambda X:sorted(tuple(sorted(tuple(v)for v in np.round(g,9)))for g in X)
    assert len(stock_mesh)==576 and sig(stock_mesh)==sig(stock_mesh@rotate_quarter_around_tire_local_W.T)
    equal=[]
    for side in (-1,1):
        i,z=crown(U,side);j,t=crown(Q,side)
        assert i==j and np.array_equal(z,t)
        equal.append(dict(side_W=side,actual_old_tire_native_triangle_zero_based=i//3,vertex=i%3,
                   both_counterfactual_true_UVW_mm=z.tolist(),same_visibility_observable_at_selected_old_proxy_point_only=True))
    a0,a1,b0=overlap(U),overlap(Q),overlap(L)
    assert a0 and b0 and not a1 and upper_gap(Q)>.115 and upper_gap(U)<-.304
    return dict(old_wheel_ids=[145,154],left_model_input_is_unchanged=True,
      identical_original_tire_visible_crown_proxies=equal,
      unlabeled_stock_tire_true_mesh_quarter_rotation_about_local_tire_axis_has_the_same_unordered_triangle_geometry_at_nine_decimals=True,
      quarter_spin_triangle_count=len(stock_mesh),
      roll_of_tire_material_about_its_OEM_axle_is_not_original_head_world_U_roll=True,
      potentially_hidden_tread_only_modified_when_original_V_above_minus34_mm_in_synthetic_foil=True,
      candidate_is_not_a_measured_elastic_shape_or_complete_camera_image_equivalence=True,
      geometric_plane_gap_control_mm=[lower_gap(L),upper_gap(U)],
      geometric_plane_gap_hidden_upper_off_mm=[lower_gap(L),upper_gap(Q)],
      strict_ideal_box_witness_control_lower=b0,strict_ideal_box_witness_control_upper=a0,
      strict_ideal_box_witness_upper_off=a1)

def source_receipts():
    d='mechanical/experiments/three-way/four-arm/'
    checks={
      "four_arm_BOM_scope_excludes_grip_force_sensor":(d+'README.md',"保持力传感器或驱动板"),
      "four_arm_numerical_force_not_verified":(d+'runtime.js','physicalForceVerified:false'),
      "four_arm_AB_PIO_and_PWM_mapping_not_contact":('wiring/spec.py','编码器 A/B、舵机、PIO 状态机'),
      "physical_EV3_Bench_input_counts_converted_to_degrees":('firmware/pico/arm_test.py','return self.enc.count() * self.deg_per_count'),
      "R_arm_uses_PWM_signal":('firmware/pico/config.py',"'SERVO': 8"),
    }
    a={}
    for k,(file,s) in checks.items():
        hit=[i for i,l in enumerate(INPUTS[file].splitlines(),1)if s in l]
        assert hit,(file,s)
        a[k]=dict(repo_file=file,original_line_number=hit[0])
    return a

def classify(F,head_start_local_deg,head_end_local_deg,layer_start_local_deg,layer_end_local_deg,threshold):
    force_e=.05
    q=[(max(0.,f-force_e),f+force_e)for f in F]
    floor=.20
    below=[j for j,(l,u)in enumerate(q)if u<floor]
    above=[j for j,(l,u)in enumerate(q)if l>floor]
    s=(layer_end_local_deg-layer_start_local_deg)-(head_end_local_deg-head_start_local_deg)
    # Two endpoints and two independent angle coordinates = four readings.
    pixel_or_actual_pose_e=.07
    two_ends_time_e=2*.003*20.
    separate_axis_reference_e=.03
    err=4*pixel_or_actual_pose_e+two_ends_time_e+separate_axis_reference_e
    gap=[max(0.,abs(s)-err),abs(s)+err]
    return dict(normalized_force_interval_for_demo_only=q,definitely_below_hypothetical_normal_floor_tire_indices=below,
        definitely_above_normal_floor_tire_indices=above,angle_change_signed_layer_minus_postgear_head_deg=s,
        signed_residual_absolute_interval_deg=gap,phase_gate="reject-relative-motion"if gap[0]>threshold else ("bounded-small-only"if gap[1]<threshold else "indeterminate"),
        independent_phase_detection_not_direct_tire_slip_or_contact=True)

def cases():
    r0=classify([1.,1.],0.,12.,0.,12.,.20)
    r1=classify([2.,0.],0.,12.,0.,12.,.20)
    r2=classify([1.,1.],0.,12.,0.,11.3,.20)
    assert r0['angle_change_signed_layer_minus_postgear_head_deg']==r1['angle_change_signed_layer_minus_postgear_head_deg']==0.
    assert r1['definitely_below_hypothetical_normal_floor_tire_indices']==[1]and r0['phase_gate']==r1['phase_gate']=='indeterminate'
    assert r2['phase_gate']=='reject-relative-motion'and r2['definitely_above_normal_floor_tire_indices']==[0,1]
    return dict(hypothetical_only_normal_floor_and_angular_reject_scale_not_the_machine=dict(
           per_tire_normal_floor_normalized=0.2,per_tire_normal_halfwidth_normalized=.05,
           phase_four_individual_reading_halfwidth_deg=.07,
           phase_independent_relative_axis_registration_halfwidth_deg=.03,
           max_angular_rate_example_deg_per_s=20.,each_of_two_synchrony_offsets_example_s=.003,
           angular_residual_reject_threshold_example_deg=.20),
       same_crown_observation_same_old_control_commands_and_zero_residual_not_a_pass=dict(
           control_both_load=r0, hidden_top_loses_load=r1,identical_force_sum_normalized=2.,
           other_support_may_supply_unaudited_vertical_and_moment_reactions=True,
           vertical_only_example_for_unit_weight4_N_lower_minus_N_upper_then_remaining_support=[4.,2.]),
       two_pads_still_carry_demo_load_with_detected_phase_disagreement=r2)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=DIR.parents[5]);a=p.parse_args()
    C=read_original(a.base.resolve())
    out=dict(base=BASE,source_manifest_sha256=hashlib.sha256(PACKAGE.read_bytes()).hexdigest(),
             status="HOLD_USE_ACTUAL_LAYER_AND_POST_GEAR_HEAD_RELATIVE_PHASE_TO_REJECT_TRANSFER_NOT_TO_CERTIFY_CONTACT",
             native_truth_counterexample=check_native(C),explicit_frozen_source_channel_receipts=source_receipts(),
             decision_counterexamples=cases(),
             optical_readable_actual_arm_feature_and_asymmetric_actual_layer_feature_and_non_target_cube_reference_required=True,
             same_camera_means_shared_uncertainties_even_if_distinct_physical_quantities=True,
             no_force_sensor_calibration_camera_device_pressure_record_or_hardware_actions_asserted=True)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
