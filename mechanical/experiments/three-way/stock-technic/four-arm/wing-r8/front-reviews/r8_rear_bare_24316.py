"""Reverse stop independent of rejected 41677 nose: retain original 32123a."""
from pathlib import Path
from itertools import product
import argparse,json, numpy as np
import r8_front_41677 as V
import r8_rear_24316 as Q
D=Path(__file__).resolve().parent

def make(F,s,phi,shift=0.):
    old,feet=F.basepose(s,phi)
    return [Q.replacement(x,phi,shift=shift) for x in old], feet

def check(F,s,phi,shift=0.):
    merged,feet=make(F,s,phi,shift)
    rails=[F.points(q) for q in merged if q['id'].startswith('twin-rail-')]
    stat=[F.points(a) for a in merged if not a['id'].startswith('twin-rail-')]
    strict=[]
    for q in rails:
        side=q[0][-1]
        names={'twin-root-41677-'+side,'twin-rigid-spacer-'+side,'twin-output-32523','twin-collar-'+side+'-30'}
        for b in stat:
            if b[0] in names:continue
            a=F.H.first([q],[b])
            if a:strict.append(a);break
    return dict(s=s,phi_deg=phi,shift_U_mm=shift,unmatched_hard=strict)

def geometry(F,s):
    rows,_=make(F,s,0.)
    m=V.by_id(rows)
    out=[]
    for side in 'PN':
        e=F.points(m['twin-rail-'+side])[2]
        old=F.points(m['twin-collar-'+side+'-30'])[2]
        rez=F.points(m['twin-output-32523'])[2]
        ann=Q.section(e,old,48.+s)
        trans=Q.section(old,rez,44.+s)
        # Fore shoulder transmits reverse load to ring, then ring compresses
        # against stock known thrust face. Front escape direction is free.
        out.append(dict(side=side,s=s,positive_rear_facing_molded_head_to_32123a=ann,
                        axial_32123a_to_32523_compression_face=trans,
                        stock_24316_axle_interval=Q.ax_ext(e),mechanical_direction='blocks -U through bearing faces',
                        axial_forward_plusU_pullout_retainer=False))
    return out

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    a.add_argument('--out',type=Path,default=D/'R8-bare-24316-rear-stop.json')
    p=a.parse_args()
    F=V.Fit(p.baseline,p.stock_sources)
    result=dict(status='HOLD_UNLOADED_24316_WITH_ORIGINAL_HALF_BUSHES',frozen_arm_revision=V.S.COMMIT,
         does_not_use_failed_41677_front=True,forward_escape_requires_additional_capture=True,
         independent_other_gates=['No installed cube contact','No true dynamic slip or force proof','No whole-body/single-wing fixture qualification'],
         at_actual_three_s=[geometry(F,s) for s in (0.,8.,16.)],
         actual_fit_trials=[])
    V.guardar(p.out,result)
    for s in (0.,8.,16.):
        # Two identical OEM shaft ends installed together. No fake supports.
        group=[check(F,s,phi) for phi in range(-180,181,10)]
        print('3L head original 32123a',s,len([x for x in group if x['unmatched_hard']]),'/',len(group),flush=True)
        result['actual_fit_trials'].extend(group);V.guardar(p.out,result)
    b,n=make(F,16.,0.)
    F.H.mpd(b,p.out.with_suffix('.mpd'))
