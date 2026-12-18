#!/usr/bin/env python3
"""One published CAD witness and three synthetic decision-rule counterexamples."""
from argparse import ArgumentParser
from hashlib import sha256
from json import dumps, loads
from math import atan2, cos, degrees, isclose, radians, sin
from pathlib import Path

SOURCE = Path("mechanical/experiments/three-way/stock-technic/round-2026-12-16"
              "/stock-original-R-layer-motion-gate.json")
SOURCE_SHA = "7f37f32d022e57678529e8435566fa2012af9a7ee9a30d24cb10b30067dbf194"
SOURCE_REV = "1971170ae6e074b7973fab28b4feb0c8b06498b2"


def near(a, b):
    assert isclose(a, b, rel_tol=0, abs_tol=1e-9), (a, b)


def replay(root):
    if not __debug__:
        raise ValueError('ASSERTIONS_REQUIRED_FOR_OFFLINE_REPLAY')
    try:
        data = (root / SOURCE).read_bytes()
    except OSError as exc:
        raise ValueError('FROZEN_CAD_SOURCE_UNAVAILABLE: ' + SOURCE.as_posix()) from exc
    assert sha256(data).hexdigest() == SOURCE_SHA, "FROZEN_CAD_SOURCE_MISMATCH"
    x = loads(data)
    assert x["machine_always_hold"] and x["actual_resolving_wrench_not_validated"]
    phase = x["motion_class"]["four_closed_runtime_start"]
    outer = phase["rigid_rotation_against_other_three_arms_and_candidate_low_tray"]
    assert {v["sign"] for v in outer} == {-1, 1}
    assert all(v["continuous_no_unresolved_boxes"] and v["whole_arc_piece_candidate_count"] == 0
               and v["from_nominal_workframe_only_excludes_same_R_axle_and_bearings"] for v in outer)
    cases = x["active_native_tire_contact_loss"]
    assert len(cases) == 4
    assert {v["world_dir"] for v in cases} == {-1, 1}
    sample = next(v for v in cases if v["world_dir"] == 1 and v["center_shift_UVW_mm"] == [0, -.30, -.40])
    tire_min = sample["co_rotating_tire_min_signed_V_mm"]

    def gap(angle):
        theta = radians(angle)
        return tire_min - (28 - .30 * cos(theta) - .40 * sin(theta))

    threshold = sample["exact_axis_projection_positive_gap_interval_absolute_deg"][0]
    peak_angle = degrees(atan2(.40, .30))
    near(gap(threshold), 0)
    near(gap(peak_angle), sample["positive_gap_peak_mm"])
    assert gap(0) < 0 < gap(1) and gap(90) > 0
    for c in cases:
        near(c["positive_gap_peak_mm"], gap(peak_angle))
        assert c["interval_start_is_first_sufficient_plane_separator_not_first_3D_loss_proof"]
    # The arithmetic below is deliberately synthetic; numbers are NOT robot settings.
    speed, available = 20, .55
    delay_ms = {"sensor_gap": 8, "processing": 4, "drive_response": 4}
    extra_brake, angle_uncertainty = .26, .04
    reach = speed * sum(delay_ms.values()) / 1000 + extra_brake + angle_uncertainty
    ignored_sensor_gap = reach - speed * delay_ms["sensor_gap"] / 1000
    assert ignored_sensor_gap < available < reach
    capacity_plus, capacity_minus, requirement = 1.22, 1.03, 1.05
    assert capacity_minus < requirement < capacity_plus
    other_layer, error, synthetic_limit = [0, .22, 0], .03, .15
    assert max(abs(v) for v in [other_layer[0], other_layer[-1]]) <= synthetic_limit
    assert max(abs(v) for v in other_layer) - error > synthetic_limit
    return {
        "status": "HOLD", "physicalCommands": 0, "physicalFaceletsCommitted": 0,
        "publishedRModelOnly": {
            "revision": SOURCE_REV, "rawSha256": SOURCE_SHA,
            "scope": "original R, ideal 56mm, frozen error corner; never actual fall, force or manufacturing tolerance",
            "externalSweepsWithoutCandidatesSigns": sorted(v["sign"] for v in outer),
            "fourSignedErrorCorners": len(cases), "planeSufficientBeyondDeg": round(threshold, 9),
            "planeGapAtZeroMm": round(gap(0), 9), "planeGapAtOneDegMm": round(gap(1), 9),
            "peakAtDeg": round(peak_angle, 9), "peakGapMm": round(gap(peak_angle), 9),
            "reason": "EXTERNAL_CLEARANCE_NOT_DYNAMIC_CUSTODY",
        },
        "syntheticOnly": [
            {"reason":"STOPPING_TAIL_EXCEEDS_CERTIFIED_ARC","availableDeg":available,
             "withoutSensorGapDeg":round(ignored_sensor_gap, 3),"withSensorGapDeg":round(reach, 3)},
            {"reason":"NEGATIVE_SIGN_REACTION_BELOW_DEMAND","dimensionlessRequirement":requirement,
             "positiveCapacity":capacity_plus,"negativeCapacity":capacity_minus},
            {"reason":"NEIGHBOR_LAYER_MOVED_MID_ARC_DESPITE_CORRECT_ENDPOINTS",
             "neighborSamplesDeg":other_layer,"guaranteedMidAbsDeg":round(max(other_layer)-error, 2),
             "illustrativeBoundDeg":synthetic_limit}
        ],
    }


if __name__ == "__main__":
    cmd = ArgumentParser(description=__doc__)
    cmd.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[5])
    args = cmd.parse_args()
    try:
        result = replay(args.repo)
    except (AssertionError, OSError, ValueError, KeyError) as exc:
        print(dumps({"status":"HOLD","physicalCommands":0,"physicalFaceletsCommitted":0,
                     "error":str(exc)}, indent=2))
        raise SystemExit(2)
    print(dumps(result, indent=2))
