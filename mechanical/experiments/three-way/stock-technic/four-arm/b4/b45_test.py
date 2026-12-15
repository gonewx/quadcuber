import unittest
import numpy as np
import b4_head as Q
import b5_head as P
import b45_fit as F

class NarrowPartsTest(unittest.TestCase):
    def test_B4_front_is_16mm_real_native(self):
        g=Q.geometry()
        self.assertEqual(g['front_U_gt50_max_envelope_W_mm'],16.0)
        self.assertEqual(g['nominal_stack_mm'],[44.,52.])
        self.assertFalse(g['release'])
    def test_B5_short_backbone_with_two_old_pivot_ids_fixed(self):
        g=P.geometry()
        self.assertAlmostEqual(g['axis_to_short_backbone_gap_mm'],.8)
        self.assertEqual(g['moving_tip_native_U_extrema']['outer-seat'],[44.,52.])
        self.assertAlmostEqual(g['closed_angle_deg'],11.33226346)
        self.assertFalse(g['release'])
        old={x['id'][-3:]:x for x in Q.parts(include_fixed=True)}
        for z in P.parts(include_fixed=True,opening_fraction=1):
            if 'short-backbone' in z['id']:
                self.assertEqual(z['part_id'],'32316.dat')
                np.testing.assert_allclose(z['origin_mm'],old[z['id'][-3:]]['origin_mm'],atol=1e-10)
    def test_basic_pressure_intent(self):
        r=F.pressure()
        self.assertTrue(all(x['nominal_penetration_mm']>=.10 for x in r))
        self.assertGreater(P.contact(1)[0]['gap_mm'],8.7)

if __name__=='__main__':unittest.main()
