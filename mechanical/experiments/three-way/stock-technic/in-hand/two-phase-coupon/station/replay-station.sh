#!/bin/sh
set -eu
D=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
R=${1:?repository root}
L=${2:?464 part all--.4 mesh}
Z=${3:?464 part all-0 mesh}
P=${4:?464 part all-.25 mesh}
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT HUP INT TERM
python -B "$D/station-stock-roller.py" "$R" "$L" "$Z" "$P" "$W/station-stock-roller.json"
cmp "$W/station-stock-roller.json" "$D/station-stock-roller.json"
python - "$W/station-stock-roller.json" <<'PY'
import json,sys
p=json.load(open(sys.argv[1]))
assert p['stand_motion_mm']==p['layer_commits']==0 and not p['allow_stand_release'] and not p['allow_power']
for a,r in p['sides'].items():
 rec=r['index0_stock_shoe_bearing_normal_geometry']
 assert len(rec)==27
 for q in rec:
  assert len(q['coincident_top_witness_mm'])==4 and q['contact_normal_world']==[0,1,0]
  w=q['signed_collision_samples']
  assert all(not s['on_4519_unmounted_station_axle'] for s in w)
  assert not w[0]['on_true_wheel_at_current_shoe_loaded_poses'] and not w[1]['on_true_wheel_at_current_shoe_loaded_poses']
  assert [v['b'] for v in w[2]['on_true_wheel_at_current_shoe_loaded_poses']]==[a+'-level-moving-keyed-upright-80']
 p0=r['retract_positions_considered']['-80.0']
 assert min(t['lower_clearance_mm'] for v in p0.values() for t in v)==2.4497869
 assert all(t['full_static_translation_over_0_to_40_mm_stator_AABB_proven'] and not t['strict_contacts_against_fixed_and_stator_index0_x0'] and t['opposite_sliding_x_separation_lower_bound_mm']>0
   for v in p0.values() for t in v)
 t56=r['fixed_anchor_fixture_without_transom_or_roller_attached']
 assert len(t56['inventory'])==5 and len(t56['named_stock_snap_interfaces'])==6 and not t56['unknown_stationary_strict_intersections']
 t72,t96=r['stationary_stock_transom_geometry_or_rejections_not_a_roller_guide']
 assert t72['transom_signed_x_mm']==72.
 h=[w for x in t72['unpowered_candidate_insertion_direction_only'] for w in x['unknown_intersections']]
 assert any(w['b']==a+'-fixed-inner-pillar-1' for w in h)
 assert t96['transom_signed_x_mm']==96.
 assert len(t96['fixed_inventory_geometry'])==10 and len(t96['named_stock_fits'])==12 and not t96['unexpected_static_strict_intersections']
 assert all(not q['unknown_intersections'] for q in t96['unpowered_candidate_insertion_direction_only'])
 g=t96['stationary_crossbeam_itself_old_drive_and_rotors_full_signed_travel']
 assert g['all_stationary_fixture_vs_stator_0_to_40_clear_by_AABB'] and g['lowest_radial_clearance_bound_mm_where_any_axial_overlap']==20.4497869
 assert t96['still_no_roller_motion_guide_no_positive_shoe_latch']
 print(a,'27 signed contacts, probe-only retraction, bracket, 96 ladder and 72 insertion refusal verified')
PY
