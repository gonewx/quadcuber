from __future__ import annotations
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("source",HERE/"five-ev3-medium-audit.py")
source=importlib.util.module_from_spec(s);s.loader.exec_module(source)
t=importlib.util.spec_from_file_location("native",HERE/"five-x-module-audit.py")
n=importlib.util.module_from_spec(t);t.loader.exec_module(n)
def setup(p):
    p["side"]=p.get("side",1);p["part"]=p["part"].removesuffix(".dat")+".dat"
    p["bbox"]=n.native.bb(p["mesh"])
    return p
def c(p,q):
    val=n.collides(p,q)
    if val is None:return None
    val["case"]="expected fitted interface or unresolved"
    if val["a_interface"]==val["b_interface"]=="body":val["case"]="rigid body/body"
    if p["part"] in {"2780.dat","6558.dat"} and q["part"] in {"2780.dat","6558.dat"}:val["case"]="pin/pin"
    return val
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    p.add_argument("--output",type=Path,default=HERE/"five-x-direct-v3-audit.json");a=p.parse_args()
    r=source.load("five-x-direct-v3.cjs",a.root)
    new=[setup(source.mk(p)) for p in r.pop("parts")]
    rig=[setup(source.mk(p)) for p in source.load("five-x-module-v2.cjs",a.root)["parts"]]
    static=[w for i,p in enumerate(new) for q in rig+new[i+1:] if (w:=c(p,q))]
    # Test only the new keyed adapter/axle against the real nonrotating right cassette;
    # they share rest with the right sleeve. This is not a full rig or loaded sweep.
    sub=[p for p in new if any(k in p["id"] for k in ('stock-key-l-link','receiver-crossmember-pin','positive-1to1-drive-axle','actual-ev3-medium-moving-hub','axial-shaft-retainer'))]
    fixed=[p for p in new if p["id"] not in {v["id"] for v in sub}]
    fixed += [p for p in rig if '-' in p["id"] and p["id"].startswith('x-p-') and not any(k in p["id"] for k in ("-shell","-axial-end-stop","-cup-core","-turntable-ring","-shelf","-couple"))]
    cases=[]
    for deg in np.arange(-90,90.001,2.5):
        yy=[setup({**p,"mesh":source.xrot(p["mesh"],float(deg),np.asarray([0,0,0]))}) for p in sub]
        cases.append({"angle_deg":float(deg),"strict":[v for p in yy for q in fixed if (v:=c(p,q))]})
    approach=[]
    for x in (0,4,8,12,16,20,24,28,32,36,40):
        hits=[v for p in new for q in rig if q["group"]=="fixed" if (v:=n.collides(p,q,x,0))]
        approach.append({"translate_mm":x,"new_drive_vs_fixed_palm":hits})
    r.update({"closed_support_no_power_contacts":static,"separate_empty_cassette_index_samples":cases,"manual_withdrawal_samples":approach,
     "gate":"HOLD","center_stand_mm":0,"commits":0,
     "torque_limit":"Direct ratio is 1:1, not 3:1; no measured motor capacity/need. Shaft bearing planes are CAD candidates, no friction or fit accepted. Requires real independent load transfer before giving power."})
    t=a.output.with_suffix(".tmp");t.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n");t.replace(a.output)
