"""Independent native triangle body intersections for the unpowered coupon."""
from __future__ import annotations

from itertools import combinations, product
import importlib.util
import json
from pathlib import Path
import sys

P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'checks' if (P.parent/'checks'/'sweep_assembly.py').is_file() else P.parent/'two'))
import numpy as np
spec=importlib.util.spec_from_file_location('eq',P/'coordinator-equalizer.py')
M=importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
import sweep_assembly as S


def bbox_hit(a,b):
    return not (np.any(a.max(axis=(0,1))<b.min(axis=(0,1))-1e-7) or np.any(b.max(axis=(0,1))<a.min(axis=(0,1))-1e-7))


def matching_same_joint(a,b):
    if a["label"].startswith("carrier") or b["label"].startswith("carrier"):
        return (a["label"].startswith("carrier") and b["label"].startswith("carrier")) or any(
            k["label"] in ("three-hole equalizer","offset axial entry (fixture only)") for k in (a,b))
    for s in ("upper","lower"):
        if all(i["label"].startswith(s) for i in (a,b)):
            return "root-joint" not in a["label"] and "root-joint" not in b["label"] or (
                 any("32-mm link" in i["label"] for i in (a,b)) and any("root-joint" in i["label"] for i in (a,b)))
        if any(i["label"].startswith(s+" output") for i in (a,b)) and any(i["label"]=="three-hole equalizer" for i in (a,b)):
            return True
    return ("single axial input" in a["label"] or "single axial input" in b["label"]) and (
        "offset axial entry (fixture only)" in (a["label"],b["label"]))


def group(depth):
    objects=M.rows(depth)
    for obj in objects:
        obj["t"]=M.C.mesh(obj["part"])*.4@obj["r"].T+obj["p"]
    return objects


def emit(a,b,res):
    return {"parts":[a["part"], b["part"]],"labels":[a["label"], b["label"]],"strict_surface_witness_mm":res[0].tolist()}


def main():
    M.B5.assets()
    unchanged=[]
    for p in M.B5.parts(include_fixed=True):
        lab=p["id"]
        if lab.startswith('L-') and lab[2:].isdigit() and 155 <= int(lab[2:]) <= 163:
            continue
        # The old original main jaw assemblies stay as rest reference, not each moved pose.
        if p["group"]=='stock-front':
            continue
        unchanged.append(dict(label=lab,part=p["part_id"],t=p["triangles_mm"]))
    items=[]
    for depth in (-1.,-.5,0.,.5,1.):
        coupon=group(depth)
        unintent, mating, stock_witness=[],[],[]
        for a,b in combinations(coupon,2):
            if not bbox_hit(a["t"],b["t"]): continue
            hit=S.mesh_cross(a["t"],b["t"])
            if hit is None: continue
            (mating if matching_same_joint(a,b) else unintent).append(emit(a,b,hit))
        for a,b in product(coupon,unchanged):
            if not bbox_hit(a["t"],b["t"]): continue
            hit=S.mesh_cross(a["t"],b["t"])
            if hit is not None: stock_witness.append(emit(a,b,hit))
        items.append(dict(y_mm_assumed=depth,mating_contact_candidate_count=len(mating),mating_contact_records=mating,
                          unintentional_internal_records=unintent,nonjaw_fixed_architecture_hits=stock_witness))
        print(depth,len(mating),len(unintent),len(stock_witness),flush=True)

    result={"status":"HOLD", "method":"Strict edge/triangle witness at 5 pressure accommodation poses. Not proof of solid separation: coplanarity, enclosure, underconstrained contact and assembly are not certified. B5 unchanged-subset test uses stationary inherited framework only; omitted jaws require separate comparison.",
            "analyses":items}
    (P/'equalizer'/'equalizer-native-check.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
