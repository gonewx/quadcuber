"""Independent sign, nominal and uncertainty controls for the 600 cup margin screen."""
import pathlib
import subprocess
import sys
import unittest

class Margin(unittest.TestCase):
    def test_cli_examples(self):
        p = subprocess.run([sys.executable, "-B", str(pathlib.Path(__file__).with_name("margin.py"))],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        import json
        r = json.loads(p.stdout)
        self.assertEqual(r["physicalDisposition"], "HOLD_UNKNOWN")
        self.assertEqual(r["ideal"]["centered0"]["+X"], [0.4, 0.4])
        self.assertEqual(r["ideal"]["x+0.40"]["+X"], [0., 0.])
        self.assertEqual(r["ideal"]["x+0.41"]["+X"], [-0.01, -0.01])
        self.assertEqual(r["ideal"]["x-0.41"]["-X"], [-0.01, -0.01])
        self.assertEqual(r["ideal"]["x+0.42_yaw+0.86"]["+X"], [-0.437105432, -0.437105432])
        self.assertEqual(r["ideal"]["same_offset_negative_yaw"]["+X"], [-0.437105432, -0.437105432])
        self.assertAlmostEqual(r["idealHullCenteredLimitDeg"], .824471451901, places=8)
        self.assertEqual(r["nominalYOnly"]["guideBelowSeamMm"], 10.666666667)
        self.assertEqual(r["nominalYOnly"]["guideAboveShiftedAxleMm"], 1.)

    def test_stationary_projection_interior_and_terminal(self):
        from margin import extent
        lo, hi = extent([56.,56.], [56.,56.], [42., 48.])
        self.assertAlmostEqual(hi, 28*2**.5)
        self.assertLess(lo, hi)
        self.assertEqual(extent([54.,54.], [60.,60.], [90.,90.]), (30.,30.))

    def test_signed_intervals_and_central_budget(self):
        from margin import by_wall
        r = by_wall([56.,56.], [56.,56.], [.125,.25], [0.,0.], [0.,0.],
                    {k:[28.35,28.45] for k in ("+X","-X","+Z","-Z")},
                    {k:[0.,.075] for k in ("+X","-X","+Z","-Z")})
        self.assertEqual(r["+X"], [0.025,0.325])
        self.assertEqual(r["-X"], [0.4,0.7])
        self.assertEqual(r["+Z"], [0.275,0.45])

    def test_unmatched_wall_or_missing_inflation_does_not_get_default(self):
        from margin import by_wall
        wall = {k:[28.4,28.4] for k in ("+X","-X","+Z","-Z")}
        with self.assertRaises(ValueError):
            by_wall([56.,56.], [56.,56.], [0.,0.], [0.,0.], [0.,0.], wall, {"+X":[0.,0.]})
        with self.assertRaises(ValueError):
            by_wall([56.,56.], [56.,56.], [0.,0.], [0.,0.], [float("nan"),0.], wall, wall)

if __name__ == "__main__":
    unittest.main()
