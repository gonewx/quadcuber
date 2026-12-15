"""S1 compact stand audit: true orthogonal four-module scenes, bare nose only."""
from pathlib import Path
import argparse,hashlib,json,sys
from itertools import combinations
import numpy as np
import compact as N
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(N.H/'two'))
sys.path.insert(0,str(N.H/'one'/'nose24'))
import two_nose_carrier_interface as W
import nose16_audit as B
W.N=N;W.D.N=N

def allowed(a,b):
    orig=B.mate(a,b)
    if orig:return orig
    ids={a['id'],b['id']}
    has=lambda s:any(i.startswith(s) for i in ids)
    pair=lambda x,y:has(x) and has(y)
    if pair('fixed-structural-tie-12L-','common-centred-vertical-riser-48-'):
        return 'genuine W32 longitudinal structure axle through the front-riser round X bore'
    if pair('fixed-structural-tie-12L-','16mm-rear-hard-stop-'):
        return 'stock guide and long spacer tie share the through-hole axes of actual rear stop'
    if pair('fixed-structural-tie-12L-','fixed-guide-48.0-') or pair('fixed-structural-tie-12L-','fixed-guide-0.0-'):
        return 'original through tie keyed locator remains centered on front and rear round X bores'
    if pair('fixed-structural-tie-12L-','fixed-structural-tie-spacing-') or pair('fixed-structural-tie-12L-','fixed-tie-collar-'):
        return 'stock tie supports and axial locating half-bushes'
    if pair('fixed-linear-guide-','8mm-stop-insert-') and not any('anchor-' in i for i in ids):
        return 'stationary long rod goes through the 60483 X-hole at W±16'
    return None

def internal(s,phi,lock):
    pp=N.one(s,phi,lock)
    b=[(x,N.mesh(x)) for x in pp]
    bb=[(p,x,x.min(axis=(0,1)),x.max(axis=(0,1))) for p,x in b]
    hits=[];mates=[]
    for (a,x,l,h),(b,y,q,r) in combinations(bb,2):
        if np.min(np.minimum(h,r)-np.maximum(l,q))<=1.e-5:continue
        w=W.A.tree.mesh_cross(x,y)
        if w is None:continue
        kind=allowed(a,b)
        z=dict(parts=[a['id'],b['id']],ldraw=[a['part'],b['part']],point_mm=w[0].tolist(),native_triangles=[int(i) for i in w[1:]],allowed=kind)
        (hits if kind is None else mates).append(z)
    return dict(s=s,phi_deg=phi,lock=lock,non_mating_strict=hits,named_mates=mates)

def four(x0,quick=False):
    platform=W.D.subjects()[3]
    out=[]
    p0=lambda h:[(i,n,t) for i,n,t,*_ in h]
    cases=[(16.,0.,True)] if quick else [(16.,0.,True),(16.,45.,True),(16.,90.,True),(8.,90.,False),(0.,90.,False),(0.,45.,False),(0.,0.,False)]
    for s,p,dk in cases:
        ps={a:p0(W.coupon(s if a=='R' else 16.,p if a=='R' else 0.,dk if a=='R' else True,x0,a)) for a in 'RLFB'}
        pairs={}
        for a,b in combinations(ps,2):
            d=W.Q.first(ps[a],ps[b])
            if d:pairs[a+b]=d
        against={}
        for a,p in ps.items():
            d=W.Q.first(p,platform)
            if d:against[a]=d
        r=dict(s=s,phi=p,dock=dk,first_against_other=pairs,first_against_fixed_platform=against)
        r['phi']=float(cases[len(out)][1]);out.append(r)
        print('4x',x0,s,r['phi'],[(k,v['parts']) for k,v in pairs.items()],[(k,v['parts']) for k,v in against.items()],flush=True)
    return out

def run(out,quick):
    i=[]
    if not quick:
        for s,p,d in [(0.,0.,False),(8.,30.,False),(16.,0.,True),(16.,45.,True),(16.,90.,True)]:
            r=internal(s,p,d);i.append(r)
            print('internal',s,p,[a['parts'] for a in r['non_mating_strict']],flush=True)
    z=dict(status='HOLD; original stator only, not powered, no world mounting ports',
           sha=hashlib.sha256(Path(N.__file__).read_bytes()).hexdigest(),
           internal=i,world_nominal_four_scene_at_x96=four(96.,quick),release=False)
    p=out.with_suffix('.tmp');p.write_text(json.dumps(z,indent=2,ensure_ascii=False)+'\n');p.replace(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'models'/'S1-audit.json')
    p.add_argument('--quick',action='store_true')
    a=p.parse_args();run(a.out,a.quick)
