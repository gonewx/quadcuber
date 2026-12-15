import unittest
import numpy as np
import nose24 as A
from nose16_audit import positive_area_patch

def lookup(pp,id):
    return next(x for x in pp if x['id']==id)
def xminmax(p):
    q=A.mesh(p)[...,0]
    return [float(q.min()),float(q.max())]

class OriginalBench(unittest.TestCase):
    def test_real_16mm_stops_not_a_slider_label(self):
        r=A.one(0); d=A.one(16,90,True)
        x0,x1=[xminmax(lookup(p,'moving-round-through-hole-crossbar')) for p in (r,d)]
        self.assertEqual(x0,[12.,20.]);self.assertEqual(x1,[28.,36.])
        self.assertEqual(xminmax(lookup(r,'16mm-rear-hard-stop-+1'))[1],x0[0])
        self.assertEqual(xminmax(lookup(d,'8mm-stop-insert-1'))[0],x1[1])
        self.assertRaises(ValueError,A.one,0,0,True)
    def test_through_key_and_independent_dock(self):
        a=A.one(16,0,True); b=A.one(16,90,True)
        q=A.proof(a)
        self.assertEqual(q['keyed_transfer']['full_key_engagement_depth_at_retract_deploy_mm'],[8.,8.])
        self.assertEqual(q['keyed_transfer']['actual_60483_input_axial_mm'],[-12.,-4.])
        self.assertFalse(q['release'])
        for t in ('N','P'):
            key='LOAD-DUAL-MANUAL-DOCK-PIN-'+t
            lock=lookup(a,key);seat=lookup(a,'moving-dock-hard-seat-'+t)
            self.assertEqual(lock['xyz_mm'],lookup(b,key)['xyz_mm'])
            # Native 6536 round hole is at +8mm local Y and has local axis Z.
            rot=np.asarray(seat['rot'],float)
            center=np.asarray(seat['xyz_mm'])+rot@[0.,8.,0.]
            sign=-1. if t=='N' else 1.
            np.testing.assert_allclose(center,np.asarray(lock['xyz_mm'])+[0,0,-4.*sign],atol=1e-8)
            self.assertGreater(abs(rot[2,2]),.999)
    def test_load_binding_real_planes(self):
        p={q['id']:A.mesh(q) for q in A.one(16,0,True)}
        pairs=[('gear-positive-front-retaining-bearing','turning-stock-60483-manual-key',-4),
            ('input-back-bridge-lower','turning-stock-60483-manual-key',-12),
            ('moving-8L-stop-spindle','front-output-key-bearing',48),
            ('front-real-compression-spacer','front-output-key-bearing',40),
            ('moving-round-through-hole-crossbar','front-real-compression-spacer',36),
            ('moving-round-through-hole-crossbar','stock-preload-vertical-compression-rib-8',28),
            ('lower-moving-round-crossbar','moving-dock-hard-seat-P',28)]
        for a,b,x in pairs:
            self.assertGreater(positive_area_patch(p[a],p[b],(0,1,2),x)['sample_points_in_both_face_projections'],0,(a,b,x))

if __name__=='__main__':unittest.main()
