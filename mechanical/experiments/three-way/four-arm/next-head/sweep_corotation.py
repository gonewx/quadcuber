"""Subdivision with exact relative-displacement guard for active head/own layer.

The rigid head roll and its cube layer use the same world axis and angle.
An assumed fixed shaft cross offset is the *only* varying quantity in the
co-rotating frame. The attached roll-bias about the same axis commutes;
that bias remains in the mesh. Translation rotates at radius hypot(dz,dy).
"""
import argparse
import json
import math
from pathlib import Path
import numpy as np
import sweep_rig as R

P=R.P
E=1e-7


def critical(variant,mat,roll,dz,dy,step):
    # Use R (other particular head+its target identical under 90° Y yaw,
    # not true for surrounding fixture interaction).
    arm="R"; axis,sgn=P.FACES[arm]
    rigid=R.arm_parts(variant,arm,0.,0.,0.,roll,0.)
    pcs=[p for p in rigid if p.role=='rotor' and p.kind==mat]
    p0=P.pose()
    cells=[p for p in P.cubies(p0) if p.i[axis]==sgn and not P.allowed_rubber(arm,mat,p,p0)]
    d=P.arm_matrix(arm)@np.array([0.,dy,dz])
    phases=[(p,c) for p in pcs for c in cells]
    for deg in np.linspace(-180.,180.,math.ceil(360./step)+1):
        # Interval in this coordinate frame captures both signs and both half-turns.
        shift=P.rotation(axis,-float(deg))@d
        yield from (bounds_at(p,c,shift,float(deg)) for p,c in phases)


def bounds_at(p,c,shift,deg):
    g=max(0.,float(R.gap(p.lo+shift,p.hi+shift,c.center-R.CUBE_HALF,c.center+R.CUBE_HALF)))
    if g>2.:
        return g,p.id,c.i,deg,None
    # AABB can be weak near an angled nose, so strengthen it with all SAT axes.
    r,w=R.strict_cube(p,c,p.tri+shift)
    return max(g,r),p.id,c.i,deg,w


def run(variant,dz,roll,dy,step):
    result={}
    actual=360./math.ceil(360./step)
    guard=2*math.hypot(dz,dy)*math.sin(math.radians(actual)/4.)
    intervals={'+90':(0.,90.),'-90':(-90.,0.),'+180':(0.,180.),'-180':(-180.,0.)}
    for mat in ('hard','rubber'):
        min_by={k:[math.inf,None,None,None,None] for k in intervals}
        first={}
        counts={k:0 for k in intervals}
        for g,id,cell,deg,w in critical(variant,mat,roll,dz,dy,actual):
            for k,(a,b) in intervals.items():
                if not a-E<=deg<=b+E:
                    continue
                if g<min_by[k][0]:
                    min_by[k]=[g,id,cell,deg,w]
                if w:
                    counts[k]+=1
                    if k not in first or abs(deg)<abs(first[k]['angle_deg']):
                        first[k]={"angle_deg":deg,"part":id,"cubie":cell,**w}
        by={}
        for k,(g,id,cell,deg,w) in min_by.items():
            by[k]={"classification":("sampled_strict_intersection" if counts[k] else
                    "continuous_relative_separation_certified" if g>guard+E else
                    "unresolved_below_sample_motion_guard"),
                   "minimum_sample_lower_bound_mm":g,"at_deg":deg,"part":id,"cubie":cell,
                   "sample_motion_guard_mm":guard,"continuous_clearance_lower_bound_mm":max(0.,g-guard),
                   "first_sampled_witness":first.get(k),"witness_sample_pairs":counts[k]}
        result[mat]=by
    return {"variant":variant,"parameters":{"dz_mm":dz,"roll_deg":roll,"dy_mm":dy},"step_deg":actual,"sides":result}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--step",type=float,default=1.)
    p.add_argument("-o","--output",type=Path)
    p.add_argument("--bridge-only",action='store_true')
    args=p.parse_args()
    if args.step<=0 or args.step>10:p.error("0 < step <= 10°")
    test=[(0.,0.,0.),(1.,2.,0.),(-1.,-2.,0.),(.8,2.,-.5)]
    if args.bridge_only:test=test[1:3]
    out={"scope":__doc__,"limits":"Rotating head vs its own intended rotating slab, not remaining layers and not other arms/frame. Only non-intentional rubber target pairs tested. Actual loaded slip, changes of axis, backlash, elastic compression and mesh/assembled tolerance not bounded by this motion model.",
         "results":[run(v,*e,args.step) for v in (('bridge',) if args.bridge_only else ('original','bridge')) for e in test]}
    m=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if args.output:args.output.write_text(m)
    else:print(m,end="")
