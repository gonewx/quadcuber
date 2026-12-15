#!/usr/bin/env python3
"""Audits moving new mechanical bodies against the same integrated existing structural cage."""
import json,subprocess
import numpy as np
from native_check import crossing
import verify_opposed_machine_envelope as e
import build_integrated_turntable_candidate as whole
b=whole.b
SKIP={'2780','6558','15100','32123a','3713','44294','32073','3707','50450','43093'}

def main():
    n,_,_=whole.lay()
    adj=[k for k,v in n.items() if v.get('partId') and v['partId'] not in SKIP and (
        v['parent'] in ('jaw-left','jaw-right','coupler','jaw-pinion','crank-root','follower-root'))]
    fixed=[k for k,v in n.items() if v.get('partId') and v['partId'] not in SKIP and v['parent']=='frame'
           and not k.startswith('motor-drive-axle')]
    raw={k:e.hull(n[k]) for k in adj+fixed}
    Rfix={k:b.mv(n[k],n,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k in fixed}
    D=[P.reshape(-1,3) for P in Rfix.values()]
    lo=np.array([P.min(0) for P in D]);hi=np.array([P.max(0) for P in D])
    js="""const m=require('./mechanism'),s=m.initial();
const fs=(N,fn)=>Array.from({length:N+1},(_,i)=>m.geom({...s,...fn(i/N)}));
console.log(JSON.stringify({
'flip held':fs(360,t=>({deckDeg:90,crank:90*t,jaw:0})),
'release':fs(48,t=>({deckDeg:90,crank:90,jaw:12*t})),
'return open':fs(360,t=>({deckDeg:90,crank:90*t,jaw:12})),
'close home':fs(48,t=>({deckDeg:0,crank:0,jaw:12*t})),
'empty-cup reindex':fs(48,t=>({deckDeg:90*t,crank:20,jaw:0}))
}));"""
    F=json.loads(subprocess.check_output(['node','-e',js],cwd=b.td,text=True))
    modes={}
    for scene,poses in F.items():
        mov={};amin=1e6;closest=None; false_positives=set()
        for i,p in enumerate(poses):
            p['jaw_gear']=p['jaw_left']*30/3.2
            b.ac.N=n; c0={}; L=[]; H=[]
            for k in adj:
                rot,t=b.ac.transform(n[k],c0,p)
                a=raw[k]@rot.T+t
                L.append(a.min(0));H.append(a.max(0))
            g=np.maximum(np.array(L)[:,None]-hi[None],lo[None]-np.array(H)[:,None]).max(2)
            a,j=np.unravel_index(np.argmin(g),g.shape)
            if g[a,j]<amin:amin=float(g[a,j]);closest=[adj[a],fixed[j],i]
            for a,j in zip(*np.where(g< -1e-6)):
                ka,kj=adj[a],fixed[j];key=ka+' + '+kj
                if key in mov:continue
                p0=b.mv(n[ka],n,p);hit=crossing(p0,Rfix[kj])
                if hit:mov[key]={'sample':i,'witness_mm':hit}
                else:false_positives.add(key)
        modes[scene]={'samples':len(poses),'minimum_part_AABB_mm':round(amin,6),'nearest_pairs':closest,'strict_crossings_mm':mov,
                    'by_mesh_dismissed_AABB_candidates':len(false_positives-set(mov))}
        print(scene,modes[scene],flush=True)
    result={'named_dynamic_structural_parts':len(adj),'named_fixed_structural_parts':len(fixed),'checks':modes,
            'scope':'Mixed moving vs stationary hard body cages, both OEM EV3 case-only, excluding ideal matching bearings/pins/shafts and unmodelled Geekservo body/feedback. No loaded/complete machine pass.',
            'physicalAcceptance':False}
    (b.here/'turntable-integrated-dynamics.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
