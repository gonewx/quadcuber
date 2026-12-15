#!/bin/sh
set -eu
D=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
R=${1:?absolute checkout root}
L=${2:?original 464 low-steady all--.4.json}
N=${3:-"$D/../rocker/rocker-native-tailcap.json"}
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT HUP INT TERM
python -B "$D/dual-42610-seat-audit.py" "$R" "$L" "$N" "$W/dual-seat.json"
cmp "$W/dual-seat.json" "$D/dual-42610-bilateral-grooves-audit.json"
python - "$W/dual-seat.json" <<'PY'
import json,sys
q=json.load(open(sys.argv[1]))
assert not q['enable_power'] and not q['enable_deliberate_shaft_release']
assert q['old_centre_stand_motion_mm']==q['layer_commits']==0
for side,t in q['x_arms'].items():
 x=t['independent_each_groove_two_axial_walls_no_other_blocker_and_synthetic_tolerances']
 assert len(x)==84 and sum(bool(r['both_molded_head_walls_sampled_with_neutral_clear']) for r in x)==62
 assert sum(not r['clear_at_exact_neutral'] for r in x)==22
 def pure(s):
  return not any(s[k] for k in ('assumed_relative_radial_error_mm','assumed_relative_tangential_error_mm',
   'assumed_relative_axial_error_mm','relative_15462_roll_deg'))
 k=[a for a in x if pure(a)]
 assert len(k)==2
 assert all(a['clear_at_exact_neutral'] and a['negative_X_first_sample']['shaft_signed_relative_to_groove_X_mm']==-.5
  and a['positive_X_first_sample']['shaft_signed_relative_to_groove_X_mm']==.5 for a in k)
 sr=t['real_grooved_wheel_side_entry_synchronized_position_without_stator_hold_or_elastic_fit']
 assert sum(s['radial_insertion_possible_at_every_discrete_sample'] for s in sr)==18
 for s in sr:
  if s['target_flange_axial_error_mm']==0.:
   assert s['radial_insertion_possible_at_every_discrete_sample']==(abs(s['shaft_relative_axial_phase_mm'])<=.25)
 ss=t['one_isolated_stock_mid_journal_dual_spindle_seat_rejection']
 assert len(ss)==2
 for each in ss:
  at={r['co_motion_true_own_wheel_plus_own_shoulder_spindle_axial_mm']:r
     for r in each['signed_reverse_and_forward_load_direction_geometry_only']}
  assert at[-.41]['single_remaining_wheel_static_32526_hardware_intersections']
  for d in [12.,24.]:
   assert not at[d]['single_remaining_wheel_static_32526_hardware_intersections']
   assert not at[d]['single_remaining_spindle_static_32526_hardware_intersections']
  assert at[24.]['axial_overlap_each_ordinary_through_bearing_not_force']==[0.,6.6]
 assert all(not v['rigid_collisions'] for v in t['single_remaining_if_its_own_bilateral_fixed_support_absent_co_translation_loss'])
 print(side,'N−1 groove contact only; stock independent seat reject confirmed')
PY
