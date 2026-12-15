import unittest
import numpy as np
import stock_head as S

class StockHeadTest(unittest.TestCase):
    def test_no_custom_hardware_or_old_front_in_build(self):
        for a in S.VARIANTS:
            parts=S.parts(a,include_fixed=True)
            self.assertEqual(len(parts),169 if a=="A-wheel" else 175)
            self.assertEqual(sum(x['material']=='rubber' for x in parts),2)
            self.assertEqual(sum(x['group']=="stock-front" for x in parts),20 if a=="A-wheel" else 26)
            ids={x['part_id'] for x in parts if x['group']=='stock-front'}
            self.assertFalse(ids&{'42610.dat','50945_nominal.dat','3032.dat','3710.dat','71709.dat'})

    def test_same_parts_open_and_closed_and_roll(self):
        for a in S.VARIANTS:
            q=S.parts(a); p=S.parts(a,opening_fraction=1); r=S.parts(a,roll_deg=90)
            self.assertEqual([x['id'] for x in q],[x['id'] for x in p])
            self.assertEqual([x['id'] for x in q],[x['id'] for x in r])
            for a0,b,c in zip(q,p,r):
                np.testing.assert_allclose(a0['triangles_mm']@S.M.rot_x(90).T,c['triangles_mm'],atol=1e-8)
                if a0['material']=='rubber':self.assertFalse(np.allclose(a0['triangles_mm'],b['triangles_mm']))

    def test_own_contact_not_style_width(self):
        for a in S.VARIANTS:
            src=S.pad_contact(a)
            self.assertEqual(len(src),2)
            for p in src:
                self.assertLess(p['gap_mm'],0)
                self.assertGreater(p['gap_mm'],-.6)
                self.assertLess(p['witness_mm'][0],-56./6.)
                self.assertGreaterEqual(p['witness_mm'][0],-28.)
        self.assertGreater(S.closed_angle('B-dogbone'),6.)

if __name__=='__main__':unittest.main()
