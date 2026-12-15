"""Same native shapes as front trials; mesh prefilter and first-hit output."""
from pathlib import Path
from itertools import product
import argparse,json
import numpy as np
import r8_front_41677 as N
import r8_front_inward_41677 as I
import fast_triangle_same_strict_eps as FTri
D=Path(__file__).resolve().parent

def pack(q):
    return np.array([[t.min((0,1)),t.max((0,1))] for _,_,t in q])
def first(K,L,H,boxes=None,ignore=frozenset(),limit=True):
    b=pack(L) if boxes is None else boxes
    for i,k in enumerate(K):
        n,p,t=k; lo,hi=t.min((0,1)),t.max((0,1))
        use=np.flatnonzero(np.all(b[:,0]<hi,axis=1)&np.all(b[:,1]>lo,axis=1))
        for j in use:
            m,d,T=L[j]
            if n==m or frozenset((n,m)) in ignore:continue
            if K is L and j<=i:continue
            cross=FTri.mesh_cross(t,T)
            if cross is not None:
                return dict(actual_pair=[n,m],part_ids=[p,d],native_point_mm=cross[0].tolist(),triangle_indices=list(map(int,cross[1:])))
    return None

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D.parent/N.S.STOCK)
    p.add_argument('--out',type=Path,default=D/'R8-two-front-native-sweeps-batched-strict.json')
    o=p.parse_args()
    F=N.Fit(o.baseline,o.stock_sources)
    check_old=F.H.TREE.mesh_cross
    frame=F.workshop(48.8)
    flank=F.neighbours('plate')
    trayboxes=pack(frame); otherboxes=pack(flank)
    permit=set()
    for e in 'PN':
        for x,y in [('41677-front-','twin-rail-'),('41677-front-','front-axial-2L-32062-'),
                    ('front-6536-','front-axial-2L-32062-'),('front-6536-','rubber-eye-cross-2L-32062-'),
                    ('actual-45590-contact-','rubber-eye-cross-2L-32062-')]:
            permit.add(frozenset((x+e,y+e)))
    raw=N.additions; bases={}
    ans=dict(used_only_R8_pin_donor=True,scope='Exact native sampled first witnesses. If own rigid hit exists, external scope skipped. Stator 0/8/16, roll -180..180 every5 deg. “Full” includes native stock 45590 with no locked angle.',
            native_strict_mode='Batched AABB exact segment/triangle test with stored source epsilon 1e-7; first witness ordering may change', certified_continuous_clearance=False,no_motor_or_free_cube_safe=True,results=[])
    bob=[(lab,variant,fn) for lab,fn in (('inward30',I.inward),('outboard90',raw)) for variant in ('plate','full')]
    for name,k,fn in bob:
        N.additions=fn
        beta=N.normal_calibration(F)
        for s in (0.,8.,16.):
            records=[]
            for phi in range(-180,181,5):
                core,feet,a=F.body(s,phi,beta,k)
                n=[F.points(q) for q in a]
                key=(s,phi)
                if key not in bases:
                    x=[F.points(q) for q in core]
                    feet0=[F.points(q) for q in feet]
                    bases.clear(); bases[key]=x,pack(x),feet0,pack(feet0)
                x,r,foot,footbox=bases[key]
                hit=first(n,x,F.H,boxes=r,ignore=permit)
                if hit is None:hit=first(n,n,F.H,ignore=permit)
                ext=None
                if hit is None:
                    w=[q[:3] for q in N.S.direct(a,F.H,104.,90.)]
                    ext=first(w,foot,F.H,boxes=footbox) or first(w,frame,F.H,boxes=trayboxes) or first(w,flank,F.H,boxes=otherboxes)
                records.append(dict(phi=phi,own_unmated_first=hit,external_first=ext,external_check_skipped_due_own_hit=hit is not None))
            row=dict(layout=name,part_set=k,s=s,real_beta_deg=beta,sample_checks=records,
                     total_samples=len(records),hard_hits=sum(bool(z['own_unmated_first'] or z['external_first']) for z in records))
            ans['results'].append(row)
            N.guardar(o.out,ans)
            print(name,k,s,row['hard_hits'],'/',len(records),flush=True)
