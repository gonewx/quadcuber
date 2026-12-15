"""Export directly inspectable native LDraw type-1 part references, not proxy blocks."""
from __future__ import annotations
import argparse
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent


def line(p,color):
    x,y,z,w=p["quat"]
    r=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    d=[1,-1,-1]
    transform=[p["center"][i]*d[i]/.4 for i in range(3)]+[r[i][j]*d[i]*d[j] for i in range(3) for j in range(3)]
    return "1 "+str(color)+" "+" ".join(f"{a:.9g}" for a in transform)+" "+p["part"]


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    args.add_argument("--output",type=Path,required=True)
    a=args.parse_args()
    s=json.loads(subprocess.check_output(["node",str(HERE/"five-native-v3-source.cjs"),str(a.root)]))
    out=["0 SINGLE PALM V3 X CAPTURE. POSITION ONLY; SUPPORT AND LOCKS NOT VERIFIED.",
         "0 Source topology dd9887f; official LDraw part references. mm output transformed to LDU. No load test.",
         "0 CAD inspection: central stand up, X sleeves at close, top/bottom and Z sleeves parked.",
         "0 Proposed 3L shoes, split braces & fit-only connectors in yellow; unmounted lock cassette excluded."]
    remove=set(s["removed"])
    out.extend(line(p,71) for p in s["inherited_capture"] if p["id"] not in remove)
    out.extend(line(p,14) for p in s["shelves"])
    assert len(out)==198-len(remove)+len(s["shelves"])+4
    a.output.write_text("\n".join(out)+"\n")

