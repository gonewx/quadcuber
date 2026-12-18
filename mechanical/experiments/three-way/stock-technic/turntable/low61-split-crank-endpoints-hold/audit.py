#!/usr/bin/env python3
"""Frozen same-version geometry diagnostics, never an operating transition."""
import argparse
import contextlib
import hashlib
import io
import json
import math
import runpy
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

SPLIT = "893ebaf7e0bb4cfac5d6cde3044edc16c3a3c3a2c8def2a0235261d009c8eb2e"
BEFORE = "e72b4f8ce96207e568209483216083a6184676be68dcad48a4f3deb18d392a59"
STOCK = "ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e"
SHOE = "1c9870be9ea64b8a24bd938d02118cec9396b1cdc6c3e93fde8c2d59a0935c54"
RD = np.diag([1., -1., -1.])  # LDraw raw local basis to analysis local basis
WORLD_PLUS_Z = np.array([0., 0., 1.])


def require(predicate, message):
    if not predicate:
        raise ValueError(message)


def pin(file, digest):
    raw = file.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, f"wrong frozen content: {file.name}")
    return raw


def rounded(value):
    v = float(value)
    return 0. if abs(v) < 1e-12 else round(v, 9)


def numbers(a):
    return np.vectorize(rounded, otypes=[float])(a).tolist()


def same(a, b):
    return np.allclose(a, b, atol=2e-10, rtol=0.)


def raw_feature(db, key):
    matches = [line.split() for line in db["s/60483s01.dat"].splitlines()
               if line.startswith("1 ") and line.endswith(" " + key)]
    require(len(matches) == 1, "one exact named hole in native 60483 subpart is required")
    r = matches[0]
    p = np.array(r[2:5], float)
    M = np.array(r[5:14], float).reshape(3, 3)
    # The primitive extends from local y=0 to 1, transformed by its native Type-1 row.
    return np.array([p, p + M[:, 1]]) * .4


def run(a):
    src = a.sources / "turntable"
    split = (src / "independent-61-right-split-drive-seat" / "split.py").resolve()
    pin(split, SPLIT)
    stored = pin(split.with_name("witness.json"), BEFORE)
    pin(a.stock / "generated/mechanical/models/FB0-held.mpd", STOCK)
    shoe = json.loads(pin(src / "independent-74-Z-outboard-return-shoe" / "Z54-witness.json", SHOE))

    # Same original physical mesh loads and report, not just a quotation of witness JSON.
    capture = io.StringIO()
    old_argv = sys.argv
    old_syspath = sys.path[:]
    try:
        sys.argv = list(map(str, (split, a.dock, a.correction, a.sweep, a.stock)))
        with contextlib.redirect_stdout(capture):
            v = runpy.run_path(str(split), run_name="low61_native_split")
    finally:
        sys.argv = old_argv
        sys.path[:] = old_syspath
    require(capture.getvalue().encode() == stored, "same-version split audit did not reproduce exact report")
    report = json.loads(stored)
    require(not any(report[k] for k in ("actualServoMount", "inwardCapture", "physical", "powered"))
            and not report["geometryInputs"]["factoryShaftModelIncluded"], "mount/support evidence changed")
    require(len(v["Lall"]) == 101 and len(v["V"]) == 15 and not (v["Lall"].keys() & v["V"].keys()),
            "same frozen collision opponent set changed")
    opponents = v["Lall"] | v["V"]
    ctr = v["rot_center"]
    q0 = Rotation.from_quat(v["v"]["quaternion"]).as_matrix()
    M0 = q0 @ RD  # Independently interpret original Type-1 row and sign.
    body = v["G"].reshape(-1, 3)
    from_raw = body @ M0.T + ctr
    actual = v["lever"].reshape(-1, 3)
    err = max(cKDTree(from_raw).query(actual)[0].max(), cKDTree(actual).query(from_raw)[0].max())
    require(err < 1e-8, "raw LDraw transformation does not match frozen swept mesh")
    local_axle = raw_feature(v["records"], "axlehol4.dat")
    # This second primitive has a surface extension whose physical hole axis is
    # 10 LDU along Z beyond the primitive origin, as explicitly indexed by the
    # two named edge rings in the unmodified primitive.
    rings = [l.split() for l in v["records"]["npeghol4.dat"].splitlines()
             if l.startswith("1 ") and l.endswith("1-16edge.dat")]
    require(rings and {float(l[4]) for l in rings} == {10.}, "native peg hole edge-ring datum changed")
    local_peg = raw_feature(v["records"], "npeghol4.dat") + np.array([0., 0., 4.])
    axle = local_axle @ M0.T + ctr
    peg = local_peg @ M0.T + ctr
    require(same(ctr, [60., -20., 40.]) and same(axle, [[60., -20., 44.], [60., -20., 36.]])
            and same(peg.mean(axis=0), [52., -20., 40.]), "wrong hole, parent frame or basis")
    shaft_box_min, shaft_box_max = axle.min(axis=0), axle.max(axis=0)
    nearest = min((np.linalg.norm(np.maximum(np.maximum(shaft_box_min-hi, lo-shaft_box_max), 0.)), k)
                  for k, T in opponents.items() for lo, hi in [v["bounds"](T)])
    # Parts are entirely contained by their native AABBs. The shaft span is
    # an axis-aligned segment, so this is conservative against all triangles.
    require(nearest[1] == "outer-upright" and same(nearest[0], 8.4),
            "fixed opponent intrudes toward the missing coaxial mate; leave HOLD")
    Rmax = np.linalg.norm((actual-ctr)[:, :2], axis=1).max()
    require(same(Rmax, v["radii"].max()), "wrong sweep radius")
    ends = []
    for angle in (-45, 45):
        S = Rotation.from_euler("z", angle, degrees=True).as_matrix()
        M = S @ M0
        P = local_peg @ M.T + ctr
        rotated = (v["lever"] - ctr) @ S.T + ctr
        separation, nearest_part = min((v["gap"](rotated, T), k) for k, T in opponents.items())
        measured_at_sample = dict(v["rot"])[float(angle)]
        require(same(separation, measured_at_sample[0]) and nearest_part == measured_at_sample[1]
                and same(local_axle @ M.T + ctr, axle)
                and np.sign(P.mean(axis=0)[1] - ctr[1]) == -np.sign(angle),
                "angle, sign or axle/round-hole mapping differs from original")
        # The fixed-axis rotation between this endpoint and another 10 degrees
        # moves every body point by at most this chord. Each opponent's positive
        # AABB separation at the endpoint is a distance bound. Consequently
        # none of THESE fixed meshes form a stop at either signed endpoint.
        extension_chord = 2. * Rmax * math.sin(math.radians(5.))
        require(separation - extension_chord > 0., "missing continuous positive overrun separation")
        ends.append({"virtualRightHandAboutWorldPlusZ_deg": angle,
                     "rawLDrawToAnalysisWorldRotationRowMajor": numbers(M),
                     "positionAnalysisWorld_mm": numbers(ctr),
                     "peripheralRoundHoleCenter_mm": numbers(P.mean(axis=0)),
                     "closestFixedPart": nearest_part,
                     "endpointFixedMeshLowerBound_mm": rounded(separation),
                     "first10DegOutwardNoStopBound_mm": rounded(separation - extension_chord),
                     "motionKey": None, "nextKey": None})
    require(shoe["shoeCentreZ_mm"] == 54.
            and "not connected to A or any static anchor" in shoe["scope"]
            and "no connection to upper shoe" in shoe["remaining"], "not the fixed Z54 HOLD artifact")
    return {"status": "HOLD", "schema": "low61-split-crank-native-diagnostic-v1",
            "source": {"split.py": SPLIT, "witness.json": BEFORE,
                       "FB0-held.mpd": STOCK, "independent74_Z54-witness.json": SHOE},
            "stationaryGeometryIDs": sorted(opponents),
            "legacyCenterCrossbeamSamples": {"strictHit": sum(bool(row) for row in v["sc"].values()),
                                             "total": len(v["sc"])},
            "originalSplitSweep": {"poses": len(v["rot"]),
                                   "continuousLowerBound_mm": rounded(report["continuousConservativeLowerBoundMm"])},
            "crank": {"sourceInstanceID": v["v"]["id"], "sourceCoordinateFrame": v["v"]["parent"],
                      "originalStockPart": "60483.dat", "axleHoleSource": "s/60483s01.dat -> axlehol4.dat",
                      "rawAxleDirectionInAnalysisWorld": numbers((axle[1] - axle[0]) / 8.),
                      "virtualAuditAxis": numbers(WORLD_PLUS_Z),
                      "fixedMateIDs": [], "proofOfInstalledParent": False,
                      "axleMouths_mm": numbers(axle),
                      "minimumFixedMateAxisSegmentAABBSeparation_mm": rounded(nearest[0]),
                      "nearestToAxisPartID": nearest[1], "maximumSwingRadius_mm": rounded(Rmax),
                      "endpointsNotCommands": ends},
            "alternative74": {"accepted": False, "partID": "outboard-11478-upper-shoe",
                              "farHoleAtHighPose_mm": shoe["externalShoeYHoleCentres"][-1],
                              "readyToUseFixedGuide": False, "armAConnection": False,
                              "actualStoppedCup": False, "wholeTurnBPermission": False,
                              "blindWithdrawalDoesNotProveSleeveParked":
                                  "blindEscape_UpperCanRetractWhenSleeveStuckHigh_AtShoeHigh" in shoe["nativeHandOffTracks"]},
            "openMotionKeys": [], "interpolation": False, "powered": False,
            "hardwareAcceptance": False, "browserVerified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("sources", "stock", "dock", "correction", "sweep"):
        p.add_argument("--" + key, required=True, type=lambda x: Path(x).resolve())
    try:
        result = run(p.parse_args())
    except (AssertionError, OSError, KeyError, ValueError) as error:
        print(f"HOLD: {error}", file=sys.stderr)
        return 3
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
