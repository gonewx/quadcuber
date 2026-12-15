#!/usr/bin/env python3
"""Two passive removable OEM bench-side cradles, not attached to the turntable."""
import json,math,csv,subprocess
from collections import Counter
from pathlib import Path
import numpy as np
from native_check import crossing,bounds
from build_572_four_point_preload_trial import lay,b,d
from build_551_return_cup_keeper import cube_box,exact_box_tri,hull
from screen_551_independent_preload_lanes import H
H=H/'catch-n3'
Y=d.rot('z',90);Z=d.rot('y',90);AX=d.rot('x',90)
QX=[.5,.5,.5,.5];QY=[-.5,-.5,-.5,.5]
ZY=[0,math.sqrt(.5),math.sqrt(.5),0.]
def build():
    S,_,_=lay()
    G={-1:[],1:[]};W={}
    def insert(g,name,p,xyz,q=d.I):
        assert str(p)+'.dat' in b.ac.RAW,p
        S[name]=dict(id=name,parent='frame',partId=str(p),meshId=str(p)+'.dat',position=list(xyz),quaternion=q,color=72,includeInBom=True)
        G[g].append(name)
        return name
    def fit(a,j):W[frozenset((a,j))]='genuine proposed pin or stock axle fit only'
    for side in (-1,1):
        rail=insert(side,f'PORT7-receiver-compact-{side}',32524,[0,-28,32*side],Z)
        sill=insert(side,f'PORT7-workbench-cross-sill-{side}',32524,[0,-124,72*side],QX)
        for wing in (-1,1):
            ring=insert(side,f'PORT7-5L-outside-track-{side}-{wing}',32316,[16*wing,-36,48*side])
            pin=insert(side,f'PORT7-compact-rail-load-pin-{side}-{wing}',2780,[16*wing,-32,32*side],Y)
            fit(pin,ring);fit(pin,rail)
            q=QY if wing==1 else b.b.qmul(d.rot('y',180),QY)
            k=insert(side,f'PORT7-support-cross-part-{side}-{wing}',6536,[24*wing,-44,56*side],q)
            ypin=insert(side,f'PORT7-support-to-track-pin-{side}-{wing}',2780,[16*wing,-40,56*side],Y)
            fit(ypin,k);fit(ypin,ring)
            upright=insert(side,f'PORT7-11L-outside-leg-{side}-{wing}',32525,[24*wing,-84,64*side],ZY)
            j=insert(side,f'PORT7-track-to-side-leg-axle-{side}-{wing}',4519,[24*wing,-44,60*side],Z)
            fit(j,k);fit(j,upright)
            for z in (50,70):
                cap=insert(side,f'PORT7-track-retention-{side}-{wing}-{z}','32123a',[24*wing,-44,z*side])
                fit(cap,j)
            toe=insert(side,f'PORT7-workbench-sill-in-{side}-{wing}',2780,[24*wing,-124,68*side],Z)
            fit(toe,upright);fit(toe,sill)
            opp=d.rot('y',180) if wing==1 else d.I
            q=b.b.qmul(opp,QY)
            foot=insert(side,f'PORT7-floor-right-angle-{side}-{wing}',6536,[16*wing,-124,80*side],q)
            footpin=insert(side,f'PORT7-floor-cross-key-{side}-{wing}',4519,[16*wing,-124,76*side],Z)
            fit(footpin,sill);fit(footpin,foot)
            # Stand on the table/bench as a separate assembly. These two feet
            # extend outboard; their real lower support plane is not an assumed machine pan.
            K=insert(side,f'PORT7-foot-top-{side}-{wing}',32316,[24*wing,-116,88*side])
            p0=insert(side,f'PORT7-foot-to-elbow-{side}-{wing}',2780,[24*wing,-120,80*side],Y)
            fit(p0,foot);fit(p0,K)
            bottom=insert(side,f'PORT7-leg-sole-{side}-{wing}',32524,[24*wing,-124,104*side])
            for u in (88,96,104):
                z=insert(side,f'PORT7-sole-two-layer-tie-{side}-{wing}-{u}',2780,[24*wing,-120,u*side],Y)
                fit(z,K);fit(z,bottom)
    return S,G,W

def poses():
    text="""const m=require('./mechanism'),i=m.initial();
const f=(crank,yaw,jaw,held=false)=>{const j=m.geom({...i,crank,deckDeg:yaw,jaw});j.jaw_gear=jaw*30/3.2;const k=m.linkage(crank);return {p:j,c:held?[0,...k.center]:[0,0,0],r:held?k.roll:0};};
console.log(JSON.stringify({held_flip:Array.from({length:181},(_,i)=>f(i/2,90,0,true)),land_and_open:Array.from({length:49},(_,i)=>f(90,90,i/4)),empty_return:Array.from({length:181},(_,i)=>f(90-i/2,90,12)),installed_full_yaw_explicit_negative:Array.from({length:181},(_,i)=>f(0,2*i,12))}));"""
    return json.loads(subprocess.check_output(['node','-e',text],cwd=b.td,text=True))

def verify(S,G,M):
    G0=set(G[-1]+G[1]);b.ac.N=S
    names=[k for k,n in S.items() if n.get('meshId')]
    H0=np.array([[0,0,0],[1,1,1]])
    native={k:hull(S[k]) for k in names}
    stock={k:b.mv(S[k],S) for k in G0}
    A={k:bounds(v) for k,v in stock.items()}
    mix=poses();summary={}
    for phase,rows in mix.items():
        solid={};cube={};tested=set();ignored=set()
        jdx={k:i for i,k in enumerate(names)}
        seq=[(i,j) for i in G0 for j in names if i!=j and (j not in G0 or i<j) and frozenset((i,j)) not in M]
        ia,ib=np.array([(jdx[i],jdx[j]) for i,j in seq]).T
        for i,row in enumerate(rows):
            J=[];K=[];cache={};p=row['p'];c=cube_box(row['c'],row['r'])
            for k in names:
                if k in A:lo,hi=A[k]
                else:
                    R,t=b.ac.transform(S[k],cache,p);z=native[k]@R.T+t;lo,hi=z.min(0),z.max(0)
                J.append(lo);K.append(hi)
            JL,KR=np.array(J),np.array(K)
            for u in np.where(np.maximum(JL[ia]-KR[ib],JL[ib]-KR[ia]).max(1)<-1.e-7)[0]:
                k,j=seq[u];a=k+' + '+j
                if a in solid or a in ignored:continue
                tested.add(u)
                if S[j]['parent']=='frame':ignored.add(a)
                q=crossing(stock[k],b.mv(S[j],S,p,k='99550c01.dat' if j in ('motor-table','motor-rocker') else None))
                if q:solid[a]=dict(pose=i,xyz_mm=q)
            if 'yaw' not in phase:
                for k in G0:
                    a,h=A[k]
                    if k in cube or np.maximum(a-c[1],c[0]-h).max()>=-1.e-7:continue
                    if q:=exact_box_tri(stock[k],c):cube[k]=dict(pose=i,xyz_mm=q)
        summary[phase]={'sample_count':len(rows),'possible_stock_pair_count':len(tested),'strict_stock_crossings':solid,'normal_56_cube_intrusions':cube}
        print(phase,'stock_count',len(solid),'hard examples',list(solid.items())[:4],'cube',cube,flush=True)
    # Separate manual stage-in/removal, never a controller imitation.
    paths={}
    for phase,row in [('insert_only_at_home_seated',mix['held_flip'][0]),
                      ('remove_only_after_actual_open_return',mix['empty_return'][-1])]:
        D0={k:b.mv(S[k],S,row['p']) for k in names};B0={k:bounds(y) for k,y in D0.items()}
        cube=cube_box([0,0,0],0);bad={}
        for s in (-1,1):
            for k in G[s]:
                lo,hi=B0[k]
                for j in (set(names)-set(G[s])):
                    a,h=B0[j]
                    if np.maximum(lo+[0,0,min(0,48*s)]-h,a-hi-[0,0,max(0,48*s)]).max()>=-1.e-7:continue
                    for v in np.linspace(48,0,97):
                        u=np.array([0,0,s*v])
                        if np.maximum(lo+u-h,a-hi-u).max()>=-1.e-7:continue
                        if q:=crossing(D0[k]+u,D0[j]):
                            bad[k+' + '+j]=dict(outer_axial_offset_mm=float(v),xyz_mm=q);break
                for v in np.linspace(48,0,97):
                    u=np.array([0,0,s*v])
                    if np.maximum(lo+u-cube[1],cube[0]-hi-u).max()>=-1.e-7:continue
                    if q:=exact_box_tri(D0[k]+u,cube):
                        bad[k+' + parked_cube']=dict(outer_axial_offset_mm=float(v),xyz_mm=q);break
        paths[phase]={'both_direction_manual_Z_translation_steps':97,'strict_stock_or_cube':bad}
    # From held nominal pose sample, a contact with one beam alone is NOT
    # reported as caught or stable retention.
    drops={}
    for i,row in enumerate(mix['held_flip'][::3]):
        cube=cube_box(row['c'],row['r']);cand=[k for k in stock if k.startswith('PORT7-receiver-compact')]
        touch={}
        for dy in np.linspace(0.,75.,151):
            C=tuple(o+np.array([0,-dy,0]) for o in cube)
            for k in cand:
                lo,hi=A[k]
                if np.maximum(lo-C[1],C[0]-hi).max()>=-1.e-7:continue
                if q:=exact_box_tri(stock[k],C):touch[k]=dict(down_only_mm=float(dy),xyz_mm=q)
            if touch:break
        drops[str(3*i)]=touch
    return summary,paths,drops

def main():
    H.mkdir(parents=True,exist_ok=True)
    S,G,W=build()
    P,T,D=verify(S,G,W)
    R={'physicalAcceptance':False,'automaticPoweredRelease':False,
       'detached_original_fixed_bench_sides':G,'native_stock_stationary_clearance':P,'manual_candidate_detach_and_insert':T,
       'virtual_single_contact_if_purely_vertical_over_61':D,'contact_probe_count':sum(bool(x) for x in D.values()),
       'limit':'Independent passive original-stock bench stands. Even when clear, static rail intersection does not test N−1 catch capacity or uncontrolled drift and rebound. No sticky assumptions about a real workbench or parts stiffness.'}
    (H/'600-detachable-bench-catch-proof.json').write_text(json.dumps(R,indent=2)+'\n')
    print('stage paths',[(k,len(v['strict_stock_or_cube'])) for k,v in T.items()],'pure vertical intersection count',R['contact_probe_count'],flush=True)
    l=set(S);z=[]
    def add(q):
        if q not in l:return
        if S[q]['parent']:add(S[q]['parent'])
        l.remove(q);z.append(S[q])
    for q in sorted(l):add(q)
    b.b.write_mpd(z,b.b.joints(),b.ac.RAW,H/'600-detachable-bench-catch-study.mpd',{})
    with (H/'600-detachable-bench-catch-added-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['oem_part','count']);w.writerows(sorted(Counter(S[k]['partId'] for k in G[1]+G[-1]).items()))
if __name__=='__main__':main()
