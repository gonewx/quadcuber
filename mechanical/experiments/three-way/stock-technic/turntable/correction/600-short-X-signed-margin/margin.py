#!/usr/bin/env python3
"""Four signed sufficient clearance screens for one same-frame 600 cup observation."""
import argparse
import json
import math
from pathlib import Path

WALLS = ("+X", "-X", "+Z", "-Z")


def interval(x):
    if not isinstance(x, (list, tuple)) or len(x) != 2 or any(
        type(v) not in (float, int) or not math.isfinite(v) for v in x
    ) or x[1] < x[0]:
        raise ValueError("need an ordered finite [lower, upper] interval")
    return x


def extent(a, b, angle):
    """Extrema of (a|cos|+b|sin|)/2 over independent width and yaw intervals."""
    a, b, angle = interval(a), interval(b), interval(angle)
    if min(a[0], b[0]) <= 0:
        raise ValueError("widths must be positive")
    lo = angle[0] % 180.
    hi = lo + min(angle[1] - angle[0], 180.)

    def extrema(w, d):
        samples = [lo, hi]
        for q in range(int(lo//90), int(hi//90)+1):
            edge = q*90.
            u, v = (w, d) if q % 2 == 0 else (d, w)
            stationary = edge + math.degrees(math.atan2(v, u))
            samples.extend(x for x in (edge, stationary) if lo <= x <= hi)
        return [0.5*(w*abs(math.cos(math.radians(x))) + d*abs(math.sin(math.radians(x)))) for x in samples]

    return min(extrema(a[0], b[0])), max(extrema(a[1], b[1]))


def by_wall(wx, wz, ex, ez, yaw, face, extra):
    """Signed gap intervals in mm. 'extra' is a signed projection correction per wall."""
    if set(face) != set(WALLS) or set(extra) != set(WALLS):
        raise ValueError("each wall requires its own face and projection correction")
    hx, hz = extent(wx, wz, yaw), extent(wz, wx, yaw)
    ex, ez = interval(ex), interval(ez)
    out = {}
    for k in WALLS:
        b, t = interval(face[k]), interval(extra[k])
        h, e = (hx, ex) if k[1] == "X" else (hz, ez)
        s = e if k[0] == "+" else [-e[1], -e[0]]
        out[k] = [round(b[0]-s[1]-h[1]-t[1], 9), round(b[1]-s[0]-h[0]-t[0], 9)]
    return out


def ideal():
    def gap(x, z, yaw):
        return by_wall([56.,56.], [56.,56.], [x,x], [z,z], [yaw,yaw],
                       dict.fromkeys(WALLS, [28.4,28.4]), dict.fromkeys(WALLS, [0.,0.]))
    return {
        "physicalDisposition": "HOLD_UNKNOWN",
        "classification": "NOMINAL_IDEAL_ONLY",
        "nativeSampleSourceSHA256": "83f01252209e6eccb8038da838c4329e39fdec02be4c28e0f633d313717b4c54",
        "ideal": {
            "centered0": gap(0.,0.,0.),
            "x+0.40": gap(.4,0.,0.),
            "x+0.41": gap(.41,0.,0.),
            "x-0.41": gap(-.41,0.,0.),
            "x+0.42_yaw+0.86": gap(.42,0.,.86),
            "same_offset_negative_yaw": gap(.42,0.,-.86),
        },
        "idealHullCenteredLimitDeg": round(45.-math.degrees(math.acos(28.4/(28*2**.5))),9),
        "nominalYOnly": {"guideBelowSeamMm": round(-28./3-(-20.),9),
                       "guideAboveShiftedAxleMm": -44.-(-45.)},
    }


def evaluate(data):
    expected = {"widthX", "widthZ", "offsetX", "offsetZ", "yaw", "face", "extra"}
    rows = []
    for row in data["sameFrameRows"]:
        if not isinstance(row.get("frameId"), str) or not row["frameId"].strip():
            raise ValueError("same-frame identity required")
        if not isinstance(row.get("provenance"), str) or not row["provenance"].strip():
            raise ValueError("dimension/observation provenance required")
        if row.get("sourceClass") not in ("NOMINAL_CAD", "ASSUMED", "MEASURED_INPUT_UNVERIFIED"):
            raise ValueError("source class required; no self-certified measurements")
        if set(row.get("intervals", {})) != expected:
            raise ValueError("unknown or missing face/projection/pose input; never fill from defaults")
        x = row["intervals"]
        rows.append(dict(frameId=row["frameId"], provenance=row["provenance"],
                         sourceClass=row["sourceClass"],
                         projectedGapMm=by_wall(x["widthX"], x["widthZ"], x["offsetX"], x["offsetZ"],
                                                x["yaw"], x["face"], x["extra"])))
    return {"physicalDisposition": "HOLD_UNKNOWN", "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(evaluate(json.loads(args.input.read_text())) if args.input else ideal(),
                         allow_nan=False, indent=2, sort_keys=True))
    except (TypeError, KeyError, ValueError, OSError) as e:
        parser.exit(2, f"HOLD_UNKNOWN: {e}\n")
