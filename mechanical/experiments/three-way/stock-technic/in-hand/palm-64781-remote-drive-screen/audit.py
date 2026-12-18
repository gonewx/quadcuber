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
# Two guide tracks and discrete geometry screening stations; not solved tooth center.
# At fixed X/Y, test long drive shaft plus coupling through occupied space.
for line,x,y in itertools.product((64,72),(48,56),(-50,-46)):
    for q,sign,flip in itertools.product((16,24,32,40,48,56,64),(1,-1),(1,-1)):
        gear=np.array([x,y,line]); at=np.array([x,y,line+sign*q])
        M=np.array([flip,-flip*sign,-sign])
        sh=outer*M+at; ss=core*M+at
        # Conservative 8 mm square: stock shaft/coupler combined corridor.
        g1=np.minimum(gear,at)+[-4,-4,0];g2=np.maximum(gear,at)+[4,4,0]
        support={}
        for n,t in zip(("near","far"),(gear+[0,0,sign*8],at-[0,0,sign*8])):
            support[n]=fits(np.array([t+[-4,-8,-4],t+[4,8,4]]))
        outerbox=fits([sh.min(0),sh.max(0)])
        axle=fits([g1,g2])
        out.append(dict(candidate_line_z_mm=line,gear_axis_trial_mm=gear.tolist(),servo_shoulder_trial_mm=at.tolist(),
            direction=sign,clocking_parity=flip,axis_separation_mm=q,
            housing_box=outerbox,shaft_coupler_corridor=axle,bearing_box_at_two_trial_stations=support,
            body_core=fits([ss.min(0),ss.max(0)])))
def clear(x):return not x["overlap_or_touch"]
body=[r for r in out if clear(r["housing_box"])]
pair=[r for r in body if clear(r["shaft_coupler_corridor"])]
triple=[r for r in pair if all(clear(x) for x in r["bearing_box_at_two_trial_stations"].values())]
assert len(out)==224
assert (len(body),len(pair),len(triple))==(56,28,28)
assert all(row["direction"]==1 and row["gear_axis_trial_mm"][0]==56 for row in triple)
# Keep failed locations as reviewable evidence, never silently optimize from broad boxes.
print(json.dumps(dict(scope="Assumed frame and approximate JM9G diagram only. No actual 3648b mesh, port support, twist compliance, capture or lock.",
    tested=len(out),body_only_count=len(body),body_and_shaft_count=len(pair),body_shaft_and_bearing_boxes_count=len(triple),
    survived_examples=triple,body_only_candidates=[r for r in body if r not in triple]),indent=2))
