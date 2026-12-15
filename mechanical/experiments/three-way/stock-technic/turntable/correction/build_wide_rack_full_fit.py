#!/usr/bin/env python3
"""Optional 8.8mm fit in the exact 434-piece baseline, no change to baseline files."""
from collections import Counter
from pathlib import Path
import argparse,csv,json,subprocess,sys
import numpy as np
from native_check import crossing
import build_integrated_turntable_candidate as whole
import build_wide_rack_cartridge as wide
import verify_opposed_machine_envelope as cup
import audit_integrated_dynamics as dynamics
b=whole.b
H=Path(__file__).resolve().parent/'wide-full-fit'
base_zero=whole.lay
dual_zero=whole.dual.build

def whole_lay():
    S,drop,meta=base_zero()
    S,_,more=wide.native(S)
    return S,drop+more,meta

def cup_lay():
    S,*a=dual_zero()
    S,*rest=wide.native(S)
    return S,*a

def audit(S,m):
    nodes=[k for k,n in S.items() if n.get('meshId')]
    G=[cup.hull(S[k]) for k in nodes]
    focus=[k for k in nodes if k.startswith('wide-') or k in wide.SWAP]
    exclude={frozenset((f'positive-floating-pull-{a}',f'jaw-rack-{a}')) for a in ('left','right')}|{frozenset((f'positive-floating-pull-{a}',('left:' if a=='left' else '')+'rack-yoke--52')) for a in ('left','right')}|{frozenset(('jaw-12t',f'jaw-rack-{a}')) for a in ('left','right')}
    pairs=[(k,j) for k in focus for j in nodes if k!=j and (j not in focus or k<j) and frozenset((k,j)) not in m and frozenset((k,j)) not in exclude]
    idx={k:i for i,k in enumerate(nodes)}
    aa,bb=np.array([(idx[k],idx[j]) for k,j in pairs]).T
    JS="""const m=require('./mechanism'),s=m.initial();let A=[];
for(const q of [0,6,12])for(let i=0;i<=180;i++)A.push(m.geom({...s,deckDeg:90,crank:i/2,jaw:q}));
for(let i=0;i<=48;i++) A.push(m.geom({...s,crank:90,deckDeg:90,jaw:i/4}));
console.log(JSON.stringify(A));"""
    P=json.loads(subprocess.check_output(['node','-e',JS],cwd=b.td,text=True))
    hits={};broad=set();seen_relative=set()
    rigid_group={'coupler','jaw-left','jaw-right','jaw-pinion'}
    for i,p in enumerate(P):
        b.ac.N=S;c={};Lo=[];Hi=[]
        p['jaw_gear']=p['jaw_left']*30/3.2
        for k,h in zip(nodes,G):
            M,v=b.ac.transform(S[k],c,p);V=h@M.T+v;Lo.append(V.min(0));Hi.append(V.max(0))
        L=np.array(Lo);U=np.array(Hi)
        for j in np.where(np.maximum(L[aa]-U[bb],L[bb]-U[aa]).max(1)<-1e-7)[0]:
            k,z=pairs[j];name=k+' + '+z;broad.add(name)
            if name in hits:continue
            parents={S[k]['parent'],S[z]['parent']}
            if parents<=rigid_group:
                phase=0. if parents=={'coupler'} else p['jaw_left']
                signature=(name,phase)
                if signature in seen_relative:continue
                seen_relative.add(signature)
            w=crossing(b.mv(S[k],S,p),b.mv(S[z],S,p))
            if w is not None:hits[name]=dict(pose_index=i,crank_deg=p['crank'],jaw_mm=p['jaw_left'],witness_mm=w)
        if i%90==0:print('full-fit progress',i,len(P),'sampled hits',len(hits),flush=True)
    return {'changed_parts':focus,'nominal_pair_count':len(pairs),'narrow_geometry_candidate_pairs':len(broad),
            'sampled_poses':len(P),'strict_nonmating_crossings':hits,'independently_proved_fits_not_counted':sorted(sorted(x) for x in exclude),'physicalAcceptance':False}

def main():
    a=argparse.ArgumentParser();a.add_argument('--extended',action='store_true');opt=a.parse_args()
    H.mkdir(exist_ok=True)
    S,_,_=base_zero();S,m,removed=wide.native(S)
    p=audit(S,m)
    remain=set(S);N=[]
    def take(k):
        if k not in remain:return
        if S[k]['parent']:take(S[k]['parent'])
        N.append(S[k]);remain.remove(k)
    for k in sorted(remain):take(k)
    c=Counter((k['partId'],k['color']) for k in N if k.get('meshId'))
    b.b.write_mpd(N,b.b.joints(),b.ac.RAW,H/'turntable-wide-option.mpd',{})
    with (H/'turntable-wide-option-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['stock_part','ldraw_color','count']);w.writerows([*q,n] for q,n in sorted(c.items()))
    p.update(removed_baseline_geometry=removed,native_instances=sum(c.values()),automaticPoweredRelease=False)
    (H/'turntable-wide-option-fit.json').write_text(json.dumps(p,indent=2)+'\n')
    print(p,flush=True)
    if opt.extended and not p['strict_nonmating_crossings']:
        b.here=H
        whole.lay=whole_lay
        dynamics.main()
        whole.dual.build=cup_lay
        sys.argv=['verify_opposed_machine_envelope.py','--coupled']
        cup.main()
if __name__=='__main__':main()
