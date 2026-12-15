"""Check whole fixed mount/coupon intended fits and dual positive encounter."""
import json
from itertools import combinations
from pathlib import Path
import numpy as np
import and_latch as L
from sweep_assembly import mesh_cross
H=L.H
def fits(k,m):
    pair=(k,m)
    b='transverse-32mm-keyed-bolt'
    if b in pair and any(t.startswith('carriage-anti-roll-guide-') for t in pair):return 'native keyed bolt W slide (fit check)'
    if b in pair and any(t in ('fixed-front-only-cross-socket','jaw-open-only-cross-socket') for t in pair):return 'nominal mated keyed receiving bore (only in clean posed gate)'
    if 'carriage-pair-structural-pin' in pair and any(t.startswith('carriage-anti-roll-guide-') for t in pair):return 'original 2780 socket pair side bore'
    if 'fixed-socket-upper-W-key' in pair and any(t.startswith(('fixed-socket-upper-W-key-retainer-','fixed-front-only-cross-socket','fixed-frame-5x7')) for t in pair):return 'anchored W axle at y16 and external half bush'
    if 'fixed-socket-orthogonal-X-registration' in pair and 'fixed-front-only-cross-socket' in pair:return 'original orthogonal 15100 snap in native middle slot'
    if 'fixed-socket-orthogonal-to-frame-pin' in pair and any(t in ('fixed-socket-orthogonal-X-registration','fixed-frame-5x7') for t in pair):return 'perpendicular stationary braced pin'
    for u in (-8.,8.):
        for y in (-16.,16.):
            if f'fixed-frame-upright-pin-{u}-{y}' in pair and any(t in (f'fixed-frame-upright-{u}','fixed-frame-5x7') for t in pair):return 'side-frame brace snap pin'
        if f'fixed-frame-sidewall-foot-{u}' in pair and f'fixed-frame-upright-{u}' in pair:return 'foot pin into brace'
        for w in (16.,24.):
            if f'fixed-frame-sidewall-deck-pin-{u}-{w}' in pair and any(t in (f'fixed-frame-sidewall-foot-{u}',f'fixed-frame-sidewall-deck-bridge-{u}','fixed-solid-sidewall-crosswise-holes') for t in pair):return 'upstream wall/deck joining snap pin'
    return None
def audit(c,j,bolt_w):
    pp=L.fixture(c,j,bolt_w)
    d={a['id']:a for a in pp}
    m={k:L.A.world(p) for k,p in d.items()}
    bx={k:(v.reshape(-1,3).min(0),v.reshape(-1,3).max(0)) for k,v in m.items()}
    proper=[];wrong=[]
    for a,b in combinations(d,2):
        ma,mb=bx[a],bx[b]
        if np.any(np.maximum(ma[0]-mb[1],mb[0]-ma[1])>=-.00001):continue
        r=mesh_cross(m[a],m[b])
        if r is not None:
            classification=fits(a,b)
            (proper if classification else wrong).append(dict(pair=[a,b],point_mm=r[0].round(6).tolist(),reason=classification))
    return {'state_cjb':(c,j,bolt_w),'unexpected':wrong,'specified_mating':proper}
if __name__=='__main__':
    rows=[]
    for c,j,b in [(0.,0.,-8.),(4.,0.,-8.),(8.,0.,-8.),(12.,0.,-8.),(16.,0.,-8.),(20.,0.,-8.),(23.9,0.,-8.),
                  (24.,0.,-8.),(24.,0.,-4.),(24.,0.,0.),(24.,0.,4.),(24.,0.,8.),(24.,3.811,8.)]:
        r=audit(c,j,b);rows.append(r); print(r['state_cjb'],r['unexpected'],flush=True)
    (H/'fixed-frame-and-coupon-audit.json').write_text(json.dumps({'status':'HOLD','cases':rows,
    'scope':'Whole-pair native triangle crossing at 13 defined assembly poses; conductor, hard anti-ejection ends, and CAD attachment of moving mate to product not installed.'},indent=2)+'\n')
