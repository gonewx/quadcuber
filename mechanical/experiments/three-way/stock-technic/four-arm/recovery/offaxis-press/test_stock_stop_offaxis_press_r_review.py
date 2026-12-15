from pathlib import Path
import json,unittest
H=Path(__file__).resolve().parent

class Review(unittest.TestCase):
 def load(self):return json.loads((H/'stock-stop-offaxis-press-r-review.json').read_text())
 def test_first_real_touch_and_strict_bracket(self):
    j=self.load();self.assertEqual(j['state'],'PRESS_GAUGE_ONLY_CLAMP_REMAINS_HOLD')
    self.assertFalse(j['nominal_hard_unmatched'])
    self.assertEqual(j['existing_bore_center_UVW_mm'],[56.,-24.,-24.])
    self.assertTrue(j['old_true_crossbolt_location_U56_Vpositive8_is_distinct'])
    d=j['original_fixed_phi0_contact_seek']['exact_surface_encounters_including_touch']
    self.assertEqual(len(d),1);self.assertEqual(d[0]['ldraw'],['24316.dat','60483.dat'])
    self.assertAlmostEqual(d[0]['first_exact_encounter']['s_enter_mm'],18.4)
    self.assertFalse(j['strict_first_contact_bracket_not_permitted_overtravel'][1]['strict'])
    self.assertTrue(j['strict_first_contact_bracket_not_permitted_overtravel'][2]['strict'])
 def test_park_does_not_turn_into_servo_or_existing_integration_pass(self):
    j=self.load()
    self.assertAlmostEqual(j['separation_at_reached_park_excludes_guide_and_motor']['continuous_any_phi_separation_lower_bound_for_gauge_only_mm'],3.418364054676232)
    d=j['old_fork_unmodified_diagnostic_if_both_concepts_shown_simultaneously_not_an_installation']['strict_against_parked_fork']
    self.assertEqual(d[0]['ldraw'],['24316.dat','3705.dat'])
    self.assertTrue(j['whole_arm_phi_anti_torque_needs_positive_index_or_drivetrain_not_this_gauge'])
 def test_layer_and_stroke_are_conditional_budgets(self):
    j=self.load()
    d=j['same_legacy_fixture_layer_only_geometric_budget']
    self.assertTrue(d['scenario_is_not_manufacturing_tolerance'])
    self.assertAlmostEqual(d['tests'][0]['remaining_one_side_mm'],1.333333333333334)
    self.assertAlmostEqual(d['tests'][-1]['remaining_one_side_mm'],-1.0437428464062481)
    self.assertLess(j['existing_geekservo_8mm_crank_theoretical_max_before_any_link_angle_or_lost_motion_mm'],18.4)
    self.assertTrue(j['unpowered_unloaded_no_shoe_no_reaction_certificate'])
if __name__=='__main__':unittest.main()
