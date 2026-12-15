"""Grounded-truss prototype. Tests true free hole seats before closing triangulation."""
import argparse, importlib.util, json, math
from itertools import combinations,product
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r',P/'turntable-rocker.py')
r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
X,Y,Z=r.X,r.Y,r.Z

def layout(q,lane="inner"):
    a=[k for k in r.model(q,'v3') if k['id']!='common-keyed-crank-axle']
    fit=[]
    def part(i,n,c,R,col=72):
        a.append(dict(id=i,part=str(n)+'.dat',xyz_mm=np.array(c),rot=np.array(R),color=col))
    pinz=np.column_stack((Z,Y,-X))
    top=16.+math.sqrt(64.**2-19.**2)
    part('anchor-crank-axle-long',3706,[0,84,-44],r.phase(q)@r.PIN_Y,0)
    fit.extend((('anchor-crank-axle-long','crank-R'),('anchor-crank-axle-long','crank-L')))
    for side,mult in (('L',-1),('R',1)):
        for z in ((-76.,-60.) if lane=="inner" else (-76.,-28.)):
            lift = 8. if lane=="inner" or z==-28. else -8.
            label=f'{side}-{z:g}'
            ba=np.array([43*mult,16.,z]);ta=np.array([24*mult,top,z])
            mid=(ba+ta)/2;mid[2]=z+lift
            d=(ta-ba)/64.
            n=np.column_stack((np.cross(Z,d),Z,d))
            part('anchor-lower-index-'+label,15100,ba,r.PIN_NEG_Y,0)
            part('anchor-upper-index-'+label,15100,ta,r.PIN_Y,0)
            part('anchor-diagonal-9L-'+label,40490,mid,n)
            # original anchor pegs on the z-centre and the real structural beam one layer forward
            for k,p in (('lower',ba),('upper',ta)):
                name=f'anchor-{k}-join-{label}'
                part(name,2780,p+lift/2*Z,pinz,0)
                fit.extend(((name,'anchor-diagonal-9L-'+label),(name,f'anchor-{k}-index-{label}')))
            gid=('left:' if side=='L' else '')+'guide-fixed-long-43'
            fit.extend((('anchor-lower-index-'+label,gid),('anchor-upper-index-'+label,'anchor-back-long-'+side)))
        part('anchor-back-long-'+side,32523 if lane=="inner" else 32524,
             [24*mult,top+8,-68 if lane=="inner" else -52],r.axes(Z))
        part('anchor-mid-long-'+side,32316,[24*mult,top+16,-60],r.axes(Z))
        for z in ((-76.,-68.,-60.) if lane=='inner' else (-68.,-60.,-52.)):
            n=f'anchor-interlayer-{side}-{z:g}'
            part(n,2780,[24*mult,top+12,z],r.PIN_Y,0)
            fit.extend(((n,'anchor-back-long-'+side),(n,'anchor-mid-long-'+side)))
        part('anchor-bearing-lateral-pin-'+side,2780,[24*mult,top+20,-44],r.PIN_Y,0)
        fit.extend((('anchor-bearing-lateral-pin-'+side,'anchor-mid-long-'+side),('anchor-bearing-lateral-pin-'+side,'anchor-7L-bearing')))
    part('anchor-7L-bearing',32524,[0,top+24,-44],r.axes(X))
    fit.append(('anchor-7L-bearing','anchor-crank-axle-long'))
    return a,{frozenset(k) for k in fit}

def audit(q,lane):
    a,pairs=layout(q,lane)
    def tup(x):return x['id'],x['part'],r.mesh(x)
    t=list(map(tup,a));bad=[];fit=[]
    for x,y in list(product(t,r.left_right(q,'v3')))+list(combinations(t,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is None:continue
        intended=r.intended(x[0],y[0],'v3') or frozenset((x[0],y[0])) in pairs
        (fit if intended else bad).append([x[0],y[0],v])
    return {'jaw_mm':q,'non_mating':bad,'proposed_fit':fit}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--lane',choices=('inner','outer'),default='outer');c=p.parse_args()
    samples=[]
    for q in (0,6,12):
        a=audit(q,c.lane)
        samples.append(a)
        print(q,len(a['non_mating']),a['non_mating'][:4],flush=True)
    (P/f'turntable-rocker-grounded-truss-{c.lane}-exploration.json').write_text(json.dumps({'purpose':'OEM anchor exploratory layout; NOT triangulated and physically HOLD, never a pass even if no triangle crossings.','results':samples},indent=2)+'\n')
