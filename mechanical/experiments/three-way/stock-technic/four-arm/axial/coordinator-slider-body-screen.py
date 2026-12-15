"""Screen which original support/stator bodies still obstruct a proposed 16mm carriage.

This deliberately returns protected host failures instead of progressively moving
everything. No parts are removed; either jaw-only or jaw plus support membership
translates in each snapshot. Additional rail and shaft meshes do not exist here.
"""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("loader",P/"coordinator-loader-sequence.py")
L=importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)

def parts_at(profile, state, arm):
    def translate(p):
        if L.moves(p): return True
        if profile in ("jaw_supports","rotor_case"):
            if "short-backbone-" in p['id'] or p["id"] in (f"{arm}-100",f"{arm}-109"):
                return True
        if profile=="rotor_case":
            return p["rotating"] and p["part_id"] not in {"18938.dat","39793.dat"}  # gear ring/central keyed stationary path protected
        return False
    a,d=state
    ps=L.native_parts(arm,1.,a)
    off=np.array([(-1. if arm=="L" else 1.)*d,0.,0.])
    moving=tuple(L.native(q,off) for q in ps if translate(q))
    retained=tuple(L.native(q) for q in ps if not translate(q))
    return dict(moving=len(moving),inherited_body_hit=L.Q.first(moving,retained),
                cube_hit=L.first_cube(moving),held_FB_hit=L.Q.first(moving,L.sideways_frame()),
                tray_at_48_8_hit=L.Q.first(moving,L.tray()))

def main():
    L.R.BASE.assets()
    cases=[]
    for st in [(60.,2.),(60.,8.),(60.,16.),(45.,16.),(0.,16.),(0.,2.)]:
        for p in ["nose_only","jaw_supports","rotor_case"]:
            q=parts_at(p,st,'R')
            print(st,p,q['inherited_body_hit'],flush=True)
            cases.append({'roll_deg':st[0],"stroke_mm":st[1],"selected_moving_region":p,**q})
    (P/'narrow-root'/'slider-body-screen.json').write_text(json.dumps({
          "scope":__doc__,"status":"HOLD_MISSING_TRUE_SLIDING_SUPPORT",
          "case_sides":"One physical R station; stops remain separate from recorded positive right-to-F/B nominal samples.",
          "cases":cases},indent=2)+'\n')
if __name__=='__main__':main()
