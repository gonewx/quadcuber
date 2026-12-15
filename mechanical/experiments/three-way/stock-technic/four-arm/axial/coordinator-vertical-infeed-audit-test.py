import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().with_name('coordinator-vertical-infeed-audit.py')
s=importlib.util.spec_from_file_location('v',p)
m=importlib.util.module_from_spec(s)
s.loader.exec_module(m)

class TestInfeed(unittest.TestCase):
    def test_bound_keeps_signed_extremes(self):
        x,z=m.bounds_each_axis(56.,2.,1.)
        self.assertLess(x,31.1)
        self.assertGreater(x,z)
        self.assertGreater(z,30.9)
    def test_zero_expansion(self):
        self.assertEqual(m.bounds_each_axis(56.,0.,0.),(28.,28.))
    def test_nominal_bad(self):
        with self.assertRaises(ValueError): m.bounds_each_axis(56.,-2.,1.)
if __name__=='__main__': unittest.main()
