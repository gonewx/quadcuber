"""R8 native accessory fitting: exact staged order and 0.5mm insertion probes."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_two_real_base_axes_r4 as R4
import twin_8184_two_real_base_axes_r5 as R5
import twin_8184_two_real_base_axes_r6 as R6
import twin_8184_r8_single_through_axis as R8
D=Path(__file__).resolve().parent

def prep(repo,models,out):
    H,F,L,_=S.source(repo,models);P.asset(H)
    data=(models/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==P.BLOB
    phase,_=R5.shortened(H,S.pose(data,H))
    plant,newfeet=R8.adapt(phase,R6.lower_brace(F,8.))
    donor={s[0]:s[:3] for s in S.direct(plant,H,104.,90.)}
    n={s['id']:P.pack(s,H) for s in newfeet}
    rail=donor[R8.OEM_NEW]
    stock=(3706,3708,50451)
    route_specs=[
      (rail,1,72.,48.8,set(),{'actual-original-eye-half-bush-58'},
          'Before lower brace is captive: remove old 3705; place original collars and 3713 on one line. Feed replacement 3706 from below (+Y) through both 32056, the donor riser and 32524 rail. Add new Y58 collar only after seating.'),
      (n['shifted-wall-true-pin-axis-80'],2,18.,48.8,{'short-lever-1:R3 low lever link','short-lever-3:short hand tab'},
        {'shifted-wall-integral-55615-on-new-receiver'},
        'Fit Y80 OEM screwless pin with rear hand lever/tab detached and stock wall still off; both old frame bores stay matched.'),
      (n['shifted-wall-integral-55615-on-new-receiver'],2,24.,48.8,{'short-lever-3:short hand tab'},set(),
        'Slide wall integral pins into the retained 32523 receiver from +W with hand tab detached. Reinstall the untouched hand lever after its own prescribed service path is cleared.')
    ]
    static_native=[q[:3] for q in F.fixture(48.8) if q[0] not in R4.REPLACED_ONLY]
    bodies=R8.verified_bores(H,L,S.direct(plant,H,104.,90.),
       P.cross_all([rail],[q for k,q in donor.items() if k!=R8.OEM_NEW],H))
    authorized={r['body'] for r in bodies}|{'dock-side-cross-spacer-rear-P-lower','paired-OEM-32056-folded-link-50','paired-OEM-32056-folded-link-54'}
    proofs=[]
    for part,axis,end,dp,omit,addon,note in route_specs:
        pool=[q for q in static_native if q[0] not in omit]+[q for k,q in n.items() if k!=part[0] and k not in addon]+[q for k,q in donor.items() if k!=part[0]]
        bb=np.array([[t.min((0,1)),t.max((0,1))] for _,_,t in pool])
        rows=[]
        for dl in np.linspace(end,0,int(end/.5)+1):
            tri=part[2]+np.eye(3)[axis]*dl
            a,b=tri.min((0,1)),tri.max((0,1))
            bad=[]
            for j in np.flatnonzero(np.all(bb[:,0]<b,axis=1)&np.all(bb[:,1]>a,axis=1)):
                w=H.first([(part[0],part[1],tri)],[pool[j]])
                if not w:continue
                if R4.type_pair(w):continue
                if part[0]==R8.OEM_NEW and pool[j][0] in authorized:
                    q=np.array(w['point_native_mm'])
                    if np.linalg.norm(q[[0,2]]-[96.,-24.])<=2.41:continue
                bad.append(w)
            rows.append(dict(offset_mm=float(dl),new_strict=bad))
        row=dict(component=part[0],feed_direction_before_seat='+'+'XYZ'[axis],sample_step_mm=.5,samples=len(rows),tray_drop_mm=dp,
                 steps=note,explicit_original_platform_parts_omitted_temporarily=sorted(omit),new_parts_added_after=sorted(addon),
                 blocked=[x for x in rows if x['new_strict']])
        proofs.append(row)
        print(part[0],len(row['blocked']),'/',row['samples'],flush=True)
        t=out.with_suffix('.tmp');t.write_text(json.dumps(dict(status='HOLD_STILL_BENCH_ONLY',planned_order_not_physical_acceptance=True,
          no_clamp_or_motor=True,original_offsets_still_require_real_pin_force=True,
          one_long_axle_not_two=True,main_parts=stock,critical_paths=proofs),indent=2)+'\n');t.replace(out)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    a.add_argument('--out',type=Path,default=D/'twin-8184-r8-install-route.json')
    p=a.parse_args();prep(p.baseline,p.stock_sources,p.out)
