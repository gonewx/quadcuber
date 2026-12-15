"""Ordered RK front-sleeve assembly probe, all parts still unpowered.

This is assembly access at rear parked station (not extra stroke, no
manual reach validation). The 15L rear bridge must be installed
before rethreading the long guides; its hardware removal order is open.
"""
from pathlib import Path
import argparse,numpy as np
import s1_g24_rk_model as RK
import s1_g24_r2_frontsplit as F
import s1_g24_r2 as G
from s1_3749_32054_isolation import nearby,local
from bare_s1_full import save_atomic,worldmap

def order(side):
    sg=-1. if side=='N' else 1.
    return ((f'positive-99008-sleeve-{side}',[24.,0.,0.]),
            (f'inner-keyed-U36-stop-{side}',[-16.,0.,0.]),
            (f'forward-key-support-{side}',[16.,0.,0.]),
            (f'side-second-hole-2780-{side}',[0.,0.,16.*sg]))

def stage(arm,side,env,nodes):
    fixed=env[:]
    allst=[]
    for suffix,travel in order(side):
        K=next(q for q in nodes if q[0].endswith(suffix))
        d=max(abs(t) for t in travel)
        steps=[]
        for m in np.linspace(1.,0.,int(np.ceil(d/2.))+1):
            B=(K[0],K[1],K[2]+m*np.array(travel))
            r=nearby([B],fixed)
            cat=[u for u in r if not F.typed(*u['parts'])]
            step=dict(initial_exterior_offset_UVW_mm=(m*np.array(travel)).tolist(),strict=cat)
            steps.append(step)
            if cat:break
        res=dict(part=K[0],part_id=K[1],frames=steps,all_frames_reached_no_unplanned=not(steps[-1]['strict']))
        allst.append(res)
        if not res['all_frames_reached_no_unplanned']:break
        fixed.append(K)
    return allst,fixed

def run(out,base):
    F.setup(base)
    e=dict(scope=__doc__,release=False,latest_reference=G.REF,frames={})
    for arm in 'RLFB':
        body,cadd=RK.model(arm,0.,0.,'inner-splice',False)
        fixed=[v for v in body+cadd if 'FR1-' not in v[0]];nodes=[v for v in cadd if 'FR1-' in v[0]]
        fixed+=local(G.C,[x for x in G.RAW if not x[0].startswith(tuple(a+'-' for a in 'RLFB'))]+G.TRAY,arm)
        O,T=worldmap(G.C,arm)
        for a in 'RLFB':
            if a==arm:continue
            o,t=worldmap(G.C,a);b,c=RK.model(a,16.,0.,'inner-splice',True)
            fixed.extend((i,n,(x@t.T+o-O)@T) for i,n,x in b+c)
        r={}
        for side in 'NP':
            t,fixed=stage(arm,side,fixed,nodes);r[side]=t
            print(arm,side,[(s['part'],s['all_frames_reached_no_unplanned'],[
                q['parts'] for q in s['frames'][-1]['strict']][:5]) for s in t],flush=True)
        e['frames'][arm]=r;save_atomic(out,e)
    return e

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('-o','--output',type=Path,default=G.H/'s1-g24-rk-front-assembly-probe.json')
    a=p.parse_args();run(a.output,a.base)

