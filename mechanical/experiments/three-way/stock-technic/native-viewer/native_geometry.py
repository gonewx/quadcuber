"""Native type 1/3/4 MPD compiler; preserves true geometry and tenfold instancing."""
from collections import defaultdict
import base64,hashlib
import numpy as np
I=np.eye(3)
ZERO=np.zeros(3)
def b64(a,d):return base64.b64encode(np.asarray(a,dtype=d).tobytes()).decode('ascii')
def inherited(code,parent):return parent if code in ('16','24') else code
def code(value):return value.strip().replace('\\','/').lower()
def tokens(block):
    d=defaultdict(list)
    for line in block.splitlines():
        p=line.strip().split(maxsplit=14)
        if p and p[0] in ('1','3','4'):d[p[0]].append(p)
    return d
def placement(p):
    q=np.asarray([float(n) for n in p[2:14]],dtype=float)
    return q[:3],q[3:].reshape(3,3)
class NativeGeometry:
    def __init__(self):
        self.geometry=[]
        self.geometry_by_hash={}
        self.shape_pool={}
        self.maps_by_id={}
    def frame(self,blocks,root,*,audit_overlay=False):
        db={b.splitlines()[0][7:].strip():tokens(b) for b in blocks}
        signature_ds={b.splitlines()[0][7:].strip():hashlib.sha256(b.encode()).hexdigest() for b in blocks}
        cache={}
        def fingerprint(name):
            if name not in cache:
                cache[name]=hashlib.sha256((signature_ds[name]+''.join(fingerprint(p[14]) for p in db[name]['1'])).encode()).hexdigest()
            return cache[name]
        internal={}
        def parse(name):
            if name in internal:return internal[name]
            c=defaultdict(list)
            for typ in ('3','4'):
                for p in db[name][typ]:
                    v=np.asarray([float(n) for n in p[2:]],dtype=float).reshape(-1,3)
                    if len(v)==3:c[p[1]].append(v)
                    else:c[p[1]].append(v[[0,1,2,0,2,3],:])
            for p in db[name]['1']:
                t,m=placement(p)
                for color,array in parse(p[14]).items():
                    c[inherited(color,p[1])].append(array@m.T+t)
            internal[name]={k:np.concatenate(v,axis=0) for k,v in c.items() if v}
            return internal[name]
        def geom(a,mirrored):
            if mirrored:
                a=a.copy();a[:,0]*=-1.
            v,i=np.unique(np.round(a,5),axis=0,return_inverse=True)
            dt='<u4' if len(v)>65535 else '<u2'
            p=b64(v,'<f4');c=b64(i,dt)
            h=hashlib.sha256((p+c).encode()).hexdigest()
            if h not in self.geometry_by_hash:
                self.geometry_by_hash[h]=len(self.geometry)
                self.geometry.append([p,c,int(dt[-1]),len(i)])
            return self.geometry_by_hash[h]
        def shape(name,mirrored):
            s=(fingerprint(name),mirrored)
            if s not in self.shape_pool:
                self.shape_pool[s]=[(c,geom(v,mirrored)) for c,v in parse(name).items()]
            return self.shape_pool[s]
        buckets=defaultdict(list)
        actual=0
        def walk(n,pos,rot,parent):
            nonlocal actual
            if n.endswith('.dat'):
                actual+=1
                mir=np.linalg.det(rot)<0
                if mir:rot=rot@np.diag([-1.,1.,1.])
                row=[*rot.round(8).reshape(9).tolist(),*pos.round(7).tolist()]
                for c,idx in shape(n,mir):
                    buckets[(idx,inherited(c,parent))].append(row)
                return
            for p in db[n]['1']:
                t,m=placement(p)
                walk(p[14],rot@t+pos,rot@m,inherited(p[1],parent))
        walk(root,ZERO,I,'7')
        frame={'instances':actual,'groups':[[idx,c,rows] for (idx,c),rows in buckets.items()]}
        if audit_overlay:
            audit=defaultdict(list)
            for typ in ('3','4'):
                for p in db[root][typ]:
                    v=np.asarray([float(n) for n in p[2:]],dtype=float).reshape(-1,3)
                    audit[p[1]].append(v if len(v)==3 else v[[0,1,2,0,2,3],:])
            if audit:
                frame['audit']=[[geom(np.concatenate(v,axis=0),False),color] for color,v in audit.items()]
                frame['auditTriangles']=sum(len(a)//3 for v in audit.values() for a in v)
        return frame
