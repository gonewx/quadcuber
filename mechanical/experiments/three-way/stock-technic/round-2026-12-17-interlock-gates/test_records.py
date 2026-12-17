from pathlib import Path
import json
import os
import unittest

import replay_32054
import verify_records

HERE=Path(__file__).resolve().parent

class SourceOnly(unittest.TestCase):
    def test_immutable_capsules_and_named_contracts(self):
        r=verify_records.replay(HERE)
        self.assertEqual(r["capturedRecord"]["R_quarter_positions_same_false_depth"],[-90.,90.])
        self.assertEqual(r["capturedRecord"]["no_capture_horizontal_stop"],True)
        self.assertEqual(r["threeLineRecord"]["true_steps_in_palm"],0)
        self.assertFalse(r["full_external_geometry_recomputed"])

    def test_four_keys_from_frozen_git_sources(self):
        actual=replay_32054.audit(Path(os.environ["QC_979_REPO"]))
        expected=json.loads((HERE/"three-line-gates.json").read_text())["fourArm"]
        self.assertEqual(actual,expected)
