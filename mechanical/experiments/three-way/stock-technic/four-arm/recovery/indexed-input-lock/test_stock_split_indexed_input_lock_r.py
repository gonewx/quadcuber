"""Indexed input prototype: genuine locks and separate rejected release paths."""
from pathlib import Path
import json,unittest
H=Path(__file__).resolve().parent
def dat():return json.loads((H/'stock-split-indexed-input-lock-r.json').read_text())
class Indexed(unittest.TestCase):
 def test_stock_cage_and_true_false_hard_walls(self):
    D=dat(); self.assertFalse(D['nominal_assembly_strict_native_unmatched'])
    self.assertEqual(len(D['actual_nominal_fit_evidence']),44)
    z={x['attempted_unpowered_axial_translation_mm']:x for x in D['same_tongue_true_versus_false_two_direction_stop']}
    for nm in(-.25,.25):
      self.assertTrue(z[nm]['locked_original_same_clock_strict_hard'])
      self.assertFalse(z[nm]['partly_inserted_shaft_does_not_cross_middle_w_false_control'])
    self.assertFalse(z[0.]['locked_original_same_clock_strict_hard'])
 def test_independent_true_end_stops_and_axial_snap_witnesses(self):
    D=dat();w={x['locked_shaft_attempted_W_shift']:x['hard_with_actual_endstop'] for x in D['true_endcap_retention_against_W_escape']}
    for v in(-.4,.4):self.assertFalse(w[v])
    self.assertEqual(len(w[-.6]),1);self.assertEqual(len(w[.6]),1)
    for c in D['independent_18654_cap_itself_native_positive_axial_and_snap_checks']:
      self.assertGreater(c['original_face_U52']['mesh_intersection_areas_sum_mm2'],8.3)
      x={p['deliberate_U_cap_motion_mm']:p for p in c['movement_with_pin_fixed_in_the_anchor']}
      self.assertTrue(x[.1]['strict_native_pin_capture'])
      self.assertTrue(x[-.4]['strict_native_backing_hard_32526_face'])
 def test_both_sides_independent_local_cap_and_crossbolt_removal(self):
    D=dat();z=D['separate_pin_connector_withdraw_two_sides']
    self.assertEqual({x['sign']for x in z},{-1.,1.})
    for x in z:
      for k in ('end_cap_1step_actual_U_withdraw','lock_bolt_true_W_withdraw_after_same_side_cap_removed','input_cross_key_W_withdraw_with_locked_tongue'):
         self.assertFalse(x[k]['exact_surface_encounters_including_touch'])
 def test_do_not_fake_fork_release_via_parked_margin(self):
    q=dat()
    self.assertEqual(len(q['not_faking_disengagement_by_hiding_fork']['with_input_pin_still_installed_after_half_mm_V_fork_move']),2)
    a=q['direct_station_fork_V_withdraw_without_first_axial_separation']['exact_surface_encounters_including_touch'][0]
    self.assertEqual(a['ids'],['fork-spacing-tube-80','rotor-guide-39793'])
    z=q['station_input_fork_1mm_minus_U_separate_from_initial_coplanar_face']['exact_surface_encounters_including_touch']
    a=next(x for x in z if 'slide-32523-shuttle' in x['ids'])
    self.assertAlmostEqual(a['first_exact_encounter']['s_enter_mm'],.4)
    self.assertEqual(a['first_exact_encounter']['actual_mesh_triangles'],[14,960])
    self.assertTrue(q['station_input_fork_V_withdraw_after_input_key_out_and_1mm_axial_break']['exact_surface_encounters_including_touch'])
    z=q['all_angle_analytic_parked_fork_disjoint_from_rotor']
    self.assertAlmostEqual(z['parked_fork_minimum_minus_V_as_radial_bound_mm']-z['maximum_true_rotor_vertex_radius_mm'],7.6706939544504)
 def test_independent_gauge_and_stock_replay_does_not_promise_a_grip(self):
    q=dat();self.assertTrue(q['no_power_no_force_no_hold'])
    a=q['independent_near_56mm_geometric_bound']
    self.assertGreater(min(z['min_true_U_mm']for z in a['rotating_hardware']),a['far_envelope_U_mm'])
    self.assertLess(a['optional_stock_3708_nose_gauge_mesh_low_and_radius']['maximum_radial_vertex_norm_mm'],a['near_center_radius_mm'])
    self.assertTrue(a['near_gauge_not_a_connected_load_actuation_output'])
    m=(H/'stock-split-indexed-input-lock-r.mpd').read_text()
    self.assertEqual(m.count('0 FILE indexed-r-'),7)
    self.assertTrue('REJECTED: input key absent' in m)
    for n in ('18938','18939','32526','44294','3705','18654','64179'):
       self.assertIn('0 FILE '+n+'.dat',m)
if __name__=='__main__':unittest.main()

