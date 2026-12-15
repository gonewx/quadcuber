"""Pure-stock two-plane 41677 root alternative with W±12 collar profile."""
from __future__ import annotations
import importlib.util
import json
from itertools import combinations
from pathlib import Path
import sys

import numpy as np

P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location("a",P/"coordinator-equalizer-audit.py")
A=importlib.util.module_from_spec(s)
s.loader.exec_module(A)
E=A.M; BASE=E.B5
import b51_head as R

REMOVE=('root-ear-', 'root-spacer-24-', 'root-spacer-32-')
VARIANT="B51-W12-twin-straight"

def replacements():
    for n,sw in [('P',1),('N',-1)]:
        yield (f'new-rear-straight-root-{n}','41677.dat',np.array([8.,0.,10.*sw]),E.B.RAIL,4,'stock-thin-root')
        yield (f'new-front-straight-root-{n}','41677.dat',np.array([16.,0.,6.*sw]),E.B.RAIL,4,'stock-thin-root')
        yield (f'new-front-end-w12-{n}','32123a.dat',np.array([24.,0.,10.*sw]),E.B.I,71,'axle-clutch-collar-no-positive-loss-proof')

def parts(arm='L',opening=0.,roll=0.,fixed=True):
    arm=str(arm).upper()
    out=[q.copy() for q in R.parts(arm,opening,roll,include_fixed=fixed)
         if not any(x in q['id'] for x in REMOVE)]
    yaw=E.M.ARM_ROT[arm]
    rr=E.M.rot_x(roll)
    b=E.M.jaw_beta(BASE.stroke(opening))
    for sy,side in ((1,'lower'),(-1,'upper')):
        trans=E.M.rot_z(sy*b)@np.diag([1.,sy,sy])
        centre=np.array([-64.,32.*sy,0.])
        for name,part,loc,rot,color,role in replacements():
            r=yaw@rr@trans@rot
            p=yaw@rr@(centre+trans@loc)
            out.append(dict(id=f'{arm}-{VARIANT}-{side}-{name}',part_id=part,rotation=r,origin_mm=p,
                            triangles_mm=E.C.mesh(part)*.4@r.T+p,group="stock-front",
                            arm=arm,material="hard",role=role,color=color,rotating=True))
    return out

def witness(q,b):
    if not A.bbox_hit(q['triangles_mm'],b['triangles_mm']):return None
    z=A.S.mesh_cross(q['triangles_mm'],b['triangles_mm'])
    if z is None: return None
    return {"ids":[q["id"],b["id"]],"parts":[q["part_id"],b["part_id"]],"witness_mm":z[0].tolist()}

def main():
    BASE.assets()
    # Compare all newly changed instances to legacy plus their own assembly at
    # three opening positions. Raw joint contacts are listed, not hidden.
    own=[]
    for f in (0.,.5,1.):
        x=parts(opening=f)
        hits=[]
        for p,q in combinations(x,2):
            if not any(VARIANT in r["id"] for r in (p,q)): continue
            w=witness(p,q)
            if w is not None:hits.append(w)
        own.append({"opening_fraction":f,"hits":hits})
        print("own",f,len(hits),flush=True)
    adj=[]
    # Compare fixed vertical F to rotating R in the spot checks which caught
    # original external lateral collars. A zero is not a continuous proof.
    fhead=parts('F',fixed=False)
    for ang in (-90.,-45.,-40.,0.,40.,45.,90.):
        hits=[]
        for p in parts('R',roll=ang,fixed=False):
            for q in fhead:
                if not any(VARIANT in r["id"] for r in (p,q)): continue
                w=witness(p,q)
                if w is not None:hits.append(w)
        adj.append({"roll_R_deg":ang,"hits":hits})
        print("adj",ang,len(hits),flush=True)
    target=P/'narrow-root';target.mkdir(exist_ok=True)
    for lbl,f,a in [('closed',0.,0.),('open',1.,0.),('roll40',0.,40.)]:
        x=parts(opening=f,roll=a)
        E.mpd([dict(part=q['part_id'],p=q['origin_mm'],r=q['rotation'],color=q['color'],label=q['id']) for q in x],target/f'root-{lbl}.mpd')
    out={"status":"HOLD_AXIAL_RETENTION_AND_FORCE",
         "physical_change":"Replace bend 32056 with two stock thin 41677 in planes W±10 (U8/16) and W±6 (U16/24); remove internal non-mating half bush rows formerly at U16/24; flush 3L W-axis at U24 ends still ±12 with half bushes at ±10.",
         "load_not_approved":"Two overlapping 41677 parts reset second support through U16; must prove torque/anti-pivot in closed fixture, and sleeve detachment along W. No assertion that LEGO clutch plus two half bushes survives power, reversal, fault, or installation.",
         "own_fit_raw":own,"adj_samples_about_known_colliding_pose":adj}
    (target/'narrow-root-result.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
