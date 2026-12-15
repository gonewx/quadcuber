"""Signed zero/empty motion of newly mounted stock S1-G24 R2.

Same R2 architecture on all neighbors, genuine feet/48.8 tray. Motion
is manual modeled with no cube. Geometry sampler, not automatic release.
No rule authorizes advancing after a strict interference witness.
"""
import argparse,json
import numpy as np
import s1_g24_r2 as G
from bare_s1_full import classify, save_atomic,worldmap

from s1_3749_32054_isolation import strict,p32054,local
VARIANT='inner-splice'
EPS=1e-7
STAGE_ANGLES=(90.,-90.,180.,-180.)

def kind(i,arm):
    if not i.startswith(arm+'-G24-'):return classify(i,arm)
    n=i[6:]
    if n.startswith('new-lower-thrust-face-half-ring'):return 'spin-slide'
    if n.startswith(('thin-11478','upper-7L-','wide-lower-','inner-vertical-','3749-','upper-round-','outer-vertical-','upper-6536-','upper-6558-')):
        return 'slide'
    return 'fixed'

def pose(geoms,styles,arm,s,p,rem):
    rx=G.rotate_x(p)
    W=[]
    for j,(i,n,T) in enumerate(geoms):
        which=styles[j]
        x=(s-16.) if which.endswith('slide') else 0.
        phi=p if which.startswith('spin') else 0.
        P=T@rx.T+[x,0.,0.] if phi else T+[x,0.,0.] if x else T
        W.append((i,n,P,x,phi,0.))
    N,P=rem
    for side,sg,delta in [('N',-1,N),('P',1,P)]:
        if delta is None:continue
        g=p32054(G.C,sg,delta)
        W.append((arm+'-G24-hand-32054-'+side,'32054.dat',g,0.,0.,sg*delta))
    return W

def target(arm):
    C=G.C
    env=local(C,[q for q in G.RAW if not q[0].startswith(tuple(a+'-' for a in 'RLFB'))]+G.TRAY,arm)
    O,T=worldmap(C,arm)
    ext=[(i,n,f,0.,0.,0.) for i,n,f in env]
    for q in 'RLFB':
        if q==arm:continue
        o,t=worldmap(C,q)
        g,h=G.local_body(q,16.,0.,VARIANT,True)
        ext.extend((i,n,(P@t.T+o-O)@T,0.,0.,0.) for i,n,P in g+h)
    return ext

def state(arm,geoms,styles,ext,s,p,rem,M,ext_bounds):
    pairs=set();named=0;bad=[]
    W=pose(geoms,styles,arm,s,p,rem)
    shape=[x[2] for x in W]
    mi=np.array([x.min((0,1)) for x in shape]);ma=np.array([x.max((0,1)) for x in shape])
    xlo,xhi=ext_bounds
    def pair(left,right):
        nonlocal named
        i,n,a,x,p,w=left; j,k,b,y,q,z=right
        own=j.startswith(arm+'-')
        m=G.mating(i,j) if own else None
        if m:
            named+=1
            return
        key=(i,j,x-y,p-q,w-z)
        if key not in M:
            r=strict(a,b)
            if r:
                # Relative stage ensures mesh result stable. Save local
                # witness in the right body's registration for replay.
                v=np.asarray(r['witness_UVW_mm'])-[y,0.,z]
                r['witness_UVW_mm_right_body_reference']=(G.rotate_x(q).T@v).tolist()
            M[key]=r
        got=M[key]
        if got:
            pt=G.rotate_x(q)@np.asarray(got['witness_UVW_mm_right_body_reference'])+[y,0.,z]
            bad.append(dict(parts=[i,j],ldraw=[n,k],witness_UVW_mm=pt.tolist(),
                            moving_triangle=got['moving_triangle'],fixed_triangle=got['fixed_triangle']))
    for k,lhs in enumerate(W):
        i,n,g,x,q,w=lhs
        new='-G24-' in i
        ii=np.flatnonzero(np.all(np.minimum(ma,ma[k])-np.maximum(mi,mi[k])>EPS,axis=1))
        for j in ii:
            if j<=k:continue
            # Old/old common own interactions are outside this altered kit;
            # old moving parts remain in exterior comparisons below.
            if not new and '-G24-' not in W[j][0]:continue
            pair(lhs,W[j])
        if new or x or q or w:
            jj=np.flatnonzero(np.all(np.minimum(ma[k],xhi)-np.maximum(mi[k],xlo)>EPS,axis=1))
            for j in jj:pair(lhs,ext[j])
    return bad,named

def complete_path(angle):
    pp=np.linspace(0.,angle,int(abs(angle)/5)+1)
    for p in pp:yield 'docked_bare_turn',16.,float(p),(0.,0.)
    for d in np.linspace(0.,20.,11):yield 'remove_N_manual',16.,angle,(float(d),0.)
    for d in np.linspace(0.,20.,11):yield 'remove_P_manual',16.,angle,(None,float(d))
    for s in np.linspace(16.,0.,9):yield 'bare_retract',float(s),angle,(None,None)
    for p in pp[::-1]:yield 'bare_empty_return_to_zero',0.,float(p),(None,None)
    for s in np.linspace(0.,16.,9):yield 'bare_advance_at_zero',float(s),0.,(None,None)
    for d in np.linspace(20.,0.,11):yield 'insert_P_manual',16.,0.,(None,float(d))
    for d in np.linspace(20.,0.,11):yield 'insert_N_manual',16.,0.,(float(d),0.)

def one(arm,angles):
    b,c=G.local_body(arm,16.,0.,VARIANT,False)
    z=b+c
    modes=[kind(x[0],arm) for x in z]
    # Validate named group transforms against direct CAD instead of using a
    # guessed slider family: all matching local vertices must be identical.
    for s,p in [(0.,-90.),(10.,90.)]:
        b0,c0=G.local_body(arm,s,p,VARIANT,False)
        actual={q[0]:q[2] for q in b0+c0}
        for i,n,g,x,a,w in pose(z,modes,arm,s,p,(None,None)):
            if np.max(abs(g-actual[i]))>2.e-7:raise ValueError('wrong trajectory class '+i)
    environ=target(arm)
    ext_bounds=(np.array([x[2].min((0,1)) for x in environ]),np.array([x[2].max((0,1)) for x in environ]))
    memo={};angles_data=[];done={}
    for a in angles:
        u=[];stop=None
        for ph,s,p,latch in complete_path(a):
            k=(s,p,latch)
            if k not in done:done[k]=state(arm,z,modes,environ,s,p,latch,memo,ext_bounds)
            bad,accepted=done[k]
            row=dict(stage=ph,slide_mm=s,phi_deg=p,handling_mm=list(latch),strict_unmatched=bad,designated_bore_AABB_pairs=accepted)
            u.append(row)
            if bad:
                # No path is advanced once a strict first obstruction is seen.
                stop=row;break
        angles_data.append(dict(angle_deg=a,total_evaluated=len(u),first_stop=stop,frames=u,
                                 nominal_zero_and_redock_reached=stop is None))
        print('arm',arm,'angle',a,'frames',len(u),'strict_first',[(x['parts']) for x in (stop['strict_unmatched'] if stop else [])][:9],flush=True)
    return dict(angle_trials=angles_data,shape_pairs_cached=len(memo),nominal_unique_poses=len(done))

def run(out,base,arms,angles):
    G.ready(base)
    doc=dict(scope=__doc__,reference=G.REF,architecture='S1-G24 R2 inner-splice independent stock-only',no_release=True,
              angle_increment_deg=5,stroke_increment_mm=2,manual_nominal_pin_step_mm=2,
              stock_module_sha=G.HASH,phases={})
    for arm in arms:
        doc['phases'][arm]=one(arm,angles)
        save_atomic(out,doc)
    return doc

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=G.Path,default=G.BASE)
    p.add_argument('--arms',default='R');p.add_argument('--angles',nargs='+',type=float,default=STAGE_ANGLES)
    p.add_argument('-o','--output',type=G.Path,default=G.H/'s1-g24-r2-motion.json')
    a=p.parse_args();run(a.output,a.base,a.arms,a.angles)

