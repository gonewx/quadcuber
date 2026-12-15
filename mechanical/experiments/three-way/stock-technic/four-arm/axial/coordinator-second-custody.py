"""Conditional second custody handoff after the unimplemented 16mm brace slide.

If independent real force has not established the currently marked holder,
control must stop before stage 0: this is a native geometry test only.
"""
from __future__ import annotations
import importlib.util
from functools import lru_cache
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("l",P/"coordinator-loader-sequence.py")
L=importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)

@lru_cache(None)
def support(pair,op,roll):
    return tuple(L.native(q) for a in pair for q in L.native_parts(a,op,roll))

def phase(pair,other,op,roll,d,support_op,support_roll,mode):
    out={}
    for arm in pair:
        x=L.native_parts(arm,op,roll)
        direction=L.R.E.M.ARM_ROT[arm]@np.array([-1.,0.,0.])
        movable=[L.native(q,d*direction if L.moves(q) else None) for q in x if q["rotating"]]
        rigid=(p for p in movable if not p[0].endswith('pressure-dogbone'))
        adjacent=support(other,support_op,support_roll)
        out[arm]={"cube":L.first_cube(movable if mode=="no_soft" else rigid),
                  "supporting_pair":L.Q.first(movable,adjacent),"48_8_lower_tray":L.Q.first(movable,L.tray())}
    return {"moving_pair":pair,"holding_pair":other,"open_fraction":op,"roll_deg":roll,"retract_mm":d,
            "static_nominal_held_op_fraction":support_op,"static_held_roll":support_roll,
            "check_expected_rubber_contact":mode=="no_soft","geometry_only":out}

def main():
    L.R.BASE.assets()
    first=[("R/L reclose at 0° while F/B holds 60°", ["LR","FB",float(op),0.,0.,L.HOLD,60.,"hard_only"])
           for op in [1.,.75,.5,.25,0.]]
    second=[("F/B opens at 60° while R/L supports at 0°", ["FB","LR",float(op),60.,0.,0.,0.,"hard_only"])
            for op in np.linspace(L.HOLD,1.,7)]
    third=[("open F/B retract while R/L supports at 0°", ["FB","LR",1.,60.,float(d),0.,0.,"no_soft"])
           for d in [0.,2.,4.,8.,12.,16.]]
    fourth=[("retracted F/B empty-rotate to 0° while R/L holds", ["FB","LR",1.,float(roll),16.,0.,0.,"no_soft"])
            for roll in [60.,55.,50.,45.,40.,30.,20.,10.,0.]]
    fifth=[("F/B advance open along axle while R/L holds in 0°", ["FB","LR",1.,0.,float(d),0.,0.,"no_soft"])
           for d in [16.,12.,8.,4.,2.,0.]]
    sixth=[("F/B reclose aligned with both pairs at 0°", ["FB","LR",float(op),0.,0.,0.,0.,"hard_only"])
           for op in [1.,.75,.5,.25,0.]]
    out={"scope":__doc__,"status":"HOLD_MISSING_POSITIVE_FORCE_CUSTODY_AND_SLIDE",
         "critical_origin":"32 samples unique initial branch 29, clear external classes but every nonzero retreat still fouls unchanged parent frame. That host failure remains true.", "steps":[]}
    for dataset in [first,second,third,fourth,fifth,sixth]:
        g={"stage":dataset[0][0],"records":[]}
        for n,p in dataset:
            q=phase(*p)
            g["records"].append(q)
            failures={arm:{k:v for k,v in k0.items() if v} for arm,k0 in q["geometry_only"].items()}
            if any(failures.values()): print(n,p[3:5],json.dumps(failures),flush=True)
        print("samples",g["stage"],len(g["records"]),flush=True)
        out["steps"].append(g)
        (P/"narrow-root"/"loader-second-custody.json").write_text(json.dumps(out,indent=2)+"\n")

if __name__=="__main__": main()
