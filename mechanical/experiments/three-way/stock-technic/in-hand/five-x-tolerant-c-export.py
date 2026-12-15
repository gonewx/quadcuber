"""Real stock shock coupon; reference uncompressed shock and neutral rigid shell/piston separately."""
from __future__ import annotations
import argparse,importlib.util,json,re,subprocess,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("ldraw",H/"five-x-module-v2-export.py")
n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
def export(root,out):
    r=json.loads(subprocess.check_output(["node",str(H/"five-x-tolerant-c.cjs"),str(root)]))
    cat={}
    for sec in re.split(r"(?m)^0 FILE ",(root/"generated/mechanical/models/FB0-held.mpd").read_text())[1:]:
        name,_,body=sec.partition("\n")
        if name.endswith(".dat"):cat[n.normal(name)]=[l for l in body.splitlines() if l!="0 NOFILE"]
    ns=lambda z:z if z in {"89953.dat","4254.dat","4255.dat"} else "qc89953/"+z
    with zipfile.ZipFile(H/"five-89953-soft-shock-source.zip") as src:
        for k in src.namelist():
            if not k.endswith(".dat"):continue
            lines=[]
            for l in src.read(k).decode().splitlines():
                if l.startswith("1 "):
                    t=l.split(maxsplit=14);t[-1]=ns(n.normal(t[-1]));l=" ".join(t)
                lines.append(l)
            cat[ns(n.normal(k.split("/",1)[1]))]=lines
    text=["0 FILE five-x-tolerant-c.ldr","0 STOCK PRELOAD HINGE COUPON / NOT A COMPLETE PALM / POWER NOT IMPLEMENTED",
          "0 89953 hard components placed at nominal 40 mm eyes. Coil not morphed.",
          "0 See free-shock-reference.ldr for the uncompressed official part.",
          "1 16 0 0 0 1 0 0 0 1 0 0 0 1 capture-shoe-coupon.ldr","0 NOFILE",
          "0 FILE capture-shoe-coupon.ldr","0 True stock piece geometry; no incorporated stand or load release."]
    for v in r["parts"]:
        color=4 if v["group"] in {"shock-shell","shock-piston"} else 14 if v["group"]=="moving-toe" else 72
        text.extend(["0 QC "+v["id"],n.ldu.line(v,color)])
    text.extend(["0 NOFILE","0 FILE free-shock-reference.ldr","0 Official neutral 89953 CAD, 44 mm eye-to-eye; not fitted to the coupon here.",
                 "1 4 0 0 0 1 0 0 0 1 0 0 0 1 89953.dat","0 NOFILE"])
    names={"capture-shoe-coupon.ldr","free-shock-reference.ldr"}
    def visit(k):
        if k in names:return
        names.add(k)
        for d in n.refs(cat[k]):visit(d)
    for k in n.refs(text):visit(k)
    for k in sorted(names-{"capture-shoe-coupon.ldr","free-shock-reference.ldr"}):
        text.extend(["0 FILE "+k]+cat[k]+["0 NOFILE"])
    out.write_text("\n".join(text)+"\n")
    print(json.dumps({"neutral_hard_model_refs":len(r["parts"]),"stock_definitions":len(names)-2,"unresolved":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=H/"five-x-tolerant-c.mpd");a=p.parse_args();export(a.root,a.output)
