"""Signed independent rear wall against transverse axle headed end; gauge before mounting."""
import argparse,importlib.util,json,math
from itertools import product
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('m',P/'turntable-rocker-servo-gauge.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
m=g.m;r=g.r;X,Y,Z=r.X,r.Y,r.Z
def audit(q,travel=0.,method="U"):
    aa,new,wh,box,removed,_=g.geometry(q)
    v=r.phase(q)@X
    wall=[];reference={}
    for tag in ('host','input'):
        f=next(a for a in aa if a['id']==f'{tag}-relay-transverse')
        base=np.asarray(f['xyz_mm'])-16*v
        f['xyz_mm']=f['xyz_mm']+travel*v
        locations=((tag+'-rear-wall-gauge',base-8*Z,r.axes(X)),) if method=='flat' else (
            (tag+'-rear-wall-gauge',base-12*Z,r.axes(X)),
            (tag+'-L-side-wall-gauge',base-12*Z-12*X,r.axes(Z)),
            (tag+'-R-side-wall-gauge',base-12*Z+12*X,r.axes(Z)),
        )
        if method in ('reduced','near'):
            locations=(
                (tag+'-rear-wall-gauge',base-12*Z,r.axes(X)),
                (tag+'-L-side-wall-gauge',base-(16 if method=='reduced' else 12)*Z-12*X+2*Y,r.axes(Z)),
            )
        for k,b,Q in locations:
            n=dict(id=k,part='41677.dat' if method in ('reduced','near') and 'side-wall' in k else '32523.dat',xyz_mm=b,rot=Q)
            wall.append(n);reference[k]=f['id']
    weld=[m.h.tup(p) for p in aa+new]+[a for a in r.left_right(q,'v3') if a[0] not in removed]
    pos=[];hits=[];boxref=[]
    for n in wall:
        p=m.h.tup(n)
        for (k,b,c) in weld:
            if r.gap(p[2],c)>=-1e-7:continue
            x=r.crossing(p[2],c)
            if x is None:continue
            (pos if k==reference[n['id']] else hits).append([n['id'],k,x])
        if r.gap(box,p[2])<-1e-7:boxref.append([n['id'],r.gap(box,p[2]),r.crossing(box,p[2])])
    return {'q':q,'shaft_travel_mm':travel,'shaft_positive_witness':pos,'other_body_hits':hits,'box':boxref}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--method',choices=('flat','U','reduced','near'),default='reduced');cfg=a.parse_args();rows=[]
    for t in (0,-2.,-4.,-6.,-8.):
        for q in (0,6,12):
            a=audit(q,t,cfg.method);rows.append(a)
            print(t,q,len(a['shaft_positive_witness']),len(a['other_body_hits']),a['other_body_hits'][:2],flush=True)
    (P/f'turntable-rocker-radial-backstop-{cfg.method}-proof.json').write_text(json.dumps({'scope':'Native separate anchored-wall concept gauge, no independent mounted path. Negative sign only, distinguish + direction keeper and molded head.', 'rows':rows},indent=2)+'\n')
