#!/usr/bin/env python3
"""Original stock cup side retainers after verified landing, not an in-flight loss-of-grip catch."""
from collections import Counter
from pathlib import Path
from itertools import product
import csv,json,math,subprocess
import numpy as np
from native_check import crossing,bounds
from build_geekservo_positive_zlock import build,b
from verify_opposed_machine_envelope import hull
H=Path(__file__).resolve().parent/'geekservo-fit'/'combined-preload'
d=b.d
def model():
    S,*_=build()
    N=[];M={}
    QX=d.rot('y',90);PY=d.rot('z',90);AX=d.rot('x',90)
    def mk(name,part,xyz,Q=d.I,c=72):
        S[name]=dict(id=name,parent='table',partId=str(part),meshId=str(part)+'.dat',position=list(xyz),quaternion=Q,color=c,includeInBom=True)
        N.append(name);return name
    def match(a,j):M[frozenset((a,j))]='intended original mounting or sleeve'
    for si in (-1,1):
        x=si*32
        rail=mk(f'keeper-cup-side-rail-{si}',32524,[x,-24,0])
        for z in (-24,24):
            pt=mk(f'keeper-cup-short-return-{si}-{z}',43857,[si*28,-40,z],QX)
            fast=mk(f'keeper-return-tie-{si}-{z}',2780,[si*24,-36,z],PY,0)
            match(fast,pt);match(fast,f'seat-{si*24}')
            spacer=mk(f'keeper-cup-spacer-{si}-{z}',3713,[x,-32,z],AX,0)
            axle=mk(f'keeper-cup-through-axle-{si}-{z}',32073,[x,-32,z],PY,0)
            for y in(-46,-18):
                h=mk(f'keeper-cup-axle-cap-{si}-{z}-{y}','32123a',[x,y,z],AX,0)
                match(h,axle)
            for k in (spacer,pt,rail):match(k,axle)
    return S,N,M

def cube_box(center,roll):
    r=math.radians(roll);c,s=math.cos(r),math.sin(r)
    M=np.array([[1.,0,0],[0,c,-s],[0,s,c]])
    p=np.array(list(product([-28.,28.],repeat=3)))@M.T+np.asarray(center)
    return p.min(0),p.max(0),p

def exact_box_tri(T,box):
    l,h,p=box
    a=np.array([[0,1,3,2],[0,1,5,4],[0,2,6,4],[4,5,7,6],[2,3,7,6],[1,3,7,5]])
    Q=np.array([p[i] for r in a for i in (r[[0,1,2]],r[[0,2,3]])])
    w=crossing(T,Q)
    if w:return w
    # Non-radial false-negative guard when any native vertex lies completely inside.
    # Center body is regular axis-rotation X; use corner edge vectors as analytic axes.
    u=np.array([(p[i]-p[0])/56 for i in (4,2,1)])
    W=(T.reshape(-1,3)-p[0])@u.T
    K=np.where(((W>1e-5)&(W<56-1e-5)).all(1))[0]
    if K.size:return T.reshape(-1,3)[K[0]].round(5).tolist()
    return None

def main():
    H.mkdir(exist_ok=True)
    S,N,M=model()
    poses_txt="""const m=require('./mechanism'),s=m.initial();
const L={};const state=(N,extra,assoc=false)=>Array.from({length:N+1},(_,i)=>{
 const A={...s,...extra(i/N)};const q=m.linkage(A.crank);
 return {motion:m.geom(A),pos:assoc?[0,...q.center]:[0,0,0],roll:assoc?q.roll:0,jaw:A.jaw};
}); L.flip=state(360,t=>({crank:90*t,jaw:0,deckDeg:90}),true);
L.land_release=state(48,t=>({crank:90,jaw:12*t,deckDeg:90}));
L.open_return=state(360,t=>({crank:90*(1-t),jaw:12,deckDeg:90}));
L.nominal_lift_reindex=state(80,t=>({crank:20*t,jaw:0,deckDeg:90}),true);
L.yaw_with_open_jaw=state(360,t=>({crank:0,jaw:12,deckDeg:360*t}));
console.log(JSON.stringify(L));"""
    states=json.loads(subprocess.check_output(['node','-e',poses_txt],cwd=b.td,text=True))
    raw={k:hull(n) for k,n in S.items() if n.get('meshId')}
    assess={}
    drops={}
    for phase,rows in states.items():
        tx=[];T=[];narrow=set();hits={};cube_hits={};ret_cube_hits={}
        for i,row in enumerate(rows):
            b.ac.N=S
            p=row['motion'];p['jaw_gear']=p['jaw_left']*30/3.2
            W={};C={}
            O=cube_box(row['pos'],row['roll']);tx.extend(O[2].tolist())
            moving_cage_parts=[k for k in raw if S[k]['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion','crank-root','follower-root')]
            measure=list(raw) if phase in ('flip','nominal_lift_reindex','yaw_with_open_jaw') else moving_cage_parts+N
            nk=[k for k in raw if S[k]['parent']!='table']
            for k in set(measure+N+nk):
                R,o=b.ac.transform(S[k],C,p);X=raw[k]@R.T+o
                W[k]=(X.min(0),X.max(0))
            def getA(k):return b.mv(S[k],S,p,k='99550c01.dat' if k in ('motor-rocker','motor-table') else None)
            for k in N:
                for j in nk:
                    if k==j or frozenset((k,j)) in M:continue
                    a,e=W[k];l,h=W[j]
                    if np.maximum(a-h,l-e).max()>=-1.e-7:continue
                    ID=k+' + '+j;narrow.add(ID)
                    if ID not in hits:
                        w=crossing(getA(k),getA(j))
                        if w is not None:hits[ID]=dict(sample=i,xyz_mm=w)
            if phase in ('land_release','open_return'):
                GX=moving_cage_parts+N
            else:
                GX=N
            for k in GX:
                a,e=W[k]
                if np.maximum(a-O[1],O[0]-e).max()>=-1.e-7:continue
                if k in cube_hits or k in ret_cube_hits:continue
                v=exact_box_tri(getA(k),O)
                if v is not None:
                    # Only q=0 or infinitesimal release native tyre bands can intentionally touch.
                    o=ret_cube_hits if k.startswith('vertical-') and 'tyre' in k and phase=='land_release' and row['jaw']<=.2500001 else cube_hits
                    o[k]={'q_mm':row['jaw'],'sample':i,'witness_mm':v}
        N6=np.array(tx)
        rr=np.array([x['pos'] for x in rows])
        drops[phase]={'uncontrolled_vertical_drop_frozen_orientation_projected_XZ_mm':[N6[:,[0,2]].min(0).tolist(),N6[:,[0,2]].max(0).tolist()],
           'rotation_free_sphere_XZ_at_moment_of_loss_mm':[(rr[:,[0,2]].min(0)-math.sqrt(3)*28).tolist(),(rr[:,[0,2]].max(0)+math.sqrt(3)*28).tolist()],
           'does_not_bound_dynamic_lateral_ejection_rebound_or_guard_load':True}
        assess[phase]={'positions':len(rows),'new_native_vs_other_cage_narrow':len(narrow),'new_native_vs_other_cage_strict':hits,
                       'keeper_or_return_body_vs_nominal_cube':cube_hits,'expected_initial_tyre_contact_only':ret_cube_hits}
        print(phase,assess[phase],flush=True)
    y0=0.;HOME={}
    for k in N:
        v=b.mv(S[k],S,{'table':0});l,h=bounds(v)
        if 'side-rail' in k:
            v0=h[0] if 'rail--1' in k else l[0]
            HOME[k]={'inner_X':float(v0),'side_qqclearance_to_56mm_upright_cube':round(abs(float(v0))-28,6)}
    emit={'poweredRelease':False,'physicalAcceptance':False,'holder_loss_caught':False,
          'assembly_scope':'Optional stock cup side rails on existing physical seat holes; not a holder/case enclosure for a dropped cube during open motion.',
          'normal_direction_contact_geometry_kg_missing':True,'tracking_poses':assess,'drop_envelope':drops,'home_side_rails':HOME}
    (H/'551-return-cup-keeper-proof.json').write_text(json.dumps(emit,indent=2)+'\n')
    S0=list(S.values())
    O=[];P=set(S)
    def put(k):
        if k not in P:return
        if S[k]['parent']:put(S[k]['parent'])
        O.append(S[k]);P.remove(k)
    for i in sorted(P):put(i)
    b.b.write_mpd(O,b.b.joints(),b.ac.RAW,H/'551-return-cup-keeper-study.mpd',{})
    with (H/'551-return-cup-keeper-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['OEM_part','qty']);w.writerows(sorted(Counter(S[k]['partId'] for k in N).items()))
if __name__=='__main__':main()
