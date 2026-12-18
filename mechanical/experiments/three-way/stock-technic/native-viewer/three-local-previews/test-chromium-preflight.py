#!/usr/bin/env python3
"""Non-browser regressions: no mock result here counts as graphics proof."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("chromium-smoke.py")
spec = importlib.util.spec_from_file_location("browser_smoke", SCRIPT)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class FailClosed(unittest.TestCase):
    def test_reports_missing_browser_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(smoke.PreflightError, "CHROMIUM_UNAVAILABLE"):
                smoke.chromium_version(Path(tmp, "no-chromium"))

    def test_missing_or_modified_html_is_rejected_before_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(smoke.PreflightError, "INPUT_MISSING"):
                smoke.verify(Path(tmp), "jaw")
            html = Path(tmp, smoke.CASES["jaw"][0])
            html.write_text("<html>not the frozen source</html>", encoding="utf-8")
            with self.assertRaisesRegex(smoke.PreflightError, "INPUT_MISMATCH"):
                smoke.verify(Path(tmp), "jaw")

    def test_input_that_changes_during_copy_never_counts_as_pinned(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as copied:
            root, target = Path(tmp), Path(copied)
            b = b"<html>test only</html>"
            filename = "layout-test.html"
            root.joinpath(filename).write_bytes(b)
            def bad_copy(path, into):
                into = Path(into)
                into.joinpath(path.name).write_bytes(b"<html>changed</html>")
            with patch.dict(smoke.CASES, {"jaw": (filename, smoke.sha256(b))}):
                with patch.object(smoke.shutil, "copyfile", side_effect=lambda x,y: bad_copy(x, y.parent)):
                    with self.assertRaisesRegex(smoke.PreflightError, "INPUT_MISMATCH"):
                        smoke.freeze_inputs(root, target)

    def test_non_chromium_executable_never_counts_as_browser(self):
        binary = shutil.which("true")
        if not binary:
            self.skipTest("true executable unavailable")
        with self.assertRaisesRegex(smoke.PreflightError, "CHROMIUM_UNAVAILABLE"):
            smoke.chromium_version(Path(binary))

    def test_only_fully_executed_graphics_report_exits_zero(self):
        base = {"browserStarted": True, "cases": [
            {"id": name, "webgl": True, "checksComplete": True} for name in smoke.CASES
        ]}
        self.assertTrue(smoke.browser_pass(base))
        for key in ("jaw", "turntable", "palm"):
            with self.subTest(key=key):
                self.assertFalse(smoke.browser_pass({**base, "cases": [
                    case for case in base["cases"] if case["id"] != key]}))
        self.assertFalse(smoke.browser_pass({**base, "browserStarted": False}))
        bad = [dict(entry) for entry in base["cases"]]
        bad[0]["webgl"] = False
        self.assertFalse(smoke.browser_pass({**base, "cases": bad}))
        repeated = [*base["cases"][:-1], base["cases"][0]]
        self.assertFalse(smoke.browser_pass({**base, "cases": repeated}))


if __name__ == "__main__":
    unittest.main()
