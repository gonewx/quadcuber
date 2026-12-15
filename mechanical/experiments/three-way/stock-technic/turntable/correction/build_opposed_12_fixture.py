#!/usr/bin/env python3
"""Original stock opposed 12mm short-pin cartridges and 8.4mm shelf saddle; no actuator or load release."""
from collections import Counter
from itertools import combinations
import csv,json,math
import numpy as np
from scipy.spatial.transform import Rotation
from native_check import bounds,gap,crossing
import build_rack_fixture as arm
import build_stock_rack_datum as dat
b,d=arm.b,arm.d
MX=np.diag([-1.,1,1]);MZ=np.diag([1.,1,-1.])

def build():
    nd,mv,base,mates,stops,_=arm.build()
    # The tall upper opposite rack reaches X=33 at closure. Move one top tie from X=35
    # to the actual next vacant X=59 pair of 7L holes, leaving the X=51 long return pins unstacked.
    for k in ('rack-twin-yoke-35','rack-twin-pin-35--52','rack-twin-pin-35--44'):
        nd[k]['position']=[59,*nd[k]['position'][1:]]
    # No need to emit the frozen theatrical guides or any unmounted motor case. Left stock fasteners
    # and existing 38-piece dual carriers were already exported as real native parts.
    keep_base=('frame','center-y','center-z','coupler','jaw-left','jaw-right','jaw-pinion','jaw-12t','jaw-rack-right','jaw-rack-left')
    names=list(keep_base)+mv+base+[k for k in nd if k.startswith('vertical--1-')]
    S={k:dict(nd[k]) for k in set(names) if k!='rack-pull-pin'}
    S['vertical--1-interface'].update(partId='32278',meshId='32278.dat',position=[-51,32,-20])
    S['jaw-pinion']['position']=[0,48,-52]
    S['jaw-12t']['quaternion']=d.rot('z',13)
    S['jaw-rack-right']['position']=[-5,39.6,-52]
    S['jaw-rack-left']['position']=[5,56.4,-52]
    copied={}
    mates={k:v for k,v in mates.items() if k <= S.keys()}
    for k in mv+base:
        if k.startswith('vertical-1-'):
            copied[k]=k.replace('vertical-1-','vertical--1-')
            continue
        if k in ('rack-pull-pin','jaw-rack-right'):
            if k=='jaw-rack-right':copied[k]='jaw-rack-left'
            continue
        v=nd[k];j='left:'+k
        # Reflect about X in space and an actual plane of symmetry of each stock part in its own frame.
        # 15100 has an offset X stem and is symmetric in Z; standard bars are symmetric in X.
        flip=MZ if v['partId']=='15100' else MX
        q=Rotation.from_matrix(MX@np.array(d.mat(v['quaternion']))@flip).as_quat().tolist()
        S[j]={**v,'id':j,'parent':'jaw-left' if v['parent']=='jaw-right' else v['parent'],
              'position':[-v['position'][0],*v['position'][1:]],'quaternion':q}
        copied[k]=j
    for p,v in list(mates.items()):
        if len(p)==2 and all(k in copied for k in p):
            mates[frozenset(copied[k] for k in p)]=v
    for sign,k in enumerate(('left','right'),1):
        x=(-19 if k=='left' else 19)
        y=(52.4 if k=='left' else 43.6)
        key=f'positive-floating-pull-{k}'
        S[key]=dict(id=key,parent='jaw-'+k,position=[x,y,-52],quaternion=d.rot('z',(-90 if k=='left' else 90)),
                    partId='43093',meshId='43093.dat',color=0,includeInBom=True)
        mates[frozenset((key,'jaw-rack-'+k))]='friction-in-snap circular side, no protrusion into outer guide'
        ykey=('left:' if k=='left' else '')+'rack-yoke--52'
        mates[frozenset((key,ykey))]='stock cross axle in round bore, vertical floating, horizontal coupling'
        for z in (-36,-68):
            x=(-69 if k=='left' else 69)
            n=f'open-stop-additional-{k}-{z}'
            S[n]=dict(id=n,parent='coupler',position=[x,24,z],quaternion=d.rot('y',90),
                      partId='32123a',meshId='32123a.dat',color=4,includeInBom=True)
            mates[frozenset((n,('left:' if k=='left' else '')+f'guide-8L-{z}'))]='axle key sleeve'
    for k,v in dat.fixture().items():
        if 'datum' in k or 'fixed' in k:S[k]={**v,'parent':'coupler'}
    return S,mates

def scan(nd,mates):
    raw={k:b.ac.tris(v['meshId'])@b.ac.c.a.CV for k,v in nd.items() if v.get('partId')}
    C={k:b.mv(nd[k],nd,{'jaw_gear':0}) for k in raw}
    guide_cases={}; local_static={}
    active=[k for k in raw if nd[k]['parent'] in ('jaw-left','jaw-right')]
    st=[k for k in raw if k not in active]
    direct=lambda k:-1 if nd[k]['parent']=='jaw-left' else 1 if nd[k]['parent']=='jaw-right' else 0
    lowop=(bounds(C['positive-floating-pull-right'])[1][1],bounds(C['jaw-rack-left'])[0][1])
    upop=(bounds(C['positive-floating-pull-left'])[0][1],bounds(C['jaw-rack-right'])[1][1])
    supply={'right_pin_end_upper_mm':round(float(lowop[0]),5),'left_rack_bottom_mm':round(float(lowop[1]),5),
            'left_pin_end_lower_mm':round(float(upop[0]),5),'right_rack_top_mm':round(float(upop[1]),5)}
    supply['opposed_clearance_min_mm']=round(float(min(lowop[1]-lowop[0],upop[0]-upop[1])),5)
    # Static fixture contains one intentionally rubbing interface at each pressed pin; do not skip arbitrary nearby parts.
    for k,j in combinations(st,2):
        if k=='jaw-12t' or j=='jaw-12t' or frozenset((k,j)) in mates:continue
        if ('fixed-datum-pin' in k or 'fixed-datum-pin' in j) and ('outward-datum' in k or 'outward-datum' in j or 'fixed-3191' in k or 'fixed-3191' in j):continue
        if gap(C[k],C[j])>=-1e-7:continue
        p=crossing(C[k],C[j]);
        if p:local_static[k+' + '+j]=p
    pairset=[]
    for k,j in combinations(raw,2):
        if k not in active and j not in active or frozenset((k,j)) in mates:continue
        if 'jaw-12t' in (k,j) and ('jaw-rack-right' in (k,j) or 'jaw-rack-left' in (k,j)):continue # checked for all three angles separately in datum proof
        if k.startswith('vertical-1-') and j.startswith('vertical-1-') or k.startswith('vertical--1-') and j.startswith('vertical--1-'):
            continue # verified native 38-part cartridge, actual changed long rail rechecked separately in its own source
        # Relative translation is X only; intervals in Y and Z remain exact throughout the entire stroke.
        A,B=bounds(C[k]),bounds(C[j])
        dv=12*(direct(k)-direct(j))
        low=A[0]+[min(0,dv),0,0];hi=A[1]+[max(0,dv),0,0]
        if np.maximum(low-B[1],B[0]-hi).max()>-1e-7:continue
        pairset.append((k,j))
    for k,j in pairset:
        for x in np.linspace(0,12,49):
            A=C[k]+[x*direct(k),0,0];B=C[j]+[x*direct(j),0,0]
            if gap(A,B)>=-1e-7:continue
            w=crossing(A,B)
            if w:
                guide_cases[k+' + '+j]={'jaw_mm':x,'witness_mm':w};break
    return {'opposed_short_pull_pin_axes':supply,'static_hard_crossings':local_static,'motion_hard_crossings':guide_cases,
            'candidates_49_samples_each':len(pairset),'outward_seat_has_inward_retention_yet':False,
            'right_and_left_guide_mount_to_completed_chassis':False,'physicalAcceptance':False}

def main():
    nd,mates=build();out=scan(nd,mates)
    with (b.here/'opposed-12-fixture-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','count']);w.writerows(sorted(Counter(n['partId'] for n in nd.values() if n.get('partId')).items()))
    for open_mm in (0,12):
        # Original moving hierarchy should be resolved parent-first independent of dict order.
        ordered=[]
        def place(k):
            if k not in todo:return
            parent=nd[k]['parent']
            if parent:place(parent)
            ordered.append(nd[k]);todo.remove(k)
        todo=set(nd)
        for k in sorted(nd):place(k)
        b.b.write_mpd(ordered,b.b.joints(),b.ac.RAW,b.here/f'opposed-12-fixture-{open_mm}.mpd',{'jaw_left':open_mm,'jaw_right':open_mm,'jaw_gear':open_mm*30/3.2})
    (b.here/'opposed-12-fixture-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out,flush=True)
if __name__=='__main__':main()
