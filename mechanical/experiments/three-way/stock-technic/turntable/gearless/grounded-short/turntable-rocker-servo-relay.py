"""Stock parallel-link input, independent fit search. No assumed servo case/connector, no release."""
import importlib.util,json,math
from itertools import combinations
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('p',P/'turntable-rocker-integrated-low.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
r=p.r;X,Y,Z=r.X,r.Y,r.Z

def new(q,arm,side,y,L):
    j,J,k=r.kin(q)[arm];tag='R' if arm==0 else 'L'
    d=side*X;S=-44.*Z+side*L*X
    p0=j.copy();p0[1]=y
    p1=p0+L*d;target=(p0+p1)/2.
    v=j.copy();v[1]=0;v[2]+=44.
    height=max(j[1],y+4)+1
    low=min(52.,y-4.)-1
    axle=3705 if height-low<=32+1e-8 else 32073 if height-low<=40+1e-8 else 3706 if height-low<=48+1e-8 else 3707
    mid=(height+low)/2.
    Q=r.phase(q)
    def row(k,id,v,A):return dict(id=k,part=str(id)+'.dat',xyz_mm=np.asarray(v),rot=A)
    return [row('crank-pin-'+tag,axle,(j[0],mid,j[2]),Q@r.PIN_Y),
            row('relay-stock-rod',32524 if L==48 else 40490,target,r.axes(d)),
            row('relay-driver-crank',41677,S+(y+6)*Y,r.axes(v)),
            row('relay-driver-pin',4519,p1+3*Y,Q@r.PIN_Y),
            row('relay-driver-shaft',3705,S+(y+16)*Y,Q@r.PIN_Y)]

def tup(x):return x['id'],x['part'],r.mesh(x)
def probe(q,arm,side,y,L,early=True):
    extra=new(q,arm,side,y,L); k=extra[0]['id']
    body,wh=p.layout(q,2)
    wh|={frozenset(a) for a in ((k,'relay-stock-rod'),('relay-stock-rod','relay-driver-pin'),
                               ('relay-driver-crank','relay-driver-pin'),('relay-driver-crank','relay-driver-shaft'))}
    V=[tup(a) for a in extra];B=[tup(a) for a in body if a['id']!=k]
    B += [a for a in r.left_right(q,'v3') if not a[0].startswith('fixed-3191-L-')]
    bad=[]
    for a in V:
        B2=[z for z in B if z[0]!=a[0]]
        for b in B2:
            if frozenset((a[0],b[0])) in wh or r.intended(a[0],b[0],'mount-crosshead'):continue
            if r.gap(a[2],b[2])>=-1e-7:continue
            v=r.crossing(a[2],b[2])
            if v is not None:
                bad.append([a[0],b[0],v])
                if early:return bad
    for a,b in combinations(V,2):
        if frozenset((a[0],b[0])) in wh or r.intended(a[0],b[0],'mount-crosshead'):continue
        if r.gap(a[2],b[2])>=-1e-7:continue
        v=r.crossing(a[2],b[2])
        if v is not None:
            bad.append([a[0],b[0],v])
            if early:return bad
    return bad
if __name__=='__main__':
    rows=[]
    for height in (70.,74.,78.,82.,86.,90.,66.,62.,58.,54.,50.):
        for arm,side in ((0,1),(1,-1)):
            K=(arm,side,height,48.)
            for q in (0.,6.,12.):
                a=probe(q,*K)
                if a:break
            print(K,q,len(a),a[:1],flush=True)
            rows.append({'crankArm':arm,'servo_side':side,'relay_mm_y':height,'length_mm':48.,'tested_until_q':q,'first_witness':a})
    scope='Only native output relay, not servo housing or reaction brace. A true parallelogram with 48mm offset on x avoids branch dead centre over 26..122 degrees if fitted.'
    (P/'turntable-rocker-relay-search.json').write_text(json.dumps({'scope':scope,'results':rows},indent=2)+'\n')
