import unittest
import numpy as np
from r8_front_41677 import by_id, additions, coordinate_reach, wing_rotation
class VerifiedNativeKinematics(unittest.TestCase):
    def test_native_plate_hole_positions_go_to_both_axles(self):
        for s in (0.,8.,16.):
            a=16+s
            f=by_id(additions(s,0.))
            for side,sign in [('P',1),('N',-1)]:
                v=f['41677-front-'+side]
                r=np.array(v['rot']);o=np.asarray(v['xyz_mm'])
                np.testing.assert_allclose(o,[a+30,8*sign,0])
                np.testing.assert_allclose(r@[0,8,0]+o,o+[8,0,0])
                np.testing.assert_allclose(r@[0,0,8]+o,[a+30,8*sign,8*sign])
    def test_outlet_and_rubber_pose_share_rigid_roll(self):
        for r in additions(16.,37.):
            self.assertAlmostEqual(np.linalg.det(r['rot']),1.)
            q=by_id(additions(16.,0.))[r['id']]
            np.testing.assert_allclose(r['xyz_mm'],wing_rotation(37.)@q['xyz_mm'],rtol=0.,atol=1.e-8)
    def test_real_geometry_report_does_not_claim_an_actuated_jaw(self):
        r=coordinate_reach()
        self.assertEqual(len(r),3)
        self.assertTrue(all('UNLOADED' in q['status'] for q in r))
if __name__=='__main__':unittest.main()
