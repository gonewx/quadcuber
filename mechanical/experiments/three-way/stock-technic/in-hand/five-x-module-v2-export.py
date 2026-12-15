"""Self-contained LDraw assembly with original stock part definitions, no proxy solids."""
from __future__ import annotations
import argparse, importlib.util, json, re, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("ldu",HERE/"five-x-v3-export.py")
ldu=importlib.util.module_from_spec(spec);spec.loader.exec_module(ldu)

def normal(path):
    return path.lower().strip().replace(chr(92),"/")
def refs(lines):
    return {normal(line.split(maxsplit=14)[-1]) for line in lines if line.startswith("1 ")}

def export(root, output):
    s=json.loads(subprocess.check_output(["node",str(HERE/"five-x-module-v2.cjs"),str(root)]))
    lib={}
    origins={}
    sources=[root/"generated/mechanical/models/FB0-held.mpd",
             root/"mechanical/experiments/three-way/turntable/turntable-study.mpd",
             root/"mechanical/experiments/three-way/turntable/assets/native-extra.mpd"]
    for f in sources:
        doc=f.read_text()
        for b in re.split(r"(?m)^0 FILE ",doc)[1:]:
            n,_,body=b.partition("\n")
            n=normal(n)
            if n not in lib and n.endswith(".dat"):
                lib[n]=[line for line in body.splitlines() if not line.startswith("0 NOFILE")]
                origins[n]=str(f.relative_to(root))
    closure=set()
    def visit(p):
        if p in closure:return
        assert p in lib, p
        closure.add(p)
        for dep in refs(lib[p]):visit(dep)
    for q in s["parts"]:visit(q["part"])
    top="five-x-module.ldr"
    closed="03-closed-both-lock-pins.ldr"
    out=["0 FILE "+top,"0 SINGLE PALM X-ONLY / FIXED STAND ABOVE / HOLD ONLY",
         "0 No powered installation, load transfer acceptance, release, flip or solve.",
         "0 Source: QuadCuber dd9887f plus stock native parts; see part headers for attribution.",
         "0 Select submodels 01 (open), 02 (near), or 03 (both pins inserted).",
         "1 16 0 0 0 1 0 0 0 1 0 0 0 1 "+closed,"0 NOFILE"]
    poses=[("01-open-no-pins.ldr",40,False),("02-near-no-pins.ldr",4,False),(closed,0,True)]
    counts={}
    for n,x,locks in poses:
        out+=["0 FILE "+n,"0 RH_Y_UP stock geometry transformed to LDraw LDU. Centre stand never lowers."]
        k=0
        for p in s["parts"]:
            if p["group"]=="pin-locked-only" and not locks:continue
            pos=p["center"].copy()
            if p["group"]=="sliding":pos[0]+=p["side"]*x
            color=14 if p["group"]=="pin-locked-only" else 1 if p["group"]=="sliding" else 72
            if p["id"].startswith(("center-","central-")):color=2
            out+=[f'0 QC {p["id"]}',ldu.line({**p,"center":pos},color)]
            k+=1
        counts[n]=k
        out.append("0 NOFILE")
    for n in sorted(closure):
        out += ["0 FILE "+n]+lib[n]+["0 NOFILE"]
    output.write_text("\n".join(out)+"\n")
    assert refs(out) <= closure|{a[0] for a in poses}
    print(json.dumps({"mpd":output.name,"pose_counts":counts,"explicit_part_definitions":len(closure),
                      "unresolved_type1":0,"bytes":output.stat().st_size,"source_notes":sorted(set(origins[n] for n in closure))},indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=HERE/"five-x-module-v2.mpd")
    a=p.parse_args()
    export(a.root,a.output)
