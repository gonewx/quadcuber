"""Self-contained coaxial fixture export. Only the closed no-load/no-power HOLD pose."""
from __future__ import annotations
import argparse, importlib.util, json, re, subprocess, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location("parts",HERE/"five-x-module-v2-export.py")
tech=importlib.util.module_from_spec(sp);sp.loader.exec_module(tech)

def export(root,out):
    x=json.loads(subprocess.check_output(["node",str(HERE/"five-x-direct-v3.cjs"),str(root)]))
    links=json.loads(subprocess.check_output(["node",str(HERE/"five-x-cup-link.cjs"),str(root)]))
    x["parts"].extend(links["parts"])
    m={}
    old=(HERE/"five-x-module-v2.mpd").read_text()
    for b in re.split(r"(?m)^0 FILE ",old)[1:]:
        path,_,body=b.partition("\n")
        path=tech.normal(path)
        m[path]=[z for z in body.splitlines() if not z.startswith("0 NOFILE")]
    frozen=(root/"generated/mechanical/models/FB0-held.mpd").read_text()
    for b in re.split(r"(?m)^0 FILE ",frozen)[1:]:
        path,_,body=b.partition("\n")
        path=tech.normal(path)
        if path.endswith(".dat") and path not in m:
            m[path]=[z for z in body.splitlines() if not z.startswith("0 NOFILE")]
    z=zipfile.ZipFile(HERE/"five-ev3-medium-source.zip")
    catalog={tech.normal(n.split("/",1)[1]):z.read(n).decode("utf-8").splitlines()
             for n in z.namelist() if n.endswith(".dat")}
    # Duplicate primitives get a private namespace; native model ID and provenance are preserved.
    def space(n):return n if n=="99455.dat" else "qc99455/"+n
    for k,doc in catalog.items():
        body=[]
        for l in doc:
            if l.startswith("1 "):
                tok=l.split(maxsplit=14)
                tok[14]=space(tech.normal(tok[14]))
                l=" ".join(tok)
            body.append(l)
        m[space(k)]=body
    missing=set()
    for p in x["parts"]:
        n=p["part"].removesuffix(".dat")+".dat"
        if n not in m and n not in ("99535c01.dat","99543.dat"):missing.add(n)
    assert not missing,sorted(missing)
    frame=m["03-closed-both-lock-pins.ldr"].copy()
    for p in x["parts"]:
        if p["id"]=="actual-ev3-medium-moving-hub":continue
        n="99455.dat" if p["id"]=="actual-ev3-medium-housing" else p["part"].removesuffix(".dat")+".dat"
        frame.extend(["0 QC "+p["id"],tech.ldu.line({**p,"part":n},4 if n=="99455.dat" else 25)])
    used=set()
    def walk(n):
        if n in used:return
        used.add(n)
        for d in tech.refs(m[n]):walk(d)
    for k in tech.refs(frame):walk(k)
    text=["0 FILE five-x-direct-v4.ldr","0 SINGLE PALM COAXIAL TEST / NEVER POWER / CENTRE STAND UP",
          "0 Genuine stock parts and EV3 Medium geometry; no load, fit, solve or release acceptance."]+frame+["0 NOFILE"]
    for n in sorted(used):text.extend(["0 FILE "+n]+m[n]+["0 NOFILE"])
    out.write_text("\n".join(text)+"\n")
    print(json.dumps({"instances":sum(line.startswith("1 ") for line in frame),"definitions":len(used),"bytes":out.stat().st_size,"unresolved":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=HERE/"five-x-direct-v4.mpd")
    a=p.parse_args();export(a.root,a.output)
