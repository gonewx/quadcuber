#!/usr/bin/env python3
"""Negative-first optional 8.8 reaction bridge with real bore, rake, and dynamic witnesses."""
from pathlib import Path
from collections import Counter
import csv,json
import numpy as np
from native_check import crossing,bounds
import build_wide_rack_full_fit as f
from screen_wide_reaction_bridge import candidate, b, H

def main():
    S,N,M=candidate()
    f.wide.SWAP=tuple(set(f.wide.SWAP)|set(N))
    for sign in (-1,1):
        tag='left:' if sign<0 else ''
        for z in (-68,-36):
            k=tag+f'guide-8L-{z}'
            for eye in (tag+f'guide-eye-moving-{z}',tag+f'guide-anchor-35-{z}',tag+f'guide-anchor-83-{z}'):
                M[frozenset((k,eye))]=1
            M[frozenset((k,f'open-stop-additional-{"left" if sign<0 else "right"}-{z}'))]=1
    radial={}
    for sign in (-1,1):
        upper=f'reaction-outer-drive-cross-axle-{sign}'
        check=[(upper,f'reaction-bound-6536-{sign}'),(upper,f'reaction-outer-top-link-{sign}'),
               (upper,f'reaction-upright-{sign}--68')]
        lower='left:' if sign<0 else ''
        check.extend((lower+f'guide-8L-{z}',f'reaction-upright-{sign}-{z}') for z in (-36,-68))
        for ax,body in check:
            A=b.mv(S[ax],S);B=b.mv(S[body],S)
            axis0,axis1=map(lambda q:round(float(q[0]),4),bounds(A))
            body0,body1=map(lambda q:round(float(q[0]),4),bounds(B))
            ray=[]
            for u in (np.array([0,.6,0]),np.array([0,-.6,0]),np.array([0,0,.6]),np.array([0,0,-.6])):
                v=crossing(A+u,B)
                ray.append(v)
            radial[ax+' + '+body]=dict(axial_insertion_mm=round(min(axis1,body1)-max(axis0,body0),4),four_radial_overtravel_0p6_mm=ray,rotation_native_mating=bool(not crossing(A,B)))
    print('radial contact diagnostics',[(k,v['axial_insertion_mm'],[t is not None for t in v['four_radial_overtravel_0p6_mm']]) for k,v in radial.items()],flush=True)
    p=f.audit(S,M)
    p.update(radial_bore_interface=radial,physicalAcceptance=False,servo_case_mounted=False)
    # Do not overwrite the archived 448-piece independent fit.
    H.mkdir(exist_ok=True)
    todo=set(S);N0=[]
    def take(k):
        if k not in todo:return
        if S[k]['parent']:take(S[k]['parent'])
        N0.append(S[k]);todo.remove(k)
    for k in sorted(todo):take(k)
    c=Counter((n['partId'],n['color']) for n in N0 if n.get('meshId'))
    p.update(native_instances=sum(c.values()),automaticPoweredRelease=False)
    b.b.write_mpd(N0,b.b.joints(),b.ac.RAW,H/'turntable-wide-reaction-candidate.mpd',{})
    with (H/'turntable-wide-reaction-bom.csv').open('w') as q:
        writer=csv.writer(q);writer.writerow(['stock_part','ldraw_color','count']);writer.writerows([*k,v] for k,v in sorted(c.items()))
    (H/'wide-reaction-bridge-dynamics.json').write_text(json.dumps(p,indent=2)+'\n')
    print('strict unexpectedly crossing',p['strict_nonmating_crossings'],flush=True)
if __name__=='__main__':main()
