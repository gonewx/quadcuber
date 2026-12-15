"""Exact projection screens for only the parked stock-B nose moving outward.

A stationary LDraw surface against a vertically translated ideal 56-mm cube
and the cylindrical union of a single 90-degree cube flip. The margin
expands the axial and radial flip bounds and the feed rectangle. Does not
check adjacent moving machine parts, sliding attachments, or real materials.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import math
from pathlib import Path
import sys
import json

import numpy as np

NORMALS = {"L": (0,-1), "R": (0,1), "F": (2,1), "B": (2,-1)}
SIDE = 56.


def clip(source, tri, limits):
    v = tri
    for axis, plane, sign in limits:
        v = source.poly_clip(v, axis, plane, sign)
        if not len(v):
            break
    return np.asarray(v)


def radial_distance(poly):
    v = poly[:, :2]
    following = np.roll(v, -1, axis=0)
    edge = following - v
    d = edge[:,0] * (-v[:,1]) - edge[:,1] * (-v[:,0])
    area2 = np.sum(v[:,0] * following[:,1] - v[:,1] * following[:,0])
    if abs(area2) > 1e-9 and (np.all(d >= -1e-9) or np.all(d <= 1e-9)):
        return 0.
    norm = (edge * edge).sum(axis=1)
    s = np.clip(np.divide(-(v * edge).sum(axis=1), norm, out=np.zeros_like(norm), where=norm > 1e-9), 0., 1.)
    return float(np.linalg.norm(v + edge*s[:,None], axis=1).min())


def required_translation(source, part, axis, sign, margin):
    r = SIDE / 2.
    span = r + margin
    disk = SIDE / math.sqrt(2) + margin
    triangles = part["triangles_mm"]
    other = 2 if axis == 0 else 0
    y_min = -68 - span  # cube center from 68 mm above to seating plane
    vertical = triangles[(triangles[:,:,1].max(axis=1)>=y_min) &
                         (triangles[:,:,1].min(axis=1)<=span) &
                         (triangles[:,:,other].max(axis=1)>=-span) &
                         (triangles[:,:,other].min(axis=1)<=span)]
    stakes = {"vertical_insert_outward_mm":0., "whole_flip_outward_mm":0.}
    lim = [(1,y_min,-1),(1,span,1),(other,-span,-1),(other,span,1)]
    for tri in vertical:
        out = clip(source, tri, lim)
        if len(out):
            stakes["vertical_insert_outward_mm"] = max(stakes["vertical_insert_outward_mm"],
                                                       span - float((sign*out[:,axis]).min()))
    cyl = triangles[:,:,[axis,1,other]]
    flattened = cyl.reshape(-1,3)
    lower, upper = flattened.min(0), flattened.max(0)
    if np.linalg.norm(np.maximum(0.,np.maximum(lower[:2],-upper[:2]))) > disk:
        return stakes
    to_check = []
    for t in cyl[(cyl[:,:,2].max(axis=1)>=-span)&(cyl[:,:,2].min(axis=1)<=span)]:
        q = clip(source, t, [(2,-span,-1),(2,span,1)])
        if len(q) and radial_distance(q) < disk:
            to_check.append(q)
    if not to_check:
        return stakes
    if not all((sign*p[:,0]).min()>0 for p in to_check):
        # Cannot apply the monotonic solver to the other side of the center.
        raise ValueError("A limiting surface reaches across the robot center.")
    low, high = 0., 80.
    for _ in range(22):
        mid = (low+high)/2.
        shift = np.array([sign*mid,0,0])
        if all(radial_distance(t+shift) >= disk for t in to_check):
            high = mid
        else:
            low = mid
    stakes["whole_flip_outward_mm"] = high
    return stakes


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--model-dir",type=Path,default=Path(__file__).resolve().parents[1]/"one")
    a.add_argument("--reserve-mm",type=float,default=1.)
    p=a.parse_args()
    if not math.isfinite(p.reserve_mm) or p.reserve_mm < 0:
        a.error("require finite nonnegative reserve")
    sys.path.insert(0,str(p.model_dir))
    import stock_head as src
    out={"status":"HOLD_PHYSICAL","source_sha256":sha256((p.model_dir/"stock_head.py").read_bytes()).hexdigest(),
         "scope":"Parked B-dogbone at zero roll, both rotating and fixed arm instances included. Vertical feed and single cube flip only. Positive requirement means a part must retreat, be relocated, or get a different separating solution. Adjacent mechanics, rail, stiffness and hardware not verified.",
         "reserve_mm":p.reserve_mm,"results":{}}
    for arm,(axis,sign) in NORMALS.items():
        affected=[]
        for part in src.parts("B-dogbone",arm,0.,0.,"ldraw",True):
            need=required_translation(src,part,axis,sign,p.reserve_mm)
            if max(need.values())>1e-5:
                affected.append({"instance":part["id"],"part":part["part_id"],"group":part["group"],**need})
        out["results"][arm]={"number_of_affected_parts":len(affected),"parts":affected,
            "vertical_limiting":max(affected,key=lambda x:x["vertical_insert_outward_mm"]) if affected else None,
            "flip_limiting":max(affected,key=lambda x:x["whole_flip_outward_mm"]) if affected else None}
    print(json.dumps(out,indent=2))


if __name__=="__main__":
    main()
