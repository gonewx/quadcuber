"""Probe true stock beams for a passive catcher around the unchanged low turntable; not a fitted catcher."""
import importlib.util,json,math,subprocess
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('r',P/'turntable-rocker.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def phases():
    js="""const m=require('./mechanism'),s=m.initial();const f=(n,fn)=>Array.from({length:n+1},(_,i)=>m.geom({...s,...fn(i/n)}));
console.log(JSON.stringify({
 'cup':[...f(12,t=>({deckDeg:90*t,jaw:12,crank:0})),...f(12,t=>({deckDeg:-90*t,jaw:12,crank:20}))],
 'flip':f(24,t=>({deckDeg:90,jaw:0,crank:90*t})),
 'return':f(24,t=>({deckDeg:90,jaw:12,crank:90*t}))
}));"""
    return json.loads(subprocess.check_output(['node','-e',js],cwd=r.B.td))
def audit():
    N=r.assembly();r.B.ac.N=N
    anchor=[k for k,n in N.items() if n.get('meshId') and n.get('parent')=='frame']
    motion=[k for k,n in N.items() if n.get('meshId') and n.get('parent') in ('table','crank-root','follower-root','coupler','jaw-left','jaw-right') and not r.dropped(k,'v3')]
    F=phases()
    first=F['cup'][0]
    A=r.native('32278.dat')@r.axes(r.X).T
    lowA,hiA=r.bounds(A)
    rows={}
    for Y in (-38,-42,-46):
        for zz in range(-56,57,8):
            id=f'origin-x-span-Z{zz:+03d}-Y{Y:+03d}'
            V=np.array([0.,float(Y),float(zz)])
            rows[id]={'mesh':A+V,'lo':lowA+V,'hi':hiA+V,'first':{},'xyz':V.tolist()}
    targets={k:r.B.mv(N[k],N,first,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None) for k in anchor}
    def hit(g,T,k,s,i):
        if (s in g['first']) or r.gap(T,g['mesh'])>=-1e-7:return
        p=r.crossing(T,g['mesh'])
        if p is not None:g['first'][s]=dict(part=k,sample=i,witness_xyz_mm=p)
    for g in rows.values():
        for k,T in targets.items():hit(g,T,k,'frame',0)
    for label,states in F.items():
        for i,p in enumerate(states):
            p['jaw_gear']=0
            bounds=[]
            for k in motion:
                rot,m=r.B.ac.transform(N[k],{},p)
                T=r.native(N[k]['meshId'])@r.CV
                aa,bb=r.bounds(T)
                centre=(aa+bb)/2
                breadth=abs(rot)@((bb-aa)/2)
                origin=rot@centre+m
                bounds.append((k,origin-breadth,origin+breadth))
            for k,l,h in bounds:
                if h[1]<-50 or l[1]>-34:continue
                candidates=[g for g in rows.values() if label not in g['first'] and max(np.maximum(l-g['hi'],g['lo']-h))<-1e-7]
                if not candidates:continue
                T=r.B.mv(N[k],N,p)
                for g in candidates:hit(g,T,k,label,i)
        print(label,'poses',len(states),'rows hit so far',sum(bool(v['first'])for v in rows.values()),flush=True)
    o=[{'xyz_mm':x['xyz'],'first_strict_part_intersection':x['first']} for x in rows.values()]
    print('per elevation survivors:',[(y,[x['xyz_mm'][2]for x in o if x['xyz_mm'][1]==y and not x['first_strict_part_intersection']])for y in (-38,-42,-46)])
    (P/'turntable-rocker-catch-ladder-cv-checked.json').write_text(json.dumps({'scope':'Exploratory stock 15L original mesh beams as true test coupons. Unmounted, not a catch, not loaded or continuously checked; surviving strips may not arrest a cube. Includes actual static body cases and table/flip motions.','rows':o},indent=2)+'\n')
if __name__=='__main__':audit()
