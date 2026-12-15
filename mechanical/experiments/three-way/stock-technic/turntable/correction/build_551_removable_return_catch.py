#!/usr/bin/env python3
"""OEM passive side cinch for already-landed cube, installed only in stationary handoff with a verified independent catch."""
from collections import Counter
import csv,json,subprocess
from pathlib import Path
import numpy as np
from native_check import crossing,bounds
import build_551_return_cup_keeper as old
from build_geekservo_positive_zlock import build,b
H=Path(__file__).resolve().parent/'geekservo-fit'/'combined-preload'
d=b.d

def make():
    S,*_=build();R=[];G=[];L=[];target={}
    def add(n,p,pos,q=d.I,group=R,col=72):
        S[n]=dict(id=n,parent='table',partId=str(p),meshId=str(p)+'.dat',position=list(pos),quaternion=q,color=col,includeInBom=True)
        group.append(n);return n
    def fit(a,j):target[frozenset((a,j))]='dedicated native shared aperture'
    QY=d.rot('z',90);BX=d.rot('x',90)
    for si in(-1,1):
        outer=add(f'park-return-side-rail-{si}',32524,[si*36,-24,0],group=G)
        for sg in(-1,1):
            z=sg*16;z0=sg*8
            orient=d.rot('x',90*sg)
            finder=add(f'park-native-receiver-{si}-{sg}',6536,[si*16,-44,z],orient)
            a=add(f'park-receiver-through-Y-{si}-{sg}',4519,[si*16,-40,z0],QY,col=0)
            for k in (finder,f'seat-{si*16}'):fit(a,k)
            sh=add(f'park-receiver-seat-spacer-{si}-{sg}','32123a',[si*16,-38,z0],BX,col=0);fit(a,sh)
            tail=add(f'park-receiver-end-cap-{si}-{sg}','32123a',[si*16,-50,z0],BX,col=0);fit(a,tail)
            out=add(f'park-native-detachable-bracket-{si}-{sg}',6536,[si*36,-44,z],orient,group=G)
            a=add(f'park-detachable-Y-axle-{si}-{sg}',32073,[si*36,-34,z0],QY,group=G,col=0)
            for k in (out,outer):fit(a,k)
            for y in(-46,-38,-30,-18):
                # All seated assembly retains both layers on true cross axle.
                sp=add(f'park-detachable-spacer-{si}-{sg}-{y}','32123a',[si*36,y,z0],BX,group=G,col=0);fit(a,sp)
            # Axis X lock pulled out first. Intervening shaft is the actual centre-to-centre X direction.
            k=add(f'park-keyed-catch-lock-{si}-{sg}',32073,[si*28,-44,z],d.I,group=L,col=0)
            for j in (out,finder):fit(k,j)
            for a1 in (22,26,30):
                s=add(f'park-keyed-catch-shim-{si}-{sg}-{a1}','32123a',[si*a1,-44,z],d.rot('y',90),group=L,col=0)
                fit(k,s)
    return S,R,G,L,target

def scan(S,R,G,L,fit):
    phases={}
    # Model closure only at cradle stopped in the verified receiving position, then
    # real native empty return. Keeper not attached during bottom turns or flips.
    js="""const m=require('./mechanism'),s=m.initial();
function f(k,deck,jaw){const m0=m.geom({...s,crank:k,deckDeg:deck,jaw:jaw});m0.jaw_gear=jaw*30/3.2;return m0;}
console.log(JSON.stringify({
before_landing_held_flip:Array.from({length:181},(_,i)=>f(i/2,90,0)),
before_yaw_and_bottom_rotate:Array.from({length:361},(_,i)=>f(0,i,0)),
locked_after_landing_release:Array.from({length:49},(_,i)=>f(90,90,i/4)),
locked_empty_return:Array.from({length:361},(_,i)=>f(90-i/4,90,12))
}));"""
    rows=json.loads(subprocess.check_output(['node','-e',js],cwd=b.td,text=True))
    raw={k:old.hull(n) for k,n in S.items() if n.get('meshId')}
    def B(k,p,C):A,t=b.ac.transform(S[k],C,p);U=raw[k]@A.T+t;return [U.min(0),U.max(0)]
    all_n=set(raw)
    new=set(R+G+L)
    for phase,poses in rows.items():
        F={}
        Ts=set(R) if phase.startswith('before_') else new
        check=[(k,j) for k in Ts for j in (all_n-(new-Ts)) if k!=j and (j not in Ts or k<j) and frozenset((k,j)) not in fit]
        ids=sorted(set(k for ij in check for k in ij));I={k:i for i,k in enumerate(ids)}
        ia,ib=np.array([(I[k],I[j]) for k,j in check]).T
        broad=set()
        for i,p in enumerate(poses):
            b.ac.N=S
            C={};A,Z=map(np.array,zip(*(B(k,p,C) for k in ids)))
            wid=np.maximum(A[ia]-Z[ib],A[ib]-Z[ia]).max(1)
            for q in np.where(wid<-1.e-7)[0]:
                k,j=check[q];name=k+' + '+j
                if name in F:continue
                broad.add(q)
                if w:=crossing(b.mv(S[k],S,p),b.mv(S[j],S,p)):F[name]=dict(frame=i,witness_mm=w)
            # Once the receiving cradle has been confirmed stable, the cube model is the conservative 56mm slab.
            if phase.startswith('locked_'):
                O=old.cube_box([0,0,0],0)
                for k in Ts:
                    r=k+' + nominal_56_cube'
                    if r in F:continue
                    a,h=A[I[k]],Z[I[k]]
                    if np.maximum(a-O[1],O[0]-h).max()>=-1.e-7:continue
                    if w:=old.exact_box_tri(b.mv(S[k],S,p),O):F[r]=dict(frame=i,witness_mm=w)
        phases[phase]={'samples':len(poses),'scope_pairs':len(check),'narrow_pairs':len(broad),'strict_new_crossings':F}
        print(phase,phases[phase],flush=True)
    # Mount guard from each side after landing, all shafts out. This initial
    # engineering branch does not rely on an unmodeled moving "future latch".
    pose=rows['locked_after_landing_release'][0]
    B0={k:b.mv(S[k],S,pose) for k in raw}
    B1={k:bounds(v) for k,v in B0.items()}
    Q0=old.cube_box([0,0,0],0)
    C={}
    for sign in (-1,1):
        group=[k for k in G if f'-{sign}' in k and (k.endswith(f'-{sign}') or any(k.startswith(p+f'-{sign}-') for p in ('park-native-detachable-bracket','park-detachable-Y-axle','park-detachable-spacer')))]
        R0,_=b.ac.transform(S['table'],{},pose)
        axis=np.array([sign,0,0])@R0.T
        for k in group:
            lo,hi=B1[k]
            for j in all_n-set(group+L):
                if j==k or frozenset((k,j)) in fit:continue
                a,w=B1[j]
                if np.maximum(lo+np.minimum(0,24*axis)-w,a-hi-np.maximum(0,24*axis)).max()>=-1.e-7:continue
                for v in np.linspace(24,0,97):
                    e=v*axis
                    if np.maximum(lo+e-w,a-hi-e).max()>=-1.e-7:continue
                    if hit:=crossing(B0[k]+e,B0[j]):
                        C[k+' + '+j]={'offset_mm':float(v),'witness_mm':hit}
                        break
            for v in np.linspace(24,0,97):
                e=v*axis
                if np.maximum(lo+e-Q0[1],Q0[0]-hi-e).max()>=-1.e-7:continue
                if hit:=old.exact_box_tri(B0[k]+e,Q0):
                    C[k+' + nominal_56_cube']={'offset_mm':float(v),'witness_mm':hit}
                    break
    return phases,C

def main():
    H.mkdir(exist_ok=True)
    S,R,G,L,M=make()
    P,Q=scan(S,R,G,L,M)
    O=[];todo=set(S)
    def take(k):
        if k not in todo:return
        if S[k]['parent']:take(S[k]['parent'])
        O.append(S[k]);todo.remove(k)
    for k in sorted(todo):take(k)
    b.b.write_mpd(O,b.b.joints(),b.ac.RAW,H/'551-removable-return-catch-study.mpd',{})
    U={'physicalAcceptance':False,'automaticPoweredRelease':False,'assembly_scope':'Actual OEM sealed-roof case unpowered prototype, not a full in-flight N−1 catch. Install rail only after real cup support, halt tray and keep the known clamp until rail seating is externally confirmed.',
       'all_actuator_sweeps':P,'locked_before_release_external_cage_insertion':Q,
       'new_permanent_receiver_count':len(R),'new_side_removable_fixture_count':len(G),'new_hard_lock_count':len(L)}
    (H/'551-removable-return-catch-proof.json').write_text(json.dumps(U,indent=2)+'\n')
    lf=Counter((('permanent' if k in R else 'removable' if k in G else 'lock'),S[k]['partId']) for k in R+G+L)
    with (H/'551-removable-return-catch-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['function','original','qty']);w.writerows([*r,n] for r,n in sorted(lf.items()))
    print('actual rail approach; external lock plug removed',Q,flush=True)
if __name__=='__main__':main()
