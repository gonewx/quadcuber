import unittest
import numpy as np
import b2_head as B
import b2_fit as F
import b21_head as D

class StockCrossPin(unittest.TestCase):
    def test_b2_drops_pressure_at_captive_limit(self):
        r=F.geometry()
        self.assertEqual([x['in_both_faces'] for x in r['axial_only_geometric_stop_faces']],[True]*3)
        self.assertGreater(r['shifts'][-1]['faces'][0]['gap_mm'],.089)
        self.assertIsNone(r['shifts'][-1]['faces'][0]['ideal_intersection_contact_box_mm'])
        self.assertAlmostEqual(r['nominal_max_forward_for_0p15mm_overlap_mm'],.92358,places=4)
    def test_stock_real_stack_and_two_rails(self):
        x=D.geometry()
        d=x['u_intervals_mm']
        np.testing.assert_allclose(d['positive-root-5713'],[28.4,59.8],atol=1e-6)
        np.testing.assert_allclose(d['pressure-dogbone'],[44.,52.],atol=1e-6)
        np.testing.assert_allclose(d['pad-capture-inner-stop'],[52.,56.],atol=1e-6)
        np.testing.assert_allclose(d['pad-capture-outer-stop'],[56.,60.],atol=1e-6)
        self.assertAlmostEqual(x['nominal_axial_face_stack_gap_mm'],0.,places=7)
        self.assertLess(x['u_intervals_mm']['positive-root-5713'][1],x['front_rigid_bulkhead_u_mm'])
        self.assertEqual(x['two_outer_rail_attachment_centers_u_mm'],[24.,32.])
        self.assertGreater(x['transverse_rail_axis_to_native_5713_min_gap_mm'],1.99)
        self.assertEqual(x['geometry_only_release'],False)
    def test_B21_exact_ids_and_views(self):
        a=D.parts(); b=D.parts(opening_fraction=1); c=D.parts(roll_deg=90)
        self.assertEqual([z['id'] for z in a],[z['id'] for z in b])
        self.assertEqual([z['id'] for z in a],[z['id'] for z in c])
        self.assertEqual(len(D.parts(include_fixed=True)),227)
        self.assertEqual(len(a),133)
        for z,x in zip(a,c):
            np.testing.assert_allclose(z['triangles_mm']@B.M.rot_x(90).T,x['triangles_mm'],atol=1e-9)
        # Contact image uses the unchanged B2 pad only, not a false new setpoint.
        np.testing.assert_allclose([p['gap_mm'] for p in D.contact()],[-.3,-.3],atol=1e-8)

if __name__=='__main__':unittest.main()
