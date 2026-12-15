"""48.8 mm two-sided OEM hardstop candidate, no modification to source guides.

Replace each 32523 horizontal 40.8-mm stop by one 32140 real L-arm,
two existing inner guide holes on x=±72 y104/112; stop toe at x=±80
y120. No change to the old branch or motion commands. Exact native parts
and fit checks make this only a candidate; a real physical build is missing.
"""
from functools import lru_cache
from pathlib import Path
import json,sys
import numpy as np
import two_stock as A
import two_short_locator as S
import two_fixture as G
import two_angle_window as Q
import two_legal_roll as R

B,C=A.tree.B,A.C
TRAVEL=48.8
REGULAR=S.short_fixture
OLD_TRAVEL=40.8

def xy_fit(p):
    return p.rot,p.pos*.4,p.name

@lru_cache(None)
def changes():
    core={p.note:p for p in C.core_parts()}
    delta=[]
    for side,orient in [('R',np.eye(3)),('L',np.diag([-1.,1.,-1.]))]:
        tx=[72.,96.,-8.]
        tm=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
        toe=B.native('32140.dat',orient@tx,orient@tm,side+'_low48_L32140',14)
        oldpin=core[side+'_endpin72_112']
        detail=[]
        checks=[]
        for y in (104.,112.):
            raw=oldpin.pos*.4
            raw[1]=y
            pi=B.native(oldpin.name,raw,oldpin.rot,side+f'_low48_pin72_{y:g}',oldpin.color)
            detail.append(pi)
            hosts={}
            for q in [toe,core[side+'_inner9L']]:
                c=[]
                for P,ax in S.holes(q.name):
                    xyz=q.rot@P+q.pos*.4;D=q.rot@ax
                    if abs(abs(D[2])-1)<1e-7 and np.allclose(xyz[:2],raw[:2],atol=1e-7):
                        c.append(xyz.tolist())
                hosts[q.note]=[list(x) for x in sorted({tuple(t) for t in c})]
            checks.append(dict(pin=pi.note,pin_axis_mm=raw.tolist(),hosts=hosts,
                 two_real_round_primitive_holes=all(hosts.values())))
        delta.append((side,toe,detail,checks))
    return delta

def retired(id):
    return id in ('R_end112','L_end112','R_endpin72_112','R_endpin88_112',
        'L_endpin72_112','L_endpin88_112')

@lru_cache(maxsize=74)
def fixture(d):
    if not 0.<=d<=TRAVEL+1e-8:
        raise ValueError('outside separately designed bilateral stop')
    # Never bypass the baseline guarded API: independently move the validated
    # carriage frame and rebuild its original lever arc for this new hardstop.
    out=[]
    for id,n,t,r in REGULAR(0.):
        if retired(id) or r=='short-lever':continue
        out.append((id,n,t+[0.,d,0.] if r=='moving' else t,r))
    for i,p in enumerate(B.lever(d),1):
        out.append((f'short-lever-{i}:{p.note}',p.name,C.world(p),'short-lever'))
    for side,toe,pin,check in changes():
        for p in [toe,*pin]:
            out.append((p.note,p.name,C.world(p),'fixed'))
    return out

def y_hits(T,x,z):
    # Ray through native triangular surfaces.
    a=T[:,0,[0,2]];u=T[:,1,[0,2]]-a;v=T[:,2,[0,2]]-a
    p=np.array([x,z])-a;den=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    nz=np.abs(den)>1.e-9
    s=np.divide(p[:,0]*v[:,1]-p[:,1]*v[:,0],den,where=nz,out=np.zeros_like(den))
    t=np.divide(u[:,0]*p[:,1]-u[:,1]*p[:,0],den,where=nz,out=np.zeros_like(den))
    ok=nz&(s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)
    yy=T[:,0,1]+s*(T[:,1,1]-T[:,0,1])+t*(T[:,2,1]-T[:,0,1])
    return yy[ok]

def assembly():
    recovered={p[0]:p for p in fixture(OLD_TRAVEL)}
    for id,n,t,r in REGULAR(OLD_TRAVEL):
        if not retired(id) and not np.allclose(t,recovered[id][2],atol=1.e-8,rtol=0.):
            raise RuntimeError('Independent fixture must reproduce old geometry before extending candidate range: '+id)
    obj={'baseline_geometry_match_at_40p8':True,'variant':'48.8 mm bilateral OEM 32140 stop','limits':__doc__,'stations':[]}
    base=[(i,n,T) for i,n,T,r in REGULAR(0.) if r in ('fixed','frame','pivot') and not retired(i)]
    c0={p.note:p for p in C.core_parts(0.)}
    for s,toe,pin,checks in changes():
        target=c0[s+'_front_nativeL']; x=80. if s=='R' else -80.; z=-8. if s=='R' else 8.
        U=C.world(toe);F=C.world(target)
        stopper=float(y_hits(U,x,z).min()); f=float(y_hits(F,x,z).max())
        raw=[(p.note,p.name,C.world(p)) for p in [toe,*pin]]
        # Known matched pin and bore pairs counted separately, not collision proof.
        skip={s+'_inner9L'}
        witness={'L-body':Q.first(raw[:1],base),'pins':Q.first(raw[1:],[r for r in base if r[0] not in skip])}
        obj['stations'].append(dict(side=s,stock_mating=checks,foot_xy_native=[x,z],
            fixed_stop_y_native=stopper,nominal_test_y_hit_move_at_top=f,
            paired_travel_mm=stopper-f,strict_other_fixed_geometry=witness))
    return obj

def tray_scan(out):
    out['rigid_tray_vs_static']=[]; out['rigid_lever_vs_static']=[]
    for d in np.linspace(0.,TRAVEL,62):
        p=fixture(float(d))
        fixed=[(i,k,t) for i,k,t,r in p if r in ('fixed','frame','pivot')]
        mover=[(i,k,t) for i,k,t,r in p if r=='moving']
        lev=[(i,k,t) for i,k,t,r in p if r=='short-lever']
        r=Q.first(mover,fixed)
        # Whitelist only the documented coaxial lever arm + its same-side
        # split pivot shaft; baseline raw native triangles intersect there
        # from d=0. The other lever bodies and pivot towers remain tested.
        w=None
        for i,k,t in lev:
            p_skip = None
            if '64 mm inner arm -24' in i:p_skip='split pivot N 5L'
            elif '64 mm inner arm 24' in i or 'short hand tab' in i:p_skip='split pivot P 5L'
            f0=[b for b in fixed if p_skip is None or p_skip not in b[0]]
            w=Q.first([(i,k,t)],f0)
            if w:break
        if r and not out['rigid_tray_vs_static']:
            out['rigid_tray_vs_static'].append(dict(drop_mm=float(d),**r))
        if w and not out['rigid_lever_vs_static']:
            out['rigid_lever_vs_static'].append(dict(drop_mm=float(d),**w))
        if out['rigid_tray_vs_static'] and out['rigid_lever_vs_static']:break
    out['only_mating_mesh_whitelist']=['short arm -24 vs existing split pivot N 5L; bore and shaft coaxial','short arm +24 vs existing split pivot P 5L; bore and shaft coaxial','original hand tab bore [64,80,32] vs existing split pivot P 5L; bore and shaft coaxial at 0/40.8/48.8']
    out['scope_scan']='Pure nominal geometry and discrete sampling; no plastic engagement and no moving tray/cube release, hidden matings can be intentional.'
    return out

def flips(v):
    S.short_fixture=fixture
    G.fixture=fixture
    G.T=TRAVEL
    data=[]
    for task in R.stages('flip'):
        if '-z-' not in task[0]:continue
        x=R.search(v,*task,step=4.)
        print(x['stage'],x['sample'],x['sample_goal'],[c['parts'] for c in x['strict']],flush=True)
        data.append(x)
    return data

if __name__=='__main__':
    out=assembly()
    print(out,flush=True)
    P=Path('two_oem_stop48_assembly.json')
    P.write_text(json.dumps(out,indent=2)+'\n')
    if 'flip' in sys.argv:
        out['Z_flip']=flips('B51-flush-root')
    elif 'tray' in sys.argv:
        out=tray_scan(out)
    path=Path('two_oem_stop48_'+str(sys.argv[-1])+'.json')
    path.write_text(json.dumps(out,indent=2)+'\n')
