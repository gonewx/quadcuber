import os
import unittest
from pathlib import Path

from identity import replay

ROOT = Path(os.environ["QC_FOUR_IDENTITY_BUNDLE"])


class IdentityScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x = replay(ROOT)

    def test_exact_reference_is_not_hardware_permission(self):
        self.assertEqual(self.x["exactLocalReference"]["membership"], "MATCHED_LOCAL_SOURCE_REFERENCE_ONLY")
        self.assertEqual(self.x["physical"], {"status": "HOLD", "commands": 0, "physicalFaceletsCommitted": 0})

    def test_all_six_expanded_memberships_keep_static_parts(self):
        rows = self.x["exactLocalReference"]["stations"]
        self.assertEqual(len(rows), 6)
        self.assertTrue(all((r["instances"], r["stationaryForThisStroke"], r["nonrotating18939"]) == (988, 292, 4) for r in rows))
        self.assertEqual([r["displacedFromZero"] for r in rows], [0, 87, 87, 174, 348, 348])

    def test_scope_and_raw_bundle_are_independent(self):
        x = self.x["negative"]
        self.assertEqual(x["report_only_with_wrong_bundle"]["reasons"], ["DIFFERENT_FROZEN_BUNDLE"])
        self.assertEqual(x["same_exact_mpd_relabeled_as_old_loaded_layer"]["reasons"],
                         ["DIFFERENT_CONFIG_ID", "DIFFERENT_OPERATION_SCOPE"])
        self.assertEqual(x["loaded_with_same_fixture_id"]["reasons"], ["DIFFERENT_OPERATION_SCOPE"])

    def test_missing_static_count_and_equal_count_alias_both_reject(self):
        x = self.x["negative"]
        self.assertEqual(x["omit_48_static_62462"]["displayedInstances"], [940]*6)
        self.assertEqual(x["delete_one_shared_nonrotating_18939"]["displayedInstances"], [984]*6)
        self.assertEqual(x["replace_18939_with_rotor_18938"]["displayedInstances"], [988]*6)
        for k in ["omit_48_static_62462", "delete_one_shared_nonrotating_18939", "replace_18939_with_rotor_18938"]:
            self.assertEqual(x[k]["reasons"], ["DIFFERENT_COMPLETE_INSTANCE_SET"])
