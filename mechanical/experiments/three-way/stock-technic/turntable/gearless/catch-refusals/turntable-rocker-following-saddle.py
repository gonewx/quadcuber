"""Removable non-actuated stock follow-saddle interference trial. Never qualified for D turn, loading, catch or powered operation."""
import importlib.util,json,math,subprocess
from itertools import combinations
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('r',P/'turntable-rocker.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
X,Y,Z=r.X,r.Y,r.Z
def saddle(q):
    ps=[];fit=[]
    def put(k,n,p,A):ps.append(dict(id=k,part=str(n)+'.dat',xyz_mm=np.array(p),rot=np.array(A)))
    def m(a,b):fit.append(frozenset((a,b)))
    A=np.column_stack((Z,X,Y))
    top=np.column_stack((-Y,-Z,X))
    B=np.column_stack((Y,Z,X))
    ZP=np.column_stack((Z,Y,-X))
    for role,sg in (('R',1.),('L',-1.)):
        x=(51.+q)*sg
        for z in (-28.,12.):
            h=f'{role}-{z:+g}'
            a='safety-pin-to-cartridge-'+h;c='safety-follow-leg-'+h
            p='safety-follow-upper-pin-'+h;v='safety-follow-shelf-'+h;t='safety-follow-lower-pin-'+h
            put(a,15100,[x,40,z],top)
            put(c,32525,[x+8*sg,0.,z],A)
            put(p,2780,[x+4*sg,40,z],np.eye(3))
            elbow='safety-follow-lower-index-'+h
            put(elbow,15100,[x,-32.,z],np.diag([sg,sg,1.]))
            put(v,32316,[(35.+q)*sg,-32,z+8.],B)
            put(t,2780,[x,-32.,z+4.],ZP)
            m(elbow,c);m(t,elbow)
            m(a,'vertical-1-interface' if role=='R' else 'vertical--1-interface')
            m(p,a);m(p,c);m(t,v)
    return ps,set(fit)
def phases():
    js="""const m=require('./mechanism'),s=m.initial();
console.log(JSON.stringify(Array.from({length:19},(_,i)=>({angle:i*5,trans:m.geom({...s,deckDeg:90,crank:i*5,jaw:0})}))));"""
    return json.loads(subprocess.check_output(['node','-e',js],cwd=r.B.td))
def stage():
    n=r.assembly();r.B.ac.N=n;pn=phases()
    plants=[k for k,v in n.items() if v.get('meshId') and not r.dropped(k,'v3')]
    parts,fit=saddle(0.)
    native=[(p['id'],r.mesh(p))for p in parts]
    known=[]
    for (k,A),(l,B) in combinations(native,2):
        if r.gap(A,B)<-1e-7 and r.crossing(A,B) and frozenset((k,l)) not in fit:known.append((k,l))
    ans=[]
    for step in pn:
        p=step['trans']; k0={};R,off=r.B.ac.transform(n['coupler'],k0,p)
        W=[(k,mesh@R.T+off)for k,mesh in native]
        fixed=[]
        for k in plants:
           A,m=r.B.ac.transform(n[k],k0,p)
           T=r.native('99550c01.dat' if k in ('motor-table','motor-rocker') else n[k]['meshId'])
           a,b=r.bounds(T);sz=abs(A)@((b-a)/2);ct=A@((b+a)/2)+m
           fixed.append((k,ct-sz,ct+sz))
        witnesses=[];knownfit=[]
        for k,T in W:
           a,b=r.bounds(T)
           for j,l,h in fixed:
               if np.maximum(a-h,l-b).max()>=-1e-7:continue
               c=r.crossing(T,r.B.mv(n[j],n,p,k='99550c01.dat' if j in ('motor-table','motor-rocker') else None))
               if c is not None:
                   (knownfit if frozenset((k,j)) in fit else witnesses).append([k,j,c])
        ans.append({'input_crank_deg':step['angle'],'body_noise':known,'unexpected_real_body_intersections':witnesses,'requested_native_fits':knownfit})
        print(step['angle'],len(witnesses),witnesses[:2],flush=True)
    (P/'turntable-rocker-following-saddle-clear-axle-v3-proof.json').write_text(json.dumps({'scope':'Independent real OEM geometry test of a hand-mode cage under the held cube; shelf joint is not assembled load-safe and this must never be present during bottom-layer rotation. Never counts as a released catcher.','rows':ans},indent=2)+'\n')
if __name__=='__main__':stage()
