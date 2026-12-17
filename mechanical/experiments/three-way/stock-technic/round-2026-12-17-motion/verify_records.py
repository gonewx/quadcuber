#!/usr/bin/env python3
"""Check exact archived numeric records and evidence invariants. No geometry loader or device."""
import hashlib,json,math,pathlib
P=pathlib.Path(__file__).resolve().parent

def frozen(name,sha):
    raw=(P/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha,name
    return json.loads(raw)

r=frozen('four-arm-R/stock-original-R-offset-vs-contact-regression.json','cadd39cbce3beeac1550f88951db8df43d8865c067128158db6cb8ba8b6b5d0a')
assert r['R_parts']==167 and r['newly_observed_physical_data'] is False
assert r['all_results_no_real_contact_pressure_friction_torque_or_drop_claim'] and len(r['rows'])==7
A,B,C,D,E,F,G=r['rows']; assert [z['name'][0] for z in r['rows']]==list('ABCDEFG')
assert A['parked_W_neighbor_hard_sweep_margin_lower_mm']==B['parked_W_neighbor_hard_sweep_margin_lower_mm']
assert round(A['parked_W_neighbor_hard_sweep_margin_lower_mm'],6)==.633235
assert D['parked_W_neighbor_true_hard_overlap']
assert [t['true_surface_vertex_edge_mid_or_centroid_at_start_inside_target_mm'] for t in A['active_56_R_tire_cases']]==[t['true_surface_vertex_edge_mid_or_centroid_at_start_inside_target_mm'] for t in B['active_56_R_tire_cases']]
assert any(math.isclose(t['strongest_V_plane_separation_lower_bound_mm'],.195729,abs_tol=1e-6) for t in B['active_56_R_tire_cases'])
q=frozen('model-records/single-side-geometry.json','1dd5dbbadcd01bb24c466c5ba4334ee6f1fa695e05a43ecc950bb5ceb2ecb8dd')
assert len(q['results'])==8 and {w['sign'] for w in q['results']}=={-1,1}
for w in q['results']:
    assert sorted((w['left_height_mm'],w['right_height_mm']))==[0,34]
    assert abs(w['first_strict_sample_deg'])=={56:.95,55:2.125}[w['ideal_axis_aligned_input_width_mm']]
    assert all(p['point_distance_to_nearest_box_plane_mm']>0 for p in w['witness'].values())
n=frozen('model-records/two-side-necessary.json','5942ff08c3eb16479bc51cf866f351b80c4017b919cf45515311744525aadad1')
assert n['model_sha256']==q['model_sha256'] and n['no_proof_of_existing_mechanical_cross_link']
for w in n['proof_per_side']:
    assert w['shift_for_zero_touch_mm']==32 and w['true_vertex_world_no_lift_mm'][1]==-4
    assert w['witness_vertex_xz_radius_mm']<n['quarter_yaw_union_xz_radius_mm']
c=frozen('model-records/rear-crossbeam-native.json','2d3e8aa231b21534caa1ac5ab0afb91678b23830ef024bcb4c5b215990cbc6a3')
assert c['frozen50']==q['model_sha256'] and c['part_count']==12 and not c['physicalAcceptance']
assert len(c['stationary_expected_named_stock_fit_pairs'])==16
assert math.isclose(c['min_continuous_Y_sweep_AABB_axis_separation_to_frozen_fixed_plus_outer_rails_mm'][0],.4)
assert all(not z['may_permit_B'] for z in c['jam_motion_constraints_not_real_load_fixtures']) and c['hardwareCommands']==0
fall=c['synchronized_fall_from_plus34_with_cube_fixed_yaw_collision']
assert set(fall)=={'-1','1'} and all(w['first_strict_grid_common_lift_mm']==31.75 and w['proof'] for w in fall.values())
print('7 R cases, 8 strict single-side geometry witnesses, 2 separate lift obligations, 12 stock bridge pieces; saved data only / HOLD')
