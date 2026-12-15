#!/bin/sh
set -eu
D=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
R=${1:?root}; Lo=${2:?464 mesh all--.4}; Zero=${3:?464 mesh all-0}; Hi=${4:?464 mesh all-.25}
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT HUP INT TERM
node "$D/rocker-native.cjs" "$R" > "$W/native.json"
cmp "$W/native.json" "$D/rocker-native-tailcap.json"
python -B "$D/station-input-rocker.py" "$R" "$Lo" "$Zero" "$Hi" "$W/native.json" "$W/rocker.json"
cmp "$W/rocker.json" "$D/station-input-rocker-tailcap.json"
python - "$W/rocker.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['stand_motion_mm']==d['layer_commits']==0 and not d['allow_power']
for a,s in d['side_by_side_geometry'].items():
 half=s['native_32526_double_fixed_bearing_branch']
 assert len(half['known_station_mount_intersections'])==14 and not half['other_station_mount_intersections']
 for l in half['frictionless_axial_retention_refusal']:
  if l['assumed_turning_axle_unrestrained_shift_signed_mm']==-16:
   assert l['bearing_full_axial_overlap_each_mm']==[0.,0.]
 samples=s['station_face_on_true_32140_relation']
 assert len(samples)==83 and sum(1 for h in samples if h['true_tangency_vertices']==4)==3
 assert all(not h['other_rigid_contact_new_station_members'] and not h['unexplained_rigid_my_parts'] and not h['unexpected_between_moving_rocker_and_intact_axle_cap'] for h in samples)
 guard=s['true_park_existing_X_slide_and_roll_against_station_pack_bounds']
 def lower(theta):
  return min(v['lower_radial_clearance_bound_mm'] for v in guard[theta] if v['lower_radial_clearance_bound_mm'] is not None)
 assert lower('0.0')==2.4884865 and lower('10.0')<0.
 cap=half['removable_outward_axial_cap_cad_not_loaded_fit']
 assert len(cap['named_fixed_pin_interfaces'])==7 and not cap['other_strict_fixed_tailcap_intersections']
 assert all(not x['unexpected'] for x in cap['service_installation_signed_samples'])
 assert all(not x['other_obstructions'] for x in cap['actual_pre_cap_axial_installation_shift_sweep'])
 ring={r['short_32002_forced_plus_X_mm']:r['ring_against_true_32523_only'] for r in cap['outer_stop_short_pin_molded_flange_material_not_friction_scan']}
 assert not ring[-.81] and ring[-.79] and ring[0.]
 fault=[v for v in cap['one_cap_fastener_loss_swing_unpowered_counterexample'] if abs(v['unloaded_cap_roll_degrees_about_survivor'])==90.]
 assert len(fault)==4 and all(not v['cap_jams_elsewhere'] and not v['against_axle_free_witness_plus12mm_postulated_after_pivot'] for v in fault)
 at={x['shaft_signed_free_drift_trial_mm']:x for x in cap['signed_axial_keeper_pressure_and_missing_bumper_tests']}
 f=[v['b'] for v in at[3.21]['intact_tailcap_contacts']]
 assert f==[a+'-station-axial-cap-short-32002-bumper']
 assert not at[3.21]['with_32002_bumper_removed_contacts']
 assert [v['b'] for v in at[8.0]['with_32002_bumper_removed_contacts']]==[a+'-station-axial-cap-32523']
 assert not at[24.0]['tailcap_not_tied_to_bearings_assumed_removed_not_deformed_geometry']
 assert not at[24.0]['rocker_hole_conservative_axial_overlap_discarding_1_mm_both_bevels']
 k=cap['park_with_cap_and_bumper_only_probe_full_X_and_roll']
 assert min(v['lower_radial_clearance_bound_mm'] for v in k if v['lower_radial_clearance_bound_mm'] is not None)==2.4884865
 assert all(not v['old_stator_could_overlap_AABB_candidates'] for v in k)
 print(a,'verified support, park bounds, cap and loss invariants independently')
PY
