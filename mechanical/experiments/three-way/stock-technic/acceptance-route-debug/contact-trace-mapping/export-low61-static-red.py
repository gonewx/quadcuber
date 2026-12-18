#!/usr/bin/env python3
"""Only three exact OEM roots from the already recorded low61 pin/cylinder false index."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from scipy.spatial.transform import Rotation

def need(ok, reason):
    if not ok: raise ValueError(reason)

def file_pin(src,wanted):
    need(sha256(src.read_bytes()).hexdigest()==wanted,"different existing source: "+src.name)

def main():
    c=argparse.ArgumentParser(description=__doc__)
    for k in ("late-renderer","false-index","shock-source","stock","dock","correction","sweep","output"):
        c.add_argument("--"+k,type=lambda x:Path(x).absolute(),required=True)
    a=c.parse_args()
    need(not a.output.exists() and not a.output.is_symlink(),"new output file required")
    file_pin(a.late_renderer,"b4a1b460fc81067aa1d771889edec3381f2f52b52c203c90a5384021b9f2a16c")
    file_pin(a.false_index,"3aecb817e7bf705c2ce961036a8af4afee7e597ff7afa757f5945457a54d55cf")
    t=runpy.run_path(str(a.late_renderer)); v=runpy.run_path(str(a.false_index))
    z=v["native"](a.shock_source,"shock",(a.dock,a.correction,a.sweep,a.stock))
    d=8.4
    pin=z["p"]+d*np.array([0.,0.,1.])
    cyl=z["U"]; up=z["outer"]
    pz=v["zrange"](pin)
    cz=v["zrange"](cyl)
    need(np.allclose(pz,[28.4,52.4],atol=1e-10,rtol=0) and np.allclose(cz,[20.,28.],atol=1e-10,rtol=0),"not the original pin and cylinder datum")
    need(z["strict"](pin,cyl) is None and z["strict"](pin,up) is not None,"not the independently released cylinder red sample")
    sources={"frame":{t["canon"](k):vv.splitlines() for k,vv in z["records"].items()},"shock":z["pack"]}
    parts={"frame":["32054.dat","32524.dat"],"shock":["4255.dat"]}
    closure={}
    def visit(ns,name):
        if name in closure[ns]: return
        closure[ns].add(name)
        for n in t["children"](sources[ns][name]):
            visit(ns,n)
    for ns,names in parts.items():
        closure[ns]=set()
        for n in names: visit(ns,n)
        t["recursive_authors"](sources[ns],names)
    # Shared primitives need identical native shape before these separate
    # original namespaces can be represented by the same unqualified Type-1 references.
    mesh={ns:t["raw_triangles"](db) for ns,db in sources.items()}
    cross_ns={}
    for name in sorted(closure["frame"]&closure["shock"]):
        common1,common2=mesh["frame"](name),mesh["shock"](name)
        need(common1.shape==common2.shape and np.allclose(common1,common2,atol=1e-9,rtol=0),
             "same-name stock closure geometry differs: "+name)
        cross_ns[name]=len(common1)
    upright=z["seat"]["outer-upright"]
    rows={
      "u-32054/+Z8.4":t["ldraw"]("32054.dat",[72.,8.,40.4],Rotation.from_quat(z["r"]("y",90)).as_matrix(),
                                 pin,mesh["frame"]("32054.dat"),rh=True),
      "actual-U-cylinder-4255":t["ldraw"]("4255.dat",[72.,8.,24.],z["rot"],
                                        cyl,mesh["shock"]("4255.dat"),rh=True),
      "outer-upright":t["ldraw"]("32524.dat",upright["position"],Rotation.from_quat(upright["quaternion"]).as_matrix(),
                                 up,mesh["frame"]("32524.dat"),rh=True)
    }
    key="independent-low61-u-pin-upright-only-Z84-red"
    t["NOTE"][key]="Independent three-part fault probe. U pin still intersects upright, yet is Z-separated from the actual cylinder. Not a position to run."
    lines,meta=t["render"](key,rows,len(closure["frame"]|closure["shock"]))
    with a.output.open("xb") as f: f.write(lines)
    print(json.dumps(dict(meta,clipScope="low61 rotor, remaining seat, spring, drive and any force path not shown",operationalMotionBound=False,
        pinnedNativeWitnessReproduced=True,relativeZProbeMm=d,minimumPinCylinderZGapMm=round(float(pz[0]-cz[1]),9),
        currentNativeCylinderStrictCrossing=False,currentNativeUprightStrictCrossing=True,
        caseFamiliesNotJoined=True,compatibleSharedClosureBlocks=len(cross_ns)),indent=2))

if __name__=="__main__":
    try: main()
    except (KeyError,ValueError,AssertionError,OSError) as e:
        print("HOLD: "+str(e),file=sys.stderr)
        sys.exit(3)
