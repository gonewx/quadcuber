"""True 41677 / 6536 / 45590 staged mating and reverse geometric removal."""
from pathlib import Path
from itertools import product
import argparse,json,numpy as np
import r8_front_41677 as F
D=Path(__file__).resolve().parent

def approach(f,R,M,vec,skip):
    n=[(x[0],x[1],x[2]+vec) for x in R]
    out=[]
    for x in n:
        for y in M:
            if frozenset((x[0],y[0])) in skip:continue
            if np.any(x[2].min((0,1))>y[2].max((0,1))) or np.any(y[2].min((0,1))>x[2].max((0,1))):continue
            z=f.H.first([x],[y])
            if z:out.append(z);break
        if out:break
    return out

def run(p):
    F0=F.Fit(p.baseline,p.stock_sources)
    beta=F.normal_calibration(F0)
    ans=dict(status='HOLD_NO_FINAL_HANDOFF_OR_PHYSICAL_VALIDATION',no_force_and_no_fabricated_mounts=True,
       stage_sequence='Seat naked 41677 first, then real key+angle adapter, then rubber, then transverse axle. Each independent unpowered insertion; no future move approved.',
       actual_three_s_install_checks=[],removal='Same chosen insertion path in reverse only if exact parts/relative jig unchanged; no physical clips or preload force modeled.')
    for s in (0.,8.,16.):
        stock,foot,added=F0.body(s,0.,beta,'full')
        base=[F0.points(q) for q in stock]
        d={q['id']:F0.points(q) for q in added}
        z=[]
        know=[p for p in product('PN',range(4))]
        live=list(base)
        for side,k in know:
            # Attach one side at a time to measure actual contacts and retain
            # the already fixed other side.
            sym=1. if side=='P' else -1.
            if k==0:
                keys=['41677-front-']; v0=np.array([16.,0.,0.]); allow=[('41677-front-','twin-rail-')]
            elif k==1:
                keys=['front-6536-','front-axial-2L-32062-']; v0=np.array([16.,0.,0.])
                allow=[('front-axial-2L-32062-','41677-front-'),('front-6536-','front-axial-2L-32062-')]
            elif k==2:
                keys=['actual-45590-contact-'];v0=np.array([0.,0.,-16.*sym]);allow=[]
            else:
                keys=['rubber-eye-cross-2L-32062-'];v0=np.array([0.,0.,-16.*sym])
                allow=[('rubber-eye-cross-2L-32062-','front-6536-'),('rubber-eye-cross-2L-32062-','actual-45590-contact-')]
            move=[d[g+side] for g in keys]
            skip={frozenset((q+side,r+side)) for q,r in allow}
            r=[]
            for q in np.linspace(1.,0.,33):
                v=q*v0;n=approach(F0,move,live,v,skip)
                r.append(dict(offset_local_uvw_mm=v.tolist(),hard_witness=n[0] if n else None))
            out=dict(stage=s,step=k,side=side,pieces=[q[1] for q in move],path_samples=len(r),
                     blocked_count=sum(q['hard_witness'] is not None for q in r),first_block=next((q for q in r if q['hard_witness']),None),
                     final_fit_reported_even_if_previous_part_failed=any(m['blocked_count'] for m in z))
            live.extend(move)
            z.append(out)
        print(s,[(k['side']+str(k['step']),k['blocked_count']) for k in z if k['blocked_count']],flush=True)
        ans['actual_three_s_install_checks'].append(dict(stage_s=s,measure_beta_deg=beta,
           native_fixed_real_joints=F0.engagement(beta,s),checks=z))
        F.guardar(p.out,ans)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=D.parent/F.S.STOCK)
    a.add_argument('--out',type=Path,default=D/'R8-front-41677-native-insertion.json')
    run(a.parse_args())
