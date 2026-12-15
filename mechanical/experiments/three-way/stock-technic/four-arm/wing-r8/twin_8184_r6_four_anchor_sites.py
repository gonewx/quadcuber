"""Which actual existing platform holes could retain R6-style twin Y posts."""
from pathlib import Path
from itertools import combinations,product
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_two_real_base_axes_r4 as R4
import twin_8184_two_real_base_axes_r5 as R5

D=Path(__file__).resolve().parent

def anchors(H,F,L):
    old=F.B.frame_parts()
    pivot=F.B.pivot_parts()
    R=H.M.ARM_ROT['R']
    r=[]
    for arm,x,y in product('RLFB',(96.,104.),(112.,120.,128.)):
        M=H.M.ARM_ROT[arm]@R.T; target=M@[x,y,-32.]
        candidates=[]
        for q in old:
            for v,j in L.holes(q.name):
                t=q.rot@v+q.pos*.4
                if np.allclose(t,target,atol=1.e-7) and abs((q.rot@j)[1])>.9999:
                    candidates.append(dict(native_id=q.note,part=q.name,coaxial=candidates==[]))
        occupied=[]
        for q in pivot:
            c=q.pos*.4;T=q.rot
            if np.allclose(c[[0,2]],target[[0,2]]) and q.note.startswith('mount post '):
                occupied.append(dict(native_id=q.note,part=q.name,nominal_centre=c.tolist()))
        r.append(dict(arm=arm,world_X_Y_W_mm=target.tolist(),relative_X_Y_W_mm=[x,y,-32.],original_Y_holes=candidates,
                      existing_same_axis_axles=occupied))
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    p.add_argument('--out',type=Path,default=D/'twin-8184-r6-four-base-holes-scout.json')
    d=p.parse_args()
    H,F,L,_=S.source(d.baseline,d.stock_sources)
    ax=P.asset(H)
    raw=(d.stock_sources/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==P.BLOB
    n,k=R5.shortened(H,S.pose(raw,H))
    R=S.direct(n,H,104.,90.)
    M=H.M.ARM_ROT['R'].T
    v={a:[(a+':'+q[0],q[1],q[2]@(H.M.ARM_ROT[a]@M).T) for q in R] for a in 'RLFB'}
    native=anchors(H,F,L)
    out=dict(status='NO_FOUR_WING_ATTACHMENT_APPROVED',axes_in_existing_base=native,bare_donor_pose_contact_pairs={},
        meaningful_warning='Actual printed Y bore matches are not a fastener or approved fit. R6 itself assembled only on R. Four mirrored donor tests omit new stands and unchanged walls; separately name wall+platform probes.')
    for a,b in combinations('RLFB',2):
        out['bare_donor_pose_contact_pairs'][a+b]=H.first(v[a],v[b])
    out['bare_donor_to_current_unmodified_platform']={}
    for a in v:
        tray=[q[:3] for q in F.fixture(48.8) if q[0] not in (R4.REPLACED_ONLY if a=='R' else set())]
        out['bare_donor_to_current_unmodified_platform'][a]=H.first(v[a],tray)
    d.out.write_text(json.dumps(out,indent=2)+'\n')
    print('actual platform bore stations ',sum(bool(x['original_Y_holes']) for x in native),'/',len(native),flush=True)
    for a in v:
        print(a,out['bare_donor_to_current_unmodified_platform'][a],flush=True)
if __name__=='__main__':main()
