"""Embed concise local evidence into standalone view.html without runtime requests."""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "view.html"
DATA_RE = re.compile(r'(<script type="application/json" id="source-data">)[\s\S]*?(</script>)')


def read(name):
    return json.loads((HERE/name).read_text())


def material(row):
    part = row.get("part") or {}
    proof = row.get("witness") or {}
    return {"margin_mm":row.get("margin_mm"),
            "part":" ".join(str(part[k]) for k in ("id","ldraw") if part.get(k)),
            "witness_angle_deg":(proof.get("angles_for_travel") or {}).get("+90")}


def digest():
    native=read("native_head.json")
    sweep=read("sweep-results.json")
    stack=read("stack_demo_report.json")
    with (HERE/"bench-samples.csv").open(newline="") as f:
        measured=sum(row.get("provenance","").strip().upper()=="MEASURED" for row in csv.DictReader(f))
    cases=[]
    for c in sweep["cases"]:
        sides={side:{k:material(v) for k,v in slots.items()} for side,slots in c["sides"].items()}
        cases.append({"id":c["id"],"sides":sides,"params":c.get("params",{})})
    return {"staticHeadCount":native["part_instances_per_head"],"stackCaseCount":len(stack["cases"]),
            "measuredCount":measured,"cases":cases}


def refresh(verify=False):
    old=TARGET.read_text()
    js=json.dumps(digest(),ensure_ascii=False,separators=(",", ":")).replace("<",r"\u003c")
    updated,n=DATA_RE.subn(lambda m:m[1]+js+m[2],old)
    assert n==1, "expected one inert evidence block"
    if verify:
        assert old==updated, "stale evidence block; run view_refresh.py"
    else:
        TARGET.write_text(updated)
    print("viewer evidence is synchronized with local JSON/CSV sources")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--verify",action="store_true")
    refresh(p.parse_args().verify)
