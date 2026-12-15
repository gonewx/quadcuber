"""Screen no-new-axis manual insertion paths for a stock head.

Cube translation has constant reference orientation. Swept volume is the
convex hull of two axis-aligned 56 mm cubes; intersect actual mesh triangles
with its inward half-spaces (continuous, not endpoints). May allow nominal
plane touch; human hand access, grip force, and power separation are not proved.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
import argparse,json,sys
import numpy as np
from scipy.spatial import ConvexHull
import two_fixture as G
import two_stock as A
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root if (root/'stock_head.py').is_file() else root/'one'))
import stock_head
H=28.
CORNERS=np.array(list(product((-H,H),repeat=3)),float)


def clip_polygon(polygon,eq):
    res=[]
    for i,v in enumerate(polygon):
        b=polygon[(i+1)%len(polygon)]
        e=np.dot(eq[:3],v)+eq[3]
        f=np.dot(eq[:3],b)+eq[3]
        if e<=0:res.append(v)
        if (e<=0)!=(f<=0):res.append(v+(b-v)*e/(e-f))
    return np.array(res)


def witnessed_fraction(q,a,b):
    lo,hi=0.,1.
    for x,p,d in zip(q,a,np.asarray(b)-a):
        h=H-1e-7
        if abs(d)<1e-12:
            if abs(x-p)>=h:return None
            continue
        p0,p1=sorted(((x-p-h)/d,(x-p+h)/d))
        lo,hi=max(lo,p0),min(hi,p1)
        if lo>=hi:return None
    return (lo+hi)/2


def sweep_mesh(part_tri,a,b):
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float)
    cloud=np.concatenate((CORNERS+a,CORNERS+b))
    eq=np.unique(np.round(ConvexHull(cloud).equations,12),axis=0)
    eq[:,3]+=1e-6 # interior only
    l,h=cloud.min(0),cloud.max(0)
    tr=part_tri
    near=np.flatnonzero(np.all(tr.min(1)<=h,axis=1)&np.all(tr.max(1)>=l,axis=1))
    for k in near:
        xy=tr[k]
        for e in eq:
            xy=clip_polygon(xy,e)
            if len(xy)==0:break
        if len(xy):
            w=xy.mean(0)
            s=witnessed_fraction(w,a,b)
            if s is not None:
                return {'point_native_ldraw_mm':w.tolist(),'triangle':int(k),'fraction':float(s)}
    return None


@lru_cache(maxsize=12)
def scene(var, f, l):
    layout={'F':f,'B':f,'R':l,'L':l}
    out=[]
    for arm in layout:
        for p in A.candidate_parts(var,arm,1.,layout[arm],True):
            out.append((p['id'],p['part_id'],p['triangles_mm'],p['material']))
    for id,n,T,r in G.fixture(0.):
        out.append((id,n,T,'hard'))
    return [(id,n,T,m,*G.bounds(T)) for id,n,T,m in out]


def check(var,f,l,waypoints):
    bodies=scene(var,f,l)
    for i,(a,b) in enumerate(zip(waypoints,waypoints[1:])):
        l=np.minimum(a,b)-H
        h=np.maximum(a,b)+H
        hits=[]
        for id,ldraw,t,mat,lo,hi in bodies:
            if np.any(l>hi) or np.any(lo>h):continue
            found=sweep_mesh(t,a,b)
            if found:
                hits.append({'part':id,'ldraw':ldraw,'material':mat,**found})
        if hits:
            return {'first_blocked_segment':i+1,'witnesses':sorted(hits,key=lambda w:w['fraction'])[:12]}
    return {'first_blocked_segment':None,'witnesses':[]}


def routes():
    c=(0.,0.,0.)
    yield 'top-straight',[(0.,-78.,0.),c]
    for x,z in ((-1,0),(0,-1),(-1,-1),(-1,1),(1,-1),(1,0),(0,1),(1,1)):
        mid=(52.*x,0.,52.*z)
        high=(mid[0],-78.,mid[2])
        yield f'offset-top-slide-{x:+}-{z:+}',[high,mid,c]
        wide=(86.*x,0.,86.*z)
        yield f'plane-slide-{x:+}-{z:+}',[wide,c]
        # Tilt/semi-open jaws are not invented; just translate horizontally
        # at y=-6 before the last 6 mm seating.
        r=(mid[0],-6.,mid[2])
        yield f'side-then-seat-{x:+}-{z:+}',[high,r,(0.,-6.,0.),c]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--variant',default='B-dogbone')
    p.add_argument('--only',help='Shortcut for angle pair e.g. 0,0')
    p.add_argument('-o','--output',type=Path)
    a=p.parse_args()
    pairs=[tuple(map(float,a.only.split(',')))] if a.only else [(f,r) for f in (0.,90.) for r in (0.,50.)]
    res=[]
    for f,l in pairs:
        for label,points in routes():
            result=check(a.variant,f,l,points)
            res.append({'layout':{'FB_native':f,'RL_native':l},'path':label,'points':points,**result})
            print(f,l,label,result['first_blocked_segment'],(result['witnesses'][0]['part'] if result['witnesses'] else 'none'),flush=True,file=sys.stderr)
    obj={'scope':__doc__,'variant':a.variant,'attempts':res,'passed_nominal_geometry_only':sum(not r['witnesses'] for r in res)}
    text=json.dumps(obj,ensure_ascii=False,indent=2)+"\n"
    if a.output:a.output.write_text(text)
    else:print(text,end='')
