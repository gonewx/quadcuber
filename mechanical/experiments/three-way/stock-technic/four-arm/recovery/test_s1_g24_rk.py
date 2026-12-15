"""Verify the RK kit does not inherit original R2 tip end contacts."""
from pathlib import Path
import csv,json, unittest
H=Path(__file__).resolve().parent
def read(s):return json.loads((H/s).read_text())
class RK(unittest.TestCase):
    def test_combined_same_version_four_arms_empty_return_and_manual_relock(self):
        j=read('s1-g24-rk-motion.json')
        self.assertTrue(j['no_release'])
        self.assertTrue(j['no_grip_no_force_no_power'])
        self.assertEqual('RLFB',''.join(j['phases']))
        levels=0
        for v in j['phases'].values():
            self.assertEqual([90.,-90.,180.,-180.],[a['angle_deg'] for a in v['angle_trials']])
            for a in v['angle_trials']:
                self.assertIsNone(a['first_stop'])
                self.assertTrue(a['nominal_zero_and_redock_reached'])
                self.assertTrue(all(not z['strict_unmatched'] for z in a['frames']))
                self.assertEqual([0.,0.],a['frames'][-1]['handling_mm'])
                self.assertEqual(0.,a['frames'][-1]['phi_deg'])
                self.assertEqual(16.,a['frames'][-1]['slide_mm'])
                s=[r for r in a['frames'] if r['stage']=='bare_empty_return_to_zero']
                self.assertTrue(all(t['slide_mm']==0. for t in s))
                levels+=len(a['frames'])
        self.assertEqual(1888,levels)
    def test_replaced_pin_projections_are_not_silently_carried_in_mpd(self):
        m=(H/'s1-g24-rk-bare-two-poses.mpd').read_text()
        self.assertNotIn('G24-rear-center-native-6558-through-',m)
        self.assertNotIn('G24-front-low-2780-',m)
        self.assertIn('G24-FR1-positive-99008-sleeve-',m)
        self.assertIn('G24-RS1-monolithic-32278-rear',m)
        frames=m.split('\n0 FILE ')
        self.assertEqual([1037,1035],[sum(r.startswith('1 ') for r in f.splitlines()) for f in frames[:2]])
        count={}
        for r in csv.DictReader((H/'s1-g24-rk-bom.csv').read_text().splitlines()):
            k=r['case'];count[k]=count.get(k,0)+int(r['qty'])
        self.assertEqual({'all-docked':1037,'R-unlocked-retracted-zero':1035},count)
    def test_no_inaccurate_automatic_or_force_gate(self):
        q=read('s1-g24-rk-motion.json')
        self.assertTrue(q['manual_latch_only'])
        self.assertTrue(q['no_release'])

    def test_same_combination_end_pairs_and_native_solid_subset(self):
        z=read('s1-g24-rk-solids-and-end-clearance.json')
        self.assertEqual('RLFB',''.join(z['arms']))
        self.assertEqual(2536,sum(p['pin_pairs_before_rays'] for row in z['arms'].values() for p in row['challenged_interface_postures']))
        for row in z['arms'].values():
            for p in row['challenged_interface_postures']:
                self.assertFalse(p['unrelated_positive_probe'])
                self.assertFalse(p['finite_axis_screen']['coaxial']['not_separated_by_bound'])
                self.assertGreaterEqual(p['finite_axis_screen']['orthogonal']['tightest_bound']['common_safe_separation_bound_mm'],2.-1.e-7)
            for e in row['rear_front_independent_physical_end_probes']:
                self.assertEqual(0.,e['end_plane_coplanar_common_material']['mesh_intersection_areas_sum_mm2'])
                self.assertEqual([0.,.1,.8],[x['artificial_overshoot_mm'] for x in e['isolated_axial_overshoot_probe_only']])
                for x in e['isolated_axial_overshoot_probe_only']:
                    self.assertIsNone(x['strict_triangle'])
                    self.assertIsNone(x['material_ball_witness'])
                    self.assertTrue(x['this_probe_does_not_relocate_the_actual_hard_stop'])

    def test_stop_has_a_real_stationary_reaction_face_on_both_ends(self):
        z=read('s1-g24-rk-stop-reaction-faces.json')
        self.assertEqual('RLFB',''.join(z['arms']))
        for v in z['arms'].values():
            for p in v:
                self.assertGreater(p['rear_aim_to_travel_guide']['mesh_intersection_areas_sum_mm2'],9.9)
                self.assertGreater(p['rear_support_into_monolithic_tie']['mesh_intersection_areas_sum_mm2'],27.6)
                self.assertGreater(p['front_aim_to_low_crossbar']['mesh_intersection_areas_sum_mm2'],8.3)
                self.assertGreater(p['front_support_into_old_fixed_40490']['mesh_intersection_areas_sum_mm2'],26.9)

    def test_front_assembly_probe_all_bays_has_native_order(self):
        z=read('s1-g24-rk-front-assembly-probe.json')
        self.assertFalse(z['release'])
        self.assertEqual('RLFB',''.join(z['frames']))
        count=0
        for v in z['frames'].values():
            for steps in v.values():
                self.assertEqual([13,9,9,9],[len(q['frames']) for q in steps])
                self.assertTrue(all(s['all_frames_reached_no_unplanned'] for s in steps))
                count+=sum(len(s['frames']) for s in steps)
        self.assertEqual(320,count)

if __name__=='__main__':unittest.main()

