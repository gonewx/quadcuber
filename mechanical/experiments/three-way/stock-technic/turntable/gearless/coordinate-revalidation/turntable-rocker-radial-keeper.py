"""True stock double-bore transverse-axle keeper prototype. No physically certified latch."""
import argparse,importlib.util,json,math
from itertools import combinations,product
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('m',P/'turntable-rocker-servo-datum.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
r=m.r;X,Y,Z=r.X,r.Y,r.Z
def fixture(q,dx=0.,short=True):
    old,wh,proxy,removed,meta=m.grow(q,1,'above')
    a=math.radians(r.angle(q));v=np.cos(a)*X+np.sin(a)*Z;u=-np.sin(a)*X+np.cos(a)*Z
    head=next(n for n in old if n['id']=='mounted-full-crank-axle')
    c=head['xyz_mm']
    f=np.column_stack((v,u,-Y));fminus=np.column_stack((v,-u,Y))
    kz=np.column_stack((Y,-v,u));ku=np.column_stack((u,Y,v)) # u x Y = -v, corrected below
    ku=np.column_stack((u,Y,np.cross(u,Y)))
    lq=np.column_stack((np.cross(Y,v),Y,v))
    new=[]
    def part(k,n,p,A,col=72):new.append(dict(id=k,part=str(n)+'.dat',xyz_mm=np.array(p),rot=A,color=col))
    def ok(a,b):wh.add(frozenset((a,b)))
    for mark,base in (('host',c),('input',c+48*X)):
        sink=f'{mark}-relay-transverse';link=f'{mark}-relay-oem-right-angle'
        if dx:
            j=next(n for n in old if n['id']==sink);j['xyz_mm']=j['xyz_mm']+dx*v
        reverse_cap=f'{mark}-keeper-6536-opp'
        part(reverse_cap,6536,base+32*v,fminus)
        ok(reverse_cap,sink)
        for side in (1,-1):
            name=f'{mark}-keeper-{side:+}'
            origin=base+side*8*u
            inlet=24. if side==1 else 32.
            w=name+'-side-rail'
            part(w,32316 if side==1 else 32523,origin+(40. if side==1 else 40.)*v-8*Y,lq)
            k=name+'-side-input-pin'
            if side==1:
                # One 3L pin from side rail, through native right-angle eye, to the relay rod above.
                j=next(t for t in old if t['id']==f'{mark}-relay-drive-pin')
                j.update(part='6558.dat',xyz_mm=origin+inlet*v)
                k=j['id']
            else:part(k,2780,origin+inlet*v-4*Y,r.PIN_Y,0)
            ok(k,w);ok(k,link if side==1 else reverse_cap)
            b=name+'-radial-end-6536'
            part(b,6536,origin+48*v,kz)
            z=name+'-side-end-drive-axle'
            part(z,32062 if short else 4519,origin+48*v-4*Y,r.PIN_Y,0)
            ok(z,w);ok(z,b)
        p0=f'{mark}-keeper-paired-cross-snap'
        part(p0,6558,base+40*v,ku,0)
        ok(p0,f'{mark}-keeper-+1-radial-end-6536');ok(p0,f'{mark}-keeper--1-radial-end-6536')
    return old,new,wh,proxy,removed,meta

def check(q,dx=0.,short=True):
    aa,new,wh,box,removed,_=fixture(q,dx,short)
    A=[m.h.tup(p) for p in new];B=[m.h.tup(p) for p in aa]+[a for a in r.left_right(q,'v3') if a[0] not in removed]
    bad=[];fit=[];boxref=[]
    for x,y in list(product(A,B))+list(combinations(A,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is None:continue
        (fit if frozenset((x[0],y[0])) in wh else bad).append([x[0],y[0],v])
    for b in A:
        if r.gap(box,b[2])<-1e-7:boxref.append([b[0],r.gap(box,b[2]),r.crossing(box,b[2])])
    return {'q':q,'axis_push_mm':dx,'native_strict':bad,'known_snap_or_key':fit,'box':boxref}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--long',action='store_true');cfg=ap.parse_args();out=[]
    for dx in (0.,2.):
        for q in (0.,6.,12.):
            a=check(q,dx,not cfg.long);out.append(a)
            print(dx,q,len(a['native_strict']),a['native_strict'][:8],a['box'][:2],flush=True)
    (P/('turntable-rocker-radial-keeper-proof.json' if cfg.long else 'turntable-rocker-radial-keeper-short-proof.json')).write_text(json.dumps({'scope':'Prototype radial end keeper for both native transverse axles. Not a qualified attachment or gate. Positive motor/retention force not established.','rows':out},indent=2)+'\n')
