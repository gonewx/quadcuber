"""Use authentic 99455 and stock parts; keep motor disabled regardless of geometric outcome."""
from __future__ import annotations
import argparse,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("native",HERE/"five-native-v3-audit.py")
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)

def xrot(shape,deg,center):
    c,s=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
    return (shape-center)@np.array([[1,0,0],[0,c,s],[0,-s,c]])+center

def load(script,root):
    return json.loads(subprocess.check_output(["node",str(HERE/script),str(root)]))

def mk(part):
    part["mesh"]=np.asarray(part.pop("positions")).reshape(-1,3,3)
    return part

def witness(a,b,ta=0,tb=0):
    hit=native.strict(a["mesh"]+ta,b["mesh"]+tb)
    return None if hit is None else {"a":a["id"],"b":b["id"],"point_mm":hit}

def check(root):
    m=load("five-ev3-medium-layout.cjs",root)
    parts=[mk(x) for x in m.pop("parts")]
    mod=[mk(x) for x in load("five-x-module.cjs",root)["parts"]]
    ring=next(x for x in mod if x["id"]=="x-p-turntable-ring")
    pin=parts[2]
    gap=np.linalg.norm((np.array(ring["center"])-np.array(pin["center"]))[[1,2]])
    assert np.isclose(gap,40)
    found=[]
    for handedness in [-1,1]:
        for phase in np.arange(0,18,.5):
            cs=np.asarray(ring["center"]);ps=np.asarray(pin["center"])
            fail=next((float(a) for a in np.arange(0,6.01,.5)
                   if native.strict(xrot(ring["mesh"],a,cs),xrot(pin["mesh"],phase+3*handedness*a,ps)) is not None),None)
            if fail is None:
                long=next((float(a) for a in np.arange(-90,90.01,1)
                       if native.strict(xrot(ring["mesh"],a,cs),xrot(pin["mesh"],phase+3*handedness*a,ps)) is not None),None)
                found.append({"pinion_sign":handedness,"initial_phase_deg":float(phase),"first_crossing_1deg_quarter_samples":long})
    m["x_ring_center_distance_mm"]=round(gap,6)
    m["pinion_phase_0p5deg_screen_then_1deg"]=found
    m["motor_package_pair_crossings"]=[w for i,a in enumerate(parts) for b in parts[i+1:] if (w:=witness(a,b))]
    m["closed_pose_body_and_mount_crossings"]=[w for a in parts for b in mod if b["id"]!=ring["id"] or a["id"]!=pin["id"] if (w:=witness(a,b))]
    rows=[]
    for x in (0,4,8,16,24,32,40):
        d=np.asarray([x,0,0])
        rows.append({"withdrawal_mm":x,"crossings":[w for a in parts for b in mod if b["group"]=="fixed" if (w:=witness(a,b,d))]})
    m["motion_samples_stock_mount_vs_palm"]=rows
    m["status"]="HOLD_CANDIDATE_UNMOUNTED"
    m["limitations"]="Two test beams mate to four native case holes only. They do not currently connect to the X structural carriage. Need shaft guides, fit/load/backlash, and signed sweep. Pins/axle interface crossing is not a release or the same as an unexpected body-body clash."
    return m

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=HERE/"five-ev3-medium-layout.json")
    a=p.parse_args()
    report=check(a.root)
    t=a.output.with_suffix(".tmp")
    t.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    t.replace(a.output)
    print("Authentic LDraw EV3 Medium audit: HOLD; report "+a.output.name)
