"""Audit same-motion moving joints as well as asynchronous manual stroke."""
from __future__ import annotations
import argparse,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("native",HERE/"five-x-module-audit.py")
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)

def run(root):
    scene=json.loads(subprocess.check_output(["node",str(HERE/"five-x-module-v2.cjs"),str(root)]))
    parts=scene["parts"]
    for p in parts:
        p["mesh"]=np.array(p.pop("positions")).reshape(-1,3,3)
        p["bbox"]=native.native.bb(p["mesh"])
    m=[p for p in parts if p["group"]=='sliding'];s=[p for p in parts if p["group"]=='fixed']
    pos=[p for p in m if p["side"]>0]
    neg=[p for p in m if p["side"]<0]
    internal={}
    for i,p in enumerate(m):
        for q in m[i+1:]:
            if p["side"]!=q["side"]:continue
            v=native.collides(p,q)
            if not v:continue
            ident=p["id"]+","+q["id"]
            case="part-interface-review"
            if v['a_interface']==v['b_interface']=='body':
                case="same-carriage-hard-body-witness"
                if {p["part"],q["part"]}=={"18938.dat","18939.dat"}:case="native-snap-bearing-two-halves"
            elif p["part"] in {"2780.dat","6558.dat"} and q["part"] in {"2780.dat","6558.dat"}:
                case="pin-to-pin-hard-witness"
            internal[ident]={**v,"case":case}
    cases=[]
    for z,x in [(40,40),(4,40),(0,40),(40,0),(0,4),(4,0),(1,0),(0,1),(0,0)]:
        samples=[]
        posNeg=[(p,q,z,x) for p in pos for q in neg]
        movingStatic=[(p,q,z if p["side"]>0 else x,0) for p in m for q in s]
        for p,q,d,e in posNeg+movingStatic:
            v=native.collides(p,q,d,e)
            if v:samples.append(v)
        cases.append({"positive_withdrawal_mm":z,"negative_withdrawal_mm":x,"strict":samples})
    return {"interior_crossings":internal,"signed_sequential_pose_crossings":cases,"center_stand_mm":0,"layer_commits":0,
            "status":"HOLD","scope":"Stock LDraw surfaces, rigid discrete poses; no measured force, clearance, pin fit or movement acceptance."}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=HERE/"five-x-module-v2-internal.json")
    a=p.parse_args()
    t=a.output.with_suffix(".tmp"); t.write_text(json.dumps(run(a.root),ensure_ascii=False,indent=2)+"\n"); t.replace(a.output)
