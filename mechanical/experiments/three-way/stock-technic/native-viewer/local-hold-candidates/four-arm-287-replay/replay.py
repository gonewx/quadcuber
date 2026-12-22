#!/usr/bin/env python3
"""Replay partial 287-piece hold candidate. Requires locally supplied historical V104 generator."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

def verify_sha(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"{path.name}: SHA-256 {actual}, expected {expected}")

def box(p):
    return p["tri"].min((0,1)), p["tri"].max((0,1))

def scan(v, candidate, scene, omit=()):
    lo, hi = box(candidate)
    out = {}
    for key, part in scene.items():
        if key in omit:
            continue
        a, b = box(part)
        if np.any(np.maximum(lo-b,a-hi) > 1e-8):
            continue
        witness = v.G.strict(candidate["tri"], part["tri"])
        if witness is not None:
            out[key] = witness
    return out

def replay(v, m, j, q, long_axle):
    scene, removed = v.alternate_old(v.exact_pose(m,0.,{-1:q,1:q}))
    scene |= v.st.sleeves(m)
    scene |= v.fixture(m,True)[0]
    if len(scene) != 283 or len(removed) != 8:
        raise ValueError("unexpected native scene identity")
    X,Y,Z = np.eye(3)
    root, pin = f"{j:+}:root", f"{j:+}:pin48"
    scene[root] = v.piece(m,"32525",[80,j*(40+q),0],scene[root]["rotation"],"carrier")
    scene[pin] = v.piece(m,"32054",[48,j*(40+q),0],np.column_stack([-j*Y,j*X,Z]),"reversed_U48")
    intersections = scan(v, scene[pin], scene, (pin,))
    expected = {f"{j:+}:{role}" for role in ("contact","back-liner","root")}
    if set(intersections) != expected:
        raise ValueError(intersections)
    results = []
    for u in (104,112):
        for n,o,axes in (("6536",[u,j*(56+q),0],[j*Y,-j*Z,-X]),
                         ("4519",[u,j*(48+q),0],[j*Y,-j*X,Z])):
            p = v.piece(m,n,o,np.column_stack(axes),"partial")
            hits = scan(v,p,scene)
            if hits:
                raise ValueError(hits)
            key = f"partial:{j:+}:{u}:{n}"
            scene[key] = p
            results.append(key)
    row = {"q_mm":q,"mirror":j,"count":len(scene),"pin48_intersections":intersections,
           "added_with_no_strict_intersection":results}
    if long_axle:
        # 60485 published 2025-09 top-level transforms, historical primitives.
        a,b = m.mesh("axleend2.dat"), m.mesh("axlehol8.dat")
        t = np.concatenate([a@np.array([[0,-1,0],[1,0,0],[0,0,1]]).T+[90,0,0],
                            a@np.array([[0,1,0],[1,0,0],[0,0,-1]]).T+[-90,0,0],
                            b@np.array([[0,-175,0],[1,0,0],[0,0,1]]).T+[87.5,0,0]])*.4
        p = {"tri":t@np.column_stack([X,j*Y,j*Z]).T+[80,j*(56+q),-8*j]}
        lo,hi = box(p)
        row["60485_mixed_source"] = {"triangles":len(t),"bbox":[lo.tolist(),hi.tolist()],
            "strict":scan(v,p,scene),"U112_axis_overlap_mm":float(min(hi[0],116)-max(lo[0],108)),
            "not_included":["60483","32140","U48 toes","float stops"]}
    return row

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--historical-generator",required=True,type=Path)
    p.add_argument("--base",type=Path)
    p.add_argument("--archives",type=Path)
    p.add_argument("--long-axle",action="store_true")
    a=p.parse_args()
    path=a.historical_generator.resolve()
    verify_sha(path,"bc5412a7ac5977653102053cda67b8140f3b402718f71f47ed48e9afcbe96dfa")
    sys.path.insert(0,str(path.parent))
    import verify_shear as v
    if Path(v.__file__).resolve() != path:
        raise ValueError("unexpected generator import")
    m=v.loader(a.base or v.st.BASE,a.archives or v.st.ARCHIVES)
    print(json.dumps({"status":"HOLD","poses":[replay(v,m,j,q,a.long_axle)
          for q in (0.,4.025) for j in (-1,1)]},indent=2))

if __name__=="__main__":
    main()
