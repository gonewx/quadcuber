"""Digital whole-fixture collision samples at lower tray for stock trials.

Check actual head heads and native fixed cradle. Local self-assembly fits and
moving cube contacts are separate reports. Models and no-hit samples never
grant physical release. All first strict intersections retain CAD triangle IDs.
"""
import argparse,json
from pathlib import Path
import numpy as np
import two_fixture as G
import two_angle_window as Q
import two_short_locator as S

PAIRS={'x':('R','L'),'z':('F','B')}

def first_collision(a,d,fixture_0,limit=4):
    hits=[]
    for arm in 'RLFB':
        x=Q.first(d[arm],fixture_0)
        if x:hits.append(dict(scope='head-fixed-cradle',arm=arm,**x))
    for i,arm in enumerate('RLFB'):
        for arm2 in 'RLFB'[i+1:]:
            x=Q.first(d[arm],d[arm2])
            if x:hits.append(dict(scope='head-head',arms=[arm,arm2],**x))
            if len(hits)>=limit:return hits
    return hits

def search(variant,stage,poses,step=3.):
    last=max(abs(v[1]-v[0]) for v,vw in poses.values())
    n=int(np.ceil(last/step))
    static0=[(i,k,t) for i,k,t,r in S.short_fixture(G.T)]
    static={}
    for arm,(p,op) in poses.items():
        if p[0]==p[1]:
            static[arm]=Q.open_head(variant,arm,p[0]) if op==1 else [(s.id,s.part,s.tri) for s in G.head_cached(variant,arm,op,p[0])]
    for i in range(n+1):
        f=i/max(n,1)
        current={}
        d=dict(static)
        for arm,((a,b),op) in poses.items():
            q=a+(b-a)*f; current[arm]=dict(open_fraction=op,roll_deg=q)
            if arm not in d:d[arm]=[(s.id,s.part,s.tri) for s in G.head_cached(variant,arm,op,q)]
        hits=first_collision(current,d,static0)
        if hits:return dict(stage=stage,variant=variant,step_deg=last/max(n,1),sample=i+1,
                            sample_goal=n+1,native_pose=current,strict=hits)
    return dict(stage=stage,variant=variant,step_deg=last/max(n,1),sample=n+1,sample_goal=n+1,strict=[])

def stages(group):
    if group in ('turn','all'):
        for a in 'RLFB':
            for x in (90,-90,180,-180):
                yield f'layer-{a}-{x}',{u:((0.,x) if u==a else (0.,0.),0.) for u in 'RLFB'}
    if group in ('flip','all'):
        for k,mv in PAIRS.items():
            for s in (1,-1):
                yield f'whole-{k}-{s}',{
                    a: ((0.,-90.*s),0.) if a==mv[0] else (((0.,90.*s),0.) if a==mv[1] else ((0.,0.),1.)) for a in 'RLFB'}
    if group in ('return','all'):
        for a in 'RLFB':
            for x in (90,-90,180,-180):
                yield f'empty-return-{a}-{x}',{u:((x,0.) if u==a else (0.,0.),1. if u==a else 0.) for u in 'RLFB'}

if __name__=='__main__':
    s=argparse.ArgumentParser(description=__doc__)
    s.add_argument('--variant',default='B3-short-cage')
    s.add_argument('--group',default='all',choices=['all','turn','flip','return'])
    s.add_argument('--step',default=3.,type=float)
    s.add_argument('--limit',type=int)
    s.add_argument('-o','--output',required=True,type=Path)
    v=s.parse_args()
    r=[]
    for p in stages(v.group):
        if v.limit is not None and len(r)>=v.limit:break
        x=search(v.variant,*p,v.step)
        r.append(x)
        v.output.write_text(json.dumps(r,indent=2)+'\n')
        print(x['stage'],x['sample'],x['sample_goal'],[(s['scope'],s['parts']) for s in x['strict']][:1],flush=True)
