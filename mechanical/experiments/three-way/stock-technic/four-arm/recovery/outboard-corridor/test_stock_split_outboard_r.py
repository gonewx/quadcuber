"""Tests freeze positive radial corridor and negative full-arm integration separately."""
import json,unittest
from pathlib import Path
H=Path(__file__).resolve().parent
class Corridor(unittest.TestCase):
 def test_positive_geometric_clearance_but_no_shoe_or_force(self):
    d=json.loads((H/'stock-split-outboard-corridor-r.json').read_text())
    self.assertEqual(d['state'],'ARCHITECTURE_HOLD')
    self.assertEqual(d['source']['official_socket_centers_mm'][-1], [0.,0.,40.])
    self.assertAlmostEqual(d['continuous_native_link_to_assumed_adjacent_sweep_lower_gap_mm'],.8082813527940402)
    self.assertTrue(d['centered_signed_stem_does_not_claim_a_root_or_shoe'])
    fr=d['extended_tongue_vs_unchanged_original_fixture']['ideal_plus_U_two_mm']['exact_surface_encounters_including_touch'][0]
    self.assertEqual(fr['ids'],['trial-extra-two-rod-input-bores-32316','rotor-guide-39793'])
    self.assertAlmostEqual(fr['first_exact_encounter']['s_enter_mm'],.4)
 def test_static_and_real_fork_collision_bracket(self):
    d=json.loads((H/'stock-split-outboard-yoke-r.json').read_text())
    self.assertEqual(d['status'],'HOLD')
    self.assertFalse(d['unmatched_strict_nominal_hard'])
    self.assertTrue(d['no_distal_clamp_pivot_no_real_two_sided_rotor_reaction_no_power'])
    x=d['do_not_transfer_previous_fork_path_without_rescanning_new_parts']['exact_surface_encounters_including_touch'][0]
    self.assertEqual(x['ids'],['fork-spacing-tube-Vneg8','new-stock-2739a-corridor--1'])
    self.assertAlmostEqual(x['first_exact_encounter']['s_enter_mm'],.07102135523613844)
    self.assertEqual(x['first_exact_encounter']['actual_mesh_triangles'],[210,107])
    self.assertFalse(d['near_first_true_fork_collision_strict_bracket_to_render'][0]['strict'])
    self.assertTrue(d['near_first_true_fork_collision_strict_bracket_to_render'][2]['strict'])
    self.assertFalse(d['separate_long_tongue_hit_old_39793_with_key_and_lock_removed_for_probe_only'][1]['strict'])
    self.assertTrue(d['separate_long_tongue_hit_old_39793_with_key_and_lock_removed_for_probe_only'][2]['strict'])
 def test_mpd_contains_strict_independent_five_frames(self):
    p=(H/'stock-split-outboard-yoke-r.mpd').read_text()
    self.assertEqual(sum(x.startswith('0 FILE outboard-r-')for x in p.splitlines()),5)
    blocks=p.split('0 FILE outboard-r-')[1:]
    self.assertEqual([sum(x.startswith('1 ')for x in b.split('0 FILE ',1)[0].splitlines())for b in blocks],[55,54,54,27,27])
    self.assertIn('03-native-hard-hit-0p073.ldr',p)
    self.assertIn('05-separate-tongue-hard-hit-old-guide.ldr',p)
if __name__=='__main__':unittest.main()
