"""Sweep the genuine four bare modules at fixed +90° housing index in X104 mount plan."""
import argparse
import importlib.util
from functools import lru_cache
from itertools import combinations,product
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('q',P/'coordinator-quarter-housing-screen.py')
Q=importlib.util.module_from_spec(sp)
sp.loader.exec_module(Q)
H,N,A=Q.H,Q.N,Q.Q
X,INDEX=104.,90.
POSES=list(product((0.,8.,16.),(-90.,0.,90.)))

@lru_cache(None)
def local(s,phi):
    return tuple((q['id'],np.array(q['xyz_mm']),np.array(q['rot']),N.mesh(q),q['part']) for q in N.one(s,phi,s==16.))

def static_ids():
    a={p[0]:p for p in local(*POSES[0])}
    keep=set(a)
    for q in POSES[1:]:
        b={p[0]:p for p in local(*q)}
        keep={k for k in keep if k in b and np.allclose(a[k][1],b[k][1]) and np.allclose(a[k][2],b[k][2])}
    return frozenset(keep)

@lru_cache(None)
def world(arm,s,phi):
    y=H.M.ARM_ROT[arm]
    o=y@np.array([-X,0.,0.])
    r=y@N.rX(INDEX)
    return tuple((arm+':'+name,part,mesh@r.T+o) for name,p,v,mesh,part in local(s,phi))

def main():
    global X
    pa=argparse.ArgumentParser(description=__doc__)
    pa.add_argument("--origin-mm",type=float,default=X)
    args=pa.parse_args()
    X=args.origin_mm
    constrained=static_ids()
    def state(arm,s,phi,keep_static):
        return tuple((n,p,t) for n,p,t in world(arm,s,phi) if (n.split(':',1)[1] in constrained)==keep_static)
    data=[]
    for a,b in combinations('LRFB',2):
        shell= A.first(state(a,0.,0.,True),state(b,0.,0.,True))
        proof={"pair":a+b,"fixed_fixed_hit":shell,"pose_pairs_checked":0,"dynamic_pair_witnesses":[]}
        if not shell:
            for x,y in product(POSES,POSES):
                m=state(a,*x,False)
                n=state(b,*y,False)
                h=A.first(m,world(b,*y)) or A.first(state(a,*x,True),n)
                proof['pose_pairs_checked']+=1
                if h is not None:
                    proof["dynamic_pair_witnesses"].append({"pose_"+a:list(x),"pose_"+b:list(y),"strict":h})
        print(a+b,proof["pose_pairs_checked"],len(proof["dynamic_pair_witnesses"]),flush=True)
        data.append(proof)
    world_checks=[]
    tray=Q.moving_tray()
    for a in 'LRFB':
        for s,p in POSES:
            q=world(a,s,p)
            world_checks.append(dict(arm=a,travel_mm=s,phi_deg=p,
                 cube=H.first_cube(q),only_moving_tray_and_lever=A.first(q,tray)))
    out={"status":"HOLD_FOOTING_SHAFT_ADAPTER_CLAMP_FORCE_ABSENT",
         "method":"Static shell all six combinations, plus exact triangles of the moving stock rows against partner shell and moving hardware at independent paired samples.",
         "source_geometry":H.source_geometry(),
         "scope":"Four bare modules, no new mounting brackets, no actual jaw attachment and no motor. 48.8 tray moving components and lever only, not historical common-base or side walls. No continuous guarantee.",
         "fixed_housing_index_deg":INDEX,"radial_origin_mm":X,"native_locally_fixed_part_count":len(constrained),
         "pair_results":data,"world_checks":world_checks}
    (H.output_dir()/f'vertical-housing-motion-X{X:g}.json').write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__': main()
