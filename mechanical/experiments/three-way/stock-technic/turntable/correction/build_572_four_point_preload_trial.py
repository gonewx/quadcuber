#!/usr/bin/env python3
"""OEM moving 41677 transfer pawls + mounted neutral 45590 on both driven ends."""
from collections import Counter
from pathlib import Path
import csv,hashlib,json
import numpy as np
from native_check import crossing,bounds,gap
import screen_572_driven_end_bayonets as drive
from screen_551_independent_preload_lanes import H,b,d,f
ASSET=Path(__file__).resolve().parent/'geekservo-fit'/'drive-assets'/'41677.dat'
LDRAW_SHA='3f191b47ab7e31b425a4b8bd96e3b2ddb4216d703b5f579d0e9b60202b1ca071'
OUT=H/'drive-end-n2'
def lay():
    S,_,old,AP=drive.build()
    c=ASSET.read_bytes()
    assert hashlib.sha256(c).hexdigest()==LDRAW_SHA
    b.ac.RAW['41677.dat']=['0 FILE 41677.dat',*c.decode('utf-8-sig').splitlines()]
    M={**AP};N=[]
    z90=d.rot('y',90);y90=d.rot('z',90)
    def k(n,p,xyz,q,jaw):
        S[n]=f(p,xyz,q,jaw,n);N.append(n);return n
    def m(a,j):M[frozenset((a,j))]='stock cross axle or pin fit; no designed load sign presumed'
    for sign in (1,-1):
        lower=sign==1
        name='low' if lower else 'high'
        jaw='jaw-right' if lower else 'jaw-left'
        pin=f'TAIL-exterior-2L-cross-18651-{name}'
        old=f'TAIL-instrumented-collar-{name}'
        del S[old];M={k:v for k,v in M.items() if old not in k}
        yy=32 if lower else 64
        # The genuine 0.5L 41677 ends both have axle bores. First end sits
        # exactly in the existing detachable collar interval. Second
        # projects forward +8 Z rather than competing with the Y-guide.
        blade=k(f'DRV-oem-thin-pawl-{name}',41677,[19*sign,yy,-52],d.rot('y',180),jaw)
        m(blade,pin)
        coreY=26 if lower else 70
        q=d.rot('x',-90)
        if lower:q=b.b.qmul(d.rot('y',180),q)
        elastic=k(f'DRV-native-45590-neutral-{name}',45590,[19*sign,coreY,-44],q,jaw)
        shaft=k(f'DRV-pawl-to-first-spring-eye-{name}',32062,[19*sign,28 if lower else 68,-44],y90,jaw)
        m(shaft,blade);m(shaft,elastic)
        # Reaction returns to this jaw's pre-existing 15L moving spine
        # through a separately pinned outside connector and a true 7L brace.
        # Before this revision a rear (z=-68) moving bracket would enter the
        # fixed guide axle. Route to a genuine forward plate without sharing
        # the driven cross clamp: one 3L pin spans 3 stock layers in Z.
        cY=24 if lower else 72
        Zb=d.rot('z',-90 if lower else 90)
        pbase=16 if lower else 80
        brace=k(f'DRV-separate-draw-brace-{name}',43857,[7*sign,pbase,-44],d.rot('y',90),jaw)
        elbow=k(f'DRV-brace-6536-{name}',6536,[3*sign,cY,-44],Zb,jaw)
        bp=k(f'DRV-brace-to-oem-boom-{name}',6558,[-5*sign,cY,-52],z90,jaw)
        tc=k(f'DRV-3L-forward-bridge-sleeve-{name}',3713,[-5*sign,cY,-52],d.I,jaw)
        m(bp,elbow);m(bp,tc);m(bp,'LOW-co-moving-15L' if lower else 'HIGH-co-moving-15L')
        ax=k(f'DRV-bent-brace-axle-{name}',4519,[3*sign,20 if lower else 76,-44],y90,jaw)
        m(ax,brace);m(ax,elbow)
        for capY in ([10,30] if lower else [66,86]):
            z=k(f'DRV-bent-brace-endcap-{name}-{capY}','32123a',[3*sign,capY,-44],d.rot('x',90),jaw)
            m(ax,z)
        u=k(f'DRV-second-spring-eye-key-{name}',4519,[11*sign,21 if lower else 75,-44],y90,jaw)
        m(u,elastic);m(u,brace)
        for capY in ([10,32] if lower else [64,86]):
            z=k(f'DRV-adjustable-measure-collar-{name}-{capY}','32123a',[11*sign,capY,-44],d.rot('x',90),jaw)
            m(u,z)
    return S,N,M

def audit(S,N,M):
    A={k:b.mv(n,S) for k,n in S.items() if n.get('meshId') and n['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion')}
    L={k:bounds(p) for k,p in A.items()}
    def v(k):return (1 if S[k]['parent']=='jaw-right' else -1 if S[k]['parent']=='jaw-left' else 0)
    bd={};ok={};done=set()
    for i in N:
        for j in A:
            p=frozenset((i,j))
            if i==j or p in done:continue
            done.add(p);a,t=L[i];l,q=L[j];d0=v(i)-v(j)
            if np.maximum(a+[min(0,12*d0),0,0]-q,l-t-[max(0,12*d0),0,0]).max()>=-1.e-7:continue
            for xx in np.linspace(0.,12.,49) if d0 else [0.]:
                if w:=crossing(A[i]+[xx*d0,0,0],A[j]):
                    (ok if p in M else bd)[i+' + '+j]={'q_mm':float(xx),'witness_mm':w};break
    return {'strict_nonmating_native':bd,'stock_native_mating_part_witnesses':ok,'sampled_slide_positions':49}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    S,N,M=lay()
    a=audit(S,N,M)
    o=dict(**a,physicalAcceptance=False,automaticPoweredRelease=False,actual_elastomer_force_or_shear_not_measured=True,
       oem_thin_41677_asset=dict(direct_source='https://library.ldraw.org/library/official/parts/41677.dat',sha256=LDRAW_SHA,license='CC BY 4.0, Orion Pobursky'),
       installed_arm_scope='Opposed genuine stock moving braces and neutral OEM elastomer bodies at both driven and existing free ends. Candidate with any hard hits is rejected. Clamp collar friction, axial positive retention, biased displacement and loaded release require independent physical evidence.')
    (OUT/'572-four-point-preload-trial-proof.json').write_text(json.dumps(o,indent=2)+'\n')
    O=[];todo=set(S)
    def add(k):
        if k not in todo:return
        if S[k]['parent']:add(S[k]['parent'])
        O.append(S[k]);todo.remove(k)
    for k in sorted(todo):add(k)
    b.b.write_mpd(O,b.b.joints(),b.ac.RAW,OUT/'572-four-point-preload-trial.mpd',{})
    with (OUT/'572-four-point-preload-added-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['oem','count']);w.writerows(sorted(Counter(S[k]['partId'] for k in N).items()))
    print('strict',a['strict_nonmating_native'],'mate count',len(a['stock_native_mating_part_witnesses']),flush=True)
if __name__=='__main__':main()
