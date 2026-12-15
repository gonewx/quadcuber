"""Stock topology constraints; absolutely not an operating state."""
from pathlib import Path
import json,unittest
H=Path(__file__).resolve().parent
def data():return json.loads((H/'stock-split-principle-geometry.json').read_text())
class Evidence(unittest.TestCase):
    def test_two_distinct_sufficient_envelopes(self):
        q=data()['dimensional_gate']
        self.assertAlmostEqual(q['far_axis_sufficient_U_min_mm'],43.0228240151837)
        self.assertAlmostEqual(q['near_all_phase_sufficient_radius_mm'],5.908489064596295)
        self.assertTrue(data()['no_power_no_holder_approval'])
    def test_rings_have_a_real_hit_not_just_bounding_overlap(self):
        d=data()['whole_ring_pair'];a,b,c=d['two_complete_bearings']
        self.assertEqual(a['axis_separation_mm'],16.)
        self.assertEqual(a['part_pair_strict_triangle_witnesses'][0]['real_pair'],['18939.dat','18938.dat'])
        self.assertEqual(a['part_pair_strict_triangle_witnesses'][0]['moving_triangle'],388)
        self.assertEqual(a['part_pair_strict_triangle_witnesses'][0]['fixed_triangle'],464)
        self.assertAlmostEqual(a['part_pair_strict_triangle_witnesses'][0]['witness_UVW_mm'][0],67.59924444444444)
        self.assertEqual(b['relation_axis_bound_gap_mm'],0.)
        self.assertEqual(c['relation_axis_bound_gap_mm'],8.)
        self.assertAlmostEqual(d['sufficient_axial_ring_body_clearance_lower_mm'],.9771759848163)
    def test_true_wheel_hard_leads_soft(self):
        w=data()['wheel_changed_axis']
        self.assertAlmostEqual(w['actual_frontmost_native_vertices']['42610']['world_nearest_UVW_mm'][0],26.2)
        self.assertAlmostEqual(w['actual_frontmost_native_vertices']['59895']['world_nearest_UVW_mm'][0],28.)
        self.assertAlmostEqual(w['hard_stands_proud_before_soft_mm'],1.8)
    def test_gauge_is_not_the_cross_axle_or_proven_hold(self):
        d=data()['push_roots']
        self.assertAlmostEqual(d['native_hollow_bearings_and_rods']['18654']['minimum_native_surface_distance_to_whole_axis_mm'],2.3539048433771037)
        c=d['true_cross_3705_through_18654_static_clock_probe']
        self.assertIsNone(c[0]['actual_hard_triangle_witness'])
        self.assertIsNotNone(c[1]['actual_hard_triangle_witness'])
        self.assertEqual(c[1]['relative_angle_deg'],45.)
        self.assertAlmostEqual(d['plain_stock_bar_gauge_only']['radial_min_native_bore_allowance_mm'],.7539048433771037)
        self.assertTrue(d['plain_stock_bar_gauge_only']['not_a_clamp_actuator_key_axial_retainer_or_proven_compression_load_member'])
        self.assertTrue(all(abs(a['y_face_mm'])==28. for a in d['contact_planes_do_not_define_force']))
    def test_replay_is_native_and_contains_four_isolated_probes(self):
        t=(H/'stock-split-principle-geometry.mpd').read_text()
        self.assertEqual(t.count('0 FILE stock-split-principle-'),4)
        for n in ('18938','18939','42610','59895','18654','3705'):self.assertIn('0 FILE '+n+'.dat',t)
if __name__=='__main__':unittest.main()

