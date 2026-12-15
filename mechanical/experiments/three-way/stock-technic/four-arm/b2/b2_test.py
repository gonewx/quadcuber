import unittest
import numpy as np
import b2_head as B
class B2Test(unittest.TestCase):
    def test_captive_axle_and_tail_margin(self):
        g=B.capture()
        self.assertGreaterEqual(g['rear_solid_face_u_mm'],27.5)
        self.assertGreaterEqual(g['max_captive_end_play_total_mm'],3.2)
        self.assertLessEqual(g['max_captive_end_play_total_mm'],3.801)
        self.assertGreater(g['min_forward_capture_seat_overlap_mm'],4.5)
        self.assertGreater(g['transverse_noninterference_y_mm'],3.)
        self.assertEqual(g['geometry_only_release'],False)
    def test_legitimate_pose_id_chains(self):
        a=B.parts(); b=B.parts(opening_fraction=1); c=B.parts(roll_deg=90.)
        self.assertEqual([p['id'] for p in a],[p['id'] for p in b])
        self.assertEqual([p['id'] for p in a],[p['id'] for p in c])
        for z,x in zip(a,c):np.testing.assert_allclose(z['triangles_mm']@B.M.rot_x(90).T,x['triangles_mm'],atol=1e-9)
        names={x['part_id'] for x in a}
        self.assertTrue({'24316.dat','6536.dat','45590.dat','32056.dat','32524.dat'}<=names)
        self.assertFalse(names&{'32039.dat','59895.dat','3032.dat','3710.dat','71709.dat'})
    def test_nominal_pressure_face_not_old_close(self):
        q=B.contact()
        self.assertEqual(len(q),2)
        self.assertTrue(all(p['gap_mm']<0 and p['gap_mm']>-.6 and -28<=p['point_mm'][0]<=-56/6 for p in q))
        self.assertGreater(B.closed_angle(),B.M.CLAMP_BETA*180/np.pi)

if __name__=='__main__':unittest.main()
