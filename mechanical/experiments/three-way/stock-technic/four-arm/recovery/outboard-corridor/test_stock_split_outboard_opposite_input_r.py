"""Reject only the one opposite +V mode despite a legitimately removed input key."""
from pathlib import Path
import json,unittest
H=Path(__file__).resolve().parent

class Opposite(unittest.TestCase):
 def test_lock_and_independent_key_ends_are_different(self):
    q=json.loads((H/'stock-split-outboard-opposite-input-r.json').read_text())
    self.assertTrue(q['U56_crosslock_remains_assembled_between_every_action'])
    self.assertEqual(len(q['key_actual_assigned_mating_holes']),3)
    for u in q['true_U56_still_checks_separate_5L_tongue_test_motion']:
      self.assertTrue(u['strict']);self.assertFalse(u['false_control_only'])
    self.assertEqual(len(q['do_not_pull_fork_plus_V_while_the_U64_key_is_installed']),2)
    for e in q['one_U64_key_two_physical_W_ends_before_same_fork_action']:
      for k in ('actual_extraction','insertion_reverse'):
         self.assertEqual(e[k]['eligible_native_triangle_pairs'],0)
         self.assertFalse(e[k]['exact_surface_encounters_including_touch'])
    self.assertEqual(q['choose_first_valid_signed_W_for_nominal_sequence'],-1.)

 def test_same_original_fork_cannot_exit_opposite_side(self):
    q=json.loads((H/'stock-split-outboard-opposite-input-r.json').read_text())
    self.assertEqual(q['status'],'REJECT_FORK_EXIT_DESPITE_ACTUAL_KEY_EXTRACTION')
    x=q['same_original_fork_plus_V_after_key_removed_keep_U56_lock']
    self.assertEqual((x['axis'],x['signed_travel_mm']),('V',64.))
    h=x['exact_surface_encounters_including_touch'][0]
    self.assertEqual(h['ids'],['fork-spacing-tube-V0','separate-5L-long-tongue'])
    self.assertAlmostEqual(h['first_exact_encounter']['s_enter_mm'],.4)
    self.assertEqual(h['first_exact_encounter']['actual_mesh_triangles'],[14,1326])
    b=q['native_first_hit_strict_bracket']
    self.assertFalse(b[0]['strict'])
    self.assertAlmostEqual(b[2]['attempted_plus_V_mm'],.41)
    self.assertEqual(b[2]['strict']['fixed_triangle'],16)

if __name__=='__main__':unittest.main()
