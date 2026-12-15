import json
from pathlib import Path
import unittest
import importlib.util

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('compliance', here/'coordinator-compliance.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class TestCompliance(unittest.TestCase):
    def test_contact_positive_both_ways(self):
        out = m.assess([(-.3,-.3),(.2,-.8),(-.8,.2)], .15, 0.)
        self.assertAlmostEqual(out["required_each_shoe_inward_mm"], .35)
        self.assertAlmostEqual(out["required_each_shoe_outward_mm"], .65)
        self.assertAlmostEqual(out["required_equalizer_each_side_mm"], .5)
        self.assertAlmostEqual(out["required_independent_relative_span_mm"], 1.)
        self.assertEqual(out["fixed_endpoint_two_pad_geometric_contact_cases"], 1)
    def test_reserve_is_adversarial_at_each_endpoint(self):
        out = m.assess([(.2,-.8),(-.8,.2)], .15, .1)
        self.assertAlmostEqual(out["required_each_shoe_inward_mm"], .45)
        self.assertAlmostEqual(out["required_each_shoe_outward_mm"], .75)
        self.assertAlmostEqual(out["required_equalizer_each_side_mm"], .6)
        self.assertAlmostEqual(out["required_independent_relative_span_mm"], 1.2)
    def test_reject_missing_or_nonfinite(self):
        for cases in ([], [(.2,)], [(None,-.8)], [(float('nan'),0)]):
            with self.assertRaises(ValueError):
                m.assess(cases, .15, 0.)
        with self.assertRaises(ValueError):
            m.assess([(.2,-.8)], .15, -.01)
    def test_screen_only_no_release(self):
        result = m.report(here/'coordinator-axial-contact.json', .15, 0.)
        self.assertEqual(result['status'], 'HOLD_LOAD_AND_ASSEMBLY')
        self.assertEqual(result['variants']['B']['result']['sampled_states'], 7)

if __name__ == '__main__':
    unittest.main()
