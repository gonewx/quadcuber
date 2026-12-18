from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import unittest,tempfile
sp=spec_from_file_location("matrix",Path(__file__).with_name("chromium-smoke-five.py"))
m=module_from_spec(sp);sp.loader.exec_module(m)
class FailClosed(unittest.TestCase):
    def test_demands_all_five_real_cases_not_a_partial_green(self):
        report={"browserStarted":True,"cases":[dict(id=k,webgl=True,checksComplete=True) for k in m.ORDER]}
        self.assertTrue(m.browser_pass(report))
        self.assertFalse(m.browser_pass({**report,"cases":report["cases"][:-1]}))
        self.assertFalse(m.browser_pass({**report,"browserStarted":False}))
        clone=[*report["cases"][:-1],report["cases"][0]]
        self.assertFalse(m.browser_pass({**report,"cases":clone}))
        failed=[{**x,"webgl":False} if i==3 else x for i,x in enumerate(report["cases"])]
        self.assertFalse(m.browser_pass({**report,"cases":failed}))
    def test_diagnostics_require_original_hash_and_unchanged_shared_source(self):
        with tempfile.TemporaryDirectory() as target:
            root=Path(target)
            with self.assertRaisesRegex(RuntimeError,"MISSING_OR_CHANGED_SHARED_SMOKE"):
                m.shared(root/"chromium-smoke.py")
            f=root/m.EXTRA["ring6"][0]
            f.write_text("<html>not source bytes</html>")
            with self.assertRaisesRegex(RuntimeError,"ARTIFACT_PIN_MISMATCH"):
                m.extra_input(root,"ring6")
    def test_unseen_or_reordered_diagnostic_cannot_be_a_valid_pose_inventory(self):
        good=[dict(key=k,poseSHA256="f"*64) for k in m.RUNTIME["ring6"]["keys"]]
        self.assertEqual(len(m.expected_frames("ring6",{"frames":good})),6)
        for x in (good[::-1],good[:-1],good+[good[0]],[{**q,"poseSHA256":"missing"} for q in good]):
            with self.assertRaisesRegex(RuntimeError,"DIAGNOSTIC_SOURCE_ORDER_OR_SIGNATURE"):
                m.expected_frames("ring6",{"frames":x})

if __name__=="__main__":unittest.main()
