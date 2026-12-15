import importlib.util
from pathlib import Path
import unittest

p=Path(__file__).resolve().with_name('coordinator-one-servo-stroke.py')
spec=importlib.util.spec_from_file_location('drive_stroke',p)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class StrokeTest(unittest.TestCase):
    def test_stock_16_old_not_enough(self):
        x=m.stage(16.,-8.,48.,30.,150.,24.,3.811081126882854)
        self.assertAlmostEqual(x['raw_distance_mm'],27.71281292110204)
        self.assertLess(x['nominal_unallocated_mm'],0.)
        self.assertEqual(x['geometry_gate'],'INSUFFICIENT_STROKE')

    def test_stock_24_has_geometric_headroom_only(self):
        x=m.stage(24.,-16.,48.,50.,130.,24.,3.811081126882854)
        self.assertAlmostEqual(x['nominal_unallocated_mm'],3.042724138071037)
        self.assertEqual(x['geometry_gate'],'GEOMETRY_ONLY_HOLD')
        self.assertGreater(x['certified_abs_slope_lower_mm_per_rad'],0.)

    def test_bad_command_not_accepted(self):
        for a,b in [(None,150.),(120.,60.),(0.,180.),(50.,180.)]:
            with self.assertRaises(ValueError):
                m.stage(24.,-16.,48.,a,b,24.,3.81)
if __name__=='__main__': unittest.main()
