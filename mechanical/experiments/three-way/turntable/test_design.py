import collections
import math
import unittest

import design as d


class TurntableDesign(unittest.TestCase):
    def test_exact_orientation_group(self):
        reachable = d.orientations()
        self.assertEqual(len(reachable), 24)
        self.assertEqual(len(set(reachable.values())), 24)
        self.assertEqual(d.bottom_turn(90), 'D')
        self.assertEqual(d.bottom_turn(-90), "D'")
        self.assertEqual(d.bottom_turn(180), 'D2')

    def test_three_distinct_actions(self):
        scene = d.scene()
        yaw, flip, layer = scene["actions"]
        self.assertEqual(d.to_orientation(yaw["frames"][-1]["cube"]["quaternion"]), (0,0,1,0,1,0,-1,0,0))
        self.assertEqual(flip["frames"][-1]["cube"]["position"], [0,0,0])
        self.assertEqual(d.to_orientation(flip["frames"][-1]["cube"]["quaternion"]), (1,0,0,0,0,-1,0,1,0))
        self.assertEqual(layer["frames"][-1]["cube"]["moves"], ["D"])
        self.assertEqual(layer["frames"][-1]["cube"]["quaternion"], [0,0,0,1])

    def test_gate_controls_exclusive_set(self):
        for spec in d.scene()['actions']:
            for frame in spec["frames"]:
                p = frame["pose"]
                ct = frame["cube"]
                if ct.get("turn"):
                    self.assertEqual(p["arm_slide"], 0)
                    self.assertEqual(p["arm_lift"], 0)
                    self.assertEqual(p["arm_roll"], 0)
                if abs(p["arm_roll"]) > 1e-8 and ct["position"][1] < d.FLIP_RISE:
                    self.assertIn(p["arm_roll"], [90])
        self.assertFalse(d.scene().get("physicalAcceptance", True))

    def test_export_bom_orientations_and_clearance(self):
        sc = d.scene()
        n = collections.Counter(v["partId"] for v in sc["nodes"] if v.get("includeInBom"))
        self.assertGreater(n["2780"], 8)
        self.assertGreater(n["32524"], 2)
        self.assertEqual(n["18938"], 1)
        self.assertEqual(n["18939"], 1)
        self.assertNotIn("32017", n)
        self.assertEqual(len(sc["nodes"]), len({p["id"] for p in sc["nodes"]}))
        for node in sc["nodes"]:
            self.assertAlmostEqual(sum(v*v for v in node['quaternion']), 1)
        self.assertGreater(d.verify()["analytic"]["flip_table_gap_mm"], 0)
        self.assertGreater(d.verify()["analytic"]["arm_lower_slice_gap_mm"], 0)
        self.assertGreater(d.verify()["analytic"]["park_yaw_gap_mm"], 0)
