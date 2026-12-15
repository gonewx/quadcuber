import importlib.util
from pathlib import Path
import unittest

path=Path(__file__).resolve().with_name('coordinator-equalizer.py')
spec=importlib.util.spec_from_file_location('eq',path)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class EqualizerTest(unittest.TestCase):
    def test_symmetric_solution(self):
        x,g=m.solve(11.,11.)
        self.assertAlmostEqual(g,0.)
        self.assertAlmostEqual(m.closure_residual(x,g,11.,11.),0.)
    def test_mirror_is_not_commanded_fixed_position(self):
        a=m.solve(11.,12.)
        b=m.solve(12.,11.)
        self.assertAlmostEqual(a[0],b[0])
        self.assertAlmostEqual(a[1],-b[1])
        self.assertGreater(abs(a[1]),.3)
        self.assertAlmostEqual(m.closure_residual(*a,11.,12.),0.)
    def test_stock_links_and_round_rocker(self):
        for case in m.cases():
            self.assertLess(case["link_length_error_max_mm"],1e-6)
            self.assertAlmostEqual(case["pad_gaps_mm"][0],-.15,places=6)
            self.assertAlmostEqual(case["pad_gaps_mm"][1],-.15,places=6)
        x=m.rows(0.)
        self.assertTrue(any(q["part"]=="32523.dat" and q["label"]=="three-hole equalizer" for q in x))
        self.assertEqual(sum(q["part"]=="32316.dat" for q in x),2)
if __name__=='__main__': unittest.main()
