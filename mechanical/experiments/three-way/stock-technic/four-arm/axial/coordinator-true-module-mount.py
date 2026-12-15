"""Native 16mm bare keyed module placement against preserved R stator/bench.

This tests a necessary geometric mounting condition, not a replacement for
the old arm or a holder. The original moving head is removed from the
comparison, but original fixed material is deliberately left untouched.
"""
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("l",P/"coordinator-loader-sequence.py")
L=importlib.util.module_from_spec(s)
s.loader.exec_module(L)
STOCK=(L.R.E.STOCK/'nose16' if (L.R.E.STOCK/'nose16'/'nose24.py').is_file() else L.R.E.STOCK/'nose24')
sys.path.insert(0,str(STOCK))
import nose24 as N

Y_180=np.diag([-1.,1.,-1.])

def stage(s):
    LR=L.native_parts('R',1.,0.)
    return [(q['id'],q['part_id'],q['triangles_mm']) for q in LR if not q['rotating']]

def outland(p,x):
    return (p['id'],p['part'],N.mesh(p)@Y_180.T+[x,0.,0.])

def main():
    L.R.BASE.assets()
    old_stator=stage(0)
    common=L.R.E.C.retained_base()
    base=tuple((f"old common base {i+1}",x.name,L.R.E.C.world(x)) for i,x in enumerate(common))
    neighbor=L.sideways_frame()
    stages=[]
    for x0 in (88.,96.,104.):
        for pos,roll,lock in ((0.,0.,False),(8.,45.,False),(16.,0.,True),(16.,45.,True),(16.,90.,True)):
            pp=[outland(p,x0) for p in N.one(pos,roll,lock)]
            row={"world_x_mm_for_U0":x0,"slide_mm":pos,"key_roll_deg":roll,"two_dock_pins_modeled":lock,
                 "native_part_count":len(pp),"to_retained_R_stator":L.Q.first(pp,old_stator),
                 "to_old_fixed_common_base":L.Q.first(pp,base),
                 "to_adjacent_holding_or_frame":L.Q.first(pp,neighbor),"to_tray_or_surround":L.Q.first(pp,L.tray()),
                 "to_standard_cube_sharp_cad":L.first_cube(pp)}
            print(json.dumps(row),flush=True)
            stages.append(row)
    doc={"status":"HOLD_MOUNT_AND_GRIPPING_NOSE_ABSENT",
         "scope":__doc__,"axis_map":"Local centre U to native world -X, Y unchanged, W flips. World X96 gives original R output ring X104 at local keyed block U-8. X88 and X104 are only alternative axial station references, not same coupler length.",
         "raw_checks":stages}
    (P/"narrow-root"/"true-nose16-mount-screen.json").write_text(json.dumps(doc,indent=2)+"\n")

if __name__=='__main__': main()
