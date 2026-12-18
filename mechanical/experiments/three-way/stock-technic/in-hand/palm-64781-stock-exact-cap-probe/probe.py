"""Find native cap surfaces in the actual approach line, not its bounding box."""
from contextlib import redirect_stdout
from functools import lru_cache
from pathlib import Path
import io,runpy,sys,json
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
@lru_cache(None)
def tris(n):
    out=[]
    for line in m['files'][n].splitlines():
        t=line.split()
        if not t:continue
        if t[0]=='1':
            verts=tris(' '.join(t[14:]).lower()) @ np.array(t[5:14],float).reshape(3,3).T + np.array(t[2:5],float)
            out.extend(verts)
        if t[0] in ('3','4'):
            verts=np.array(t[2:],float).reshape(-1,3)
            out.append(verts[:3])
            if t[0]=='4':out.append(verts[[0,2,3]])
    return np.array(out).reshape(-1,3,3)
def ray(T,x,z):
    a,b,c=np.moveaxis(T,1,0)
    e,f=b-a,c-a
    e=e[:,[0,2]];f=f[:,[0,2]]
    det=e[:,0]*f[:,1]-e[:,1]*f[:,0]
    good=abs(det)>1e-8
    d=[x,z]-a[:,[0,2]]
    p=np.divide(d[:,0]*f[:,1]-d[:,1]*f[:,0],det,out=np.zeros_like(det),where=good)
    q=np.divide(e[:,0]*d[:,1]-e[:,1]*d[:,0],det,out=np.zeros_like(det),where=good)
    ok=good&(p>=-1e-8)&(q>=-1e-8)&(p+q<=1+1e-8)
    return np.unique(np.round((a[:,1]+p*(b-a)[:,1]+q*(c-a)[:,1])[ok],6))
def inspect(part,y,z,upper):
    T=tris(part)[:,:,[1,0,2]]*.4+[48,y,z]
    out=[]
    for station in (88.,96.):
        hits=[]
        # Center is inside 4L cross axle tip. The eight translated probes explore
        # tolerance within its known cross profile; not a complete tip-surface mesh.
        samples=[(0,0),(.4,0),(-.4,0),(0,.4),(0,-.4),(.3,.3),(-.3,.3),(.3,-.3),(-.3,-.3)]
        for x,dz in samples:
            intersection=ray(T,48+x,station+dz)
            hits.append(dict(offset=[x,dz],nearest_cap=float(intersection.min() if upper else intersection.max()) if len(intersection) else None))
        out.append(dict(stock_anchor_Z=station,rays=hits))
    return out
data=[]
for z in (88,96,104):
    lower=inspect('32316.dat',-64,104,False)
    upper=inspect('32449.dat',-24,z,True)
    margins=[]
    for low,up in zip(lower,upper):
        a=[r['nearest_cap'] for r in low['rays'] if r['nearest_cap'] is not None]
        b=[r['nearest_cap'] for r in up['rays'] if r['nearest_cap'] is not None]
        if a and b:margins.append(round(min(b)-max(a)-32,6))
        else:margins.append(None)
    data.append(dict(topZ=z,bottom_native=lower,top_native=upper,axle_travel_earliest_tested_contacts_mm=margins))
print(json.dumps(dict(scope='Nine vertical rays per 4L axle tip, native surface only; not load, attachment or tolerance.',
                      tested=data),indent=2))
