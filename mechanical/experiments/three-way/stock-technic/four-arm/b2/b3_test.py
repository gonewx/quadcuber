import unittest
import numpy as np
import b3_head as A
import b21_head as D

class B3Test(unittest.TestCase):
    def test_shorter_native_rail_and_direct_held_pad(self):
        g=A.geometry()
        self.assertAlmostEqual(g['original_b21_rail_tip_u_mm']-g['b3_rail_tip_u_mm'],16.)
        self.assertAlmostEqual(g['axial_pad_cage_nominal_gap_mm'],0.)
        self.assertAlmostEqual(g['remaining_front_support_engagement_mm'],7.8)
        self.assertEqual(len(g['native_front_stop_join']['shared_points_vw_mm']),4)
        self.assertFalse(g['ready'])
    def test_pose_no_change_of_stock_jaw_contact(self):
        a=A.parts(); b=A.parts(opening_fraction=1); c=A.parts(roll_deg=90.)
        self.assertEqual([p['id'] for p in a],[p['id'] for p in b])
        self.assertEqual([p['id'] for p in a],[p['id'] for p in c])
        self.assertEqual(len(a),129)
        self.assertEqual(len(A.parts(include_fixed=True)),223)
        for x,z in zip(a,c):
            np.testing.assert_allclose(x['triangles_mm']@A.B.M.rot_x(90.).T,z['triangles_mm'],atol=1e-10)
        for x,z in zip([p for p in a if p['material']=='rubber'],[p for p in D.parts() if p['material']=='rubber']):
            np.testing.assert_allclose(x['triangles_mm'],z['triangles_mm'],atol=1e-10)

if __name__=='__main__':unittest.main()
