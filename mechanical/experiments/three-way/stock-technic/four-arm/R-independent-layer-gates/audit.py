"""Derive separate screening controls from the frozen original R evidence."""
import hashlib,json,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="cadd39cbce3beeac1550f88951db8df43d8865c067128158db6cb8ba8b6b5d0a"
rows=json.loads(raw)["rows"]
summary={}
for row in rows:
    tires={str(t["V_side"]): {
        "positive_gap_witness_mm": max(0,round(t["strongest_V_plane_separation_lower_bound_mm"],7)),
        "positive_ideal_geometric_contact_witness_mm": max(0,round(t["true_fixed_triangle_point_continuous_target_interior_mm"],7))
    } for t in row["active_56_R_tire_cases"]}
    hard=row["parked_W_neighbor_true_hard_overlap"]
    summary[row["name"].split("_",1)[0]]={
        "cube_center_UVW_mm":row["cube_center_UVW_mm"],
        "world_roll_about_U_deg":row["world_Rx_fixed_bias_deg"],
        "tire_reports_by_V_side":tires,
        "hard_witness_signs":sorted({t["signed_W_neighbor"] for t in hard}),
        "hard_witness_part_numbers":sorted({t["part"] for t in hard}),
        "same_pose_clearance_pass_not_proven":not bool(hard),
    }
assert any(t["positive_gap_witness_mm"]>0 for t in summary["B"]["tire_reports_by_V_side"].values())
assert not summary["B"]["hard_witness_signs"]
assert all(t["positive_ideal_geometric_contact_witness_mm"]>0 for t in summary["D"]["tire_reports_by_V_side"].values())
assert summary["D"]["hard_witness_signs"]==[-1,1]
assert summary["E"]["hard_witness_signs"]==[-1] and summary["F"]["hard_witness_signs"]==[1]
print(json.dumps(dict(status="REJECTION_CONTROLS_NOT_RELEASE",tests=summary),indent=2,sort_keys=True))
