"""Run the real fourbar trajectory with the local gearless jaw parts installed."""
import argparse, hashlib, importlib.util, json, math, subprocess
from collections import defaultdict
import numpy as np
from pathlib import Path

P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('stock_rocker',P/'turntable-rocker.py')
r=importlib.util.module_from_spec(s);s.loader.exec_module(r)

def run(mode, divisions):
    b=r.B;n=r.assembly()
    anchor=None
    if mode in ('grounded-outer','closed-reaction','integrated-low-v2','relay-tube','servo-above-proxy','servo-gauge-coupled','dual-sign-v4','dual-sign-v5','dual-sign-v6','dual-sign-v8'):
        source={'grounded-outer':'turntable-rocker-anchor','closed-reaction':'turntable-rocker-closed-reaction','integrated-low-v2':'turntable-rocker-integrated-low','relay-tube':'turntable-rocker-servo-head-relay','servo-above-proxy':'turntable-rocker-servo-datum','servo-gauge-coupled':'turntable-rocker-servo-gauge','dual-sign-v4':'turntable-rocker-dual-sign-keeper-v4-archived','dual-sign-v5':'turntable-rocker-dual-sign-keeper-v5-archived','dual-sign-v6':'turntable-rocker-dual-sign-keeper-v6-archived','dual-sign-v8':'turntable-rocker-dual-sign-keeper-v8-candidate'}[mode]
        ss=importlib.util.spec_from_file_location('rocker_anchor',P/(source+'.py'))
        anchor=importlib.util.module_from_spec(ss);ss.loader.exec_module(anchor)
    model_mode='mount-crosshead' if mode in ('integrated-low-v2','relay-tube','servo-above-proxy','servo-gauge-coupled','dual-sign-v4','dual-sign-v5','dual-sign-v6','dual-sign-v8') else ('v3' if anchor is not None else mode)
    def discard(k):
        return r.dropped(k,model_mode) or (mode in ('integrated-low-v2','relay-tube','servo-above-proxy','servo-gauge-coupled','dual-sign-v4','dual-sign-v5','dual-sign-v6','dual-sign-v8') and k.startswith('fixed-3191-L-'))
    names=[k for k,v in n.items() if v.get('meshId') and not discard(k)
           and v['parent'] in ('frame','crank-root','follower-root','center-y','center-z','coupler','jaw-left','jaw-right','yaw-ring','deck','cup','flip-arm','tray','table','input_drive')]
    excluded={k:v.get('parent') for k,v in n.items() if v.get('meshId') and not discard(k) and k not in names}
    v8="""const m=require('./mechanism'),s=m.initial(),D=Number(process.argv[1]);
const fs=(N,fn)=>Array.from({length:N+1},(_,i)=>m.geom({...s,...fn(i/N)}));
console.log(JSON.stringify({
'flip-held':fs(3*D,t=>({deckDeg:90,crank:90*t,jaw:0})),
'open-up':fs(D,t=>({deckDeg:90,crank:90,jaw:12*t})),
'open-return':fs(3*D,t=>({deckDeg:90,crank:90*(1-t),jaw:12})),
'close-home':fs(D,t=>({deckDeg:0,crank:0,jaw:12*(1-t)})),
'cup-reindex-and-hold':fs(D,t=>({deckDeg:90*t,crank:20,jaw:0}))
}));"""
    poses=json.loads(subprocess.check_output(['node','-e',v8,str(divisions)],cwd=b.td,text=True))
    b.ac.N=n
    local={};fixed={}
    for k in names:
        a=n[k];part=('99550c01.dat' if k in ('motor-table','motor-rocker') else a['meshId'])
        A=r.native(part)@r.CV # legacy quaternion is viewer axes; apply same conversion as the repository's B.mv
        v=A.reshape(-1,3);l,h=v.min(0),v.max(0)
        local[k]=(A, (l+h)/2.,(h-l)/2.)
        if a['parent']=='frame':
            T,p=b.ac.transform(a,{},{});fixed[k]=A@T.T+p
    witness_axis=[]
    allp=poses['open-up'][len(poses['open-up'])//2]
    for key in names:
        if not (key.startswith(('motor-','adaptor-','left_APQ:adaptor-','seat-','vertical-','rack-yoke','follower-link'))):continue
        a=n[key]
        part=('99550c01.dat' if key in ('motor-table','motor-rocker') else a['meshId'])
        Q,t0=b.ac.transform(a,{},allp)
        own=r.native(part)@r.CV@Q.T+t0
        ref=b.mv(a,n,allp,k=part)
        e=float(np.max(np.abs(own-ref)))
        delta=float(np.max(np.abs(r.native(part)@Q.T+t0-ref)))
        assert e<1e-8,(key,e)
        witness_axis.append((key,round(e,10),round(delta,6)))
    assert any(x[2]>1.0 for x in witness_axis),witness_axis
    seen={}
    result={}
    for seg,steps in poses.items():
        stage={};checks=0;candidates=0;new_penetration=0;lower=float('inf')
        for i,p0 in enumerate(steps):
            p=dict(p0); q=float(p['jaw_left']);p['jaw_gear']=0
            c0={};R,t=b.ac.transform(n['coupler'],c0,p)
            proxy=None
            if mode=='grounded-outer':parts,mates=anchor.layout(q,'outer')
            elif mode=='closed-reaction':parts,mates=anchor.layout(q)
            elif mode=='integrated-low-v2':parts,mates=anchor.layout(q,2)
            elif mode=='relay-tube':
                host,relay,mates,_=anchor.geometry(q,48.,1,24.,'tube')
                parts=host+relay
            elif mode=='servo-above-proxy':
                parts,mates,proxy,_,_=anchor.grow(q,1,'above')
            elif mode=='servo-gauge-coupled':
                pts,new,mates,proxy,_,_=anchor.geometry(q)
                parts=pts+new
            elif mode in ('dual-sign-v4','dual-sign-v5','dual-sign-v6','dual-sign-v8'):
                pts,new,mates,_,proxy=anchor.layout(q,0.)
                parts=pts+new
            else:parts,mates=r.model(q,mode),set()
            known=lambda i,j: r.intended(i,j,model_mode) or frozenset((i,j)) in mates
            W={a['id']:r.mesh(a)@R.T+t for a in parts}
            if proxy is not None:W['nominal-vendor-envelope-not-real-shape']=proxy@R.T+t
            pose_names=[];lo=[];hi=[];trans={}
            for k in names:
                A,u,e=local[k]
                if k in fixed:
                    L,H=r.bounds(fixed[k]);trans[k]=None
                else:
                    T,d=b.ac.transform(n[k],c0,p);trans[k]=(T,d)
                    c=T@u+d;v=abs(T)@e;L,H=c-v,c+v
                pose_names.append(k);lo.append(L);hi.append(H)
            lo=np.asarray(lo);hi=np.asarray(hi)
            for k,m in W.items():
                a,z=r.bounds(m)
                g=np.maximum(a-hi,lo-z).max(1)
                lower=min(lower,min((float(x) for j,x in enumerate(g) if not known(k,pose_names[j])),default=1e9))
                checks+=len(g)
                for j in np.flatnonzero(g<-1e-7):
                    old=pose_names[j]
                    if known(k,old):continue
                    candidates+=1
                    key=f'{k} :: {old}'
                    if key in stage:continue
                    if old in fixed: mesh=fixed[old]
                    else:
                        T,d=trans[old];mesh=local[old][0]@T.T+d
                    cross=r.crossing(m,mesh)
                    if cross is None:continue
                    stage[key]={'sample':i,'local_jaw_mm':q,'crank_deg':p['crank'],'deck_deg':p['table'],'witness_world_mm':cross}
                    if key not in seen:
                        new_penetration+=1
                        seen[key]=seg
        result[seg]={'samples':len(steps),'pair_checks':checks,'AABB_candidates':candidates,
                     'minimum_AABB_separation_mm_not_penetration':round(lower,6),'unique_strict_crossings':stage}
        print(seg,'poses',len(steps),'pairs',checks,'strict',len(stage),'new',new_penetration,list(stage.items())[:4],flush=True)
    return {'phase':mode,'native_base_sha256':hashlib.sha256((r.FOUR/'build_integrated_turntable_candidate.py').read_bytes()).hexdigest(),
            'purpose':'Diagnose swept new components (any vendor envelope is not a measured shape) only. Local self pairs are in the companion HOME report. True nominal geometry samples, not continuous solver or load sign acceptance.',
            'evaluated_legacy_nodes':names,'excluded_other_parent':excluded,'physical_acceptance':False,'legacy_viewer_basis_validated_against_B_mv':witness_axis,'paths':result}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mode',default='mount')
    ap.add_argument('--divisions',type=int,default=4)
    c=ap.parse_args()
    out=run(c.mode,c.divisions)
    (P/f'rocker-{c.mode}-coupled-cv-checked-{c.divisions}.json').write_text(json.dumps(out,indent=2)+'\n')
