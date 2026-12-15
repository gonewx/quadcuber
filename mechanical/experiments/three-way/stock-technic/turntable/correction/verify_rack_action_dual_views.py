#!/usr/bin/env python3
"""Four actual rack ends, front/oblique ray visibility in native operation stages."""
import json,subprocess
import numpy as np
from native_check import bounds
from prove_rack_preload_probe_access import TARGETS,ray_first
from build_geekservo_slot_study import lay,H,b,DOC

def placed(S,p):
    b.ac.N=S
    M,z=b.ac.transform(S['coupler'],{},p)
    A={k:b.mv(n,S,p) for k,n in S.items() if n.get('meshId')}
    return M,z,A
def one(A,AB,M,z,origin,aim,owner):
    O=np.asarray(origin)@M.T+z
    E=np.asarray(aim)@M.T+z
    l=np.minimum(O,E); h=np.maximum(O,E)
    H0={}
    for k,A0 in A.items():
        x,y=AB[k]
        if np.maximum(l-y,x-h).max()>1.e-7:continue
        r=ray_first(A0,O,E)
        if r is not None:H0[k]=round(r,6)
    # A native rack sight line with H0 first non-rack is never silently considered visible.
    order=sorted(H0,key=lambda k:H0[k])
    return {'from_coupler':origin,'toward_coupler':aim,'first_part':order[0] if order else None,
            'first_true_rack':bool(order and order[0]==owner),'trace':[(k,H0[k]) for k in order[:5]]}
def main():
    S,_,_=lay()
    js="""const m=require('./mechanism'),s=m.initial();
let out={};
const set=(s0,v)=>{out[s0]=m.geom({...s,...v});};
set('clamp closed before motion',{crank:0,jaw:0,deckDeg:0});
set('clockwise tray seated',{crank:0,jaw:0,deckDeg:90});
set('counterclockwise tray seated',{crank:0,jaw:0,deckDeg:-90});
set('reindex lightly raised',{crank:20,jaw:0,deckDeg:90});
set('flip held middle',{crank:45,jaw:0,deckDeg:90});
set('flip seated closed',{crank:90,jaw:0,deckDeg:90});
set('release opening 3',{crank:90,jaw:3,deckDeg:90});
set('release opening 6',{crank:90,jaw:6,deckDeg:90});
set('release opening 9',{crank:90,jaw:9,deckDeg:90});
set('release fully open',{crank:90,jaw:12,deckDeg:90});
set('open return middle',{crank:45,jaw:12,deckDeg:90});
set('unloaded open home',{crank:0,jaw:12,deckDeg:0});
console.log(JSON.stringify(out));"""
    stages=json.loads(subprocess.check_output(['node','-e',js],cwd=b.td,text=True))
    R={};miss=[];mode_count={}
    for stage,p in stages.items():
        q=p['jaw_left'];p['jaw_gear']=q*30/3.2
        M,z,A=placed(S,p)
        BB={k:bounds(v) for k,v in A.items()}
        rr={}
        for k,(owner,root,y,sign) in TARGETS.items():
            x=root+q*sign
            aim=[x,y,-52.]
            # Two candidate front optical aperture families. The oblique view is from the
            # left outboard; it never substitutes the fixed riser seen in the front trace.
            combos={
                'direct_front':([x,y,-20.],aim),
                'oblique_front_left':([x-12.,y+1.,-20.],aim),
                'oblique_front_right':([x+12.,y+1.,-20.],aim),
                'direct_rear':([x,y,-82.],aim),
            }
            row={n:one(A,BB,M,z,o,a,owner) for n,(o,a) in combos.items()}
            selected=next((n for n in ('direct_front','oblique_front_left','oblique_front_right') if row[n]['first_true_rack']),None)
            if not selected:miss.append([stage,k])
            mode_count[selected]=mode_count.get(selected,0)+1
            rr[k]={'selected_front_aperture':selected,'front_optical_gate_pass':selected is not None,'all_rays':row}
        R[stage]=rr
    rejects=[(s,k,z0['all_rays']['direct_front']['first_part'],z0['selected_front_aperture'])
             for s,r in R.items() for k,z0 in r.items() if not z0['all_rays']['direct_front']['first_true_rack']]
    out={'physicalAcceptance':False,'power_assumption':False,'actual_native_parts_count':len(A),
         'stages':R,'front_dual_view_unavailable':miss,'selected_front_modes_counts':mode_count,'direct_front_negative_cases':rejects,
         'scope':'Native closed-slot coupler and entire fixed/turntable skeleton. Four actual rack end surfaces; geometric measurement-aperture candidates only. A rear/direct or oblique optical aperture still needs physical independent calibration/cable routing. No dummy shell. The factory keepout is behind any front ray. A shown near ray is not proof of camera FOV, physical clearances or actual actuation.',
         'stop_condition':'If a required endpoint cannot produce a first-hit rack ray in its selected real aperture, independent seating is unknown. Do not synthesize reading from command, actuator angle or near-end reading.'}
    (H/'wide-rack-action-dual-views-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print('stages',len(stages),'native parts',len(A),'mode',mode_count,'missing',miss,'direct rejects',rejects,flush=True)
if __name__=='__main__':main()
