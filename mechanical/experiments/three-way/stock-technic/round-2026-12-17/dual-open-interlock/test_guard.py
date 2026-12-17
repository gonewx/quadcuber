import dataclasses as dc
import unittest
from guard import MODEL, Completion, End, Frame, State, simulate, scenario_rows

A = 42
NOW = 103
S = State(A, 0, "fixture-layer-digest", 0)

def end(side):
    return End(f"injected-{side}-end", MODEL, 7, 100, "OPEN")

def fixture():
    return Frame(A, 7, 100, end("L"), end("R"), "CONFIRMED")

def proof(delta=15):
    return Completion("injected-cube-relative-readback", MODEL, 7, 0, delta, delta, S.layers)

class Interlock(unittest.TestCase):
    def blocked(self, frame, code):
        for sign in (-15, 15):
            with self.subTest(sign=sign):
                result = simulate(S, frame, NOW, sign, proof(sign))
                self.assertIn(code, result.reasons)
                self.assertFalse(result.simulated_intent)
                self.assertFalse(result.hardware_commands)
                self.assertIs(result.state, S)

    def test_qualified_both_sides_and_signed_confirmation_change_only_whole_yaw(self):
        for sign in (-15, 15):
            result = simulate(S, fixture(), NOW, sign, proof(sign))
            self.assertTrue(result.simulated_intent)
            self.assertEqual(result.reasons, ())
            self.assertEqual((result.state.a, result.state.b, result.state.layers, result.state.generation),
                             (A, sign, S.layers, 1))
            self.assertFalse(result.hardware_commands)

    def test_unknown_or_single_side(self):
        self.blocked(dc.replace(fixture(), left=None), "LEFT_UNKNOWN")
        self.blocked(dc.replace(fixture(), right=None), "RIGHT_UNKNOWN")
        self.blocked(dc.replace(fixture(), left=None, right=None), "LEFT_UNKNOWN")
        self.blocked(dc.replace(fixture(), right=dc.replace(end("R"), position="CLOSED")), "RIGHT_NOT_OPEN")

    def test_age_mixed_snapshot_and_future(self):
        self.blocked(dc.replace(fixture(), left=dc.replace(end("L"), tick=98)), "LEFT_STALE")
        self.blocked(dc.replace(fixture(), right=dc.replace(end("R"), tick=98)), "RIGHT_STALE")
        self.blocked(dc.replace(fixture(), right=dc.replace(end("R"), tick=104)), "RIGHT_FUTURE")
        self.blocked(dc.replace(fixture(), right=dc.replace(end("R"), capture=6)), "RIGHT_UNSYNC")
        self.blocked(dc.replace(fixture(), left=dc.replace(end("L"), tick=101)), "LEFT_UNSYNC")

    def test_duplicate_source_a_derived_or_wrong_model(self):
        self.blocked(dc.replace(fixture(), right=end("L")), "RIGHT_SOURCE")
        self.blocked(dc.replace(fixture(), right=dc.replace(end("R"), source="injected-A-encoder")), "RIGHT_SOURCE")
        self.blocked(dc.replace(fixture(), left=dc.replace(end("L"), revision="old")), "LEFT_REVISION")

    def test_support_unconfirmed_or_frame_stale(self):
        self.blocked(dc.replace(fixture(), support="UNKNOWN"), "SUPPORT_UNCONFIRMED")
        self.blocked(dc.replace(fixture(), support="LOST"), "SUPPORT_UNCONFIRMED")
        self.blocked(dc.replace(fixture(), tick=98), "FRAME_STALE")

    def test_no_completion_keeps_state(self):
        result = simulate(S, fixture(), NOW, 15, None)
        self.assertTrue(result.simulated_intent)
        self.assertIn("COMPLETION_REQUIRED", result.reasons)
        self.assertIs(result.state, S)

    def test_completion_not_matched_or_cube_not_following_keeps_state(self):
        for item in (dc.replace(proof(), cube_delta=0), dc.replace(proof(), b_delta=-15),
                     dc.replace(proof(), layers="different"), dc.replace(proof(), capture=6),
                     dc.replace(proof(), source="injected-A-encoder"), dc.replace(proof(), revision="old")):
            with self.subTest(item=item):
                result = simulate(S, fixture(), NOW, 15, item)
                self.assertTrue(result.simulated_intent)
                self.assertIn("COMPLETION_MISMATCH", result.reasons)
                self.assertIs(result.state, S)

    def test_capture_cannot_commit_twice(self):
        first = simulate(S, fixture(), NOW, 15, proof())
        second = simulate(first.state, fixture(), NOW, 15, proof())
        self.assertIn("CAPTURE_REPLAY", second.reasons)
        self.assertFalse(second.simulated_intent)
        self.assertIs(second.state, first.state)

    def test_report_uses_one_a_value_and_no_hardware(self):
        rows = scenario_rows()
        self.assertEqual({row["a_reading"] for row in rows}, {A})
        self.assertTrue(all(not row["hardware_commands"] for row in rows))
        self.assertEqual(sum(row["b_state_updated"] for row in rows), 2)
        self.assertEqual(len(rows), 26)

if __name__ == "__main__":
    unittest.main()
