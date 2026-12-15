"""Dimension screen for clamp normal accommodation from native rigid CAD gaps.

This translates hypothetical pressure faces only. It does not design a link,
simulate a contact force or allow a hardware command. Coordinates are outward
from their respective pressure faces; positive correction moves each face
inward. A gap below zero is signed CAD penetration, not elastic deflection.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path


def assess(cases, target_mm, uncertainty_mm):
    def numeric(f):
        return isinstance(f, (float, int)) and not isinstance(f, bool) and isfinite(f)
    if not all(numeric(f) and f >= 0 for f in (target_mm, uncertainty_mm)):
        raise ValueError("Compression target and signed per-pad reserve must be finite and nonnegative.")
    if not cases or any(len(case) != 2 or not all(numeric(f) for f in case) for case in cases):
        raise ValueError("At least one valid, complete two-pad state is required.")
    corrections = [(upper + target_mm, lower + target_mm) for upper, lower in cases]
    flat = [one for pair in corrections for one in pair]
    common = [(a+b)/2. for a,b in corrections]
    diff = max(abs(a-b)/2. for a,b in corrections)
    inward = max(0., max(flat) + uncertainty_mm)
    outward = max(0., -min(flat) + uncertainty_mm)
    return {
        "sampled_states": len(cases),
        "fixed_endpoint_two_pad_geometric_contact_cases": sum(max(case) <= 0 for case in cases),
        "required_each_shoe_inward_mm": inward,
        "required_each_shoe_outward_mm": outward,
        "required_independent_relative_span_mm": inward + outward,
        "required_equalizer_each_side_mm": diff + uncertainty_mm,
        "required_equalizer_common_low_mm": min(common) - uncertainty_mm,
        "required_equalizer_common_high_mm": max(common) + uncertainty_mm,
        "max_uncompensated_symmetric_indent_mm": max(0., -min(min(c) for c in cases)),
    }


def report(source, target_mm, uncertainty_mm):
    document = json.loads(source.read_text())
    frame = {
        "status":"HOLD_LOAD_AND_ASSEMBLY",
        "input_sha256":sha256(source.read_bytes()).hexdigest(),
        "source_geometry":source.name,
        "compression_target_mm_hypothetical":target_mm,
        "signed_independent_per_pad_reserve_mm_hypothetical":uncertainty_mm,
        "meaning":"Necessary geometric travel for the listed CAD states, assuming purely normal independent pad translation. Not a recommended loaded indentation, a general continuous clearance bound, or a proof that a pushrod or spring will supply travel or press force.",
        "variants": {},
    }
    for label, cases in document["variants"].items():
        gaps = [tuple(one["final_soft_pressure_face_signed_gap_mm"].values()) for one in cases]
        frame["variants"][label] = {
            "result": assess(gaps,target_mm,uncertainty_mm),
            "replayed_pose_values": [{"dy_mm_assumed":one["assumed_dy_mm"],
                 "dz_mm_assumed":one["assumed_dz_mm"],"roll_deg_assumed":one["assumed_roll_deg"],"signed_gaps_mm":list(gap)}
                 for one,gap in zip(cases,gaps)],
        }
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=Path(__file__).with_name("coordinator-axial-contact.json"))
    parser.add_argument("--target",type=float,default=.15)
    parser.add_argument("--reserve",type=float,default=0.)
    args=parser.parse_args()
    print(json.dumps(report(args.source,args.target,args.reserve),indent=2))


if __name__ == "__main__":
    main()
