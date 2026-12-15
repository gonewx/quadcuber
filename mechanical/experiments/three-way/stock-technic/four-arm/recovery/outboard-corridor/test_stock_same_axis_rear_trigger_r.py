import json,unittest
from pathlib import Path
H=Path(__file__).resolve().parent

class Axial(unittest.TestCase):
 def load(self):return json.loads((H/'stock-same-axis-rear-trigger-r.json').read_text())
 def test_original_24316_negative_probes_and_true_lock_preserved(self):
    j=self.load()
    self.assertEqual(j['status'],'HOLD')
    self.assertTrue(j['preserves_U56_crosslock_and_native_outboard_rods'])
    self.assertTrue(all(x['native_strict_against_real_U56_lock'] for x in j['hard_unchanged_U56_shuttle_remains_gated']))
    for e,h in zip((38.,39.6),j['shapes']):
       d=h['shaft_all_hit_pairs']['exact_surface_encounters_including_touch'][0]
       self.assertEqual(d['ldraw'],['24316.dat','39793.dat'])
       self.assertAlmostEqual(d['first_exact_encounter']['s_enter_mm'],e,places=6)
       self.assertTrue(any(q['rod_in_preserved_39793_strict'] and q['stroke_mm']<46.0
          for q in h['probe_samples_are_not_authorized_overtravel']))
 def test_30374_touches_existing_target_not_first_old_frame(self):
    j=self.load()['same_axis_true_30374_is_alignment_gauge_only']
    self.assertAlmostEqual(j['actual_gauge_radial_outer_mm'],1.6000403994899632)
    self.assertAlmostEqual(j['nearest_actual_mesh_clear_radius_before_target'][0]['minimum_radius_mm'],2.3539048433771033)
    hits=j['continuous_full_probe_goal_only']['exact_surface_encounters_including_touch']
    self.assertEqual(len(hits),1);self.assertEqual(hits[0]['ldraw'],['30374.dat','32316.dat'])
    self.assertAlmostEqual(hits[0]['first_exact_encounter']['s_enter_mm'],46.4)
 def test_same_old_signed_actual_triangle_crosses_at_gauge_has_no_effect(self):
    j=self.load()['old_original_16mm_whole_hard_fork_geometry_not_measured']
    self.assertEqual(j['frozen_R_source_model_part_count'],167)
    self.assertFalse(j['literal_measured_original_fork_width_claim'])
    self.assertTrue(all(not s['native_actual_hits'] for s in j['scenarios'][0]['hits']))
    p=j['scenarios'][1]['hits'][0]['native_actual_hits'][0]
    self.assertEqual((p['id'],p['part'],p['native_triangle']),('original-R-147','32449.dat',108))
    self.assertAlmostEqual(p['radial_inside_envelope_mm'],1.0469380438181872)
    self.assertTrue(p['part_turns_when_own_R_axis_active_not_during_these_neighbor_cases'])
if __name__=='__main__':unittest.main()
