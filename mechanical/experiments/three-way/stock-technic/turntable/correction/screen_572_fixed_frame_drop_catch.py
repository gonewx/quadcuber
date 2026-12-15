#!/usr/bin/env python3
"""OEM removable drop interception rails mounted to chassis, not the old rotating ring."""
from collections import Counter
from pathlib import Path
import csv,json,math,subprocess
import numpy as np
from native_check import bounds,crossing
import screen_oem_preload_on_moving_carriers as base
from build_551_return_cup_keeper import cube_box,exact_box_tri,hull
from screen_551_independent_preload_lanes import H,b,d
OUT=H/'catch-n2'
QX=[.5,.5,.5,.5];PY=d.rot('z',90);QZ=d.rot('y',90);AX=d.rot('x',90)
QY=[-.5,-.5,-.5,.5];ZY=[0,2.**-.5,2.**-.5,0]

def layout():
    S,_,m0=base.model()
    P,R,M=[],[],{}
    def put(n,p,xyz,q=d.I,remo=False):
        assert str(p)+'.dat' in b.ac.RAW,p
        S[n]=dict(id=n,parent='frame',partId=str(p),meshId=str(p)+'.dat',position=list(xyz),quaternion=q,color=72,includeInBom=True)
        (R if remo else P).append(n);return n
    def fit(a,v):M[frozenset((a,v))]='named OEM press-fit receiver geometry'
    for s in(-1,1):
        for j in(-1,1):
            # A real stock rail is reached via true bottom-fork bores. No
            # catch-related piece is assigned parent=table.
            z=40*j;x=80*s
            fixed=put(f'NR2-foundation-angle-{s}-{j}',6536,[x,-64,z],QY if s>0 else b.b.qmul(d.rot('y',180),QY))
            att=put(f'NR2-foundation-press-pin-{s}-{j}',2780,[72*s,-68,z],PY)
            fit(att,fixed);fit(att,f'foundation-{72*s}-16')
            b0=put(f'NR2-static-upright-{s}-{j}',40490,[x,-40,48*j],ZY)
            e=put(f'NR2-static-keel-3L-{s}-{j}',4519,[x,-64,44*j],QZ)
            for v in (b0,fixed):fit(e,v)
            for zz in(34,54):
                cl=put(f'NR2-keel-end-keeper-{s}-{j}-{zz}','32123a',[x,-64,zz*j])
                fit(e,cl)
            a=put(f'NR2-removable-shoulder-{s}-{j}',32523,[72*s,-32,z],QX,True)
            p=put(f'NR2-outer-detent-pin-{s}-{j}',2780,[x,-32,44*j],QZ,True)
            fit(p,a);fit(p,b0)
            l=put(f'NR2-fall-intercept-11L-{s}-{j}',32525,[s*48,-32,j*32],QX,True)
            for a1 in (64,72):
                m=put(f'NR2-cross-shoulder-pin-{s}-{j}-{a1}',2780,[a1*s,-32,j*36],QZ,True)
                fit(m,a);fit(m,l)
    for j in(-1,1):
        join=put(f'NR2-detachable-centre-bridge-{j}',32316,[0,-32,40*j],QX,True)
        for x in(-16,-8,8,16):
            h=put(f'NR2-detachable-centre-pin-{j}-{x}',2780,[x,-32,36*j],QZ,True)
            fit(h,join);fit(h,f'NR2-fall-intercept-11L-{1 if x>0 else -1}-{j}')
    return S,P,R,M

def verify(S,P,R,M):
    dynamics="""const m=require('./mechanism'),s=m.initial();
const pose=(crank,deck,jaw,carries)=>{const p=m.geom({...s,crank,deckDeg:deck,jaw});p.jaw_gear=jaw*30/3.2; const c=m.linkage(crank);return {p,C:carries?[0,...c.center]:[0,0,0],ox:carries?c.roll:0,jaw};};
const ds={stowed_full_yaw:Array.from({length:361},(_,i)=>pose(0,i,12,false)),deployed_held_flip:Array.from({length:181},(_,i)=>pose(i/2,90,0,true)),deployed_release:Array.from({length:49},(_,i)=>pose(90,90,i/4,false)),deployed_open_return:Array.from({length:181},(_,i)=>pose(90-i/2,90,12,false))};
console.log(JSON.stringify(ds));"""
    states=json.loads(subprocess.check_output(['node','-e',dynamics],cwd=b.td,text=True))
    raw={k:hull(n) for k,n in S.items() if 'partId' in n}
    added=set(P+R);records={}
    for phase,rows in states.items():
        c=set(P if phase.startswith('stowed') else P+R)
        active=set(raw)-(added-c)
        tasks=[(x,j) for x in sorted(c) for j in sorted(active) if x!=j and (j not in c or x<j) and frozenset((x,j)) not in M]
        keys=sorted(active);idx={k:i for i,k in enumerate(keys)}
        aa,bb=np.array([(idx[k],idx[j]) for k,j in tasks]).T
        Z0={};narrow=set();boxneg={};static_seen=set()
        for i,row in enumerate(rows):
            b.ac.N=S;T={};a=[];h=[]
            p=row['p'];cube=cube_box(row['C'],row['ox'])
            for k in keys:
                V,u=b.ac.transform(S[k],T,p);v=raw[k]@V.T+u;a.append(v.min(0));h.append(v.max(0))
            a=np.array(a);h=np.array(h)
            ids=np.where(np.maximum(a[aa]-h[bb],a[bb]-h[aa]).max(1)<-1.e-7)[0]
            for j in ids:
                k,r=tasks[j];narrow.add(j);tag=k+' + '+r
                if tag in Z0 or tag in static_seen:continue
                if S[r]['parent']=='frame':static_seen.add(tag)
                A=b.mv(S[k],S,p);B=b.mv(S[r],S,p)
                if w:=crossing(A,B):Z0[tag]={'pose':i,'xyz_mm':w}
            # Only box-test for actual carried flip or retained seated cube;
            # stowed whole-yaw cube might rotate with the cup.
            if not phase.startswith('stowed'):
                for k in sorted(c):
                    iA=idx[k]
                    if k not in boxneg and np.maximum(a[iA]-cube[1],cube[0]-h[iA]).max()<-1.e-7:
                        if w:=exact_box_tri(b.mv(S[k],S,p),cube):boxneg[k]=dict(frame=i,xyz_mm=w)
        records[phase]=dict(frames=len(rows),native_pairs=len(tasks),narrow_count=len(narrow),strict_native_others=Z0,
                           regular_held_or_seated_cube_intrusions=boxneg)
        print(phase,len(Z0),'native staged hits',list(Z0.items())[:4],'cube',boxneg,flush=True)
    interp={}
    # Normal motion is not loss. Separately, gravity translation from frozen
    # actual flip attitude: a rail intersection can be located but cannot
    # decide contact dynamics or rebound/holding (no physical parts impacted).
    for i,row in enumerate(states['deployed_held_flip'][::6]):
        cube=cube_box(row['C'],row['ox'])
        rails=[k for k in R if k.startswith('NR2-fall-intercept')]
        A={k:b.mv(S[k],S,row['p']) for k in rails}
        L={k:bounds(V) for k,V in A.items()}
        tag={}
        for dy in np.linspace(0,90,91):
            cb=tuple(v+np.array([0,-dy,0]) for v in cube)
            for k,V in A.items():
                a,h=L[k]
                if np.maximum(a-cb[1],cb[0]-h).max()>=-1.e-7:continue
                if w:=exact_box_tri(V,cb):
                    tag={'static_projected_vertical_travel_mm':float(dy),'part':k,'contact_witness':w};break
            if tag:break
        interp[str(i*6)]=tag
    return records,interp

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    S,P,R,M=layout();H0,Z=verify(S,P,R,M)
    o={'physicalAcceptance':False,'has_uncontrolled_drop_rebound_receiver':False,'hardwareRelease':False,
       'separate_static_foundation_rooted_modules':True,'actual_rigid_trajectory_tests':H0,
       'single_vertical_fall_probe_even_if_guard_rejected':Z,
       'cases_of_static_projected_single_contact_only':sum(bool(x) for x in Z.values()),
       'scope':'Static anchored guard variants. Any stock or cube collision rejects adopted geometry. Vertical-only probes omit fall rotation, lateral velocity, bounce and impact; one contact does not equal safe catch. Rails removable but actual stage-in installation holds until validated.'}
    (OUT/'572-fixed-frame-catch-proof.json').write_text(json.dumps(o,indent=2)+'\n')
    O=[];T=set(S)
    def add(k):
        if k not in T:return
        if S[k]['parent']:add(S[k]['parent'])
        T.remove(k);O.append(S[k])
    for k in sorted(T):add(k)
    b.b.write_mpd(O,b.b.joints(),b.ac.RAW,OUT/'572-fixed-frame-catch-trial.mpd',{})
    with (OUT/'572-fixed-frame-catch-stock-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['plate','oem','qty'])
        c=Counter((('removable' if k in R else 'permanent'),S[k]['partId']) for k in P+R)
        w.writerows([*r,n] for r,n in sorted(c.items()))
    print('plain vertical probe contacts',o['cases_of_static_projected_single_contact_only'],'/',len(Z),flush=True)
if __name__=='__main__':main()
