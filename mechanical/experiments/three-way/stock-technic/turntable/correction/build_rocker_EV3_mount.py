#!/usr/bin/env python3
"""Second OEM 95658: nominal right four-bar drive mounts at its two real X-facing forward lugs."""
from collections import Counter
import csv, json
from itertools import combinations
import numpy as np
import verify_right_PQ_replacement as p
from native_check import bounds,crossing,gap
b=p.b;d=b.d
normal_X_vertical=b.b.qmul(d.rot('x',90),d.rot('z',-90))
crossblock_XY=d.rot('x',-90)
H='99550c01.dat'; O='99617c01.dat'

def build():
    nd,scope,_,_,_,_=p.build()
    mount=[];mates={}
    def add(n,k,P,q=d.I,color=72):
        assert str(k)+'.dat' in b.ac.RAW
        nd[n]=dict(id=n,parent='frame',position=list(P),quaternion=q,partId=str(k),meshId=str(k)+'.dat',includeInBom=True,color=color)
        mount.append(n);return n
    def mate(i,j,rule):
        mates[frozenset((i,j))]=rule
    for z in (-64,-80):
        lug=add(f'rocker-lug-pull-{z}',32316,(104,-88,z),normal_X_vertical)
        pin=add(f'rocker-lug-pin-{z}',2780,(108,-72,z),d.I,0)
        mate(pin,lug,'factory 1L peg each half')
        mate(pin,'motor-rocker','native forward lug X')
        a=add(f'rocker-base-turn-block-{z}',6536,(72,-96,z),crossblock_XY)
        q=add(f'rocker-base-pin-{z}',2780,(72,-92,z+8),d.rot('z',90),0)
        mate(q,a,'native pin bore Y to base')
        mate(q,'foundation-low-72--88','stock 15L existing foundation normal Y hole')
        sh=add(f'rocker-mount-7L-X-{z}',44294,(88,-96,z),d.I,0)
        mate(sh,a,'coaxial X keyed hole')
        mate(sh,lug,'coaxial X round side hole')
        for x in (80,88,96):
            k=add(f'rocker-mount-1L-sleeve-{x}-{z}',3713,(x,-96,z),d.rot('y',90),7)
            mate(sh,k,'8mm keyed axle spacer seats against next shoulder')
        for x in (66,110):
            k=add(f'rocker-mount-half-cap-{x}-{z}','32123a',(x,-96,z),d.rot('y',90),0)
            mate(sh,k,'axial stock half-bush retainer')
    return nd,scope,mount,mates

def check(nd,scope,mount,mates):
    case=b.mv(nd['motor-rocker'],nd,k=H)
    K={k:b.mv(nd[k],nd) for k in mount}
    blocked={};meshes={}
    for k,A in K.items():
        w=crossing(case,A)
        if w:
            if k.startswith('rocker-lug-pin-') and abs(w[1]+72)<3.3 and abs(w[2]-nd[k]['position'][2])<3.3:
                meshes[k]=w
            else:blocked[k]=w
    hard={}
    fixed_scope={n for n,v in nd.items() if v.get('partId') and v['parent']=='frame' and n not in mount+['motor-rocker']}
    other={k:b.mv(nd[k],nd) for k in fixed_scope}
    for k,A in K.items():
        for j,B in {**K,**other}.items():
            if j==k or j in K and j<k or frozenset((k,j)) in mates or gap(A,B)>=-1e-7:continue
            w=crossing(A,B)
            if w:hard[k+' + '+j]=w
    shifted={}
    drive=[]
    # Each physical bore fits only when rotating with the keyed shaft; do not infer coupling by using a parked hole.
    for t in np.linspace(0,360,181):
        rot=d.rot('x',t)
        c0=case
        shaft=b.mv(nd['input-cross-shaft'],nd,{'crank':t})
        rocking={**nd['motor-rocker'],'quaternion':b.b.qmul(nd['motor-rocker']['quaternion'],rot)}
        hub=b.mv(rocking,nd,k=O)
        p0=crossing(shaft,c0)
        p1=crossing(shaft,hub)
        if p0 or p1:drive.append({'angle_deg':t,'shaft_case_crossing':p0,'shaft_hub_crossing':p1})
    return {'blocked_case_crossings':blocked,'expected_press_witnesses':meshes,'other_nonmating_fixed_crossings':hard,
            'nominal_synchronous_home_axis_spin_181_positions_crossings':drive,
            'right_mount_path':'OEM pair of X lugs → two 5L native pins/arms → dual 7L tie axles and solid 24 mm spacers → two right-angle stock mounts → existing 15L foundation',
            'physicalAcceptance':False,'torque_measured':False}

def main():
    nd,scope,mount,mates=build();out=check(nd,scope,mount,mates)
    first=['frame','crank-root','motor-rocker','input-cross-shaft','foundation-low-72--88']
    b.b.write_mpd([nd[k] for k in first+mount],b.b.joints(),b.ac.RAW,b.here/'rocker-EV3-mount-study.mpd',{})
    with (b.here/'rocker-EV3-mount-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','count']);w.writerows(sorted(Counter(nd[k]['partId'] for k in first+mount if nd[k].get('partId')).items()))
    (b.here/'rocker-EV3-mount-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:(len(v),v[:2]) if isinstance(v,list) else v for k,v in out.items()},flush=True)
if __name__=='__main__':main()
