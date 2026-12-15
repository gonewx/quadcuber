"""Strict native geometry samples for V5 clearance revisions, with no stand motion or front-facing assembly claim."""
from __future__ import annotations
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("io",H/"five-ev3-medium-audit.py")
io=importlib.util.module_from_spec(s);s.loader.exec_module(io)
t=importlib.util.spec_from_file_location("geo",H/"five-x-module-audit.py")
g=importlib.util.module_from_spec(t);t.loader.exec_module(g)
p=argparse.ArgumentParser();p.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
p.add_argument("--output",type=Path,default=H/"five-x-tolerant-a-motion.json");a=p.parse_args()
d=io.load("five-x-tolerant-a.cjs",a.root)
changed={p["id"] for p in d["changed"]}
parts=[]
for x in d["parts"]:
 x=io.mk(x);x["part"]=x["part"].removesuffix(".dat")+".dat";x["bbox"]=g.native.bb(x["mesh"]);parts.append(x)
live=[p for p in parts if p["group"]=="sliding" and p["id"] in changed]
stable=[p for p in parts if p["group"]=="fixed"]
moves=[]
for travel in range(0,41,4):
 hs=[v for p in live for q in stable if (v:=g.collides(p,q,travel,0))]
 moves.append({"withdrawal_mm":travel,"changed_vs_fixed":hs})
fixed_cassette=[p for p in parts if p["id"].startswith("x-p-") and any(k in p["id"] for k in
 ("-turntable-base","-real-ring-bearer","-real-ring-native-pin","-moving-drop-","-moving-eye","-coax-shaft-"))]
rotor=[p for p in live if p["side"]>0]
turns=[]
for ang in np.arange(-90,90.001,2.5):
 positions=[{**p,"mesh":io.xrot(p["mesh"],ang,np.zeros(3))} for p in rotor]
 h=[w for p in positions for f in fixed_cassette if (w:=io.witness(p,f))]
 turns.append({"deg":float(ang),"new_rotating_parts_vs_native_fixed_case":h})
data={"status":"HOLD","stand_motion":0,"commits":0,"scope":"Only changed vs fixed body in approach; only isolated empty revised rotor vs individual stationary cassette in angle scan, no full-palm roll assertion.","approach":moves,"empty_local_angles":turns}
temp=a.output.with_suffix(".tmp");temp.write_text(json.dumps(data,indent=2)+"\n");temp.replace(a.output)
