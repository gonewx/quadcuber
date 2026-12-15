"""S1-4F: try real universal two foundations per registered S1 arm.

Both branches attach to existing 48.8-frame triple through-bore positions. No
old support peg or lever is removed for this variant. Geometry candidate only.
"""
from pathlib import Path
from itertools import combinations
from collections import Counter
import argparse,json
import numpy as np
import r3_foot as R

W,N=R.W,R.N
HERE=Path(__file__).resolve().parent
HOST={
 'R':{'P':('B32','B78','B56'),'N':('B4','B63','B51')},
 'L':{'P':('B44','B84','B58'),'N':('B15','B69','B53')},
 'F':{'P':('B20','B72','B54'),'N':('B27','B75','B55')},
 'B':{'P':('B9','B66','B52'),'N':('B39','B81','B57')}
}
def one():
    pp=[p for p in R.build() if p['id']!='R-foot-lower-N' and not p['id'].startswith(('R-foot-lap-key-N-','R-foot-host-key-N-','R-foot-host-end-N-'))]
    def add(id,n,v,r=np.eye(3),c=71,st=2):
        pp.append(dict(id=id,part=n+'.dat',xyz_mm=list(v),rot=np.asarray(r).tolist(),group='new-foot',color=c,step=st))
    add('4F-N-9L-lower-leg','40490',[112.,64.,-40.],R.F.BEAM_Y_HOLES_Z)
    for y in (32,48):
        for z in (-62.,-66.):
            add(f'4F-N-4L-lap-bridge-{y}-{z:g}','32449',[100.,y,z],R.XBEAM_WHOLES)
        add(f'4F-N-lap-top-3L-{y}','4519',[88.,y,-60.],R.F.AXIS_Z,c=0)
        for z in (-50.,-70.):
            add(f'4F-N-lap-top-end-{y}-{z:g}','32123a',[88.,y,z])
        add(f'4F-N-lap-lower-5L-{y}','32073',[112.,y,-52.],R.F.AXIS_Z,c=0)
        for z in (-48.,-56.):
            add(f'4F-N-lap-lower-spacer-{y}-{z:g}','3713',[112.,y,z])
        for z in (-34.,-70.):
            add(f'4F-N-lap-lower-end-{y}-{z:g}','32123a',[112.,y,z])
    add('4F-N-vertical-8L-through-original-stack','3707',[104.,104.,-32.],R.YAX,c=0,st=3)
    r=np.array([[1.,0,0],[0,0,1],[0,-1.,0]])
    for y,n in ((74,'32123a'),(88,'3713'),(104,'3713'),(134,'32123a')):
        add(f'4F-N-stack-spacing-{y}',n,[104.,y,-32.],r,st=3)
    for y in (80,96):
        add(f'4F-N-base-output-6536-{y}','6536',[104.,y,-32.],R.R_OUT,st=3)
        add(f'4F-N-base-round-W-pin-{y}','2780',[112.,y,-36.],R.F.AXIS_Z,c=0,st=4)
    return pp

def frame_for(arm):
    return W.M.ARM_ROT[arm]@W.M.ARM_ROT['R'].T
def mounted_parts(arm):
    r=frame_for(arm)
    result=[]
    for p in one():
        q=p.copy()
        q['id']=arm+'::'+p['id']
        q['xyz_mm']=(r@p['xyz_mm']).tolist()
        q['rot']=(r@p['rot']).tolist()
        result.append(q)
    return result
def nodes(arm):
    return [(p['id'],p['part'],N.mesh(p)) for p in mounted_parts(arm)]

def mate(a,b,arm):
    a=a.split('::')[-1].split(':')[-1].strip()
    b=b.split('::')[-1].split(':')[-1].strip()
    if b.startswith(arm+'-dock-side-'):
        b='R-'+b[2:]
    if a.startswith(arm+'-dock-side-'):
        a='R-'+a[2:]
    ids={a,b}
    if len(ids)!=2:return None
    for side,axle in [('P','R3-P-vertical-8L-through-original-stack'),('N','4F-N-vertical-8L-through-original-stack')]:
        if axle in ids:
            other=(ids-{axle}).pop()
            if other.startswith('R5 frame '):
                return 'existing named three-layer original Y holes, no guessed anchor' if other.removeprefix('R5 frame ') in HOST[arm][side] else None
    old=R.mate(a,b)
    if old:return old
    pref=lambda s:any(k.startswith(s) for k in ids)
    if '4F-N-vertical-8L-through-original-stack' in ids and (pref('4F-N-stack-spacing-') or pref('4F-N-base-output-6536-')):
        return 'stock keyed left-post carrier and genuine annular locating collars on Y axle'
    if pref('4F-N-base-round-W-pin-') and (pref('4F-N-base-output-6536-') or '4F-N-9L-lower-leg' in ids):
        return 'stock W snap through two aligned actual round bores'
    if pref('4F-N-lap-top-3L-') and ('R-foot-top-N' in ids or pref('4F-N-lap-top-end-') or pref('4F-N-4L-lap-bridge-')):
        return 'genuine original keyed end into original half sleeves and round-bore foot'
    if pref('4F-N-lap-lower-5L-') and ('4F-N-9L-lower-leg' in ids or pref('4F-N-lap-lower-end-') or pref('4F-N-lap-lower-spacer-') or pref('4F-N-4L-lap-bridge-')):
        return '5L stock axle with exactly two native spacing sleeves and original cheeks'
    return None

def hits(P,Q,arm):
    return [dict(**x,reason=mate(*x['pair'],arm)) for x in W.scoped_pairs(P,Q)
            if x['pair'][0]!=x['pair'][1]]

def verify_platform_holes():
    floor={p.note:p for p in W.E.B.frame_parts()}
    out=[]
    for a,ds in HOST.items():
        T=frame_for(a)
        for side,levels in ds.items():
            z=48. if side=='P' else -32.
            for y,k in zip((112.,120.,128.),levels):
                p=floor['R5 frame '+k]
                at=T@[104.,y,z]
                ok=any(np.allclose(p.pos*.4+p.rot@q,at) and abs((p.rot@d)[1])>.9999 for q,d in W.S.holes(p.name))
                out.append(dict(arm=a,side=side,world_hole=at.tolist(),host=p.note,native_Y_hole=ok))
    return out

def run(out):
    f={a:nodes(a) for a in 'RLFB'}
    plat={d:[(i,n,t) for i,n,t,g in W.E.fixture(d)] for d in (0.,24.4,48.8)}
    pack=lambda p:[(i,n,t) for i,n,t,*_ in p]
    state=(16.,0.,True)
    modules={a:pack(W.coupon(*state,96.,a)) for a in 'RLFB'}
    fixed=[]
    for a in 'RLFB':
        print('platform',a,flush=True)
        for d,v in plat.items():
            bad=hits(f[a],v,a)
            fixed.append(dict(arm=a,tray_drop_mm=d,strict_non_mating=[r for r in bad if not r['reason']],
                              matched_mates=[r for r in bad if r['reason']]))
    mutual=[]
    for a,c in combinations('RLFB',2):
        h=hits(f[a],f[c],a)
        mutual.append(dict(pair=a+c,strict_non_mating=[s for s in h if not s['reason']]))
    mounted=[]
    for a in f:
        print('module/feet',a,flush=True)
        own=hits(f[a],f[a],a)
        for s,p,lock in [(16.,0.,True),(16.,90.,True),(0.,90.,False)]:
            q=pack(W.coupon(s,p,lock,96.,a))
            bad=hits(f[a],q,a)
            cross=[r for c,v in modules.items() if c!=a for r in hits(f[a],v,a)]
            mounted.append(dict(arm=a,s=s,phi_deg=p,docked=lock,
                non_mating_at_pose=[r for r in (own+bad+cross) if not r['reason']]))
    g=dict(no_machine_release=True,original_platform_pins_kept=True,
           four_platform_native_actual_Y_holes=verify_platform_holes(),
           candidate='S1-4F fully specified OEM feet; physical fitting, stiffness, working load and powered operation not shown.',
           foot_instances_one_arm=len(one()),fixed_foot_cad=one(),host_part_sets=HOST,
           foot_world_splice_scene='Independent all-original CAD four stock module stations closed at X0=96. No added powered drive or pad.',
           against_platform=fixed,foot_pairs=mutual,against_modules=mounted,
           BOM_single_foot=dict(Counter(q['part'] for q in one())))
    t=out.with_suffix('.tmp');t.write_text(json.dumps(g,indent=2,ensure_ascii=False)+'\n');t.replace(out)
    print('strict counts',sum(len(x['strict_non_mating']) for x in fixed),sum(len(x['strict_non_mating']) for x in mutual),sum(len(x['non_mating_at_pose']) for x in mounted))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=HERE/'models'/'S1-4F-four-foot-audit.json')
    a=p.parse_args();run(a.out)
