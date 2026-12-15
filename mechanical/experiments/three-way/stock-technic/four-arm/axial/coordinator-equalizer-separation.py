"""Conservative symmetric-motion separation of the lower jaw link and 6L brace."""
from __future__ import annotations

import importlib.util
import json
from math import ceil, pi, radians, sin, sqrt
from pathlib import Path

import numpy as np

here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('eq',here/'coordinator-equalizer.py')
E=importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


def mesh(obj):
    return E.C.mesh(obj["part"])*.4@obj["r"].T+obj["p"]


def bound(points,xl,xh):
    m=points[(points[:,:,0].max(axis=1)>=xl)&(points[:,:,0].min(axis=1)<=xh)]
    out=[]
    for a in m:
        poly=E.B.S.poly_clip(a,0,xl,-1)
        poly=E.B.S.poly_clip(poly,0,xh,1)
        out.extend(p[1] for p in poly)
    return min(out, default=float('inf'))


def main():
    E.B5.assets()
    lower_parts=E.rows(0.,True,False)
    initial=E.measure(0.)['beta_degrees'][1]
    maximum=25.
    a,b=radians(initial),radians(maximum)
    # Original socket +8 mm on the input axis is fixed in XY for this symmetric
    # branch. j moves 16 mm/rad. L is the genuine 32 mm pair of terminal holes.
    # q_x=j_x+sqrt(L^2-(j_y-8)^2); denominator is bounded at the small angle.
    dy_max=32.-16.*sin(a)-8.
    minimum_horizontal_link=sqrt(32.**2-dy_max**2)
    Dq=16.*sin(b)+dy_max*16./minimum_horizontal_link
    size=np.linalg.norm(E.C.mesh('32316.dat')*.4,axis=-1).max()
    # For the moving link: origin=(q+j)/2, and angular speed of link axis is
    # at most |q'-j'|/L under constant length. Rigid any-point speed bound.
    lip=(16.+Dq)/2. + size*(16.+Dq)/32.
    n=ceil((maximum-initial)/.05)
    spacing=(b-a)/n
    reserve=lip*spacing/2.+1e-7
    brace=next(mesh(obj) for obj in lower_parts if obj["label"]=="bench external 6L guide brace" and obj["p"][1]>0)
    xl,xh=brace[:,:,0].min(),brace[:,:,0].max()
    ymax=brace[:,:,1].max()
    values=[]
    for k,beta in enumerate(np.linspace(initial,maximum,n+1)):
        m=next(mesh(q) for q in E.rows(0.,open_deg=float(beta)) if q["label"]=="lower 32-mm link")
        y=bound(m,xl-reserve,xh+reserve)
        values.append((float(y-ymax-reserve),k,float(beta)))
    out={"paired_parts":["32316 lower 32 mm link","3706 lower 6L brace"],
         "scope":"Only synchronous, centred ideal geometric branch beta=beta and static brace; no elastic load, backlash, general brace shell/ring or other phases. With positive bound the separation of these two bodies holds across this branch under the stated CAD poses.",
         "pose_count":n+1,"beta_deg":[initial,maximum],"max_gap_degrees":spacing*180./pi,
         "rigid_link_speed_bound_mm_per_radian":float(lip),"interval_space_reserve_mm":float(reserve),
         "brace_native_bbox":[[float(xl),float(xh)],float(ymax)],
         "min_bound_mm":min(values)[0],"min_beta_deg_nearest_sample":min(values)[2]}
    assert out["min_bound_mm"] > 0.,out
    (here/'equalizer'/'equalizer-6L-separation.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__': main()
