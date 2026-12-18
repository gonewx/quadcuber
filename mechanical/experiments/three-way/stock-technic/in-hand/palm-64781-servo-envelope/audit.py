"""Compare nominal Geekservo box placements; no claim of exact product geometry."""
from pathlib import Path
import hashlib,itertools,json,subprocess,sys
import numpy as np
repo=Path(sys.argv[1]); extract=Path(sys.argv[2])
assert hashlib.sha256(extract.read_bytes()).hexdigest()=="6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510"
f=repo/"mechanical/experiments/three-way/stock-technic/turntable/correction/geekservo-fit/geekservo-slot-proof.json"
raw=f.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="e28870ef63131df7e4d1cac30db32e14e5922f1597ebed6c853882bea153a7fd"
draw=json.loads(raw)["drawing"]
assert draw["ears_front_view_XY_mm"][-1][0]-draw["output_axis_to_right_ear_column_mm"]==0
# Rebase the existing drawing-derived body bounds at the shaft shoulder:
# X0 from the right ear, Y48 from the two ear rows, Z-92 from body front.
datum=np.array([0,48,-92])
core=np.asarray(draw["housing_center_box_mm"])-datum
outer=np.asarray(draw["reference_outer_bracket_box_mm"])-datum
def local(amt):
    d=json.loads(subprocess.check_output(["node",str(extract),str(repo),str(amt)]))
    return {x["id"]:np.array(x["positions"]).reshape(-1,3) for x in d["inherited"]}
a,b=local(0),local(48)
assert len(a)==len(b)==198 and a.keys()==b.keys()
roll={}
prismatic={}
for k,v in a.items():
    qq=b[k]
    du=qq[0]-v[0]
    assert np.allclose(qq-v,du,atol=1e-7)
    l=np.minimum(v.min(0),qq.min(0)); h=np.maximum(v.max(0),qq.max(0))
    if k.startswith(("x-p-","x-n-","z-p-","z-n-")) and not k.endswith(("-turntable-base","-motor","-pinion")):
        ax=0 if k.startswith("x-") else 2
        roll[k]=(ax,l[ax],h[ax],np.linalg.norm(np.delete(v,ax,axis=1),axis=1).max())
    else:
        prismatic[k]=(l,h)
assert len(roll)==92
def fits(A):
    lo,hi=A
    tests={k:float(np.maximum(l-hi,lo-h).max()) for k,(l,h) in prismatic.items()}
    for k,(ax,l,h,r) in roll.items():
        dist=np.linalg.norm(np.delete(np.maximum(np.maximum(lo,-hi),0),ax))
        tests[k]=float(max(l-hi[ax],lo[ax]-h,dist-r))
    return dict(overlap_or_touch=[k for k in sorted(tests) if tests[k]<=1.e-7],
                closest_conservative_axis_gap_mm=round(min(tests.values()),6))
out=[]
# This is a stroke-index filter first. The gear axis must read the measured
# first-to-last tooth span at both extremes. It is not a solved gear mesh.
for line,x,y,n,direction,flip in itertools.product((64,72),(48,56),(-50,-46),(6,10),(1,-1),(1,-1)):
    rack_y=-60
    assert max(abs(x-28),abs(x-76))<=33.6
    at=np.array([x,y,line+direction*n])
    M=np.array([flip,-flip*direction,-direction]) # proper orientation; back faces selected Z
    assert np.prod(M)==1
    boxes={}
    for key,sh in [("core",core),("outer_reference",outer)]:
        b0=sh*M+at
        boxes[key]=fits([b0.min(0),b0.max(0)])
    row=dict(line_z=line,nominal_shoulder=at.tolist(),rear_direction_z=direction,mirror_x=flip,nominal_box=boxes)
    out.append(row)
keep=[x for x in out if not x["nominal_box"]["outer_reference"]["overlap_or_touch"]]
assert len(out)==64 and not keep
assert all("z-guide-1-1" in x["nominal_box"]["core"]["overlap_or_touch"] for x in out)
print(json.dumps(dict(scope="Frozen center and upper/lower. Nominal drawing box, not user's actual housing. No exact 3648b mesh, mount, lock, cable or load.",
                      checked=len(out),survivors=len(keep),surviving_positions=keep,all_positions=out),indent=2))
