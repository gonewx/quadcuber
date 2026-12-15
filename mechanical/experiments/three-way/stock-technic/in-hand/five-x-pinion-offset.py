"""Nominal-only 20T/60T X gear, including stock half-bush axial sensitivity."""
from __future__ import annotations
import argparse,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("source",HERE/"five-ev3-medium-audit.py")
source=importlib.util.module_from_spec(spec);spec.loader.exec_module(source)

def band(p,minR):
    c=np.asarray(p["center"])
    t=p["mesh"].reshape(-1,3);q=t[np.linalg.norm((t-c)[:,[1,2]],axis=1)>=minR]
    return [float(q[:,0].min()),float(q[:,0].max())]

def check(root):
    e=source.load("five-ev3-medium-layout.cjs",root)
    pin=next(source.mk(x) for x in e["parts"] if x["id"]=="rotor-pinion-candidate")
    m=source.load("five-x-module-v2.cjs",root)
    r=next(source.mk(x) for x in m["parts"] if x["id"]=="x-p-turntable-ring")
    R,P=np.asarray(r["center"]),np.asarray(pin["center"])
    br,bp=band(r,30.2),band(pin,10.2)
    # Several crank sectors are not interchangeable in the source mesh.
    tight=[-90,-89,-84,-66,-60,-30,-12,-6,0,6,12,30,60,66,84,89,90]
    ring={a:source.xrot(r["mesh"],a,R) for a in tight}
    trials=[]
    for ds in [-8,-4,0,4,8]:
        overlap=max(0.,min(br[1],bp[1]+ds)-max(br[0],bp[0]+ds))
        results=[]
        for ph in np.arange(0,18,.5):
            detail=[]
            for a in tight:
                w=source.native.strict(ring[a],source.xrot(pin["mesh"],ph-3*a,P)+[ds,0,0])
                if w is not None:detail.append({"ring_deg":a,"witness_mm":w})
            results.append({"phase_deg":float(ph),"crossings":detail})
        survivors=[x["phase_deg"] for x in results if not x["crossings"]]
        qchecks=[]
        for ph in survivors:
            found=None
            for a in np.arange(-90,90.0001,.5):
                W=source.native.strict(source.xrot(r['mesh'],a,R),source.xrot(pin["mesh"],ph-3*a,P)+[ds,0,0])
                if W is not None:
                    found={"ring_deg":float(a),"witness_mm":W};break
            qchecks.append({"phase_deg":ph,"first_crossing":found})
        trials.append({"axial_shift_mm":ds,"tip_band_overlap_mm":round(overlap,6),"full_quarter_sampled_candidates":qchecks,"sector_phase_cases":results})
    return {"status":"HOLD","pitch_center_distance_mm":round(float(np.linalg.norm((R-P)[[1,2]])),6),
     "unshifted_axis_tip_bands_mm":{"ring":br,"pinion":bp},"trials":trials,
     "disclaimer":"Positive tooth-tip vertical overlap and zero sampled cross do not establish transmitted force, continuous running clearance or loaded contact. 0 or tiny overlap is not a viable gear placement. Shift values are target geometry, not installed hardware or output commands."}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path,default=HERE/"five-x-pinion-offset.json")
    q=p.parse_args(); tmp=q.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(check(q.root),ensure_ascii=False,indent=2)+"\n"); tmp.replace(q.output)
