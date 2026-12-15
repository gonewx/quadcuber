#!/usr/bin/env python3
"""OEM 3673 crown supports in true original holes. Optional CAD, not installed or powered."""
from collections import Counter
from pathlib import Path
import csv,json
import numpy as np
from native_check import crossing,bounds
import build_opposed_12_fixture as opposed
b=opposed.b
d=b.d
H=Path(__file__).resolve().parent
ROOT=('frame','center-y','center-z','coupler','jaw-left','jaw-right','jaw-pinion','jaw-12t','jaw-rack-right','jaw-rack-left')
SWAP=('jaw-rack-right','jaw-rack-left','positive-floating-pull-right','positive-floating-pull-left')
Y=(32,64)
PIN=d.rot('y',90)
WIDE=8.8
C=[.5,.5,.5,.5]

def native(S):
    remove=[j for j in S if 'outward-datum' in j or j.startswith('fixed-datum-pin-')]
    for k in remove:del S[k]
    S['jaw-rack-right']['position']=[-5,48-WIDE,-52]
    S['jaw-rack-left']['position']=[5,48+WIDE,-52]
    for key,sign in (('positive-floating-pull-right',-1),('positive-floating-pull-left',1)):
        p=S[key]['position']
        S[key]['position']=[p[0],p[1]+.4*sign,p[2]]
    fits={}
    def add(k,p,x,y,z,rot=C):
        assert str(p)+'.dat' in b.ac.RAW
        S[k]=dict(id=k,partId=str(p),meshId=str(p)+'.dat',position=[x,y,z],quaternion=rot,parent='coupler',color=72,includeInBom=True)
        return k
    for y in Y:
        card=add(f'wide-crown-centre-{y}',32316,0,y,-60)
        rear=add(f'wide-crown-rear-{y}',32525,0,y,-68)
        for x in (-8,8):
            k=add(f'wide-crown-body-tie-{x}-{y}',2780,x,y,-64,PIN)
            for j in (card,rear):fits[frozenset((j,k))]='stock friction pin in both adjacent native plates'
        # Lower ±32 has no receiving bore: inspect the actual asymmetric 32526.
        for x in ((-24,24) if y==32 else (-32,32)):
            k=add(f'wide-crown-outer-tie-{x}-{y}',2780,x,y,-64,PIN)
            fits[frozenset((k,rear))]='rear plating bore'
            fits[frozenset((k,f'fixed-3191-L-{24 if x>0 else -24}'))]='matching native 32526 receiver'
        for x in ((-16,0,16) if y==32 else (-24,-16,0,16,24)):
            k=add(f'wide-crown-smooth-pin-{x}-{y}',3673,x,y,-56,PIN)
            fits[frozenset((k,card if abs(x)<24 else f'fixed-3191-L-{x}'))]='native smooth pin register'
    return S,fits,remove

def audit():
    S,fits,_=native(opposed.build()[0])
    new=[k for k in S if k.startswith('wide-')]
    physical={k:b.mv(n,S) for k,n in S.items() if n.get('partId')}
    ab={k:bounds(t) for k,t in physical.items()}
    mov=lambda k:12 if S[k]['parent']=='jaw-right' else -12 if S[k]['parent']=='jaw-left' else 0
    bad={};joints={};tested=0;done=set()
    for i in new:
        for j in physical:
            pair=frozenset((i,j))
            if i==j or pair in done:continue
            done.add(pair)
            A,B=ab[i],ab[j];dv=mov(j)
            if np.maximum(A[0]-B[1]-[max(0,dv),0,0],B[0]+[min(0,dv),0,0]-A[1]).max()>-1e-7:continue
            tested+=1
            for q in np.linspace(0,1,49) if dv else [0.]:
                if (p:=crossing(physical[i],physical[j]+[q*dv,0,0])) is not None:
                    (joints if pair in fits else bad)[i+' + '+j]={'qmm':q*12,'witness_mm':p}
                    break
    assert all(any(k in i and 'fixed-3191' in i for i in joints) and any(k in i and 'wide-crown-rear' in i for i in joints) for k in new if k.startswith('wide-crown-outer-tie-')), 'Do not float an unpinned side'
    contacts={}
    for rack,y,si in (('jaw-rack-right',32,1),('jaw-rack-left',64,-1)):
        vs=[physical[k] for k in new if k.startswith('wide-crown-smooth-pin-') and k.endswith(f'-{y}')]
        cnt=[sum(crossing(physical[rack]+[float(q)*si,-.02*si,0],v) is not None for v in vs) for q in np.linspace(0,12,121)]
        contacts[rack]={'min_true_0p02_outward_probe_contacts':min(cnt),'unsupported_q_samples':sum(i<2 for i in cnt)}
    return S,new,dict(physicalAcceptance=False,hasPreload=False,hasSensors=False,new_stock_parts=len(new),nominal_spacing_mm=8.8,
             native_fits_both_sides_all_ties=True,narrow_candidate_pairs=tested,static_or_49_jaw_pose_strict_crossings=bad,intended_pin_witnesses=joints,radial_gauge_contact_probe=contacts)

def main():
    S,new,p=audit()
    K=list(ROOT)+['fixed-3191-L--24','fixed-3191-L-24']+new
    N=[S[k] for k in K]
    c=Counter(n['partId'] for n in N if n.get('partId'))
    b.b.write_mpd(N,b.b.joints(),b.ac.RAW,H/'wide-rack-cartridge.mpd',{})
    with (H/'wide-rack-cartridge-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','qty']);w.writerows(sorted(c.items()))
    p.update(total_coupon_parts=sum(c.values()))
    (H/'wide-rack-cartridge-proof.json').write_text(json.dumps(p,indent=2)+'\n')
    print({k:v for k,v in p.items() if k!='intended_pin_witnesses'})
if __name__=='__main__':main()
