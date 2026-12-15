import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().with_name('coordinator-flat-contact.py')
spec=importlib.util.spec_from_file_location('flat',p)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class FlatTest(unittest.TestCase):
    def test_b5_equalized_nominal_plane(self):
        e=m.E.measure(0.)
        self.assertAlmostEqual(m.gap(e['beta_degrees'][1],1,0.,0.,0.),-.15)
    def test_excluding_edge_catches_radially_outward_loss(self):
        a,b=m.E.measure(0.)['beta_degrees']
        self.assertGreater(m.gap(b,1,-1.,0.,1.5),0.035)
        self.assertLess(m.gap(b,1,0.,0.,1.5),0.)
        self.assertAlmostEqual(m.threshold(a,-1,-1.,0.),m.threshold(b,1,-1.,0.),places=4)
if __name__=='__main__': unittest.main()
