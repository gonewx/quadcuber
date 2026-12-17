"""Integration only. No generated artifacts are read from the existing worktree."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
TOOL = HERE / "prepare_pinned_inputs.py"
BASE = "c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f"
TIP = "7529f2838619e0c7df78b5420e632decf3ae2c97"
STOCK = "mechanical/experiments/three-way/stock-technic"
ZIP = "OPEN-ROOF-CASSETTE-EVIDENCE.zip"
MESH = "mechanical/experiments/three-way/viewer/meshes.js"
CASSETTE_AUDIT_FILES = (
    "five-x-level-shoe-band-install-path.py", "five-x-heel-belt-tube.py",
    "five-x-heel-audit.py", "five-x-module-audit.py", "five-ev3-medium-audit.py",
    "five-native-audit.py", "five-native-v3-audit.py",
)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

class PinIntegration(unittest.TestCase):
    def setUp(self):
        self.repo = Path(os.environ["QC_TEST_REPO"])
        self.zip = os.environ.get("QC_TEST_PINNED_ZIP")

    def run_pin(self, dest, zip_path=None):
        cmd = [sys.executable, "-B", str(TOOL), "--repo", str(self.repo), "--output", str(dest)]
        if zip_path is not None:
            cmd += ["--palm-zip", str(zip_path)]
        return subprocess.run(cmd, capture_output=True, text=True)

    def test_rebuild_two_exact_outputs(self):
        with TemporaryDirectory() as work:
            output = Path(work) / "new"
            r = self.run_pin(output, self.zip)
            self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
            self.assertIn("54 LDraw part meshes, 0 network requests", r.stdout)
            self.assertIn("128 attributed blocks", r.stdout)
            self.assertEqual(sha(output/"c5835d"/MESH), "26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063")
            self.assertEqual(sha(output/"cassette-three-local-poses-embedded.mpd"), "dfea42024a68e581d37a1453dad5d63936d3f7d3f9ccac6f7d5daad054cb1119")
            self.assertEqual(sha(output/ZIP), "4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9")
            # Matching caches alone cannot show the final exporter has its imports.
            git_env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
            for name in CASSETTE_AUDIT_FILES:
                with self.subTest(audit_import=name):
                    rel = f"{STOCK}/in-hand/{name}"
                    expected = subprocess.check_output(
                        ["git", "--no-replace-objects", "-C", str(self.repo), "show", f"{BASE}:{rel}"],
                        env=git_env)
                    actual = output/"c5835d"/rel
                    self.assertTrue(actual.is_file(), f"missing cassette export import: {name}")
                    self.assertEqual(actual.read_bytes(), expected)

    def test_refuse_wrong_local_zip_and_never_create_output(self):
        with TemporaryDirectory() as work:
            w = Path(work)
            fake = w/ZIP
            fake.write_bytes(b"not the original zip")
            r = self.run_pin(w/"new", fake)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("ZIP identity", r.stderr)
            self.assertFalse((w/"new").exists())

    def test_refuse_existing_output_and_leave_it_unchanged(self):
        with TemporaryDirectory() as work:
            w = Path(work)
            keep = w/"keep"
            keep.write_bytes(b"existing")
            r = self.run_pin(w, self.zip)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("output already exists", r.stderr)
            self.assertEqual(keep.read_bytes(), b"existing")
