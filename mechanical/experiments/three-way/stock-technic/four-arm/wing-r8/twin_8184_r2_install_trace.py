"""R2 real installation probes, explicit work-on-order, no machine release."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import twin_8184_two_real_base_axes_r2 as R
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P

D=Path(__file__).resolve().parent
ABSENT=('R_wall55615','pivot-9:mount post N-96')

def asnative(p,id=None,part=None,move=0):
    return dict(id=p.note if id is None else id,part=p.name if part is None else part,
                xyz_mm=(p.pos*.4+[0.,move,0.]).tolist(),rot=p.rot.tolist(),
                group='unchanged original tray and frame',color=p.color,step=1)

def floor_rows(F,H,drop):
    ref={p.note:p for p in F.C.core_parts(0.)}
    for kind,parts in [('frame',F.B.frame_parts()),('pivot',F.B.pivot_parts()),('short-lever',F.B.lever(drop))]:
        for i,p in enumerate(parts,1):ref[f'{kind}-{i}:{p.note}']=p
    for _,toe,pins,_ in F.changes():
        for p in (toe,*pins):ref[p.note]=p
    rows=[]
    for id,n,t,role in F.fixture(drop):
        if id in ABSENT:continue
        row=asnative(ref[id],id,n,drop if role=='moving' else 0.)
        real=H.N.mesh(row)
        assert np.allclose(real,t,atol=1.e-7,rtol=0.),id
        rows.append(row)
    return rows

def original_donor_rows(s,fixed_rows,H):
    o=[]
    for p in fixed_rows:
        id,n,_,tx,T=next(iter(S.direct([p],H,104.,90.)))
        o.append(dict(p,id='R:'+id,xyz_mm=tx.tolist(),rot=T.tolist(),step=10,color=72))
    return o

def check_straight(H,candidate,stationary,axis,dist_offsets):
    a=P.pack(candidate,H)
    full=np.array([[x[2].min((0,1)),x[2].max((0,1))] for x in stationary])
    out=[]
    for d in dist_offsets:
        a0=(a[0],a[1],a[2]+np.eye(3)[axis]*d)
        lo,hi=a0[2].min((0,1)),a0[2].max((0,1))
        targets=np.flatnonzero(np.all(full[:,0]<hi,axis=1)&np.all(full[:,1]>lo,axis=1))
        bad=[]
        for i in targets:
            x=H.first([a0],[stationary[i]])
            if x and not R.classify(x):
                bad.append(x)
        out.append(dict(offset_mm=float(d),strict_nonmating=bad))
    return out

def length_and_routes(H,L,new,donor,base):
    rows={p['id']:p for p in new}
    fake=[]; before=[]
    for id in ('R96-original-3707-replaced-by-16L','R104-second-independent-12L-Y','real-coupler-stepped-rear-eye-3L'):
        a=rows[id]
        t=H.N.mesh(a); dims=t.max((0,1))-t.min((0,1))
        local=h=L.holes(a['part'])
        fake.append(dict(part=a['part'],id=id,native_Y_length_mm=float(dims[1]),native_Y_extreme_mm=[float(t[...,1].min()),float(t[...,1].max())]))
    routes=[]
    known=[('R96-original-3707-replaced-by-16L',1,-88.,'from top; OEM collinear 3707 removed, 50451 fed before installing collars/couplers'),
           ('R104-second-independent-12L-Y',1,-88.,'feed independent 3708 before adding its removable collars'),
           ('real-coupler-stepped-rear-eye-3L',1,30.,'from below, start with folded-link bridge above the base and collars absent'),
           ('shifted-wall-true-pin-axis-56',2,18.,'install fresh 2780 with wall body still absent'),
           ('shifted-wall-true-pin-axis-72',2,18.,'install fresh 2780 with wall body still absent'),
           ('shifted-wall-integral-55615-on-new-receiver',2,24.,'from outside W+, two actual 2780 already holding 32523 into original beam')]
    for id,axis,offset,sequence in known:
        omit=set()
        if id.startswith('shifted-wall-true-pin'):
            omit={'shifted-wall-integral-55615-on-new-receiver'}
        elif 'through' in id or 'independent' in id or 'replaced' in id or 'coupler' in id:
            omit={n for n in rows if n.startswith('actual-original-')}
            if id.startswith('real-coupler'):
                omit|={n for n in rows if n.startswith(('R104','R96'))}
        stat=base+donor+[P.pack(q,H) for k,q in rows.items() if k!=id and k not in omit]
        ds=list(np.linspace(offset,0.,int(abs(offset)*2)+1))
        sub=check_straight(H,rows[id],stat,axis,ds)
        routes.append(dict(id=id,sequence=sequence,axis='XYZ'[axis],offset_step_mm=.5,
            no_continuous_or_physical_install_claim=True,
            sample_count=len(sub),blocked_count=sum(bool(j['strict_nonmating']) for j in sub),
            first_failure=next((j for j in sub if j['strict_nonmating']),None),
            blocked_samples=[j for j in sub if j['strict_nonmating']]))
    return fake,routes

def main():
    r=argparse.ArgumentParser(description=__doc__)
    r.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    r.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    r.add_argument('--out',type=Path,default=D/'twin-8184-r2-install-trace')
    p=r.parse_args()
    H,F,L,_=S.source(p.baseline,p.stock_sources)
    pkg=P.asset(H)
    raw=(p.stock_sources/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==P.BLOB
    axes=S.pose(raw,H)
    dock_rows=original_donor_rows(16.,axes,H)
    dock=[x[:3] for x in S.direct(axes,H,104.,90.)]
    layout=R.design()
    wall=next(n for n in F.C.core_parts(0.) if n.note=='R_wall55615')
    layout.append(P.native_part('shifted-wall-integral-55615-on-new-receiver','55615',wall.pos*.4+[0.,0.,8.],wall.rot,71,5))
    for drop in (0.,48.8):
        original=floor_rows(F,H,drop)
        title='R-only OEM mount. R96-16L replacing the old axle, and R104 native independent axis; wall refitted. Model HOLD, no jaws/drive.'
        fn=p.out.with_name(p.out.name+f'-R-tray{drop:g}.mpd')
        H.mpd(original+dock_rows+layout,fn)
        tx=fn.read_text().splitlines()
        tx[0]='0 FILE '+fn.stem+'.ldr';tx[1]='0 '+title
        fn.write_text('\n'.join(tx)+'\n')
    foundation=[x[:3] for x in F.fixture(48.8) if x[0] not in ABSENT]
    stockdims,dynamic=length_and_routes(H,L,layout,dock,foundation)
    w=next(a for a in layout if 'receiver-3L' in a['id'])
    old=next(a for a in F.C.core_parts(0.) if a.note=='R_outer9L')
    wall_connect=[]
    for y in (56.,64.,72.):
       at=np.array([88.,y,0.])
       wall_connect.append(dict(y=y,world_W_axis_88=True,round_receiver=P.true_holes(L,w['part'],np.asarray(w['rot']),np.array(w['xyz_mm']),2,at),
         original_round=P.true_holes(L,old.name,old.rot,old.pos*.4,2,at),
         meaning='native integral 55615 pin seat at centre' if y==64. else 'separate original 2780 holds new 32523 to original 40490'))
    assert all(q['round_receiver'] and q['original_round'] for q in wall_connect)
    record=dict(status='HOLD_UNLOADED_R_ONLY',native_axes=stockdims,stock_wall_mount=wall_connect,
        original_3707_removal='remove on old X96/W−32 bore ONLY; retain five original 32123a, two 6536, sample all 3 original bore layers',
        independence='Second shaft uses currently empty X104/W−32 3-layer of same platform; folded bridge via two 32056 leads to donor W−24. No second lower footing claimed for L/F/B.',
        source_cad_pinned=S.COMMIT,asset=pkg,poses_installation_order=dynamic,
        note='Individual axial insertion probes with specified staged omissions. Must prove simultaneous order/clearance, actual half-bush push-pull hold, wall clips and service loads on physical stock. Never run cube/attached motor.')
    fn=p.out.with_suffix('.json')
    fn.write_text(json.dumps(record,indent=2)+'\n')
    print('stock lengths',stockdims,flush=True)
    print('routes: fail/sample',[(x['id'],x['blocked_count'],x['sample_count']) for x in dynamic],flush=True)
if __name__=='__main__':main()
