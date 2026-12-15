import importlib.util
from pathlib import Path
import unittest
import numpy as np

p=Path(__file__).resolve().with_name('coordinator-twin-axial-port.py')
s=importlib.util.spec_from_file_location('a',p)
m=importlib.util.module_from_spec(s)
s.loader.exec_module(m)

class PortTest(unittest.TestCase):
    def test_replaces_old_6536_only(self):
        a=m.H.N.one(16.,0.,True)
        b=m.rows(16.,0.,True,True)
        lookup={v['id']:v for v in b}
        self.assertEqual([v['id'] for v in a if v['id'] not in lookup],['front-output-key-bearing'])
        for v in a:
            if v['id'] in lookup:self.assertEqual(v,lookup[v['id']])

    def test_eight_mm_stack_and_two_axes(self):
        b=m.rows(16.,0.,True,True)
        rows=[p for p in b if p['id'].startswith('twin-root-41677')]
        intervals=[]
        for p in rows:
            x=m.H.N.mesh(p)[:,:,0];intervals.append((x.min(),x.max()))
        self.assertEqual(sorted(intervals),[(40.,44.),(44.,48.)])
        axes=sorted(p['xyz_mm'][1] for p in b if p['id'].startswith('twin-rail-'))
        self.assertEqual(axes,[-8,8])

    def test_output_bridge_still_stock(self):
        b=m.rows(16.,90.,True,True)
        q=next(p for p in b if p['id']=='twin-output-32523')
        self.assertEqual(q['part'],'32523.dat')
        self.assertEqual(q['xyz_mm'],[56.,0.,0.])
        self.assertAlmostEqual(np.linalg.det(np.asarray(q['rot'])),1.)
if __name__=='__main__':unittest.main()
