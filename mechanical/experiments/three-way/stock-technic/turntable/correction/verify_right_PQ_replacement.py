#!/usr/bin/env python3
"""Substitute real X-axis right P/Q hinges instead of keeping the original mutually intersecting plane."""
import json,subprocess
from collections import Counter
from itertools import combinations
from pathlib import Path
import csv
import numpy as np
import build_right_guide_adapter as a
from native_check import bounds,crossing,gap
b=a.b;R=b.d.rot('z',-90)

def build():
    nd,mov,bed,ad,fit,result=a.build()
    # Explicitly replace, never hide, the old wing and old right crank assembly in this generated local variant.
    removed=[]
    for k in list(nd):
        if k.startswith(('coupler-post-64-', 'coupler-upper-64-', 'coupler-tie-64-', 'coupler-pin-64-',
                         'carrier-side-64-', 'carrier-bridge-32-', 'follower-pin-72','follower-bush-72')):
            removed.append(nd.pop(k))
    # Q now occupies exactly the former 8 mm home spacer, nominal bore normal X.
    surrogate='adaptor-X-inner8--16'
    ad.remove(surrogate); removed.append(nd.pop(surrogate))
    nd['input-link-64'].update(position=[63,0,24],quaternion=R)
    nd['input-pin-64'].update(position=[67,0,48],partId='2780',meshId='2780.dat')
    nd['follower-link-72'].update(position=[79,0,40],quaternion=R)
    import build_keyed_input_coupon as key
    key_local=key.layout('legacy-7L')
    keynames=[]
    for k,v in key_local.items():
        if k.startswith('A-') and k!='A-shaft':
            nd[k]={**v,'parent':'crank-root'};keynames.append(k)
    al=['input-link-64','input-pin-64','follower-link-72','input-cross-shaft',*keynames]
    local=mov+bed+ad+al
    for p in (['input-pin-64','input-link-64'],['input-pin-64','adaptor-X-PQ-L'],
              ['adaptor-X-axle--16','follower-link-72'],
              ['A-transmit-offset-round','input-link-64'],['A-transmit-offset-round','A-keyed-and-offset-factory'],
              ['input-cross-shaft','A-keyed-and-offset-factory'],['input-cross-shaft','input-link-64'],
              ['input-cross-shaft','A-retainer-49'],['input-cross-shaft','A-retainer-69']):
        fit[frozenset(p)]='real X pin or shaft bearing'
    return nd,local,ad,al,fit,removed

def audit(nd,scope,al,fit):
    # All non-yoke links relative to fixture can rotate through the full crank domain.
    js="""const m=require('./mechanism'),s=m.initial();console.log(JSON.stringify(Array.from({length:361},(_,i)=>m.geom({...s,crank:i/4}))));"""
    fs=json.loads(subprocess.check_output(['node','-e',js],cwd=b.td,text=True))
    pk=[k for k in scope if k not in al]
    # Only the newly moving P/Q model vs this force-frame. Pinion, wheel, rack checks remain in separate proofs.
    frozen={k: b.ac.tris(nd[k]['meshId'])@b.ac.c.a.CV for k in al}
    static={k:b.mv(nd[k],nd,fs[0]) for k in pk}
    raw_pairs=[(i,j) for i in al for j in pk]+list(combinations(al,2))
    shifts={k:float(nd[k]['parent']=='jaw-right') for k in pk}
    strict={};expected={}
    for jaw in (0,8,16):
        stat={k:P+[jaw*shifts[k],0,0] for k,P in static.items()}
        sb={k:bounds(P) for k,P in stat.items()}
        for ii,pose in enumerate(fs):
            fr={};b.ac.N=nd
            m,v=b.ac.transform(nd['coupler'],fr,pose)
            active={k:(b.ac.mesh(nd[k],P,fr,pose)-v)@m for k,P in frozen.items()}
            bb={k:bounds(P) for k,P in active.items()};bb.update(sb)
            for k,j in raw_pairs:
                name=k+' + '+j
                if name in strict or name in expected:continue
                ka,kb=bb[k];ja,jb=bb[j]
                if np.maximum(ka-jb,ja-kb).max()>=-1e-7:continue
                K,J=active[k],active[j] if j in active else stat[j]
                w=crossing(K,J)
                if not w:continue
                p=(np.asarray(w)@m.T+v).round(4).tolist()
                if frozenset((k,j)) in fit:
                    expected[name]={'crank_input_deg':ii/4,'jaw_mm':jaw,'witness_mm':p}
                else:strict[name]={'crank_input_deg':ii/4,'jaw_mm':jaw,'witness_mm':p}
    return {'sample_count':len(fs)*3,'crank_step_deg':.25,'jaw_samples_mm':[0,8,16],
       'expected_nominal_pin_surface_witnesses':expected,'moving_strict_crossings_mm':strict}

def main():
    nd,scope,ad,al,fit,old=build()
    ae=audit(nd,scope,al,fit)
    # Every adaptor part is external in X and either fixed in the same coupler or rotates about X;
    # its exact X coordinate is invariant for the entire tested four-bar domain.
    minx=min(bounds(b.mv(nd[k],nd))[0][0] for k in ad)
    ab=bounds(b.mv(nd['motor-table'],nd,k='99550c01.dat'))
    cd=np.concatenate([b.mv(n,nd).reshape(-1,3) for k,n in nd.items() if n.get('meshId') and n['parent']=='table'])
    cup= np.linalg.norm(cd[:,[0,2]],axis=1).max()
    ow={'replacement_local_link_check':ae,'removed_original_fixed_wing_and_legacy_pin_positions':[x['id'] for x in old],
        'right_offset_adapter_continuous_yaw_cup_X_gap_mm':round(float(minx-cup),5),
        'right_offset_adapter_continuous_motor_case_X_gap_mm':round(float(minx-ab[1][0]),5),
        'scope':'Right guide rectangle, stock keyed 60483 A input, and coaxial P/Q in old nominal four-bar plane. No left mirror, actual EV3-to-cross-axle seat, whole-machine tolerance/phase or hardware proof.',
        'physicalAcceptance':False}
    ids=['frame','center-y','center-z','coupler','jaw-right','jaw-left','jaw-pinion','jaw-12t','jaw-rack-left','crank-root','follower-root']+scope
    cad=[nd[k] for k in ids]
    b.b.write_mpd(cad,b.b.joints(),b.ac.RAW,b.here/'rack-right-PQ-replacement.mpd',{'jaw_gear':a.r.GEAR_PHASE})
    with (b.here/'rack-right-PQ-replacement-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','quantity']);w.writerows(sorted(Counter(n['partId'] for n in cad if n.get('partId')).items()))
    (b.here/'rack-right-PQ-replacement-proof.json').write_text(json.dumps(ow,indent=2)+'\n')
    print(ow,flush=True)
if __name__=='__main__':main()
