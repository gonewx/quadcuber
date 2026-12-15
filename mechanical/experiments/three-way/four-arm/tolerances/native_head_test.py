"""Regression checks: frozen instance ordering, raw poses and exact local clip."""
import collections
import unittest
import numpy as np
import native_head as H

class NativeHeadTest(unittest.TestCase):
    def test_source_fingerprints(self):
        self.assertEqual(H.check_frozen_sources(),H.SOURCE_HASHES)

    def test_frozen_part_boundary(self):
        for arm in 'RLFB':
            parts=H.head_parts(arm)
            self.assertEqual(len(parts),73)
            self.assertEqual(len({p['id'] for p in parts}),73)
            self.assertTrue(all(p['id'].startswith(arm+'-') for p in parts))
            front=collections.Counter(p['part_id'] for p in parts if p['group']=='fork-front')
            self.assertEqual(front,{'32449.dat':4,'4519.dat':2,'32123a.dat':4,
                '32054.dat':2,'32062.dat':2,'42610.dat':2,'50945_nominal.dat':2})
            self.assertEqual(sum(x['material']=='rubber' for x in parts),2)

    def test_native_basis_matches_viewer(self):
        for arm in 'RLFB':
            a=H.head_parts(arm,coord='ldraw')
            b=H.head_parts(arm,coord='viewer')
            for p,q in zip(a,b):
                np.testing.assert_allclose(p['triangles_mm']*np.array([1,-1,-1]),q['triangles_mm'])
                self.assertEqual(p['id'],q['id'])
            np.testing.assert_array_equal(H.arm_face(arm,'viewer'),H.arm_face(arm,'ldraw')*np.array([1,-1,-1]))

    def test_clip_not_raw_width(self):
        simple=np.array([[[-37.,0.,8.],[-27.,0.,11.],[-27.,30.,12.]]])
        like=[dict(id='L-001',part_id='sample.dat',group='fork-front',material='hard',triangles_mm=simple)]
        out=H.static_envelope(like,56.,axis='z')
        self.assertAlmostEqual(out['hard']['negative_margin_mm'],56/6.+10.7)
        self.assertTrue(out['hard']['positive_margin_mm'] < 0.)
        self.assertAlmostEqual(out['hard']['positive_witness']['witness_cube_point_mm'][2],11.933333333333333)

    def test_pose_and_slab(self):
        closed=H.head_parts('L')
        wide=H.head_parts('L',opening_deg=25)
        ferrules=[p for p in closed if p['part_id']=='32449.dat']
        self.assertAlmostEqual(max(float(p['triangles_mm'][...,2].max()) for p in ferrules),8.)
        self.assertAlmostEqual(min(float(p['triangles_mm'][...,2].min()) for p in ferrules),-8.)
        for a,b in zip(closed,wide):
            self.assertEqual(a['id'],b['id'])
        i=next(i for i,p in enumerate(closed) if p['material']=='rubber')
        self.assertFalse(np.allclose(closed[i]['triangles_mm'],wide[i]['triangles_mm']))

    def test_vertical_bias_can_remove_one_nominal_contact(self):
        raw=H.head_parts('L')
        pads=H.pad_contact(raw)
        self.assertTrue(all(-.31 < p['signed_gap_to_pad_face_mm'] < -.29 for p in pads))
        moved=H.pad_contact(H.transform_parts(raw,cube_center_mm=(0.,.5,0.)))
        self.assertTrue(any(p['signed_gap_to_pad_face_mm']>0 for p in moved))
        self.assertTrue(any(p['signed_gap_to_pad_face_mm']<-.79 for p in moved))

    def test_yaw_and_translated_cube_preserve_instance_ids(self):
        raw=H.head_parts('L')
        tilted=H.transform_parts(raw,head_tilt_deg=(0.,2.,0.),head_tilt_pivot_mm=(-104.,0.,0.),
                                cube_center_mm=(0.,0.,2.))
        self.assertEqual([p['id'] for p in raw],[p['id'] for p in tilted])
        self.assertNotEqual(float(raw[0]['triangles_mm'][0,0,2]),float(tilted[0]['triangles_mm'][0,0,2]))

if __name__=='__main__':
    unittest.main()
