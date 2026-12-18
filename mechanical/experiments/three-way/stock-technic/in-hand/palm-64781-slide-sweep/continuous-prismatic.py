"""Conservative independent slide sweep; does not include roll or prelock."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
d=Path(__file__).resolve().parent
repo=sys.argv[1]
def nodes(k):
    data=json.loads(subprocess.check_output(["node",str(d/"extract.cjs"),repo,str(k)]))
    return {p["id"]:np.array(p["positions"]).reshape(-1,3) for p in data["inherited"]}
start,mid,end=(nodes(k) for k in (0,24,48))
assert len(start)==198 and start.keys()==mid.keys()==end.keys()
lo=[]; hi=[]; translating=[]
keys=sorted(start)
for k in keys:
    a,b,c=start[k],mid[k],end[k]
    vector=c[0]-a[0]
    assert np.allclose(c-a,vector,atol=1e-7,rtol=0), k
    assert np.allclose(b,(a+c)/2,atol=1e-7,rtol=0), k
    assert (np.count_nonzero(abs(vector)>1e-7)==0 or
            (np.count_nonzero(abs(vector)>1e-7)==1 and np.isclose(np.linalg.norm(vector),48))), k
    if np.linalg.norm(vector)>1e-7:translating.append(k)
    lo.append(np.minimum(a.min(0),c.min(0)))
    hi.append(np.maximum(a.max(0),c.max(0)))
lo,hi=np.array(lo),np.array(hi)
reports={}
for z in (56,64,72):
    # Enclose measured CAD bounds, rounding outward.
    a=np.array([-24,-64,z-4]);b=np.array([128,-55.9998,z+4])
    sep=np.maximum(lo-b,a-hi)
    hit=(sep.max(axis=1)<=1e-7)
    gaps=sep.max(axis=1)
    reports[str(z)]=dict(all_pose_overlap_candidates=[k for k,h in zip(keys,hit) if h],
                          nearest_axis_box_separation_mm=round(float(gaps.min()),6),
                          nearest_box_root=keys[int(gaps.argmin())])
assert len(translating)>0
print(json.dumps(dict(cases=reports,knownMovingRoots=len(translating),allRoots=len(keys),
    limits="Prismatic positions only. CAD zero rotations and center/U/L frozen. No gear, Servo body, mount, incoming wiring or mechanical lock."),indent=2))
