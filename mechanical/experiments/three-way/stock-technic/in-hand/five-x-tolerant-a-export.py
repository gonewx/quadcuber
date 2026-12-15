"""Self-contained native V5 A2 inspection only; no substitute geometry or power actions."""
from __future__ import annotations
import argparse,importlib.util,json,re,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("ldraw",H/"five-x-module-v2-export.py")
n=importlib.util.module_from_spec(s);s.loader.exec_module(n)

def export(root,out):
    d=json.loads(subprocess.check_output(["node",str(H/"five-x-tolerant-a.cjs"),str(root)]))
    files={}
    for text in [(H/"five-x-direct-v4.mpd").read_text(),(root/"generated/mechanical/models/FB0-held.mpd").read_text()]:
        for b in re.split(r"(?m)^0 FILE ",text)[1:]:
            name,_,cho=b.partition("\n");name=n.normal(name)
            if name.endswith(".dat") and name not in files:files[name]=[l for l in cho.splitlines() if l!="0 NOFILE"]
    changed={x["id"] for x in d["changed"]}
    poses={"01-x-cups-out.ldr":(40,40,False),"02-x-lock-inspection-hold.ldr":(0,0,True)}
    text=["0 FILE five-x-tolerant-a.ldr","0 STOCK-ONLY V5 A2 / FIXED CENTRE STAND / NO POWER / HOLD",
          "0 Open and closed display positions only; no physical preload or rotation",
          "1 16 0 0 0 1 0 0 0 1 0 0 0 1 02-x-lock-inspection-hold.ldr","0 NOFILE"]
    count={}
    for name,(p,nx,lock) in poses.items():
        count[name]=0;text.extend(["0 FILE "+name,"0 All stock LDraw geometry. Keep stand planted; no powered motion."])
        for part in d["parts"]:
            if part["id"]=="actual-ev3-medium-moving-hub" or (not lock and part["group"]=="pin-locked-only"):continue
            color=2 if part["id"].startswith("center-") else 25 if part["id"] in changed else 1 if part["group"]=="sliding" else 72
            name0="99455.dat" if part["id"]=="actual-ev3-medium-housing" else part["part"].removesuffix(".dat")+".dat"
            pos=part["center"].copy()
            if part["group"]=="sliding":pos[0]+=p if part["side"]>0 else -nx
            text.extend(["0 QC "+part["id"],n.ldu.line({**part,"part":name0,"center":pos},color)]);count[name]+=1
        text.append("0 NOFILE")
    seen=set(poses)
    def walk(p):
        if p in seen:return
        seen.add(p)
        for q in n.refs(files[p]):walk(q)
    for q in n.refs(text):walk(q)
    for f in sorted(seen-set(poses)):text.extend(["0 FILE "+f]+files[f]+["0 NOFILE"])
    out.write_text("\n".join(text)+"\n")
    print(json.dumps({"stock_definitions":len(seen)-len(poses),"poses":count,"unresolved":0,"stand_motion_mm":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=H/"five-x-tolerant-a.mpd");a=p.parse_args();export(a.root,a.output)
