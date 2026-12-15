"""Independent ideal cube signed no-down check for the four native V4 inspection positions."""
from __future__ import annotations
import argparse,importlib.util,json,re,subprocess
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location("native",H/"five-x-module-audit.py")
natural=importlib.util.module_from_spec(sp);sp.loader.exec_module(natural)
seq=importlib.util.spec_from_file_location("pose",H/"five-x-direct-v4-sequence.py")
poses=importlib.util.module_from_spec(seq);seq.loader.exec_module(poses)
def run(root):
    def read(s):return json.loads(subprocess.check_output(["node",str(H/s),str(root)]))["parts"]
    new=[{**p,"group":"sliding","side":1} for p in read("five-x-direct-v3.cjs")]
    complete=read("five-x-module-v2.cjs")+read("five-x-cup-link.cjs")+new
    for p in complete:
        p["mesh"]=np.array(p.pop("positions")).reshape(-1,3,3)
    results=[]
    for phase,(pos,neg,lock) in poses.POSES.items():
        parts=[]
        for p in complete:
            if p["group"]=="pin-locked-only" and not lock:continue
            x=(pos if p["side"]>0 else -neg) if p["group"]=="sliding" else 0
            mesh=p["mesh"]+np.array([x,0,0])
            parts.append({**p,"mesh":mesh,"bounds":natural.native.bb(mesh)})
        samples=[]
        for xyz in ([0,0,0],[.5,0,0],[-.5,0,0],[0,.25,0],[0,-.25,0],[0,0,.5],[0,0,-.5]):
            ref=np.asarray(xyz)
            bounds=np.stack((ref-28,ref+28))
            hits=[{"id":p["id"],"point_mm":w} for p in parts if natural.native.pairgap(p["bounds"],bounds)<=0
                   if (w:=natural.cube_intrusion(p["mesh"],xyz,56)) is not None]
            pads=[natural.signed_seat(p,xyz,56) for p in parts if re.search(r"-shelf-shoe-?1$",p["id"]) or p["id"].startswith("center-cap-")]
            samples.append({"assumed_cube_center_offset_mm":xyz,"strict_penetration":hits,"stock_contact_pads":pads})
        results.append({"phase":phase,"stand_y_mm":0,"part_world_orientation_changed":False,"signed_samples":samples})
    assert all(not r["signed_samples"][0]["strict_penetration"] for r in results)
    assert all(r["stand_y_mm"]==0 for r in results)
    final=results[-1]["signed_samples"]
    assert all(final[i]["strict_penetration"] for i in (1,2,4,5,6))
    assert all(p["signed_gap_mm"]>0 for p in final[3]["stock_contact_pads"])
    return {"status":"HOLD","physical_contact_forces":"not measured",
            "geometry_scope":"Incl. native short coupling axes and assembled motor; ideal rigid box only, discrete placements.",
            "assumed_cube_side_mm":56,"no_lowering":True,"commits":0,"phase_results":results}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=H/"five-x-direct-v4-signed-check.json");o=p.parse_args()
    t=o.output.with_suffix(".tmp");t.write_text(json.dumps(run(o.root),ensure_ascii=False,indent=2)+"\n");t.replace(o.output)
