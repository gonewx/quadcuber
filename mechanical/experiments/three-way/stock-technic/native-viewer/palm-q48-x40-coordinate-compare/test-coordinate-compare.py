"""Validate independent static panels and a real invalid-source refusal."""
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

EXP, BASE, OUTPUT = map(Path, sys.argv[1:4])
sys.argv[1:] = []
SELF = Path(__file__).resolve().parent
STOCK = Path("mechanical/experiments/three-way/stock-technic")
WALK = STOCK / "in-hand/palm-fixed-u-x40-local-return"
Q48 = STOCK / "native-viewer/first-same-revision-diagnostics/palm-q48-reference-audit.json"
EXTRACT = STOCK / "in-hand/palm-64781-slide-sweep/extract.cjs"

class StaticComparison(unittest.TestCase):
    def test_native_sources_never_share_motion(self):
        data = json.loads((OUTPUT / "palm-q48-x40-coordinates.json").read_text())
        old, new = data["studies"]
        self.assertEqual(data["coordinateSystem"], "RH_Y_UP_XYZ_mm")
        self.assertFalse(data["browserVerified"])
        self.assertFalse(data["geometryAssetIncluded"])
        self.assertIsNone(old["motionKey"])
        self.assertIsNone(new["motionKey"])
        self.assertEqual(len(old["parts"]), 5)
        self.assertEqual(len(old["strictCrossings"]), 5)
        self.assertEqual(len(new["parts"]), 36)
        self.assertEqual(new["sharedSourceCentralCaps"], 4)
        self.assertEqual(new["parkedSideSeparatingCoordinate"]["gapMm"], .4)
        self.assertEqual(new["parkedSideSeparatingCoordinate"]["axis"], "Y")
        self.assertEqual(new["UOnlyVerticalBoundsGapMm"], 12.)
        self.assertEqual(data["stageLinks"], [])
        self.assertFalse(any(x["physicalAcceptance"] for x in (old,new)))
        self.assertFalse(new["fixedCommonReturnKnown"])
        self.assertIn("D_ground_frame", {p["id"] for p in new["parts"]})
        self.assertNotIn("wrist-foot48--48", {p["id"] for p in new["parts"]})

    def test_svg_no_motion_external_assets_or_mesh(self):
        root = ET.parse(OUTPUT / "palm-q48-x40-coordinate-compare.svg").getroot()
        panels = {e.get("id"): e for e in root.iter() if e.get("data-mm-scale")}
        self.assertEqual(set(panels), {"legacy-xy", "legacy-xz", "x40-xy", "x40-xz"})
        self.assertEqual(len({e.get("data-mm-scale") for e in panels.values()}), 1)
        self.assertEqual(root.get("data-motion"), "none")
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            self.assertIn(tag, {"svg","title","desc","g","line","rect","text"})
            for attr in element.attrib:
                self.assertFalse(attr.rsplit("}", 1)[-1].startswith(("href","on")))

    def test_wrong_source_stops_before_any_output(self):
        with tempfile.TemporaryDirectory() as temp:
            exp = Path(temp)
            for suffix in (WALK/"x40-direct.py", WALK/"witness.txt", Q48, EXTRACT):
                target = exp/suffix
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((EXP/suffix).read_bytes())
            script = exp/WALK/"x40-direct.py"
            script.write_bytes(script.read_bytes()+b'\nraise SystemExit("must not run")\n')
            out = exp/"out"
            r = subprocess.run([sys.executable, "-B", str(SELF/"compare.py"),
                "--experiment", str(exp), "--baseline", str(BASE), "--output", str(out)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            self.assertEqual(r.returncode, 3)
            self.assertIn("source identity failed: x40-direct.py", r.stderr)
            self.assertFalse(out.exists())

if __name__ == "__main__":
    unittest.main()
