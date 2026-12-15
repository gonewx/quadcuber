"""R-wing retrofit: independent through-base Y posts, W+8 wall remounted."""
from pathlib import Path
from itertools import combinations
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P

D=Path(__file__).resolve().parent
V2=True
R180=np.diag([-1.,-1.,1.])

def design():
    rows=[]
    a=lambda *z:rows.append(P.native_part(*z))
    a('R96-original-3707-replaced-by-16L','50451',[96.,84.,-32.],P.AXY,0,2)
    a('R104-second-independent-12L-Y','3708',[104.,92.,-32.],P.AXY,0,2)
    a('real-coupler-stepped-rear-eye-3L','4519',[96.,48.,-24.],P.AXY,0,2)
    for y in (50.,54.):
        a(f'paired-OEM-32056-folded-link-{y:g}','32056',[96.,y,-32.],np.eye(3),71,3)
    for k,x,z,ys in (('96',96.,-32.,(34.,46.,58.)),('104',104.,-32.,(46.,58.,134.,106.)),('eye',96.,-24.,(46.,58.))):
        for y in ys:
            a(f'actual-original-{k}-half-bush-{y:g}','32123a',[x,y,z],P.BWY,72,4)
    a('shifted-wall-receiver-3L','32523',[88.,64.,8.],P.BZW,71,4)
    for y in (56.,72.):
        a(f'shifted-wall-true-pin-axis-{y:g}','2780',[88.,y,4.],P.AXW,0,5)
    return rows

def classify(x):
    k=m=None
    for a,b in (tuple(x['parts']),tuple(x['parts'][::-1])):
        if a=='R96-original-3707-replaced-by-16L':
            if b.startswith('actual-original-96-half-bush-') or b.startswith('paired-OEM-32056-folded-link-') or b=='dock-side-5L-riser-rear-P':
                return 'intentional true Y through axle location'
            if 'post collar N-96-' in b or 'post crossblock N-96-' in b or ('R5 frame' in b and b.endswith(('B4','B51','B63'))):
                return 'all original host/key sleeves retained, true original Y axis'
        if a=='R104-second-independent-12L-Y':
            if b.startswith(('actual-original-104-half-bush-','paired-OEM-32056-folded-link-')) or ('R5 frame' in b and b.endswith(('B4','B51','B63'))):
                return 'second actual coaxial base Y holes or linked collar'
        if a=='real-coupler-stepped-rear-eye-3L' and (b.startswith(('actual-original-eye-half-bush-','paired-OEM-32056-folded-link-')) or b=='dock-side-5L-riser-rear-P'):
            return 'separate original short shaft into folded bridge and donor rear 32316'
        if a.startswith('shifted-wall-true-pin-axis-') and b in ('shifted-wall-receiver-3L','R_outer9L'):
            return 'new wall two W fasteners in real matching round holes'
        if a=='shifted-wall-integral-55615-on-new-receiver' and b=='shifted-wall-receiver-3L':
            return 'wall integral pin into native W round receiver; retain wall load path'
    return None

def audit(H,F,L,donor,drop):
    rows=design()
    ref=next(p for p in F.C.core_parts(0.) if p.note=='R_wall55615')
    rows.append(P.native_part('shifted-wall-integral-55615-on-new-receiver','55615',ref.pos*.4+[0.,0.,8.],ref.rot,71,5))
    new=[P.pack(q,H) for q in rows]
    absent=('R_wall55615','pivot-9:mount post N-96')
    floor=[q[:3] for q in F.fixture(drop) if q[0] not in absent]
    groups={}
    for k,ww in [('donor',P.cross_all(new,donor,H)),('original_floor',P.cross_all(new,floor,H)),
                 ('internal',[h for a,b in combinations(new,2) for h in [H.first([a],[b])] if h])]:
        aa=[]; bb=[]
        for z in ww:
            why=classify(z)
            (aa if why else bb).append(dict(**z,assembly_match=why))
        groups[k]=dict(authorized_design_matched_coordinates=aa,new_hard_collisions=bb)
    return rows,groups

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    ap.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    ap.add_argument('--out',type=Path,default=D/'twin-8184-dual-real-base-axes-r2.json')
    d=ap.parse_args()
    H,F,L,_=S.source(d.baseline,d.stock_sources)
    ax=P.asset(H)
    raw=(d.stock_sources/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==P.BLOB
    q=S.direct(S.pose(raw,H),H,104.,90.)
    donor=[p[:3] for p in q]
    eligible=[p for p in F.B.frame_parts() if p.note in ('R5 frame B4','R5 frame B51','R5 frame B63')]
    base=[]
    for x in (104.,96.):
        for e in eligible:
            base.append(dict(x=x,existing=e.note,holes=P.true_holes(L,e.name,e.rot,e.pos*.4,1,np.asarray([x,0.,-32.]))))
    assert len(base)==6 and all(p['holes'] for p in base)
    shared=[p for p in q if p[0]=='dock-side-5L-riser-rear-P'][0]
    native=[]
    for z in (-24.,-32.):native.append(dict(w=z,holes=P.true_holes(L,shared[1],shared[4],shared[3],1,np.asarray([96.,0.,z]))))
    assert all(n['holes'] for n in native)
    ans=dict(status='HOLD_STOCK_R_ONLY',OE_16L_package=ax,published_8184_source=S.COMMIT,old_3707_replaced_not_doubled=True,
             paired_base_6_native_Y_round_bores=base,donor_dual_Y_connections=native,
             no_built_gripper_or_measured_stiffness=True,rows=[])
    for y in (48.8,24.4,0.):
        model,r=audit(H,F,L,donor,y)
        ans['rows'].append(dict(tray_mm=y,results=r))
        ans['native_R_change_set']=model
        t=d.out.with_suffix('.tmp');t.write_text(json.dumps(ans,indent=2)+'\n');t.replace(d.out)
        print(y,{k:[v['parts'] for v in x['new_hard_collisions']] for k,x in r.items()},flush=True)
    H.mpd(model,d.out.with_suffix('.mpd'))
if __name__=='__main__':main()
