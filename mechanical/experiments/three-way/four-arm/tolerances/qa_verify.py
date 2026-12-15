"""Independent arithmetic checks for the four-arm adjacent-layer screen."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def axial_side_gaps(edge: float, width: float, center_shift: float) -> tuple[float,float]:
    """(Positive-, negative-side) axial gap of an ideal equal-layer cube."""
    seam = edge / 6.0
    return seam - (center_shift + width / 2.0), (center_shift - width / 2.0) + seam


def inside_rotated_sharp_square(x: float, y: float, edge: float, angle_deg: float) -> bool:
    """Independent inverse rotation of XY plane about the neighbor's +axis."""
    a = math.radians(angle_deg)
    u = x * math.cos(a) + y * math.sin(a)
    v = -x * math.sin(a) + y * math.cos(a)
    return max(abs(u), abs(v)) <= edge / 2.0 + 1e-9


def close(a, b, *, abs_tol=1e-9):
    assert math.isclose(a, b, abs_tol=abs_tol, rel_tol=0), (a,b)


def arithmetic():
    zero = axial_side_gaps(56,16,0)
    close(zero[0],4/3)
    close(zero[1],4/3)
    plus = axial_side_gaps(56,16,2)
    minus = axial_side_gaps(56,16,-2)
    assert plus == minus[::-1]
    close(plus[0],-2/3)
    close(minus[1],-2/3)
    assert min(axial_side_gaps(56,16,.7+.7))<0
    assert min(axial_side_gaps(56,16,math.hypot(.7,.7)))>0
    assert not inside_rotated_sharp_square(32,0,56,0)
    assert not inside_rotated_sharp_square(32,0,56,90)
    assert inside_rotated_sharp_square(32,0,56,45)
    assert math.isclose(56*math.sqrt(2),79.19595949289332)
    return {"nominal_gap_mm":zero[0],"plus2_mm":plus,"minus2_mm":minus,
            "same_sign_sum_mm":1.4,"same_sign_rss_mm":math.hypot(.7,.7),
            "angle_test_deg":[0,45,90],"inside_flags":[False,True,False]}


def read_json(name):
    path = HERE / name
    return json.loads(path.read_text()) if path.exists() else None


def audit_bench(report):
    counts = {}
    for name in ("bench-samples.csv","bench-bounds.csv"):
        path = HERE / name
        if not path.exists():
            continue
        with path.open(newline="") as f:
            rows = list(csv.DictReader(f))
        counts[name] = sum(str(row.get("provenance","")).strip().upper() == "MEASURED"
                           for row in rows)
    report["measured_rows"] = counts
    report["release"] = "HOLD"  # This independent screen never authorizes energizing the mechanism.
    return counts


def audit_native(data):
    assert data["frozen_commit"].startswith("dd9887f"),data["frozen_commit"]
    for name, expected in data["source_files"].items():
        raw = (HERE.parents[4] / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected, name
    d=data["nominal_dimensions"]
    edge=d["nominal_cube_mm"]; width=d["two_support_beam_outer_width_mm"]
    close(edge,56); close(width,16)
    close(d["nominal_layer_width_mm"],edge/3)
    close(d["nominal_if_centered_box_slack_per_side_mm"],min(axial_side_gaps(edge,width,0)))
    assert data["part_instances_per_head"] == 73
    assert data["fork_instances_per_head"] == 18
    assert len(data["poses"]) == 8
    for tag, pose in data["poses"].items():
        parts=pose["parts"]
        assert len(parts)==73==len({p["id"] for p in parts}),tag
        assert all(p["triangle_count"]>0 for p in parts),tag
        seen={p["material"] for p in parts}
        assert {"hard","rubber"} <= seen, (tag,seen)
    return {"source_hashes":len(data["source_files"]),"poses":len(data["poses"]),
            "head_instances":73,"fork_instances":18}


def audit_sweep(data):
    geo=data["geometry"]; edge=geo["cube_mm"]
    seam=geo["layer_inner_abs_z_mm"]; end=geo["layer_outer_abs_z_mm"]
    radius=geo["sweep_circle_radius_mm"]
    close(seam,edge/6);close(end,edge/2);close(radius,edge/math.sqrt(2))
    assert geo["vertices_or_edges_only"] is False
    gains={}
    limits=witnesses=angles_checked=0
    for case in data["cases"]:
        gains[case["id"]]={}
        for side,sgn in (("positive",1),("negative",-1)):
            gains[case["id"]][side]={}
            for material in ("rigid","rubber"):
                row=case["sides"][side][material]
                if row.get("margin_mm") is None: continue
                limit=row["limit_point_mm"]
                assert math.hypot(*limit[:2])<=radius+1e-6
                close(row["margin_mm"],seam-sgn*limit[2],abs_tol=1e-7)
                gains[case["id"]][side][material]=row["margin_mm"]
                limits+=1
                proof=row.get("witness")
                if proof is None: continue
                xyz=proof["point_mm"]
                assert seam < sgn*xyz[2] < end,(case["id"],side,proof)
                angle_sweep=proof["angles_for_travel"]
                assert set(angle_sweep)=={"+90","-90","+180","-180"}
                for travel,angle in angle_sweep.items():
                    assert 0<abs(angle)<abs(int(travel)) and angle*int(travel)>0
                    assert inside_rotated_sharp_square(*xyz[:2],edge,angle), (case["id"],side,travel,proof)
                    angles_checked+=1
                a=math.radians(angle_sweep["+90"])
                expected=(xyz[0]*math.cos(a)+xyz[1]*math.sin(a),
                          -xyz[0]*math.sin(a)+xyz[1]*math.cos(a),xyz[2])
                for target,actual in zip(expected,proof["cube_local_at_positive_angle_mm"]):
                    close(target,actual,abs_tol=1e-6)
                close(proof["cross_layer_axis_mm"],sgn*xyz[2]-seam,abs_tol=1e-6)
                witnesses+=1
    nominal=gains["ideal"]
    for side in nominal:
        close(nominal[side]["rigid"],4/3);close(nominal[side]["rubber"],19/3)
    fault=next(c for c in data["cases"] if c["id"]=="mix_dz0.8_roll1")
    assert fault["sides"]["positive"]["rigid"]["witness"] is not None
    assert fault["sides"]["positive"]["rigid"]["part"]["id"]=="L-138"
    assert fault["sides"]["positive"]["rubber"]["margin_mm"]>0
    return {"cases":len(gains),"recomputed_limits":limits,"interior_witnesses":witnesses,
            "signed_travel_checks":angles_checked, "nominal":nominal,
            "mixed_positive":gains["mix_dz0.8_roll1"]["positive"]}


def audit_stack(demo, raw, unmeasured):
    assert demo["physical_acceptance"] is False
    assert unmeasured["physical_acceptance"] is False
    assert unmeasured["status"]=="HOLD_MISSING_INPUTS"
    assert all(not case["materials"] and case["missing"] for case in unmeasured["cases"])
    raw={c["id"]:c for c in raw["cases"]}
    checked=0
    for item in demo["cases"]:
        given=raw[item["id"]]
        terms={axis:given["head_shift_mm"][axis] for axis in "xyz"}
        terms["roll"]=given["head_roll_deg"]
        seen={**item["totals"]["head_shift_mm"], "roll":item["totals"]["head_roll_deg"]}
        for axis, coeffs in terms.items():
            ranges=[x["range"] for x in coeffs.values()]
            if any(x is None for x in ranges): continue
            close(sum(x[0] for x in ranges),seen[axis][0],abs_tol=1e-6)
            close(sum(x[1] for x in ranges),seen[axis][1],abs_tol=1e-6)
            checked+=1
        assert item["status"].startswith("HOLD"),item["status"]
    return {"cases":len(demo["cases"]),"interval_sums":checked,"unmeasured_status":unmeasured["status"]}


def audit_report(strict=False):
    report={"scope":"digital/idealized only","arithmetic":arithmetic()}
    expected=["native_head.json","sweep-results.json","stack_demo_report.json",
              "stack_demo.json","stack_unmeasured_report.json"]
    values = {name:read_json(name) for name in expected}
    report["loaded"] = [name for name,value in values.items() if value is not None]
    report["unavailable"]=[name for name in expected if values[name] is None]
    if values["native_head.json"] is not None:
        report["native"] = audit_native(values["native_head.json"])
    if values["sweep-results.json"] is not None:
        report["sweep"] = audit_sweep(values["sweep-results.json"])
    if all(values[name] is not None for name in expected[2:]):
        report["stack"] = audit_stack(*(values[name] for name in expected[2:]))
    audits=audit_bench(report)
    if strict:
        assert not report["unavailable"], report["unavailable"]
        assert len(audits)==2, "missing raw or derived measured-template CSV"
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--strict",action="store_true")
    print(json.dumps(audit_report(p.parse_args().strict), ensure_ascii=False, indent=2))
