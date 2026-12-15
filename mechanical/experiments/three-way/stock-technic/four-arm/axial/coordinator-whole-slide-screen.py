"""Test 16 mm whole-module slide envelope against the old common base.

This is not a designed track; physically the old base module pins would be
removed/replaced by a real carriage. The check records precisely which old
external host pairs interfere, rather than claiming unchanged base works.
"""
import importlib.util
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("sec",P/"coordinator-second-custody.py")
Q=importlib.util.module_from_spec(s)
s.loader.exec_module(Q)
L=Q.L

def main():
    L.R.BASE.assets()
    B=L.R.E.C
    base=tuple((f'retained-common-base-{i:03}:{p.note}',p.name,B.world(p)) for i,p in enumerate(B.retained_base(),1))
    out=[]
    for arm,other,s_frac,s_roll in [('R','FB',L.HOLD,60.),('F','LR',0.,0.)]:
        direction=L.R.E.M.ARM_ROT[arm]@np.array([-1.,0.,0.])
        side_frame=Q.support(other,s_frac,s_roll)
        for roll,d in [(60.,0.),(60.,2.),(60.,8.),(60.,16.),(45.,16.),(0.,16.)]:
            x=L.native_parts(arm,1.,roll)
            moving=tuple(L.native(p,d*direction) for p in x)
            q={"arm":arm,"roll_deg":roll,"retreat_mm":d,
               "cube":L.first_cube(moving),"perpendicular_head_or_frame":L.Q.first(moving,side_frame),
               "old_common_base":L.Q.first(moving,base),"48_8_lower_tray":L.Q.first(moving,L.tray())}
            print(json.dumps(q),flush=True)
            out.append(q)
    y={"status":"HOLD_UNBUILT_WHOLE_MODULE_TRACK_AND_LOCK","scope":__doc__,"cases":out}
    (P/'narrow-root'/'whole-module-slide-screen.json').write_text(json.dumps(y,indent=2)+'\n')
if __name__=='__main__':main()
