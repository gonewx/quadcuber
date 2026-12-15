#!/usr/bin/env python3
"""Candidate native clamp cartridges; a correctly snapped roller is not an anti-roll grip."""
from collections import Counter
from itertools import combinations
import csv,json,math,subprocess
from pathlib import Path
import numpy as np
import build_correction as b
from native_check import bounds,crossing,gap

X,Y,Z=b.d.I,b.d.rot('x',90),b.d.rot('y',90)

def layout(kind):
    assert kind in ('snap','locked','vertical')
    old,nd,_=b.layout()
    b.ac.RAW.update({f.name.lower():['0 FILE '+f.name]+f.read_text(encoding='utf-8-sig').splitlines() for f in (b.here/'ldraw').glob('*.dat')})
    nd={k:n for k,n in nd.items() if not k.startswith(('jaw-finger','jaw-wheel','jaw-tire','jaw-pad-axle','jaw-joint','jaw-stop'))}
    addk=[]; mates={}
    def add(k,p,x,y,z,side,q=X,color=72):
        assert str(p)+'.dat' in b.ac.RAW
        nd[k]={'id':k,'parent':'jaw-'+('left' if side<0 else 'right'),'position':[side*x,y,z],
            'quaternion':q,'partId':str(p),'meshId':str(p)+'.dat','color':color,'includeInBom':True}
        addk.append(k);return k
    def fit(a,c,w):
        mates[frozenset((a,c))]=w
    if kind=='vertical':
        qpin=b.d.rot('z',90)
        for side in (-1,1):
            key=f'{kind}-{side}-'
            def A(label,p,x,y,z,q=X,color=72):return add(key+label,p,x,y,z,side,q,color)
            webs=[A(f'keyed-web-{y}',32449,35,y,0) for y in (14,18)]
            interface=A('interface',32316,51,32,4)
            for z in (-12,12):
                bush=A(f'keyed-bush-{z}','32123a',35,8,z,Y)
                tyre=A(f'tyre-{z}',59895,35,8,z,Y,0)
                axle=A(f'axle-{z}',4519,35,12,z,qpin,0)
                inner=A(f'retainer-low-{z}','32123a',35,4,z,Y)
                outer=A(f'retainer-high-{z}','32123a',35,22,z,Y)
                for p in webs+[bush,inner,outer]:fit(p,axle,'stock cross axle on keyed end bores')
                fit(bush,tyre,'native 32123ac01 combination')
                fit(tyre,inner,'fixed rubber groove against inner retainer')
            for z in (-4,4):
                arm=A(f'top-arm-{z}',32523,43,24,z,Z)
                pin=A(f'web-pin-{z}',2780,35,20,z,qpin,0)
                out=A(f'interface-pin-{z}',2780,51,28,z,qpin,0)
                for p in webs+[arm]:fit(p,pin,'round bore, two half plates and full top arm')
                for p in (arm,interface):fit(p,out,'round bore')
        return nd,addk,mates
    for side in (-1,1):
        for s in (-1,1):
            key=f'{kind}-{side}-{s}-'
            def A(label,p,x,y,z,q=X,color=72):return add(key+label,p,x,y,s*z,side,q,color)
            post=A('post',32523,35,24,24,Y)
            plate=A('interface',32523,35,32,32,Y)
            stem2=A('thick-pin2',6558,35,24,24,Z,1)
            stem3=A('post-plate-pin',2780,35,32,28,Z,0)
            fit(post,stem2,'aligned round pin bore')
            fit(post,stem3,'aligned round pin bore');fit(plate,stem2,'aligned round pin bore');fit(plate,stem3,'aligned round pin bore')
            stem1=A('thick-pin1',2780,35,16,20,Z,0);fit(post,stem1,'aligned round pin bore')
            if kind=='snap':
                rim=A('rim',42610,35,8,8)
                tyre=A('tyre',50951,35,8,8,X,0)
                snap=A('snap',3673,35,8,12,Z,1)
                truss=A('bearing',32316,35,24,16,Y)
                fit(rim,tyre,'certified factory tire/rim groove');fit(rim,snap,'stock 3673 factory snap')
                for p in (snap,stem1,stem2):fit(truss,p,'aligned pin bore')
            else:
                rim=A('keyed-bush',"32123a",35,8,8)
                tyre=A('tyre',59895,35,8,8,X,0)
                axle=A('axle',4519,35,8,12,Z,0)
                inner=A('inner-retainer',"32123a",35,8,4)
                outer=A('outer-retainer',"32123a",35,8,22)
                for z in (14,18):
                    truss=A(f'bearing-{z}',32449,35,20,z,Y)
                    for p in (axle,stem1,stem2):fit(truss,p,'aligned native keyed end or round pin bore')
                for p in (rim,inner,outer):fit(p,axle,'keyed axle with two axial retainers')
                fit(rim,tyre,'official LDraw 32123ac01 inserts 32123a + 59895');fit(tyre,inner,'nominal tire flange/retainer, not a second grip contact')
    return nd,addk,mates

def mesh_points(n,nd):
    return np.unique((b.ac.tris(n['meshId'])@b.ac.c.a.CV).reshape(-1,3),axis=0)

def local_audit(nd,names,mates):
    raw={name:b.mv(nd[name],nd) for name in names}
    strict={}; expected={}
    for k,j in combinations(names,2):
        p,q=raw[k],raw[j]
        if gap(p,q)>1e-6:continue
        w=crossing(p,q)
        if w is None:continue
        fit=mates.get(frozenset((k,j)))
        if fit:expected[k+' + '+j]={'witness_mm':w,'fit':fit}
        else:strict[k+' + '+j]=w
    return strict,expected

def sweep(nd,names):
    # Measured proofs from the frozen motion; lower cup rails use real triangles.
    # Positions everywhere, not relying on animation labels or false state bits.
    script="""const m=require('./mechanism'),s=m.initial();
const sample=(id,N,fn)=>Array.from({length:N+1},(_,i)=>[id,i/N,m.geom({...s,...fn(i/N)})]);
console.log(JSON.stringify([
...sample('turn seated low layer',360,t=>({deckDeg:360*t,jaw:0})),
...sample('carry entire cube',360,t=>({deckDeg:90,crank:90*t,jaw:0})),
...sample('carry at cup home',360,t=>({deckDeg:0,crank:90*t,jaw:0})),
...sample('release after reseat',64,t=>({deckDeg:90,crank:90,jaw:16*t})),
...sample('return empty',360,t=>({deckDeg:90,crank:90*t,jaw:16})),
...sample('full claw motion',64,t=>({jaw:16*t}))
]));"""
    poses=json.loads(subprocess.check_output(['node','-e',script],cwd=b.td,text=True))
    surrounding=[k for k,n in nd.items() if ('meshId' in n and n['parent']=='table') or k=='motor-table']
    native={k:mesh_points(nd[k],nd) for k in names+surrounding}
    b.ac.N=nd
    stats={}
    for stage,t,pose in poses:
        rec=stats.setdefault(stage,{'samples':0,'min_sample_AABB_mm':1e4,'first_min_witness':None,'native_crossings':{}})
        rec['samples']+=1
        a={}; minmax={}
        for k,P in native.items():
            m,v=b.ac.transform(nd[k],a,pose)
            Q=P@m.T+v
            minmax[k]=(Q.min(0),Q.max(0))
        al=np.array([minmax[k][0] for k in names]);ah=np.array([minmax[k][1] for k in names])
        bl=np.array([minmax[k][0] for k in surrounding]);bh=np.array([minmax[k][1] for k in surrounding])
        gs=np.maximum(al[:,None,:]-bh[None,:,:],bl[None,:,:]-ah[:,None,:]).max(axis=2)
        idx=np.unravel_index(np.argmin(gs),gs.shape);g=float(gs[idx])
        if g<rec['min_sample_AABB_mm']:
            rec['min_sample_AABB_mm']=round(g,6)
            rec['first_min_witness']={'fraction':t,'parts':[names[idx[0]],surrounding[idx[1]]]}
        for ii,jj in zip(*np.where(gs< -1e-6)):
            k,j=names[ii],surrounding[jj]; key=k+' + '+j
            if key in rec['native_crossings']:continue
            v=b.mv(nd[k],nd,pose);w=b.mv(nd[j],nd,pose)
            hit=crossing(v,w)
            if hit is not None:rec['native_crossings'][key]={'fraction':t,'witness_mm':hit}
    return stats

def main():
    result={}
    for kind in (tuple(__import__('sys').argv[1:]) or ('snap','locked','vertical')):
        nd,names,mates=layout(kind)
        local,fit=local_audit(nd,names,mates)
        stats=sweep(nd,names)
        cadlist=[nd[k] for k in ('frame','center-y','center-z','coupler','jaw-left','jaw-right')]+[nd[k] for k in names]
        b.b.write_mpd(cadlist,b.b.joints(),b.ac.RAW,b.here/f'{kind}-clamp-study.mpd',{})
        tally=Counter(n['partId'] for n in cadlist if 'partId' in n)
        with (b.here/f'{kind}-clamp-bom.csv').open('w') as f:
            c=csv.writer(f);c.writerow(['part','quantity']);c.writerows(sorted(tally.items()))
        result[kind]={'stock_part_counts':dict(tally),'native_local_unexpected_crossings':local,
                      'expected_mating_surface_crossings':fit,'sweeps_against_frozen_cup_and_corrected_motor':stats,
                      'hard_stop_integrated':False,'rack_return_integrated':False,'physicalAcceptance':False}
        print(kind,'local',local,'dynamic',[(k,v['min_sample_AABB_mm'],len(v['native_crossings'])) for k,v in stats.items()],flush=True)
    proof=b.here/'clamp-cartridge-proof.json'
    if proof.exists():result={**json.loads(proof.read_text()),**result}
    proof.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
