#!/usr/bin/env python3
"""Reproduce five pre-correction part-to-part contacts, then check replacement paths."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess

import numpy as np

import audit_complete as c
import design as d

RAW=c.b.native()
N={n['id']:n for n in c.N}
OLD=[
 ('old-stop-left','32523',( -32,8,16),d.I,'jaw-left','bottom-lip--32'),
 ('old-stop-right','32523',(32,8,16),d.I,'jaw-right','bottom-lip-32'),
 ('old-front-rod','32525',(44,40,24),d.I,'jaw-right','motor-table'),
 ('old-pad-axle-left','4519',(-35,8,16),d.rot('y',90),'jaw-left','bottom-lip--32'),
 ('old-pad-axle-right','4519',(35,8,16),d.rot('y',90),'jaw-right','bottom-lip-32'),
]
NEW=[
 ('jaw-stop-left','bottom-lip--32'),('jaw-stop-right','bottom-lip-32'),
 ('jaw-rod-front-right','motor-table'),('jaw-rod-right-0','motor-table'),
 *[(f'jaw-pad-axle-{side}-{z}',lip) for side,lip in [('left','bottom-lip--32'),('right','bottom-lip-32')] for z in [-8,8]]
]

@lru_cache(None)
def tris(n):
    t=[]
    for row in RAW[n]:
        p=row.split()
        if not p:continue
        if p[0]=='1':
            v=tris(' '.join(p[14:]).lower().replace('\\','/'))
            if len(v):t.append(v@np.array(p[5:14],float).reshape(3,3).T+np.array(p[2:5],float))
        if p[0] in ('3','4'):
            q=np.array(p[2:],float).reshape(-1,3)
            t.append(q[:3][None])
            if len(q)>3:t.append(q[[0,2,3]][None])
    return np.concatenate(t) if t else np.empty((0,3,3))

def transform(n,frames,pose):
    if n['id'] in frames:return frames[n['id']]
    m=np.array(d.mat(n['quaternion'])); v=np.array(n['position'],float)
    j=c.J.get(n['id'])
    if j:
        x=pose.get(j['id'],0)
        if j['type']=='prismatic':v=v+m@np.array(j['axis'])*x
        else:
            k=next(i for i,t in enumerate(j['axis']) if t)
            m=m@np.array(d.mat(d.rot('xyz'[k],x*j['axis'][k])))
    if n['parent']:
        mm,vv=transform(N[n['parent']],frames,pose); m=mm@m;v=mm@v+vv
    frames[n['id']]=m,v
    return m,v

def mesh(n,raw_m,frames,pose):
    m,v=transform(n,frames,pose)
    return raw_m@m.T+v

def crossing(A,B):
    lo,hi=B.min(1),B.max(1)
    for s,t in ((0,1),(1,2),(2,0)):
        for p,q in zip(A[:,s],A[:,t]):
            ix=((lo<=np.maximum(p,q)+1e-7)&(hi>=np.minimum(p,q)-1e-7)).all(1);m=B[ix]
            if not len(m):continue
            e,f=m[:,1]-m[:,0],m[:,2]-m[:,0];dr=q-p;u=np.cross(dr,f);det=(e*u).sum(1);good=abs(det)>1e-9
            inv=np.divide(1.,det,out=np.zeros_like(det),where=good);pq=p-m[:,0];v=(pq*u).sum(1)*inv;z=np.cross(pq,e);w=(dr*z).sum(1)*inv;k=(f*z).sum(1)*inv
            ok=good&(v>2e-4)&(w>2e-4)&(v+w<1-2e-4)&(k>2e-4)&(k<1-2e-4)
            if any(ok):return (p+dr*k[np.where(ok)[0][0]]).round(4).tolist()
    return None

def main():
    script="""
const m=require('./mechanism.js'),s=m.initial();
console.log(JSON.stringify(Array.from({length:901},(_,i)=>m.geom({...s,crank:i/10,deckDeg:90,jaw:0}))));
"""
    poses=json.loads(subprocess.check_output(['node','-e',script],cwd=c.HERE,text=True))
    frozen={k:tris(N[k]['meshId'])@c.a.CV for k in set(x for pair in NEW for x in pair)}
    coords={}
    old_hits={}
    for id,part,p,q,parent,ob in OLD:
        node={'id':id,'position':p,'quaternion':q,'parent':parent}
        v=mesh(node,tris(part+'.dat')@c.a.CV,coords,poses[-1])
        w=mesh(N[ob],frozen[ob],coords,poses[-1])
        old_hits[id+'/'+ob]=crossing(v,w) or crossing(w,v)
    assert all(x is not None for x in old_hits.values()),old_hits
    new={'+'.join(pair):{'minimum_aabb_face_separation_mm':1e9,'aabb_overlap_samples':0,'strict_mesh_witness':None} for pair in NEW}
    native_point={k:np.unique(v.reshape(-1,3),axis=0) for k,v in frozen.items()}
    for i,pose in enumerate(poses):
        c0={}; bounds={k:((v:=mesh(N[k],mv,c0,pose)).min(0),v.max(0)) for k,mv in native_point.items()}
        for m,n in NEW:
            l,h=bounds[m];ll,hh=bounds[n];e=float(np.maximum(l-hh,ll-h).max());s=new[m+'+'+n]
            s['minimum_aabb_face_separation_mm']=min(s['minimum_aabb_face_separation_mm'],round(e,5))
            if e>=-1e-8:continue
            s['aabb_overlap_samples']+=1
            if s['strict_mesh_witness'] is None:
                v=mesh(N[m],frozen[m],c0,pose);w=mesh(N[n],frozen[n],c0,pose)
                p=crossing(v,w) or crossing(w,v)
                if p is not None:s['strict_mesh_witness']={'input_deg':i/10,'world_mm':p}
    k={'old_five_confirmed_strict_witnesses_at_input_90deg_cup_90deg':old_hits,
       'corrected_homologous_pairs_901_samples_step_0.1deg':new,
       'scope':'Original BFC triangle surfaces. Strict crossings exclude segment ends and triangle edges. Replacement AABB separation is conservative at the sampled poses only; other pairings/continuous manufacture and load not certified.'}
    (c.HERE/'contact-correction.json').write_text(json.dumps(k,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(k,ensure_ascii=False))
    assert not any(v['strict_mesh_witness'] for v in new.values()),new

if __name__=='__main__':main()
