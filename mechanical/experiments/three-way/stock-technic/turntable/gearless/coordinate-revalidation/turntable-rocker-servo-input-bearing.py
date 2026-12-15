"""Upper input gearless spindle gets its own actual stock journal, keeping motor case unloaded."""
import importlib.util,json,math
from itertools import product,combinations
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('h',P/'turntable-rocker-backstop-hanging.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
r=h.r;X,Y,Z=r.X,r.Y,r.Z
def layout(q):
    base,hung,known,removed=h.layout(q)
    base+=hung
    _,_,_,B,_,_=h.k.g.geometry(q)
    y0=16.+math.sqrt(455.)
    updated=[];ng=[]
    for a in base:
        if a['id']=='relay-direct-stock-joiner':
            a=a.copy();a['xyz_mm']=a['xyz_mm']+2*Y
        updated.append(a)
    base=updated;B=B+2*Y
    def add(k,n,x,Q,c=72):ng.append(dict(id=k,part=str(n)+'.dat',xyz_mm=np.array(x),rot=np.array(Q),color=c))
    def fit(a,b):known.add(frozenset((a,b)))
    ring=np.column_stack((-Z,-X,Y))
    A=np.column_stack((Y,Z,X));pinz=np.column_stack((Z,Y,-X))
    add('relay-independent-input-yoke-crossbeam',32525,(48.,y0+56,-68.),A)
    for qx in (32.,64.):
        point=f'relay-crossbeam-true-fixed-mate-{int(qx)}'
        add(point,2780,(qx,y0+56,-72.),pinz,0)
        fit(point,'GEK-upper-true-5x7-riser');fit(point,'relay-independent-input-yoke-crossbeam')
    for Xw,T in [(24.,'L'),(72.,'R')]:
        p=f'relay-true-input-support-port-{T}';n=f'relay-true-input-support-forward-{T}';f=f'relay-true-input-support-snap-{T}';s=f'relay-true-input-journal-snap-{T}'
        add(p,15100,(Xw,y0+56,-60),ring,0)
        fit(p,'relay-independent-input-yoke-crossbeam')
        add(n,32523,(Xw,y0+64,-52),r.axes(Z))
        add(f,2780,(Xw,y0+60,-60),r.PIN_Y,0)
        fit(f,n);fit(f,p)
        add(s,2780,(Xw,y0+68,-44),r.PIN_Y,0)
        fit(s,n);fit(s,'relay-independent-input-journal')
    add('relay-independent-input-journal',32524,(48.,y0+72,-44),r.axes(X))
    fit('relay-independent-input-journal','input-relay-5713-spindle')
    add('relay-independent-input-journal-lower',32523,(48.,y0+64,-44),r.axes(X))
    fit('relay-independent-input-journal-lower','input-relay-5713-spindle')
    for Xw in (40.,56.):
        n=f'relay-two-journal-tie-{int(Xw)}'
        add(n,2780,(Xw,y0+68,-44),r.PIN_Y,0)
        fit(n,'relay-independent-input-journal')
        fit(n,'relay-independent-input-journal-lower')
    return base,ng,known,removed,B
def audit(q):
    aa,ng,wh,removed,proxy=layout(q)
    S=[h.k.m.h.tup(p) for p in ng]+[h.k.m.h.tup(p) for p in aa if p['id']=='relay-direct-stock-joiner']
    A=[h.k.m.h.tup(p) for p in aa if p['id']!='relay-direct-stock-joiner']
    A+=[a for a in r.left_right(q,'v3') if a[0] not in removed]
    bad=[];fit=[];proxyc=[]
    for x,y in list(product(S,A))+list(combinations(S,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is None:continue
        (fit if frozenset((x[0],y[0])) in wh else bad).append([x[0],y[0],v])
    for x in S:
        if r.gap(x[2],proxy)>=-1e-7:continue
        v=r.crossing(x[2],proxy)
        proxyc.append([x[0], v])
    return {'q':q,'strict':bad,'known_native_fit':fit,'vendor_AABB_caution':proxyc}
if __name__=='__main__':
    out=[]
    for q in (0.,6.,12.):
        a=audit(q);out.append(a);print(q,len(a['known_native_fit']),len(a['strict']),a['strict'][:6],a['vendor_AABB_caution'][:4],flush=True)
    (P/'turntable-rocker-real-upper-input-two-journals-proof.json').write_text(json.dumps({'scope':'Actual independent input bearing checks. Housing outline only, motor and positive two direction radial capture still unmeasured. Stock axial journal round bore geometry does not read out installed load.','rows':out},indent=2)+'\n')
