"""Native X-only positional record: all frames keep the central stand up. No actuator code."""
from __future__ import annotations
import argparse,importlib.util,json,re,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("native",H/"five-x-module-v2-export.py")
native=importlib.util.module_from_spec(s);s.loader.exec_module(native)

POSES={
 "01-both-retracted-no-pin.ldr":(40,40,False),
 "02-positive-seat-negative-retracted.ldr":(0,40,False),
 "03-both-in-position-no-pin.ldr":(0,0,False),
 "04-both-lock-pin-hold-no-release.ldr":(0,0,True),
}
def build(root,out):
    def run(script):return json.loads(subprocess.check_output(["node",str(H/script),str(root)]))["parts"]
    rig=run("five-x-module-v2.cjs")
    motor=[]
    for p in run("five-x-direct-v3.cjs"):
        if p["id"]=="actual-ev3-medium-moving-hub":continue
        part="99455.dat" if p["id"]=="actual-ev3-medium-housing" else p["part"].removesuffix(".dat")+".dat"
        motor.append({**p,"part":part,"group":"sliding","side":1})
    rig+=motor+run("five-x-cup-link.cjs")
    assert len(rig)==381
    source=(H/"five-x-direct-v4.mpd").read_text()
    defs={}
    for b in re.split(r"(?m)^0 FILE ",source)[1:]:
        name,_,body=b.partition("\n")
        if name.endswith(".dat"):defs[name]=body
    sequence=["0 FILE five-x-direct-v4-sequence.ldr",
              "0 X CUP INSPECTION / ALL POSES: STAND FIXED / POWER DISABLED / HOLD",
              "0 The lock insertion is a CAD pose and not a measured force result.",
              "1 16 0 0 0 1 0 0 0 1 0 0 0 1 04-both-lock-pin-hold-no-release.ldr","0 NOFILE"]
    by_pose={}
    for name,(positive,negative,locked) in POSES.items():
        sequence += ["0 FILE "+name,"0 Absolute X position from the original rigid frame. Centre stand stays UP."]
        pmap={}
        for p in rig:
            if not locked and p["group"]=="pin-locked-only":continue
            pos=p["center"].copy()
            if p["group"]=="sliding":pos[0]+=positive if p["side"]>0 else -negative
            col=14 if p["group"]=="pin-locked-only" else 1 if p["group"]=="sliding" else 72
            if p["id"].startswith(("center-","central-")):col=2
            if p in motor:col=25
            sequence += ["0 QC "+p["id"],native.ldu.line({**p,"center":pos},col)]
            pmap[p["id"]]=pos
        by_pose[name]=pmap
        sequence += ["0 NOFILE"]
    assert all(len(x)==(381 if "04" in n[:2] else 375) for n,x in by_pose.items())
    assert all([p for k,p in f.items() if k.startswith("center-cap-")]==[p for k,p in next(iter(by_pose.values())).items() if k.startswith("center-cap-")] for f in by_pose.values())
    assert native.refs(sequence) <= set(defs)|set(POSES)
    for name in sorted(defs):sequence+=["0 FILE "+name]+defs[name].strip().splitlines()
    out.write_text("\n".join(sequence)+"\n")
    print(json.dumps({"poses":{n:len(f) for n,f in by_pose.items()},"stock_definitions":len(defs),"central_stand_motion_mm":0,"mpd":out.name},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=H/"five-x-direct-v4-sequence.mpd")
    a=p.parse_args();build(a.root,a.output)
