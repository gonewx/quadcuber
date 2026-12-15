"""Test a separate all-stock planar brace from genuine coupler holes.
Exact diagonal: (43,16)→(32,16+sqrt(455)) at 24 mm, (43,16)→(0,same) at 48 mm.
Does not imply this brace fits or that the higher bearing is mounted.
"""
import importlib.util,json,math
from itertools import combinations,product
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('r',P/'turntable-rocker.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
X,Y,Z=r.X,r.Y,r.Z
def layout(q,z):
    y=16.+math.sqrt(455.)
    marker=1 if z==-28 else -1
    a=[]; good=set()
    def part(id,n,p,Q,col=4):a.append(dict(id=id,part=str(n)+'.dat',xyz_mm=np.array(p),rot=np.array(Q),color=col))
    def match(a,b):good.add(frozenset((a,b)))
    pinz=np.column_stack((Z,Y,-X))
    b={side:np.array([43*m,16.,z]) for side,m in (('L',-1),('R',1))}
    c={side:np.array([32*m,y,z]) for side,m in (('L',-1),('R',1))}
    mid=np.array([0.,y,z])
    def beam(name,n,P,Q,dz):
        p=(P+Q)/2;p[2]+=marker*dz
        v=Q-P;v/=np.linalg.norm(v)
        U=np.column_stack((np.cross(Z,v),Z,v))
        part(name,n,p,U)
    for side in ('L','R'):
        base=b[side];upper=c[side]
        part('triangle-base-'+side,15100,base,r.PIN_NEG_Y,0)
        part('triangle-upper-'+side,15100,upper,r.PIN_Y,0)
        match('triangle-base-'+side,('left:' if side=='L' else '')+'guide-fixed-long-43')
        for off in (6,10):
            beam(f'triangle-short-{side}-{off}',32449,base,upper,off)
        for lbl,p in (('base',base),('upper',upper)):
            p=p+Z*(marker*(8 if side=='L' or lbl=='upper' else 12))
            name=f'triangle-{lbl}-axis-{side}'
            part(name,2780 if side=='L' or lbl=='upper' else 6558,p,pinz,0)
            match(name,'triangle-'+lbl+'-'+side)
            for off in (6,10):match(name,f'triangle-short-{side}-{off}')
        match('triangle-upper-'+side,'triangle-index-top')
    part('triangle-center',15100,mid,r.PIN_Y,0)
    match('triangle-center','triangle-index-top')
    beam('triangle-center-diagonal',32524,b['R'],mid,16)
    part('triangle-diagonal-center-axis',6558,mid+Z*(marker*8),pinz,0)
    match('triangle-diagonal-center-axis','triangle-center')
    match('triangle-diagonal-center-axis','triangle-center-diagonal')
    match('triangle-base-axis-R','triangle-center-diagonal')
    part('triangle-index-top',40490,[0,y+8,z],r.axes(X),72)
    return a,good
def audit(q,z):
    a,wh=layout(q,z)
    def tup(p):return p['id'],p['part'],r.mesh(p)
    t=list(map(tup,a));strict=[];fit=[]
    for x,y in list(product(t,r.left_right(q,'v3')))+list(combinations(t,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is None:continue
        (fit if frozenset((x[0],y[0])) in wh else strict).append([x[0],y[0],v])
    return {'jaw_mm':q,'z_anchor_mm':z,'strict':strict,'fits':fit}
if __name__=='__main__':
    result=[]
    for z in (-76.,-28.):
        for q in (0.,12.):
            s=audit(q,z)
            print(z,q,len(s['strict']),s['strict'][:5],flush=True)
            result.append(s)
    (P/'turntable-rocker-foot-triangle-proof.json').write_text(json.dumps({'scope':'Real lower triangle, independent before extending to top bearing. Fail not resolved by matching lengths','samples':result},indent=2)+'\n')
