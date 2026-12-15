"""R6 geometric lower bracing variant. R5's tray-side crossbrace is not reused."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_two_real_base_axes_r4 as R4
import twin_8184_two_real_base_axes_r5 as R5
D=Path(__file__).resolve().parent

def lower_brace(F,W=8.):
    m=[]
    for p0 in R4.design(F):
        p=p0.copy();id=p['id']
        if id in ('R-new-7L-outer-upright','R-inner-9L-moved-down-8'):
            p.update(part='32525.dat',xyz_mm=[p['xyz_mm'][0],96.,0.])
        elif id=='R-original-top-crossbrace-relocated-Y56':
            p['xyz_mm']=[p['xyz_mm'][0],128.,W]
        elif id.startswith('R-original-top-crossbrace-pin-'):
            p['xyz_mm']=[p['xyz_mm'][0],128.,W/2.]
        m.append(p)
    return m

def verify(H,L,F,q):
    d={x['id']:x for x in q}
    result=[]
    for s,x in [('R-new-7L-outer-upright',88.),('R-inner-9L-moved-down-8',72.)]:
        b=d[s]
        for id in (s,'R-original-top-crossbrace-relocated-Y56'):
            z=d[id]
            g=P.true_holes(L,z['part'],np.asarray(z['rot']),np.asarray(z['xyz_mm']),2,np.array([x,128.,0.]))
            assert g,(id,x)
            result.append(dict(geometric_role=id,centre_points=g,stock_kind=z['part'],actual_bore_axis='W',relocated_Y_mm=128.))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    p.add_argument('--out',type=Path,default=D/'twin-8184-r6-lower-brace.json')
    d=p.parse_args()
    H,F,L,_=S.source(d.baseline,d.stock_sources)
    ax=P.asset(H)
    raw=(d.stock_sources/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==P.BLOB
    original=S.pose(raw,H);qq,asset=R5.shortened(H,original)
    donor=[q[:3] for q in S.direct(qq,H,104.,90.)]
    eq=dict(status='HOLD_R_WING_ONLY_STIFFNESS_UNKNOWN',original_sourced_twin=S.COMMIT,new_model_never_claims_original_0p8=True,
       prior_R5_fail='do not use Y56 crossbrace on either W side',
       intent='keep wall intact and original true dual footing; move one top tie to Y128. Upright long-span deflection intentionally unproved despite geometry.',
       provenance_9L=asset,provenance_16L=ax,frames=[])
    for w in (8.,-8.):
        model=lower_brace(F,w);map0=verify(H,L,F,model)
        for drop in (0.,24.4,48.8):
            v=R4.scan(H,F,L,donor,model,drop)
            eq['frames'].append(dict(drop_mm=drop,side_mm=w,result=v,actual_shifted_stock_pin_map=map0))
            t=d.out.with_suffix('.tmp');t.write_text(json.dumps(eq,indent=2)+'\n');t.replace(d.out)
            print(w,drop,{k:z.get('no_pair_if_none',[p['parts'] for p in z.get('strict_nonmating',[])]) for k,z in v.items()},flush=True)
        eq['mount_parts_R_W'+str(w)]=model
    d.out.write_text(json.dumps(eq,indent=2)+'\n')
if __name__=='__main__':main()
