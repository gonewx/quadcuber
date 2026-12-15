#!/usr/bin/env python3
"""Independent compact stock rails: conservative collision / drop landing search; never claims installed receiver."""
import json,math,subprocess
import numpy as np
from native_check import bounds,crossing
from build_551_return_cup_keeper import cube_box,exact_box_tri,hull
from screen_572_fixed_frame_drop_catch import OUT,b,d
from screen_oem_preload_on_moving_carriers import model

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    S,*_=model()
    Js='''const m=require('./mechanism'),s=m.initial(); const G=(crank,jaw,flip)=>({p:m.geom({...s,crank,jaw,deckDeg:90}),c:flip?m.linkage(crank).center:[0,0],R:flip?m.linkage(crank).roll:0});
    console.log(JSON.stringify({held:Array.from({length:91},(_,i)=>G(i,0,true)),release:Array.from({length:25},(_,i)=>G(90,i/2,false)),open:Array.from({length:91},(_,i)=>G(90-i,12,false))}));'''
    states=json.loads(subprocess.check_output(['node','-e',Js],cwd=b.td,text=True))
    dates=[(p,i,row) for p,rr in states.items() for i,row in enumerate(rr)]
    ids=[k for k,n in S.items() if n.get('meshId')]
    raw=[hull(S[x]) for x in ids]
    allL=[];allU=[];flat=[]
    for phase,i,row in dates:
        p=row['p'];p['jaw_gear']=p['jaw_left']*30/3.2
        C={};b.ac.N=S;Lo=[];Hi=[]
        for k,X in zip(ids,raw):
            R,T=b.ac.transform(S[k],C,p);Y=X@R.T+T;Lo.append(Y.min(0));Hi.append(Y.max(0))
        allL.append(Lo);allU.append(Hi);flat.append(cube_box([0,*row['c']],row['R']))
    AA,BB=np.array(allL),np.array(allU)
    cache={}
    trials={}
    for y in (-28,-32,-36,-40,-44,-48,-52,-56,-64):
      for z in (32,40,48):
        for si in(-1,1):
            pin=dict(id='static-unmounted-actual-catch-32524',parent='frame',partId='32524',meshId='32524.dat',position=[0.,float(y),float(z)*si],quaternion=d.rot('y',90))
            s=b.mv(pin,S);a,e=bounds(s);hit=None;box=None
            exists=np.where(np.maximum(AA-e,a-BB).max(2)<-1.e-7)
            for f,j in zip(*exists):
                key=ids[j],int(f)
                if key not in cache:
                    row=dates[f][2]['p']
                    cache[key]=b.mv(S[ids[j]],S,row,k='99550c01.dat' if ids[j] in ('motor-table','motor-rocker') else None)
                if w:=crossing(s,cache[key]):
                    hit=dict(state_phase=dates[f][0],index=dates[f][1],other=ids[j],xyz_mm=w)
                    break
            for ff,(p,idx,row) in enumerate(dates):
                lo,h,V=flat[ff]
                if np.maximum(a-h,lo-e).max()<-1.e-7 and (w:=exact_box_tri(s,(lo,h,V))):
                    box=dict(phase=p,index=idx,witness_xyz_mm=w);break
            # A line catch is not a guard. Direct projected intersection with any stock
            # body is intentionally not called a stable catch or a safety barrier.
            drop=0
            if not hit and not box:
                for rr in states['held'][::3]:
                    Q=cube_box([0,*rr['c']],rr['R'])
                    for down in np.linspace(0,75,76):
                        car=tuple(t+[0,-down,0] for t in Q)
                        if np.maximum(a-car[1],car[0]-e).max()<-1.e-7 and exact_box_tri(s,car):
                            drop+=1;break
            trials[f'{y},{z*si}']={'rigid_nominal_native_hit':hit,'legitimate_in_place_56_box_hit':box,'staged_hypothetical_vertical_projection_contacts_per_31_if_clear':drop}
    o={'physicalAcceptance':False,'no_hidden_shell':True,'unmounted_slots_testing':len(trials),
       'scope':'Position survey of a single unmounted OEM 32524 only. Never count as a final cage receiver or replacement for physical loss/impact and external anchored tests.',
       'modeled_y_z_candidates_map':trials}
    (OUT/'572-compact-catch-slot-search.json').write_text(json.dumps(o,indent=2)+'\n')
    print('clear sample slots',[(k,v['staged_hypothetical_vertical_projection_contacts_per_31_if_clear']) for k,v in trials.items() if not v['rigid_nominal_native_hit'] and not v['legitimate_in_place_56_box_hit']],flush=True)
if __name__=='__main__':main()
