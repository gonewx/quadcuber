"""Full signed 5deg exact vertex-triangle sweep of the staggered native seat."""
from pathlib import Path
from itertools import product
import argparse,json
import r8_front_41677 as V
import r8_staggered_true_key_bridge as R
import r8_front_batched_sweeps as B
D=Path(__file__).resolve().parent
def quick(m,F,guide):
    y=[F.points(q) for q in m]
    return y,B.pack(y)
def run(o):
    F=V.Fit(o.baseline,o.stock_sources)
    bed=F.workshop(48.8)+F.neighbours('plate')
    ext=bed
    b= B.pack(ext)
    r=dict(signed_angles_deg=list(range(-180,181,5)),stage_s_mm=[0,8,16],
           unknown_actual_drive_torque=True,profile='Same exact triangles/EPS as prior stock mesh equations; every new shape checked with old stock rotor, original R stand, low tray/base and three bare neighbors.',
           source_bench_commit=V.S.COMMIT, results=[], status='HOLD_COMBINED_SIGNED_ACTUAL_CUBE_INTRUSION_CANNOT_PASS')
    for s in (0.,8.,16.):
        a,n,c=R.model(F,s,0.)
        e,bb=quick(n,F,None)
        ans=[]
        for z in range(-180,181,5):
            a,_,c=R.model(F,s,z)
            b0=[F.points(p) for p in a]; b1=[F.points(p) for p in c]
            whitelist=frozenset(frozenset((x[0],y[0])) for x in b0+b1 for y in b1 if R.resolved_pair(x[0],y[0]))
            k=B.first(b1,b0,F.H,ignore=whitelist) or B.first(b1,b1,F.H,ignore=whitelist)
            w=[q[:3] for q in V.S.direct(c,F.H,104.,90.)]
            out=B.first(w,e,F.H,boxes=bb) or B.first(w,ext,F.H,boxes=b) if k is None else None
            ans.append(dict(phi_deg=z,internal_hard_witness=k,external_hard_witness=out))
        bad=[x for x in ans if x['internal_hard_witness'] or x['external_hard_witness']]
        r['results'].append(dict(s_mm=s,poses=ans,blocked_count=len(bad),total_poses=len(ans)))
        V.guardar(o.out,r)
        print(s,len(bad),'/',len(ans),bad[0] if bad else None,flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    a.add_argument('--out',type=Path,default=D/'R8-staggered-signed-complete-sweep.json')
    run(a.parse_args())
