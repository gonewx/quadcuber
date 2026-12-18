from html.parser import HTMLParser
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("build_evidence_page", Path(__file__).with_name("build-evidence-page.py"))
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags, self.links = [], []
        self.feed(text)

    def handle_starttag(self, tag, attr):
        self.tags.append(tag)
        if tag == "a":
            self.links.append(dict(attr).get("href"))


def trace(first, move):
    return {"schema": "quadcuber-600-trace/v1", "mode": "OFFLINE_ONLY_HOLD",
            "physical": {"release": False, "actuatorOutput": False, "observationsIngested": 0, "stickersCommitted": 0},
            "frameReplay": {"verified": True, "physicalStickerUpdates": 0, "mathematicalLayerTransitions": 22},
            "input": {"facelets": "U" * 54, "valid": True}, "stages": [{"name": first, "seq": 0}],
            "algorithm": {"moves": [move] + ["D"] * 21}}


class EvidencePage(unittest.TestCase):
    def test_frozen_legal_cases_are_reported_separately_and_never_contain_facelets(self):
        a = trace("close_on_cup", "U'")
        b = trace("whole_yaw_y", "R2")
        b["input"]["facelets"] = "R" * 54
        facts = app.case_facts(a, b)
        all_html = app.render(facts)
        self.assertIn("A（legal-a）", all_html)
        self.assertIn("B（legal-b）", all_html)
        self.assertIn("U′", all_html)
        self.assertIn("R2", all_html)
        self.assertNotIn("U" * 54, all_html)
        self.assertIn("600", all_html)
        self.assertIn("不是 239", all_html)

    def test_active_content_is_only_links_to_three_unchanged_local_viewers(self):
        result = app.render([["a", "22", "U′", "原杯承托时收拢双夹"], ["b", "22", "R2", "双夹退出后绕 Y 转整方"]])
        dom = Page(result)
        self.assertEqual(dom.links, ["11478-LOCAL-HOLD.html", "239-bound-HOLD.html", "Palm-16-24-LOCAL-HOLD.html"])
        self.assertTrue(set(dom.tags).isdisjoint({"script", "iframe", "canvas", "video", "img", "button", "form"}))
        self.assertNotIn("https://", result)
        self.assertIn("先接管", result)
        self.assertIn("开位锁", result)
        self.assertIn("中心柱", result)

    def test_solver_only_report_does_not_admit_live_output_or_swapped_cases(self):
        a = trace("close_on_cup", "U'")
        b = trace("whole_yaw_y", "R2")
        b["input"]["facelets"] = "R" * 54
        with self.assertRaises(app.Blocked):
            app.case_facts(b, a)
        b["physical"]["actuatorOutput"] = True
        with self.assertRaises(app.Blocked):
            app.case_facts(a, b)

    def test_missing_or_swapped_published_rows_are_refused(self):
        report = []
        facts = [["a", "22", "U′", "原杯承托时收拢双夹"], ["b", "22", "R2", "双夹退出后绕 Y 转整方"]]
        for key, _, move, _ in facts:
            for title in ("四臂 11478", "单臂＋转台 239", "单掌 16/16+24"):
                ascii_move = move.replace("′", "'")
                report.append(f"| legal-{key} | {title} | {ascii_move} | 不冒充新模型 | 首缺 |")
        whole = "\n".join(report)
        self.assertEqual(len(app.route_rows(whole, facts)), 3)
        self.assertIn("旧名义路线", app.render(facts, app.route_rows(whole, facts)))
        self.assertNotIn("https://", app.render(facts, app.route_rows(whole, facts)))
        with self.assertRaises(app.Blocked):
            app.route_rows("\n".join(report[:-1]), facts)
        with self.assertRaises(app.Blocked):
            app.route_rows(whole.replace("| R2 |", "| U' |"), facts)

    def test_bad_input_refuses_before_creating_a_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(app.Blocked, "INPUT_MISSING"):
                app.build(folder, folder)
            self.assertFalse((folder / app.OUTPUT).exists())

    def test_exists_or_symlink_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            out = folder / app.OUTPUT
            out.write_text("existing")
            with self.assertRaises(FileExistsError):
                app.write_once(out, "should not overwrite")
            self.assertEqual(out.read_text(), "existing")
            out.unlink()
            out.symlink_to(folder / "absent")
            with self.assertRaises(FileExistsError):
                app.write_once(out, "should not follow symlinks")
            self.assertFalse((folder / "absent").exists())

    def test_wrong_viewer_hash_refuses_even_with_matching_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "239-bound-HOLD.html"
            p.write_text("<html>HOLD</html>")
            with self.assertRaisesRegex(app.Blocked, "INPUT_MISMATCH"):
                app.read_pinned(p, app.PREVIEWS["239-bound-HOLD.html"])


if __name__ == "__main__":
    unittest.main()
