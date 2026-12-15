#!/usr/bin/env python3
"""Factory-only gripper screening, never hardware release. Python standard library."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path


def radial_stock_wheel(width=56, wheel_radius=7, preload=.3, carrier_radius=3.6, reserve=.5):
    # Ideal geometric contact patch on a circular tire; not its rubber stress model.
    half=width/2
    y=half+wheel_radius-preload
    swept=math.hypot(half,half)
    x_min=math.sqrt(max(0,(swept+carrier_radius+reserve)**2-y*y))
    x_max=half-reserve-math.sqrt(2*wheel_radius*preload-preload*preload)
    return {'min_abs_x_for_support_circle_outside_mm':x_min,'max_abs_x_for_inside_contact_mm':x_max,
            'interval_exists':x_min<=x_max,'nominal_reserve_mm':reserve}


def ideal_halfstrip(width, roll_lever, offset=0, roll_abs_deg=0, bulge=0):
    bound=abs(math.radians(roll_abs_deg))
    a=min(bound,math.atan2(roll_lever,width/2))
    return 56/6 - abs(offset) - (width/2*math.cos(a)+roll_lever*math.sin(a)) - bulge


def stock_drawing_screen():
    return {
      'basis':'Nominal supplier community LDraw geometry with analytic screens. No physical assumption about fit/load/tolerance.',
      'A_10197_axis':{'drawing_stub_length_mm':7.8,'spacer_32123a_mm':4,'wheel_bush_32123a_mm':4,
          'head_retention_engagement_cad_mm':3.8,'ideal_extra_half_bush_cannot_fit':True,
          'historical_native_model_not_current':{
            'hard_nominal_margin_mm':3.90,'rubber_nominal_margin_mm':2.34,
            'hard_2mm_3deg_mm':1.98,'rubber_2mm_3deg_mm':-1.11}},
      'B_45590':{'ldraw_box_mm':[15.200185,7.200185,8.0],'local_through_bore_length_mm':8.0,
          'local_parallel_hole_center_pitch_mm':8.0,
          'cross_layer_if_line_Y_axles_X_mm':7.200185,
          'cross_layer_if_axles_Z_mm':8.0,
          '24316_nominal_stop_flange_diameter_mm':6.4,'24316_shoulder_to_end_including_tip_bevel_mm':23.0,
          'illustrative_raw_lengths_8_rubber_plus_4_thin_crosshole_plus_8_mount_mm':20.0,
          'illustrative_tail_remains_including_bevel_mm':3.0,
          'example_not_actual_actuator_offset_mm':1.0,'example_not_actual_roll_error_deg':2.0,
          'representative_roll_lever_only_not_exact_mesh_mm':34.0,
          'example_rubber_analytic_strip_no_bulge_margin_mm':ideal_halfstrip(7.200185,34,1,2),
          'example_axle_stop_analytic_6p4_strip_margin_mm':ideal_halfstrip(6.4,34,1,2)},
      'old_wheel_support_moving_outside_radial_sweep_illustration':{
          'inputs_not_measured':{'cube_mm':56,'wheel_R_mm':7,'projection_into_ideal_cube_mm':.3,
                                 'hard_support_circle_R_mm':3.6},
          'zero_reserve':radial_stock_wheel(reserve=0),
          'half_mm_on_both_faces':radial_stock_wheel()},
      'physical_acceptance':False,
    }


def evaluate_measurements(data):
    results=[]
    def check_reason(x,key,req):
        if req=='true':return None if x.get(key) is True else key
        v=x.get(key)
        return None if type(v) in (int,float) and math.isfinite(v) and (v>0 if req=='pos' else v>=0) else key
    positive=('r_min_mm','min_each_contact_preload_N','max_preload_without_cross_layer_or_structure_damage_N',
              'mu_dry_lower_bound','retention_and_locked_shoe_proof_N','required_safety_factor')
    nonnegative=('max_combined_holding_load_N','max_layer_or_anchor_torque_Nm')
    for row in data['cases']:
        witnesses={'front_positive_stop','rear_positive_stop','stop_fixed_to_root_against_both_direction_loads',
                   'paired_contacts_confirmed','dry_unmodified_original_parts','absolute_support_pose_confirmed',
                   'torque_witness_covers_this_exact_joint_and_direction','bounded_contact_load_shares_confirmed',
                   'independent_catch'}
        miss=sorted([y for k in witnesses if (y:=check_reason(row,k,'true'))]+
                    [y for k in positive if (y:=check_reason(row,k,'pos'))]+
                    [y for k in nonnegative if (y:=check_reason(row,k,'nonneg'))])
        shares=[];issues=[]
        for k in ('largest_weight_share','largest_torque_share'):
            v=row.get(k)
            if type(v) not in (float,int) or not math.isfinite(v) or not 0<v<=1:
                miss.append(k)
            else:shares.append(v)
        if isinstance(row.get('required_safety_factor'),(int,float)) and row['required_safety_factor']<1:
            miss.append('required_safety_factor_at_least_one')
        if row.get('confirmed_contact_lost') is True:
            results.append({'case':row['id'],'status':'HOLD_CONTACT_LOST','missing':miss})
            continue
        if row.get('evidence')!='MEASURED' or not row.get('evidence_note'):
            miss.append('dated_measured_fixture_record')
        if miss:
            results.append({'case':row['id'],'status':'HOLD_MISSING_EVIDENCE','missing':miss})
            continue
        fw=row['max_combined_holding_load_N']*shares[0]
        ft=row['max_layer_or_anchor_torque_Nm']*1000*shares[1]/row['r_min_mm']
        demand=row['required_safety_factor']*(fw+ft)
        pre=demand/row['mu_dry_lower_bound']
        if row['min_each_contact_preload_N']<pre:issues.append('insufficient_preload_lower_bound')
        if row['max_preload_without_cross_layer_or_structure_damage_N']<pre:issues.append('no_verified_safe_force_window')
        if row['retention_and_locked_shoe_proof_N']<demand:issues.append('insufficient_tangential_or_retention_proof')
        results.append({'case':row['id'],'pure_arithmetic_preload_lower_N':pre,'combined_demand_N':demand,
                        'issues':issues,'status':'HOLD_FORCE_BUDGET' if issues else 'MEASURED_BUDGET_ONLY_NOT_RELEASE'})
    return {'assumption':'Largest shares, moments and holding need measured for the same load direction. Load and torque spend the same traction. This does not approve whole-machine motion.',
            'status':'HOLD_NOT_RELEASED','physical_acceptance':False,'cases':results}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bench',type=Path)
    a=p.parse_args()
    result=evaluate_measurements(json.loads(a.bench.read_text(encoding='utf-8'))) if a.bench else stock_drawing_screen()
    print(json.dumps(result,indent=2,ensure_ascii=False))
