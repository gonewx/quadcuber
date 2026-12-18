from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import unittest
spec=spec_from_file_location("bridge",Path(__file__).with_name("audit-interface.py"))
a=module_from_spec(spec);spec.loader.exec_module(a)

class TestMapping(unittest.TestCase):
    def judge(self,R=(0.,0.),L=(0.,0.)):
        return a.classify({"R":R,"L":L,"F":(0.,0.),"B":(0.,0.)})

    def test_common_shaft_rejects_both_single_half_directions(self):
        for p in ((13.25,0.),(0.,13.25)):
            self.assertEqual(self.judge(p), "IMPOSSIBLE_WITH_THIS_PAIRED_SHAFT")

    def test_only_closed_and_R_both_match_local_pair(self):
        self.assertEqual(self.judge(), "CLOSED_R_DATUM_ONLY")
        self.assertEqual(self.judge((13.25,13.25)), "R_PAIRED_LOCAL_MODEL_MATCH_ONLY")
        self.assertEqual(self.judge((13.25,13.25),(13.25,13.25)), "R_PROJECTION_ONLY_LEFT_AND_ARMS_NOT_AUDITED")
        self.assertEqual(self.judge((6.625,6.625),(6.625,6.625)), "R_PROJECTION_ONLY_LEFT_AND_ARMS_NOT_AUDITED")

    def test_refuses_wrong_direction_unshown_arm_or_extrapolation(self):
        for bad in ({"R":(-13.25,-13.25)},{"R":(16.,16.)},{"F":(1.,1.)},{"B":(0.,1.)}):
            X={"R":(0.,0.),"L":(0.,0.),"F":(0.,0.),"B":(0.,0.)};X.update(bad)
            with self.assertRaisesRegex(ValueError,"outside frozen no-cube scope"):
                a.classify(X)
if __name__=='__main__':
    unittest.main()
