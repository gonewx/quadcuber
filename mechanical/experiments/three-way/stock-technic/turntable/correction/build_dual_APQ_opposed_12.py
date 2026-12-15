#!/usr/bin/env python3
"""Combine both actual keyed-crank/PQ guide receivers with the real opposed 12 mm native fixture."""
from collections import Counter
from itertools import combinations
import csv,json,subprocess
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from native_check import bounds,crossing
import verify_right_PQ_replacement as r
import build_opposed_12_fixture as op
b=r.b
S=np.diag([-1.,1,1]);Y=np.diag([1.,-1,1])

def build():
    S12,m12=op.build()
    right,_,ad,act,mat,_=r.build()
    ns=ad+act
    n={**S12,**{k:dict(right[k]) for k in ns}}
    for k in ('crank-root','follower-root'):
        n[k]=right[k]
    mirror={}
    surface_axis_samples={}
    for k in ns:
        if k=='input-cross-shaft':
            mirror[k]=k;continue
        t=Y if n[k]['partId'] in ('60483','32526') else S
        x,y,z=n[k]['position']; mat_world=np.asarray(b.d.mat(n[k]['quaternion']))
        q=Rotation.from_matrix(S@mat_world@t).as_quat()
        j='left_APQ:'+k
        n[j]={**n[k],'id':j,'position':[-x,y,z],'quaternion':q.tolist()}
        mirror[k]=j
        # Classify intentional orientations as rotations of real stock meshes. A slightly different triangulation
        # does not grant a short clearance waiver; true left geometry is scanned independently below.
        P=np.unique(b.ac.tris(n[k]['meshId']).reshape(-1,3),axis=0)
        dist=cKDTree(P).query(P@t.T)[0].max()
        surface_axis_samples[k]=round(float(dist)*.4,5)
    matches={**m12}
    for keys,why in mat.items():
        if all(k in n for k in keys):matches[keys]=why
        keys2=[mirror.get(k,'left:'+k) for k in keys]
        if all(k in n for k in keys2):matches[frozenset(keys2)]=why
    for x in ('guide-fixed-long-75',):
        for z in (-52,-60,-68,-44):
            if z in (-52,-60):
                pick=f'adaptor-branch-spacer-pin-{z}'
            elif z==-44:pick='adaptor-inlet-pin-1'
            else:continue
            matches[frozenset((x,pick))]='positive guide rectangle base joint'
            matches[frozenset(('left:'+x,'left_APQ:'+pick))]='positive guide rectangle base joint'
    return n,matches,ns,[mirror[k] for k in ns if mirror[k]!=k],surface_axis_samples

def verify(n,fit,right,left,surf):
    al=[k for k in right+left if n[k]['parent'] in ('crank-root','follower-root')]
    roots=set(al); dep=set(right+left)
    # Compare the new connected assemblies against the already screened opposed fixture.
    scan=[k for k in n if n[k].get('meshId') and k!='jaw-12t']
    stat={}
    for k in scan:
        if k not in roots:stat[k]=b.mv(n[k],n)
    raw={k:b.ac.tris(n[k]['meshId'])@b.ac.c.a.CV for k in roots}
    js="""const m=require('./mechanism'),s=m.initial();console.log(JSON.stringify(Array.from({length:181},(_,i)=>m.geom({...s,crank:i/2}))));"""
    fs=json.loads(subprocess.check_output(['node','-e',js],cwd=b.td,text=True))
    wh={}; nh={}
    for jaw in (0,6,12):
        sta={k:P+[jaw*(-1 if n[k]['parent']=='jaw-left' else 1 if n[k]['parent']=='jaw-right' else 0),0,0] for k,P in stat.items()}
        sb={k:bounds(P) for k,P in sta.items()}
        b.ac.N=n
        def active(p):
            cc={}
            m,o=b.ac.transform(n['coupler'],cc,p)
            return {k:(b.ac.mesh(n[k],P,cc,p)-o)@m for k,P in raw.items()},m,o
        old,_,_=active(fs[0]); br={k:bounds(P) for k,P in old.items()};br.update(sb)
        ok=[]; un=[]
        for k,j in combinations(scan,2):
            if not (k in dep or j in dep):continue
            x,xx=br[k];v,vv=br[j]
            if x[0]>=vv[0]-1e-7 or v[0]>=xx[0]-1e-7:continue
            (ok if frozenset((k,j)) in fit else un).append((k,j))
        for f_idx,p in enumerate(fs):
            B,m,o=active(p)
            bb={k:bounds(U) for k,U in B.items()};bb.update(sb)
            for k,j in un+ok:
                key=k+' + '+j
                if key in wh or key in nh:continue
                if f_idx>0 and k not in roots and j not in roots:continue
                lx,hx=bb[k];ly,hy=bb[j]
                if np.maximum(lx-hy,ly-hx).max()>=-1e-7:continue
                P=B[k] if k in roots else sta[k];Q=B[j] if j in roots else sta[j]
                w=crossing(P,Q)
                if w is None:continue
                w=(np.asarray(w)@m.T+o).round(5).tolist()
                (wh if frozenset((k,j)) in fit else nh)[key]={'day_native_crank_deg':f_idx/2,'jaw_mm':jaw,'witness_mm':w}
    return {'samples':543,'max_step_deg':.5,'fixed_jaw_positions_checked_mm':[0,6,12],'native_mating_witnesses':wh,'strict_nonmating_crossings':nh,
            'native_rotated_variant_vertex_checks_mm':surf,'physicalAcceptance':False,'OEM_case_attached':False,
            'both_racks_inward_preloaded_or_hardware_confirmed':False,'required_three_actuator_torques_measured':False}

def main():
    n,fit,r,l,surf=build()
    o=verify(n,fit,r,l,surf)
    todo=set(n);ordered=[]
    def visit(k):
        if k not in todo:return
        if n[k]['parent']:visit(n[k]['parent'])
        ordered.append(n[k]);todo.remove(k)
    for k in sorted(n):visit(k)
    b.b.write_mpd(ordered,b.b.joints(),b.ac.RAW,b.here/'dual-APQ-opposed-12.mpd',{})
    with (b.here/'dual-APQ-opposed-12-bom.csv').open('w') as f:
        c=csv.writer(f);c.writerow(['part','count']);c.writerows(sorted(Counter(k['partId'] for k in ordered if 'partId' in k).items()))
    (b.here/'dual-APQ-opposed-12-proof.json').write_text(json.dumps(o,indent=2)+'\n')
    print('NONMATING',o['strict_nonmating_crossings'],'mate count',len(o['native_mating_witnesses']),'mirror max',max(surf.values()),flush=True)
if __name__=='__main__':main()
