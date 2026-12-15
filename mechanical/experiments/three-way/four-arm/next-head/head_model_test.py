import unittest
import numpy as np
import head_model as H

class GeometryTest(unittest.TestCase):
    def test_fork_bore_and_pad_bools(self):
        finger,pad=H.solids()
        self.assertTrue(finger.isValid() and pad.isValid())
        self.assertEqual(len(finger.Solids()),1)
        self.assertEqual(len(pad.Solids()),1)
        self.assertFalse(finger.isInside(H.cq.Vector(0,0,0),1e-7))
        self.assertFalse(finger.isInside(H.cq.Vector(-16,0,0),1e-7))
        self.assertTrue(finger.isInside(H.cq.Vector(0,3.,0),1e-7))
        self.assertTrue(finger.isInside(H.cq.Vector(24,0,0),1e-7))
        for x in H.BUTTON_X:
            self.assertFalse(finger.isInside(H.cq.Vector(x,0,0),1e-7))
            self.assertTrue(pad.isInside(H.cq.Vector(x,0,0),1e-7))
        self.assertAlmostEqual(np.ptp(H.exact_bounds(pad)[:,2]),5.,places=6)
        self.assertAlmostEqual(finger.intersect(pad).Volume(),0.,places=6)

    def test_native_hole_compatibility(self):
        e=H.mounting_evidence()
        for f in e['connector_fits']:
            for b in f['bands']:
                self.assertGreater(b['radial_margin_mm'],.04,(f,b))
        self.assertGreater(e['rigid_root_demo']['min_nominal_radial_reserve_mm'],7.7)

    def test_real_head_revision_composition(self):
        for arm in 'RLFB':
            parts=H.parts(arm,include_fixed=True)
            self.assertEqual(len(parts),151)
            self.assertEqual(sum(p['is_rotating'] for p in parts),57)
            self.assertEqual(sum(p['part_id']=='nh-finger.dat' for p in parts),2)
            self.assertEqual(sum(p['part_id']=='nh-pad.dat' for p in parts),2)
            self.assertNotIn('50945_nominal.dat',{p['part_id'] for p in parts})
            self.assertEqual(len({p['id'] for p in parts}),151)

    def test_closed_open_roll(self):
        zero=H.parts('L')
        wide=H.parts('L',H.OPEN_STROKE_MM)
        flipped=H.parts('L',0,90)
        self.assertEqual([p['id'] for p in zero],[p['id'] for p in wide])
        pads=lambda ps:[p for p in ps if p['part_id']=='nh-pad.dat']
        for a,b,c in zip(pads(zero),pads(wide),pads(flipped)):
            self.assertFalse(np.allclose(a['triangles_mm'],b['triangles_mm']))
            rx=np.array([[1,0,0],[0,0,-1],[0,1,0]])
            np.testing.assert_allclose(a['triangles_mm']@rx.T,c['triangles_mm'],atol=1e-8)
        patch=H.contact_patch()
        self.assertGreaterEqual(patch['minimum_margin_to_target_slice_side_mm'],1.0)
        self.assertGreaterEqual(patch['hard_closed_margin_to_cube_pressure_faces_mm'],1.5)
        self.assertEqual(patch['pad_span_z_mm'],5.)

if __name__=='__main__':unittest.main()
