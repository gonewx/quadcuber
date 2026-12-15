#!/usr/bin/env python3
"""Stock witness gauge for the manufacturer 32×8 pattern. No servo meshing, no mounting claim."""
import csv,json
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
from native_check import crossing,gap,bounds
from build_geekservo_slot_study import DOC,b,QX,round_Z,H
import build_stock_rack_datum as raw
d=b.d

def gauge():
    raw.fixture()
    zy=[0,2**-.5,2**-.5,0]
    S={'frame':dict(id='frame',parent=None,position=[0,0,0],quaternion=d.I)}
    fits=set()
    def put(k,p,v,q):
        S[k]=dict(id=k,parent='frame',partId=str(p),meshId=str(p)+'.dat',position=list(v),quaternion=q,includeInBom=True,color=72)
    # Native common row at Y60 outside the largest 16mm vertical envelope.
    put('ear-probe-bridge',32316,(-4,60,-89.6),QX)
    for x in (-20,12):
        ku=f'ear-upright-{x}';pi=f'ear-unpowered-gauge-tie-{x}'
        put(ku,32316,(x,52,-97.6),zy)
        put(pi,2780,(x,60,-93.6),round_Z)
        fits|={frozenset((pi,ku)),frozenset((pi,'ear-probe-bridge'))}
    Q={k:b.mv(v,S) for k,v in S.items() if 'partId' in v}
    unexpected={};native_fits={}
    for k,j in combinations(Q,2):
        if gap(Q[k],Q[j])>=-1e-7:continue
        w=crossing(Q[k],Q[j])
        if w is not None:(native_fits if frozenset((k,j)) in fits else unexpected)[f'{k} + {j}']=w
    # Use four sacrificial short witness casts purely digitally; if the physical rack fails
    # to take an OEM unforced datum, it is rejected without stretching the gear housing.
    holes={}
    for i,(x,y) in enumerate(DOC['ears_front_view_XY_mm']):
        probe={**S['ear-unpowered-gauge-tie--20'],'position':[x,y,-97.6]}
        W=b.mv(probe,S)
        body=f'ear-upright-{x}'
        assert crossing(W,Q[body]) is not None
        holes[f'{i+1}']=dict(draw_front_hole_xy_mm=[x,y],native_coaxial_probe_witness_mm=crossing(W,Q[body]))
    hard_candidates={}
    for pn in (2780,3673,32062,43093):
        pts=b.ac.tris(str(pn)+'.dat')@b.ac.c.a.CV
        # Parts' stock peg/axle engagement direction is native X.
        maxr=float(np.linalg.norm(pts.reshape(-1,3)[:,1:],axis=1).max())
        hard_candidates[pn]=dict(max_native_outer_radius_mm=maxr,drawing_nominal_ear_radius_mm=2.4,
           rigid_full_pin_clear_through_nominal_circle=maxr<2.4-1.e-7,nominal_touch_without_reserve=abs(maxr-2.4)<=1.e-7,over_nominal_radial_mm=max(0.,round(maxr-2.4,7)))
    out={'scope':'Stock beam ear-pattern gauge; all friction-pin witnesses are within real LEGO gauge bores. Actual molded servo is NOT included.',
       'physicalAcceptance':False,'servo_case_mounted':False,'gauge_pose_outer_native_case_not_verified':True,
       'drawing':DOC,'native_gauge_pins':native_fits,'strict_nonmating_gauge_contacts':unexpected,
       'four_distinct_stock_coax_witnesses':holes,'rigid_pin_reject_reference':hard_candidates,
       'caveat':'Diameter from drawing gives neither a tolerance nor a snap flange shape. This is not a claim that any 4.8-class pin may be forced in; pin resiliency, ear flex, friction and actual retention are deliberately unqualified.'}
    return S,out

def main():
    S,out=gauge();H.mkdir(exist_ok=True)
    b.b.write_mpd(list(S.values()),[],b.ac.RAW,H/'geekservo-ear-pattern-gauge.mpd',{})
    with (H/'geekservo-ear-pattern-gauge-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['stock_part','count']);w.writerows(sorted(Counter(k['partId'] for k in S.values() if k.get('partId')).items()))
    (H/'geekservo-ear-pattern-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print('fixture hole count',len(out['four_distinct_stock_coax_witnesses']),'mates',len(out['native_gauge_pins']),'unexpected',out['strict_nonmating_gauge_contacts'],'rigid-pins',out['rigid_pin_reject_reference'],flush=True)
if __name__=='__main__':main()
