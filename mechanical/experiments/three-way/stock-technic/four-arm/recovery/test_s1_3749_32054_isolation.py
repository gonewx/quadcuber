"""Check that accepted 32054 geometry cannot override the upper-guide stop."""
from pathlib import Path
import json, unittest
H=Path(__file__).resolve().parent
def read(n):return json.loads((H/n).read_text())

class Isolation(unittest.TestCase):
    def test_spatial_dual_hole_and_reversal_are_real(self):
        j=read('s1-3749-32054-isolation.json')
        self.assertFalse(j['release'])
        for a,q in j['tests'].items():
            for side,gate in q['two_real_lock_halves'].items():
                g=gate['withdrawal_frames']
                self.assertTrue(all(not p['unexpected_same_scene_hard_intersection'] for p in g))
                self.assertEqual(g[::-1],gate['approach_frames'])
                self.assertEqual([8,8],[g[0]['bore_overlap_moving_mm'],g[0]['bore_overlap_static_mm']])
                for p in g:
                    if p['outward_mm']==8.:
                        self.assertEqual([0.,8.],[p['bore_overlap_moving_mm'],p['bore_overlap_static_mm']])
                    if p['outward_mm']>=16.:
                        self.assertEqual([0.,0.],[p['bore_overlap_moving_mm'],p['bore_overlap_static_mm']])
    def test_upper_makes_continuous_collision_and_released_probe_does_not_clear(self):
        j=read('s1-3749-32054-isolation.json')
        self.assertEqual(['R','L','F','B'],list(j['tests']))
        for a,q in j['tests'].items():
            for r in q['direct_overlap']:
                self.assertIsNotNone(r['strict_triangle'])
                self.assertAlmostEqual(15.8,r['axial_interval_shared_mm'])
                self.assertGreater(r['all_stroke_0_to_16_common_solid_disk_radius_mm'],1.13)
            for x in q['unsafe_off_path_no_lock']:
                self.assertTrue(x['no_authorized_slide'])
                self.assertTrue(all(i['strict_triangle'] for i in x['guide_blocks']))
    def test_stock_guides_cannot_be_moved_onto_two_filled_original_lanes(self):
        j=read('s1-3749-guide-relocation-negative.json')
        for a,result in j['results'].items():
            self.assertTrue(all(len(x['occupant_candidates'])==1 for x in result['original_32316_all_five_positions'].values()))
            for side in result['shift_only']:
                self.assertTrue(any('second-anchor' in ' '.join(z['parts']) for z in side['hard_witnesses']))
                self.assertEqual(40.,side['redundant_solid_axles']['axial_shared_mm'])
                self.assertTrue(side['redundant_solid_axles']['strict_surface_may_miss_coincident_faces'])
                self.assertTrue(side['sleeve_matches_not_new_hard']['original_tie_vs_sleeve'])
    def test_rejected_parts_export_has_two_states_raw_not_placeholders(self):
        t=(H/'s1-3749-32054-rejected-two-poses.mpd').read_text()
        for sym in ('rejected-3749-32054-locked.ldr','rejected-3749-32054-withdrawn.ldr','3749.dat','32054.dat','3708.dat'):
            self.assertIn('0 FILE '+sym,t)

if __name__=='__main__':unittest.main()

