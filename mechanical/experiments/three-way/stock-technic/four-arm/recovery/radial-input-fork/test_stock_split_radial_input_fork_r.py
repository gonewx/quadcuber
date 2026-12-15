"""Frozen OEM radial fork continuity and original lock scoping regressions."""
import json,unittest
from pathlib import Path
H=Path(__file__).resolve().parent

def data():return json.loads((H/'stock-split-radial-input-fork-r.json').read_text())

class Radial(unittest.TestCase):
    def test_real_eight_stock_pieces_both_cheeks_and_two_rows(self):
        d=data()
        self.assertEqual(d['fork_stock_count'],8)
        self.assertEqual(d['nominal_mesh_only_untyped_strict'],[])
        self.assertEqual(len(d['nominal_typed_stock_fits']),44)
        for a in ('fork-6632-side--1','fork-6632-side-+1'):
            hs=[x for x in d['actual_holes_and_rows'] if x['cheek']==a]
            self.assertEqual([a['bore_centre_U_V_W_mm'][1] for a in hs],[8.,0.,-8.])
            self.assertGreater(hs[1]['radial_profile_range_mm'][0],2.35)
            self.assertLess(hs[0]['radial_profile_range_mm'][0],1.42)
        for a in d['two_real_anti_skew_bridges']:
            self.assertEqual(len(a['faces']),2)
            for s in a['faces']:
                self.assertGreater(s['nominal_flat_W_face']['mesh_intersection_areas_sum_mm2'],0.)
        for a in d['diagnostic_both_cheeks_are_actually_engaged_by_key_not_free']:
            self.assertEqual(len(a['strict']),2)

    def test_key_path_and_original_caps_independent_while_fork_docked(self):
        d=data()
        self.assertEqual({x['sign'] for x in d['key_full_straight_withdrawal_and_installation_two_sides']},{-1.,1.})
        for a in d['key_full_straight_withdrawal_and_installation_two_sides']:
            for k in ('removal','insertion'):
                self.assertFalse(a[k]['exact_surface_encounters_including_touch'])
                self.assertEqual(abs(a[k]['signed_travel_mm']),40.)
                self.assertEqual(a[k]['eligible_native_triangle_pairs'],0)
        for a in d['independent_axis_and_cap_removal_while_fork_docked']:
            self.assertFalse(a['cap_U_withdraw_excluding_only_its_native_anchor']['exact_surface_encounters_including_touch'])
            self.assertFalse(a['same_side_crossbolt_only_after_that_cap_removed']['exact_surface_encounters_including_touch'])
        for a in d['lock_remains_true_versus_false']:
            self.assertTrue(a['through_actual_middle_and_ear'])
            self.assertFalse(a['false_lock_W40_outside_middle'])

    def test_continuous_actual_out_and_back_aabb_not_pose_samples(self):
        d=data()['fork_out_and_back_with_key_carried_away_and_crossbolt_still_closed']
        self.assertTrue(d['original_anchored_bearing_mesh_unchanged'])
        for k,a in [('out',-64.),('back',64.)]:
            m=d[k]
            self.assertEqual(m['axis'],'V')
            self.assertEqual(m['signed_travel_mm'],a)
            self.assertGreater(m['all_nondesignated_pairs'],200)
            self.assertEqual(m['eligible_native_part_pairs'],0)
            self.assertFalse(m['exact_surface_encounters_including_touch'])
            q=m['five_smallest_conservative_boxes'][0]
            self.assertEqual(q['moving'],'fork-spacing-tube-V0')
            self.assertEqual(q['stationary'],'slide-32523-shuttle')
            self.assertAlmostEqual(q['minimum_distance_lower_bound_mm'],.4)

    def test_adverse_signed_first_contact_does_not_assume_manufacturing_tolerance(self):
        d=data()
        a=d['first_forbidden_travel_toward_fork_from_indexed_zero']['exact_surface_encounters_including_touch'][0]
        self.assertEqual(a['ids'],['fork-spacing-tube-V0','slide-32523-shuttle'])
        self.assertGreaterEqual(a['first_exact_encounter']['s_enter_mm'],.4-1.e-8)
        self.assertTrue(d['past_dock_adverse_native_fit_scenarios_not_tolerances'][-1]['strict'])
        self.assertTrue(d['no_measured_stiffness_torque_preload_retention_or_backlash'])

    def test_park_bound_and_guard_are_scoped(self):
        d=data()
        self.assertTrue(d['unpowered_single_R_fixture_no_cube_grip_or_actuator_integration'])
        a=d['all_angle_park_reached_by_real_nominal_path']
        self.assertAlmostEqual(a['continuous_parked_fork_only_lower_gap_mm'],8.0706939544504)
        self.assertFalse(d['parked_against_native_fixed_stator_no_contact']['exact_surface_encounters_including_touch'])
        b=d['unchanged_orthogonal_cube_guard']
        self.assertGreater(b['unchanged_mount_and_lock_minimum_mesh_U_mm'],b['guard_U_mm'])
        self.assertGreater(b['rotary_fork_minimum_mesh_U_through_path_mm'],b['guard_U_mm'])

    def test_mpd_tracks_natively_reachable_and_foil_states_separately(self):
        p=(H/'stock-split-radial-input-fork-r.mpd').read_text()
        self.assertEqual(p.count('0 FILE radial-fork-r-'),7)
        self.assertIn('0 FILE radial-fork-r-03-midway-radial-out.ldr',p)
        self.assertIn('This is a control, not a locked or a use pose',p)
        for id in ('18938','18939','39793','64179','6632','62462','3705','6558','32123a','18654'):
            self.assertIn('0 FILE '+id+'.dat',p)

if __name__=='__main__':unittest.main()
