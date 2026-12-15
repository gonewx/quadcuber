"""Search nominally compatible F/B park arm angle while R/L is horizontal.

A candidate/sample is not an interval or a physical hold. We separately
check stationary fixture/heads and continuous vertical insert of a cube kept
axis-aligned. Missing angles and force closure remain unproved.
"""
import argparse,json
from pathlib import Path
import numpy as np
import two_infeed as I
import two_fixture as G
import two_stock as A

def row(inter,pid,pn,mid,mn):
    w,i,j=inter
    return {'parts':[pid,mid],'ldraw':[pn,mn],'point_native_mm':w.tolist(),'triangles':[i,j]}

def first(a,b):
    bb=[(id,n,p,*G.bounds(p)) for id,n,p in b]
    lo=np.array([t[3] for t in bb]);hi=np.array([t[4] for t in bb])
    for id,n,p in a:
        l,h=G.bounds(p)
        mask=np.flatnonzero(np.all(lo<h,axis=1)&np.all(l<hi,axis=1))
        for j in mask:
            jd,jn,q,_,_=bb[j];got=A.tree.mesh_cross(p,q)
            if got is not None:
                return row(got,id,n,jd,jn)
    return None

def open_head(var,arm,ag):
    return [(p.id,p.part,p.tri) for p in G.head_cached(var,arm,1.,ag)]

def pose(var,fb,rl):
    arms={a:open_head(var,a,fb if a in 'FB' else rl) for a in 'RLFB'}
    cradle=[(id,n,t) for id,n,t,kind in G.fixture(0.)]
    coll={}
    for a in 'RLFB':
        q=first(arms[a],cradle)
        if q:coll[a]=q
    head_hard=[]
    if not coll:
        for a in 'RL':
            for b in 'FB':
                x=first(arms[a],arms[b])
                if x:head_hard.append(x)
    vert=I.check(var,fb,rl,[(0.,-78.,0.),(0.,0.,0.)])
    return {"FB_native_deg":fb,"RL_native_deg":rl,"fixture":coll,
            "inter_head":head_hard,"vertical_translation":vert,
            "candidate_without_strict_hit":not(coll or head_hard or vert['witnesses'])}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--variant',default='B-dogbone')
    p.add_argument('--angles',default='34,38,42,46,50,54,58,62,66,70,74,78,82')
    p.add_argument('--RL',type=float,default=90.)
    p.add_argument('-o','--output',type=Path)
    args=p.parse_args()
    rows=[]
    for s in args.angles.split(','):
        a=float(s)
        res=pose(args.variant,a,args.RL)
        rows.append(res)
        print(a,'fixtures:',list(res['fixture']),'head cross',len(res['inter_head']),
              'insert hits:',len(res['vertical_translation']['witnesses']),
              'still-candidate',res['candidate_without_strict_hit'],flush=True)
    doc={'scope':__doc__,'variant':args.variant,'setups':rows}
    data=json.dumps(doc,ensure_ascii=False,indent=2)
    if args.output:args.output.write_text(data+'\n')
    else:print(data)
