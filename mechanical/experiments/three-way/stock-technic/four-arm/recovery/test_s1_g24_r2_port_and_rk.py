"""Guard against provisional/negative geometry being silently promoted."""
from pathlib import Path
import json, unittest
H=Path(__file__).resolve().parent
def read(n):return json.loads((H/n).read_text())

class Evidence(unittest.TestCase):
    def test_real_native_coaxial_and_crossed_positive_controls(self):
        j=read('s1-g24-r2-solid-qualified.json')
        self.assertTrue(j['no_release'])
        c=j['calibration']; k=c['true_OEM_duplicate_shafts']
        self.assertEqual(40.,k['axis']['common_length_mm'])
        self.assertFalse(k['prior_triangle_test'])
        self.assertGreater(k['interior']['safe_inside_ball_radius_mm'],1.13)
        k=c['true_OEM_orthogonal_positive']
        self.assertEqual('orthogonal',k['axis']['relation'])
        self.assertGreater(k['interior']['safe_inside_ball_radius_mm'],.14)
        self.assertEqual(13,len(j['frames']))
        self.assertTrue(all(not d['unplanned_positive_local_ball_screen'] for d in j['frames']))
        self.assertEqual(686,sum(d['screened_pairs'] for d in j['frames']))

    def test_r2_near_zero_global_pin_contact_cannot_be_hidden(self):
        j=read('s1-g24-r2-concurrent-tip-ends.json')
        d=[q for l in j['arms'].values() for q in l]
        self.assertEqual(16,len(d))
        for x in d:
            a=x['nonzero_nominal_coplanar_patch']['mesh_intersection_areas_sum_mm2']
            self.assertAlmostEqual(11.25746592 if x['location']=='rear' else 3.90535454,a,places=6)
            p=next(q for q in x['drift_artificial_not_stock_tolerance'] if q['forced_motion_toward_past_nominal_stop_mm']==.1)
            self.assertIsNotNone(p['strict_triangle'])
            self.assertIsNotNone(p['common_material_point_ball'])

    def test_legacy_true_b5_holds_middle_layer_but_its_return_hits_receiver(self):
        d=read('s1-g24-r2-b5-envelope.json')
        self.assertFalse(d['release'])
        self.assertEqual(11,len(d['r_empty_shape_probes']))
        for a in ('F','B'):
            self.assertEqual(2,len(d['nominal_contact_face_sections'][a]))
            for x in d['nominal_contact_face_sections'][a]:
                self.assertGreater(x['X_center_layer_margin_mm'],7.9)
        self.assertTrue(all(not k['hard'] and not k['rubber'] for k in d['adjacent_layer_r_scan']))
        r=next(p for p in d['r_empty_shape_probes'] if p['roll_deg']==-90.)
        self.assertEqual(34,len(r['meshes']['real G24 stock around R (no joint)']))
        self.assertTrue(r['no_kinematic_attachment'])

    def test_p1_is_a_real_multi_axis_candidate_not_an_as_built_held_head(self):
        d=read('s1-g24-p1-load-port.json')
        self.assertFalse(d['release'])
        self.assertEqual(16,len(d['posts']))
        for p in d['posts']:
            self.assertEqual([],p['strict_unmatched']+p['same_frame_external'])
            self.assertAlmostEqual(.6,p['U_axis_gap_3749_tip_to_new_ear_outer_U_mm'])
        g=read('s1-g24-p1-port-faces.json')
        for p in g['frames']:
            self.assertGreater(p['front_11272_to_original_55013_molded_collar']['mesh_intersection_areas_sum_mm2'],18.4)
            self.assertTrue(all(v['reverse_holding_depends_on_actual_unmeasured_clutch'] for v in p['two_native_shoulder_rows']))

    def test_new_independent_shoulders_are_not_tip_faces(self):
        f=read('s1-g24-r2-front-independent-stop.json')['variants']
        self.assertTrue(f['third-bolt']['R'][0]['unmatched_internal'])
        for x in f['offset-6536']['R']:
            self.assertFalse(x['unmatched_internal'] or x['external_hard'])
        for q in f['offset-6536']['R'][0]['extended_native_stop_witnesses']:
            self.assertGreater(q['true_positive_sleeve_behind']['mesh_intersection_areas_sum_mm2'],4.7)
            self.assertGreater(q['true_positive_sleeve_forward']['mesh_intersection_areas_sum_mm2'],4.7)
            self.assertEqual(0.,q['at_extended_stop_physical_posts']['old_moving_pin_has_no_closed_end_around_w16_candidate']['mesh_intersection_areas_sum_mm2'])
            self.assertFalse(any(x['strict_native_hit'] for x in q['at_extended_stop_physical_posts']['U_overdrive_diagnostics']))
        y=read('s1-g24-r2-rear-independent-bridge.json')['results']['R']
        self.assertTrue(all(not x['unmatched_internal'] and not x['external'] for x in y))
        for q in y[0]['pin_mouth_sections']:
            self.assertEqual(0.,q['work_x_nominal_plane_U4_mm']['mesh_intersection_areas_sum_mm2'])
            self.assertGreater(q['smallest_local_radial_void_allowance_mm'],.58)
            self.assertFalse(any(x['strict_triangle_if_any'] for x in q['directed_overshoot_diagnostic_only']))

if __name__=='__main__':unittest.main()

