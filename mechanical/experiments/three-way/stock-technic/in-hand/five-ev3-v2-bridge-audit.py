from __future__ import annotations
import argparse,importlib.util,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("native",HERE/"five-x-module-audit.py")
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

def read(script,root):
    x=json.loads(subprocess.check_output(["node",str(HERE/script),str(root)]))
    for p in x["parts"]:
        p["mesh"]=m.np.asarray(p.pop("positions")).reshape(-1,3,3);p["bbox"]=m.native.bb(p["mesh"])
        p["side"]=p.get("side",1)
        if not p["part"].endswith(".dat"):p["part"]+=".dat"
    return x

def classify(a,b,v):
    tags=v["a_interface"],v["b_interface"]
    if tags==("body","body"):return "stock-body-to-body"
    if a["part"] in {"2780.dat","6558.dat"} and b["part"] in {"2780.dat","6558.dat"}:return "stock-pin-to-pin"
    return "inspected-fastener-or-hole-interface"

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=HERE/"five-ev3-v2-bridge.json");o=p.parse_args()
    r=read("five-ev3-v2-bridge.cjs",o.root); parts=r.pop("parts")
    rig=read("five-x-module-v2.cjs",o.root)["parts"]
    local=[]
    for i,a in enumerate(parts):
        for b in parts[i+1:]+[x for x in rig if x["side"]==1 and x["group"]=="sliding"]:
            if (a["id"],b["id"])==("x-p-20t-test-gear","x-p-turntable-ring"):continue
            hit=m.collides(a,b)
            if hit:local.append({**hit,"classification":classify(a,b,hit)})
    phases=[]
    for travel in (0,4,8,12,16,20,24,28,32,36,40):
        hits=[{**hit,"classification":classify(a,b,hit)} for a in parts for b in rig if b["group"]=="fixed"
              if (hit:=m.collides(a,b,travel,0))]
        phases.append({"travel_mm":travel,"mesh_contacts":hits})
    r.update({"status":"HOLD","local_contacts":local,"static_contacts_during_approach":phases,
              "output_axis_evidence":"centerline only; no physical mount or force validation; stock mesh interference retained and bolted assembly not assumed"})
    t=o.output.with_suffix(".tmp")
    t.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n");t.replace(o.output)
