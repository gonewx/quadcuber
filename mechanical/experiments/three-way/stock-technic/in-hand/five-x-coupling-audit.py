"""Transfer published stock turntable-bearing interface into X capture and probe the positive lock."""
from pathlib import Path
import argparse,json,subprocess,importlib.util
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("basecheck",HERE/"five-native-audit.py")
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",nargs="?",default="/tmp/qc-stock-base");opts=p.parse_args()
    s=json.loads(subprocess.check_output(["node",str(HERE/"five-x-coupling-source.cjs"),opts.root]))
    for k in ("inherited_capture","carry","shelves"):
        for a in s[k]:
            a["mesh"]=np.asarray(a.pop("positions")).reshape(-1,3,3)
    prev=[a for a in s["inherited_capture"] if a["id"] not in s["removed"]]+s["shelves"]
    bbox=native.bb
    pairs=[]
    for i,a in enumerate(s["carry"]):
        for b in prev+s["carry"][i+1:]:
            if native.pairgap(bbox(a["mesh"]),bbox(b["mesh"]))>0:continue
            w=native.strict(a["mesh"],b["mesh"])
            if w is not None:pairs.append({"a":a["id"],"b":b["id"],"strict_point_mm":w})
    cheek_ap=[]
    for move in [0,4,8,16,24,32,40,48]:
        issues=[]
        for a in (v for v in s["carry"] if v["group"]=="moving"):
            sign=1 if a["id"].startswith("x-p-") else -1
            t=a["mesh"]+np.array([sign*move,0,0])
            for b in (v for v in s["carry"] if v["group"]=="fixed"):
                if native.pairgap(bbox(t),bbox(b["mesh"]))>0:continue
                w=native.strict(t,b["mesh"])
                if w is not None:issues.append({"a":a["id"],"b":b["id"],"strict_point_mm":w})
        cheek_ap.append({"move_mm":move,"crossings":issues})
    exposed=[]
    for a in prev:
        if not (a['id'].startswith(('x-p-','x-n-')) and '-turntable-' in a['id']):continue
        for b in prev:
            if not b['id'].startswith(a['id'][:3]) or b['id']==a['id'] or any(k in b['id'] for k in ('-turntable-','-shelf-', '-shaft-')):continue
            w=native.strict(a['mesh'],b['mesh'])
            if w is not None:exposed.append({"a":a['id'],"b":b['id'],"strict_point_mm":w})
    print(json.dumps({"status":"HOLD","center_stand_mm":0,"mount_added":len(s["carry"]),
     "gear_base_attachment_source":"turntable/design.py 18939 fixed ring + dual 32525 bearers + 6558 3L through pins; rigidly reoriented",
     "positive_lock_bottom_hole":"moving 32525 end hole y=-40 within same plane x=±72 shares Z pin line with two fixed 32316 cheek holes at closed X with flipped outboard bearings",
     "lock_axis":"32073 5L transverse pin, two half-bush retainers; pin absent in approach sweeps",
     "fixture_group_mounts":"Actual fixed cheek coordinates only. Two 43857 links attempt to bridge the 64179/18938 radial hole centers on each side; inspect the native clashes before any CAD or hardware release. Their attachment to the palm and the X carrier's guides/translation geometry are unproven. No load transfer.",
     "endpoint_crossings":pairs,"changed_inherited_profiles_crossings":exposed,"cheek_vs_moving_bearer_samples":cheek_ap},ensure_ascii=False,indent=2))

