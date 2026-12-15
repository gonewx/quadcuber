"""Regression tests for both deliberately rejected paired-jaw snapshots."""
import json,unittest
from pathlib import Path
P=Path(__file__).resolve().parent

class Gate(unittest.TestCase):
    def test_tongue_shared_stroke_and_nominal_hard_fail(self):
        z=json.loads((P/'stock-split-tongue-jaws-geometry-gate-r.json').read_text())
        self.assertEqual(z['status'],'HOLD')
        self.assertTrue(all(d['d_theta_deg_per_dU_mm']>0 for d in z['branch_reaction_model']))
        n=next(k for k in z['diagnostic_circle_solve']if k['attempted_U_diagnostic_mm']==0.)
        self.assertFalse(n['native_hard_cube'])
        self.assertTrue(all(q['actual_soft_skin_only'] for q in n['pinned_circle_branches']))
        self.assertTrue(z['axial_collar_fits_and_round_shoulder_witnesses'][1]['stem_native_circular_pivot_extends_to_3p6mm_not_key'])
        self.assertTrue(any('negative-near-half-bush-' in x['ids'][1]
                    for x in z['native_nominal_overhang_variants'][0]['untyped_strict']))
        e=z['exact_moved_cube_W_scenarios_not_full_tolerance_grid'][0]['worst_native'][0]
        self.assertEqual(e['native_triangle'],2768)
        self.assertAlmostEqual(e['radial_inside_envelope_mm'],.43630922177706566)
        self.assertAlmostEqual(e['signed_quarter_turn_positive'][0]-e['signed_quarter_turn_negative'][0],90.)

    def test_5996_same_case_geometry_not_a_coupled_arm(self):
        z=json.loads((P/'stock-split-5996-r-tie-probe.json').read_text())
        self.assertEqual(z['status'],'HOLD')
        self.assertEqual(z['LDraw_anchors_in_native_mm'],[[0.,0.,0.],[0.,0.,56.]])
        self.assertFalse(z['measured_force_pullout_or_snap_elasticity'])
        self.assertEqual(z['same_40490_negative_witness'][0]['native_triangle'],2768)
        for x in z['comparisons']:
            self.assertFalse(x['same_perturbation_5996'])
            self.assertFalse(x['same_perturbation_provisional_6628_studs'])
            self.assertTrue(x['unchanged_positive_and_lock_pieces_strict'])
        f=z['comparisons'][-1]
        self.assertAlmostEqual(f['conservative_positive_surface_margin_mm_same_case_only']['new-negative-native-towball-link-5996'],.55126953125)
        self.assertEqual(f['unchanged_positive_and_lock_pieces_strict'][0]['ids'],
            ['one-piece-6628-proximal','original_positive_and_negative-common-W-key'])
        self.assertEqual(f['old_mating_collar_and_jaw_still_rejected_strict'][0]['ids'],
            ['one-piece-6628-distal','negative-drive-pin-2780'])

if __name__=='__main__':unittest.main()
