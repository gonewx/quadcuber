"""True side-coupled OEM stationary rear wall; first fixed proof independent of the q12 side finger."""
import importlib.util,json,math
from itertools import combinations,product
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('k',P/'turntable-rocker-radial-backstop.py');k=importlib.util.module_from_spec(s);s.loader.exec_module(k)
r=k.r;X,Y,Z=r.X,r.Y,r.Z

def layout(q):
    old,more,fit,box,removed,msg=k.g.geometry(q)
    before=old+more
    o=next(a['xyz_mm'] for a in old if a['id']=='mounted-full-crank-axle')
    # +Y 8mm notch/index connector centre from actual original crosshead body.
    new=[]
    def part(id,n,p,A,col=72):
        new.append(dict(id=id,part=str(n)+'.dat',xyz_mm=np.array(p),rot=np.array(A),color=col))
    def mate(a,b):fit.add(frozenset((a,b)))
    # One A/B pair and the wall on the host only. Opposite input cradle needs its own anchored bearing before reuse.
    part('aft-root-wall',32524,o-12*Z,r.axes(X))
    for side,sg in (('L',-1),('R',1)):
        v=o+8*sg*X+16*Y
        # Native X along Z (output cross axle), native Y towards the actual through-hole, native Z along case normal Y.
        T=np.column_stack((Z,-sg*X,-sg*Y))
        a=f'aft-native-door-tie-front-{side}';b=f'aft-native-door-tie-back-{side}'
        part(a,6536,v+8*sg*X,T)
        part(b,6536,v+8*sg*X-12*Z,T)
        f=f'aft-door-root-snap-{side}';t=f'aft-shaft-tie-{side}';h=f'aft-half-spacer-{side}';g=f'aft-wall-snap-{side}';tube=f'aft-wall-sleeve-{side}'
        part(f,2780,v-4*Y,r.PIN_Y,0)
        mate(f,a);mate(f,'crosshead-cap-over-station')
        part(t,32073,v+8*sg*X-6*Z,np.column_stack((Z,X,Y)),0)
        mate(t,a);mate(t,b)
        part(h,'32123a',v+8*sg*X-6*Z,np.column_stack((X,Y,Z)),71)
        mate(t,h)
        part(g,6558,v-8*Y-12*Z,r.PIN_Y,0)
        part(tube,18654,v-8*Y-12*Z,np.eye(3))
        for j in (b,tube,'aft-root-wall'):mate(j,g)
    return before,new,fit,removed

def audit(q):
    old,new,fit,removed=layout(q)
    nn=[k.m.h.tup(n) for n in new];oo=[k.m.h.tup(a) for a in old]+[a for a in r.left_right(q,'v3') if a[0] not in removed]
    bad=[];ok=[]
    for x,y in list(product(nn,oo))+list(combinations(nn,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is None:continue
        (ok if frozenset((x[0],y[0])) in fit else bad).append([x[0],y[0],v])
    return {'q':q,'known_fit':ok,'other':bad}
if __name__=='__main__':
    rows=[]
    for q in (0.,6.,12.):
        z=audit(q);rows.append(z);print(q,len(z['known_fit']),len(z['other']),z['other'][:8],flush=True)
    (P/'turntable-rocker-hung-rear-wall-long-proof.json').write_text(json.dumps({'scope':'On host only. Aft real wall and original gearless structural topology, not a released two-sign keeper, requires slide retention and separate adverse authority.','rows':rows},indent=2)+'\n')
