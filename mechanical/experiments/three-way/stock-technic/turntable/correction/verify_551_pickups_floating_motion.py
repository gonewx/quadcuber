#!/usr/bin/env python3
"""Check genuine external eye travel, updated optical sites and actual cage motion; never a spring rating."""
from pathlib import Path
import json
import numpy as np
from native_check import bounds,crossing
import build_wide_rack_full_fit as whole
import verify_rack_action_dual_views as views
from build_551_independent_free_pickups import H,layout,b
from screen_wide_reaction_bridge import candidate

def check_inward(S,N,M):
    keys=[k for k,n in S.items() if n.get('meshId') and n['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion')]
    A={k:b.mv(S[k],S) for k in keys};Z={k:bounds(a) for k,a in A.items()}
    select={
        'lower':('jaw-rack-right','positive-floating-pull-right','PICK-low-free-43093','PICK-low-open-force-eye'),
        'upper':('jaw-rack-left','positive-floating-pull-left','PICK-high-free-43093','PICK-high-open-force-eye')}
    intended=set(M)
    for side,K in select.items():
        a,b0,c,d=K
        for q in ((a,b0),(a,c),(c,d),(a,'jaw-12t'),(b0,'rack-yoke--52' if side=='lower' else 'left:rack-yoke--52')):
            intended.add(frozenset(q))
    a0=set(select['lower']+select['upper'])
    class0={k:1 if k in select['lower'] else -1 if k in select['upper'] else 0 for k in keys}
    qsign={k:1 if S[k]['parent']=='jaw-right' else -1 if S[k]['parent']=='jaw-left' else 0 for k in keys}
    cases={}
    for label,fac in [('both',{'lower':1.,'upper':1.}),('lower_only',{'lower':1.,'upper':0.}),('upper_only',{'lower':0.,'upper':1.})]:
        ds={k:np.array([0,class0[k]*fac['lower' if class0[k]>0 else 'upper'],0]) for k in keys}
        possible={}
        for i in a0:
            for j in keys:
                q=frozenset((i,j))
                if i==j or q in intended or q in possible:continue
                dx=qsign[i]-qsign[j];dy=ds[i]-ds[j]
                al,ah=Z[i];bl,bh=Z[j]
                low=np.minimum([12*dx,0,0],0)+np.minimum(.2*dy,0)
                high=np.maximum([12*dx,0,0],0)+np.maximum(.2*dy,0)
                if np.maximum(al+low-bh,bl-ah-high).max() >= -1.e-7:continue
                possible[q]=(i,j,dx,dy)
        neg={}
        for (i,j,dx,dy) in possible.values():
            t=(i,j)
            n=False
            for q in np.linspace(0,12,49) if dx else [0.]:
                for d in (0,.05,.1,.15,.2) if np.any(dy) else [0.]:
                    delta=np.array([dx*q,0,0])+dy*d
                    al,ah=Z[i];bl,bh=Z[j]
                    if np.maximum(al+delta-bh,bl-ah-delta).max()>=-1.e-7:continue
                    v=crossing(A[i]+delta,A[j])
                    if v is not None:
                        neg[i+' + '+j]={'q':float(q),'virtual_inward_mm':d,'witness_mm':v}
                        n=True
                        break
                if n:break
        cases[label]={'narrow_candidate_pairs':len(possible),'strict_new_unintended':neg}
    return cases

def main():
    H.mkdir(exist_ok=True)
    S,N,_,M=layout()
    F=check_inward(S,N,M)
    print('actual selected inward cage checks',F,flush=True)
    whole.wide.SWAP=tuple(N)
    _,_,prior=candidate()
    geo=whole.audit(S,{**prior,**M})
    P={'physicalAcceptance':False,'automaticPoweredRelease':False,'product_spring_link_mounted':False,
       'native_mixed_body_pose_samples':geo,
       'virtual_lanes_inward_0_to_p2_49x5_samples':F,
       'limit':'All left/right translation both rods Y/X chosen independently. Tooth-pair analytic certificate and the candidate spring force, recovery and real X/Z mounting are separate.'}
    (H/'551-free-end-pickup-motion-proof.json').write_text(json.dumps(P,indent=2)+'\n')
    print('full dynamic new intersections',geo['strict_nonmating_crossings'],flush=True)
    # Re-sight actual parts with two new moving force eyes and relocated stock crown pins.
    views.H=H
    views.lay=lambda:(S,N,M)
    views.main()
    x=H/'wide-rack-action-dual-views-proof.json'
    x.replace(H/'551-free-end-dual-views-proof.json')
if __name__=='__main__':main()
