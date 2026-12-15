"""Keep nominal native geometry, stop witness and integrated blocker as separate gates."""
import json, unittest
from pathlib import Path
import build_rack_fixture as f

here=Path(__file__).resolve().parent

def load(file):return json.loads((here/file).read_text())

class RightRackFixture(unittest.TestCase):
    def test_actual_inner_outer_detents_have_independent_force_paths(self):
        z=load('rack-stop-phase-proof.json')['hard_stops']
        self.assertEqual(set(z),{'-36','-68'})
        for stop in z.values():
            self.assertEqual(stop['normal_gap_mm_inner_outer']['0'],[0,16])
            self.assertEqual(stop['normal_gap_mm_inner_outer']['16'],[16,0])
            self.assertEqual(stop['normal_gap_mm_inner_outer']['-0.25'][0],-.25)
            self.assertEqual(stop['normal_gap_mm_inner_outer']['16.25'][1],-.25)
            self.assertIsNone(stop['gear_phase_dependency'])

    def test_rack_mount_and_stock_guides_are_original_parts(self):
        n,*_=f.build()
        self.assertEqual(n['jaw-rack-right']['position'],[-5,40,-52])
        self.assertEqual(n['rack-pull-pin']['position'],[19,44,-52])
        self.assertEqual(n['vertical-1-interface']['partId'],'32278')
        for z in (-36,-68):
            self.assertEqual(n[f'guide-eye-moving-{z}']['partId'],'15100')
            self.assertEqual(n[f'guide-8L-{z}']['partId'],'3707')
            self.assertEqual(n[f'hard-stop-43-{z}']['partId'],'3713')

    def test_nominal_under_test_gear_geometry_rolls_but_does_not_grant_mount_release(self):
        m=load('rack-right-fixture-proof.json')
        self.assertEqual(m['static_unclassified_strict_crossings_mm'],{})
        self.assertTrue(all(v['strict_crossing'] is None for v in m['sweeps'].values()))
        n=m['gear_validation']['crossing_counts']
        self.assertEqual([n['frozen_right'],n['frozen_left']],[321,321])
        self.assertEqual([n['candidate_right'],n['candidate_left']],[0,0])
        self.assertFalse(m['servo_mount_fit_closed'])
        self.assertFalse(m['old_coupler_mount_closed'])

    def test_phase_error_is_not_silently_accepted(self):
        m=load('rack-stop-phase-proof.json')['tolerance_sweep_81_samples_per_cell']['8.25']
        self.assertEqual(m['0.0']['strict_crossings'],0)
        self.assertGreater(m['-0.5']['strict_crossings'],0)
        self.assertGreater(m['0.5']['strict_crossings'],0)

    def test_actual_frozen_carrier_breaks_fit_even_when_cup_screen_looks_clean(self):
        r=load('rack-fixture-machine-screen.json')
        self.assertGreater(len(r['retained_fixed_carriage_strict_witnesses']),0)
        q=r['retained_fixed_carriage_strict_witnesses']['vertical-1-interface + coupler-post-64--16']
        self.assertEqual(q['jaw_travel_mm'],6.)
        self.assertEqual(r['vs_cup_and_corrected_EV3']['carry entire cube']['native_crossings'],{})
        self.assertGreater(r['either_direction_bottom_layer_y_gap']['continuous_vertical_gap_mm'],9.3)
        for p in r['legacy_wrong_axis_home_exact_witnesses_mm'].values():
            self.assertNotEqual(p,None)
        self.assertFalse(r['physicalAcceptance'])

    def test_native_X_hinge_joint_axes_without_marking_the_input_hub_done(self):
        r=load('hinge-coupon-proof.json')
        self.assertEqual(set(r),{'legacy-planar','root-grid-6L'})
        for v in r.values():
            self.assertEqual(v['hard_crossings'],{})
            self.assertFalse(v['motor_input_hub_keyed'])
            self.assertFalse(v['guide_adapter_to_main_yoke'])

if __name__=='__main__':unittest.main()
