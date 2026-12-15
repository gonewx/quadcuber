"""Audit the independent stationary original-part 20T shaft-guide placement."""
from pathlib import Path
import argparse,json,subprocess,importlib.util
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("native_subroutines",HERE/"five-native-audit.py")
native=importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("root",nargs="?",default="/tmp/qc-stock-base")
    args=a.parse_args()
    s=json.loads(subprocess.check_output(["node",str(HERE/"five-pinion-guide-source.cjs"),args.root]))
    for k in ("gear","guides","station"):
        for p in s[k]:p["mesh"]=np.asarray(p.pop("positions")).reshape(-1,3,3)
    gear=next(p for p in s["gear"] if p["id"]=="replacement-pinion")
    rotating=[p for p in s["gear"] if p["id"]!="layer-pinion"]
    report={}
    for a in s["guides"]:
        near=[];hits=[]
        for p in [*rotating,*s["station"]]:
            q=native.pairgap(native.bb(a["mesh"]),native.bb(p["mesh"]));near.append((q,p["id"]))
            if q<=0:
                w=native.strict(a["mesh"],p["mesh"])
                if w:hits.append((p["id"],w))
        report[a["id"]]={"part":a["part"],"center":a["center"],
                         "near":sorted(near)[:4],"strict_crossings":hits,
                         "modeled_target_engagement":a["id"]=="drive-axle"}
    fit={}
    for item in ("lower-bearing","upper-bearing"):
        body=next(p for p in s["guides"] if p["id"]==item)
        bbox=native.bb(body["mesh"])
        fit[item]={"hole_world_xz_mm":[0,-40],"nominal_band_y":bbox[:,1].tolist(),
                   "whole_turn_safe_gap_toward_20T_mm":max(bbox[0,1]-52,44-bbox[1,1])}
    for item in fit.values():assert np.isclose(item["whole_turn_safe_gap_toward_20T_mm"],8)
    print(json.dumps({"source":s["mesh_sha256"],"axes":"Y-up mm","guides":fit,"hardware_shafts":report,
      "scope":"Two nominal bearing holes 32 mm apart; real medium EV3 mount, fixed carrier link, axle support bending and loaded trial not supplied. Stock 95658 in inherited station is not the user's medium motor; its geometry was used only to detect a potential physical packaging blocker.",
      "status":"HOLD"},ensure_ascii=False,indent=2))

