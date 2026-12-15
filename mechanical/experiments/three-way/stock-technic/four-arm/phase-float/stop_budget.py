"""Native shutter edge and genuine geometry travel for the staged coupon."""
import itertools,math,json
from pathlib import Path
import numpy as np
import floating as F
H=Path(__file__).resolve().parent
def collide(k,x,y,sh):
    rr=F.rows(x,y,True,F.POST,True,True)
    p={z['id']:z for z in rr};p[k]['xyz_mm'][0]=sh
    t=F.mesh_cross(F.A.world(p['selector-original-3705']),F.A.world(p[k]))
    return None if t is None else t[0].round(7).tolist()
def bounds(k,x,y):
    a,b=0.,8.
    assert collide(k,x,y,a) and collide(k,x,y,b) is None
    for _ in range(20):
        m=(a+b)/2
        if collide(k,x,y,m) is None:b=m
        else:a=m
    return {'shape':k,'X':x,'Y':y,'last_cut_shoulder_X_mm':a,'first_clear_sample_X_mm':b,
            'last_cut_xyz_mm':collide(k,x,y,a)}
def run():
    e=[bounds(k,x,y) for k in ('C-hard-shoulder-staged','J-hard-shoulder-staged')
          for x,y in itertools.product((-.2,0,.2),repeat=2)]
    r=max(x['first_clear_sample_X_mm'] for x in e)
    ideal_aux_slot_R32_reserves=(.41897813619080804,1.4218203597120214)
    o=dict(real_stock_at_B5p5=e,minimum_open_position_tested_at_worst_grid_point_mm=r,
      chosen_positive_shoulder_throw_mm=8.,physical_guard_force_and_transmission_efficiency=None,
      ideal_aux_reserve_mm=ideal_aux_slot_R32_reserves,
      one_8mm_shoulder_required_amplification_lower_bound=[8/s for s in ideal_aux_slot_R32_reserves],
      two_sequential_8mm_shoulders_required_amplification_lower_bound=[16/s for s in ideal_aux_slot_R32_reserves],
      warning='Only IF the limiting auxiliary reserve also pays these shoulders. No driven geometry yet. Pre-latching one guard at a true position is a different design, not a completed solution.')
    (H/'shoulder-stroke.json').write_text(json.dumps(o,indent=2)+'\n')
    print(r,flush=True)
if __name__=='__main__':run()
