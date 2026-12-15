import importlib.util
from pathlib import Path
import unittest
import numpy as np

p=Path(__file__).resolve().with_name('coordinator-short-structural-tie.py')
s=importlib.util.spec_from_file_location('q',p)
m=importlib.util.module_from_spec(s)
s.loader.exec_module(m)

class TieTest(unittest.TestCase):
    def test_exactly_two_fixed_ties_changed(self):
        prior=m.H.N.one(16.,0.,True)
        new=m.native(16.,0.,True)
        self.assertEqual(len(prior),len(new))
        dif=[(a,b) for a,b in zip(prior,new) if a!=b]
        self.assertEqual(len(dif),2)
        for a,b in dif:
            self.assertEqual(a['part'],'3708.dat')
            self.assertEqual(b['part'],'23948.dat')
            self.assertEqual(b['xyz_mm'][0],20.)
            self.assertEqual(a['rot'],b['rot'])

    def test_shorter_tie_still_overlaps_both_old_bushes(self):
        new=m.native(16.,0.,True)
        for p in new:
            if p['part']=='23948.dat' and p['id'].startswith('fixed-structural-tie'):
                x=m.H.N.mesh(p)[:,:,0]
                self.assertLess(x.min(),-8.)
                self.assertGreater(x.max(),56.)
    def test_new_parts_stay_inside_old_axis_boxes(self):
        orig=m.H.N.one(16.,0.,True)
        for a,b in zip(orig,m.native(16.,0.,True)):
            if a['part']==b['part']: continue
            x,y=m.H.N.mesh(a),m.H.N.mesh(b)
            self.assertTrue(np.all(y.min((0,1))>=x.min((0,1))-1e-9))
            self.assertTrue(np.all(y.max((0,1))<=x.max((0,1))+1e-9))

    def test_signed_joint_budget(self):
        vals=m.budget()
        self.assertLess(vals['original']['X']['joint_clearance_lower_mm'],0.)
        self.assertGreater(vals['shortened']['X']['joint_clearance_lower_mm'],1.)
if __name__=='__main__': unittest.main()
