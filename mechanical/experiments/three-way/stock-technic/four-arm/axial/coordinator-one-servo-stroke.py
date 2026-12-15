"""Geometry-only stroke budget for a stock crank, slider, and serial jaw stage."""
import json
from math import cos, isfinite, radians, sin, sqrt
from pathlib import Path


def stage(r,h,length,lo,hi,approach,squeeze):
    if not all(isinstance(x,(float,int)) and not isinstance(x,bool) and isfinite(x)
               for x in [r,h,length,lo,hi,approach,squeeze]):
        raise ValueError('All dimensions and angular commands must be finite.')
    if not 0<lo<hi<180 or min(r,length)<=0 or min(approach,squeeze)<0:
        raise ValueError('Invalid actuation sector or dimension for this unpowered screen.')
    a,b=radians(lo),radians(hi)
    low_sine=min(sin(a),sin(b))
    high_sine=1. if lo<=90<=hi else max(sin(a),sin(b))
    y=max(abs(h+r*low_sine),abs(h+r*high_sine))
    if y>=length:
        raise ValueError('Rigid forward-connecting branch may be unreachable.')
    side=y/sqrt(length**2-y*y)
    slope=r*(low_sine-side*max(abs(cos(a)),abs(cos(b))))
    def q(t):
        return r*cos(t)+sqrt(length**2-(h+r*sin(t))**2)
    delta=q(a)-q(b)
    remaining=delta-approach-squeeze
    return dict(
        geometry_gate=('CHECK_NONMONOTONE_BEFORE_USE' if slope<=0 else
                       'INSUFFICIENT_STROKE' if remaining<0 else 'GEOMETRY_ONLY_HOLD'),
        r_mm=r, offset_mm=h, link_length_mm=length, command_deg=[lo,hi],
        approach_stage_mm=approach, squeeze_stage_mm=squeeze,
        raw_distance_mm=delta, nominal_unallocated_mm=remaining,
        certified_abs_slope_lower_mm_per_rad=max(0.,slope),
        ideal_side_force_over_output_force_upper=side,
        status='HOLD_UNCOMMISSIONED',
        exclusions=['No actuator current, clutch/lock, mechanical end-stop reserve, backlash or spring force included.',
                    'A positive nominal remainder is not proof that the two stages occur in sequence.'])
def run():
    here=Path(__file__).resolve().parent
    b=[stage(16.,-8.,48.,45.,135.,24.,3.811081126882854),
       stage(16.,-8.,48.,30.,150.,24.,3.811081126882854),
       stage(24.,-16.,48.,50.,130.,24.,3.811081126882854)]
    (here/'coordinator-one-servo-stroke.json').write_text(json.dumps(b,indent=2)+'\n')
    for a in b: print(a['r_mm'],a['command_deg'],a['raw_distance_mm'],a['nominal_unallocated_mm'],a['geometry_gate'])
if __name__=='__main__': run()
