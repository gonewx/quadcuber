"""Index the true stock bare 16mm housing about its own unchanged axis.

This probes narrow vertical packing without inventing geometry. A shaft phase
and a housing index are separate; no rotating shaft or final grip is approved.
Old frame bases are excluded from positive mesh-permitted case; mounting feet,
gravity reaction, and gap-to-jaws remain unsolved.
"""
import importlib.util
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location("tm",P/"coordinator-true-module-mount.py")
T=importlib.util.module_from_spec(sp)
sp.loader.exec_module(T)
L,N,Q=T.L,T.N,T.L.Q

@lru_cache(None)
def static(arm, x, index, travel):
    y=L.R.E.M.ARM_ROT[arm]
    o=y@np.array([-x,0.,0.])
    r=y@N.rX(index)
    return tuple((arm+':'+k['id'],k['part'],N.mesh(k)@r.T+o)
                 for k in N.one(travel,0.,travel==16.))

@lru_cache(None)
def moving_tray():
    return tuple((a,b,c) for a,b,c,d in L.O.fixture(48.8) if d in ('moving','short-lever'))

def main():
    L.R.BASE.assets()
    rows=[]
    # Opposed stations share the same assembly index in native local sites.
    for x in (96.,104.,112.,120.):
        for lr,fb in ((0.,0.),(90.,0.),(0.,90.),(90.,90.),(-90.,90.),(180.,90.)):
            a,b=static('R',x,lr,16.),static('F',x,fb,16.)
            few=Q.first(a,b)
            info=dict(x_origin_mm=x,LR_stator_index_deg=lr,FB_stator_index_deg=fb,
                      first_RF_block=few,four_pair_detail=None)
            # Do not promote one clear neighbour pair without testing others.
            if not few:
                p={arm:static(arm,x,lr if arm in 'LR' else fb,16.) for arm in 'LRFB'}
                res={s+t:Q.first(p[s],p[t]) for s,t in combinations('LRFB',2)}
                info["four_pair_detail"]=res
                info["lowest_stroked_pair_check"]=Q.first(static('R',x,lr,0.),static('F',x,fb,16.))
                info["per_arm_cube"]={k:L.first_cube(v) for k,v in p.items()}
                info["per_arm_moving_tray"]={k:Q.first(v,moving_tray()) for k,v in p.items()}
            print(x,lr,fb,"RF",None if few is None else few['parts'],
                  "all pair",None if info["four_pair_detail"] is None else [q for q,v in info["four_pair_detail"].items() if v],flush=True)
            rows.append(info)
    (P/'narrow-root'/'quarter-housing-screen.json').write_text(json.dumps({
        "scope":__doc__,"status":"HOLD_NO_MOTOR_MOUNT_OR_CUBE_GRIP",
        "checked_near_dock":True,"records":rows},indent=2)+'\n')

if __name__=='__main__': main()
