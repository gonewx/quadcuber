"""Statically expand true LDraw OEM triangle closures and flag strict crossings.
Usage: python audit-cup-oem-triangles.py cup.mpd LDraw-root [frozen-dependency.mpd ...]
HOLD even if no strict crossings: method excludes coplanarity, containment, elastic snap and fixtures.
"""
import collections,itertools,json,pathlib,re,sys,zipfile
import numpy as np
ROOT=pathlib.Path(sys.argv[2]); Z=zipfile.ZipFile(ROOT); zmap={x.lower():x for x in Z.namelist()}; models={}
def norm(s):return s.replace(chr(92),'/').lower()
def mpd(path,keep=False):
 name=None
 for l in pathlib.Path(path).read_text(errors='replace').splitlines():
  if l.upper().startswith('0 FILE '):
   name=norm(l[7:].strip())
   if keep or name not in models: models[name]=[]
   else: name=None
  elif l.startswith('0 NOFILE'):name=None
  elif name:models[name].append(l)
for f in sys.argv[3:]:mpd(f)
mpd(sys.argv[1],True)
main='active-145-eight-rollers-with-opposed-heads.ldr'
def find(name):
 for a in ['ldraw/parts/'+name,'ldraw/p/'+name,'ldraw/'+name]:
  if a in zmap: return Z.read(zmap[a]).decode('utf-8',errors='replace').splitlines()
 return models.get(name)
miss=set()
cache={}
def expand(id,seen=()):
 if id in cache:return cache[id]
 f=find(id)
 if f is None:miss.add(id);return None
 if id in seen:raise ValueError(id)
 out=[];skip=False
 for l in f:
  w=l.split()
  if not w:continue
  if w[0]=='1' and len(w)>=15:
   aa=expand(norm(' '.join(w[14:])),seen+(id,))
   if aa is None:skip=True;continue
   loc=np.array(w[2:5],float);m=np.array(w[5:14],float).reshape(3,3)
   if len(aa):out.extend(aa@m.T+loc)
  elif w[0] in ('3','4'):
   q=np.array(w[2:],float).reshape(-1,3)
   out.append(q[:3])
   if len(q)==4:out.append(q[[0,2,3]])
 cache[id]=None if skip else np.array(out).reshape(-1,3,3)
 return cache[id]
parts=[];missing_parts=[]
for i,l in enumerate(models[main]):
 w=l.split()
 if not w or w[0]!='1':continue
 name=norm(' '.join(w[14:]));out=expand(name)
 if out is None:missing_parts.append([i+1,name]);continue
 if len(out):
  t=out@np.array(w[5:14],float).reshape(3,3).T+np.array(w[2:5],float)
  parts.append((i+1,name,t,t.min((0,1)),t.max((0,1))))
E=1e-8
def cross(a,b):
 for i in range(0,len(a),64):
  v=a[i:i+64]
  k,j=np.nonzero((v.min(1)[:,None,:]<=b.max(1)[None,:,:]+E).all(2)&(b.min(1)[None,:,:]<=v.max(1)[:,None,:]+E).all(2))
  if not len(k):continue
  s=v[k];p=b[j,0];u=b[j,1]-p;v=b[j,2]-p
  for n in range(3):
   o=s[:,n]; d=s[:,(n+1)%3]-o;q=o-p
   h=np.cross(d,v); V=np.einsum('ij,ij->i',u,h);safe=np.where(abs(V)>E,V,1.)
   a0=np.einsum('ij,ij->i',q,h)/safe
   H=np.cross(q,u);b0=np.einsum('ij,ij->i',H,d)/safe
   T=np.einsum('ij,ij->i',H,v)/safe
   m=(abs(V)>E)&(a0>E)&(b0>E)&(a0+b0<1-E)&(T>E)&(T<1-E)
   if m.any():
    q=np.flatnonzero(m)[0];return (o[q]+T[q]*d[q]).tolist()
def witness(a,b):
 q=cross(a,b)
 return q if q is not None else cross(b,a)

def clip(polygon,axis,bound,innerSign):
 out=[]
 for i,a in enumerate(polygon):
  b=polygon[(i+1)%len(polygon)]
  u=innerSign*(a[axis]-bound);v=innerSign*(b[axis]-bound)
  if u>=0:out.append(a)
  if u*v<0:out.append(a+(b-a)*(u/(u-v)))
 return out

def boxhit(t,l,h):
 can=((t.max(1)>l+E)&(t.min(1)<h-E)).all(1)
 for tri in t[can]:
  poly=list(tri)
  for d in range(3):poly=clip(poly,d,l[d],1);poly=clip(poly,d,h[d],-1)
  if poly:
   q=np.mean(poly,axis=0)
   if ((q>l+E)&(q<h-E)).all():return q.tolist()

rot=[p for p in parts if p[0]<=62 or p[0] in (67,68,69) or 123<=p[0]<=153]; dyn=[p for p in parts if p[0] in (93,94,98,120)]
fixed=[p for p in parts if p[0] not in {q[0] for q in rot+dyn}]
skip={(40,93),(40,94),(41,65),(41,66),(93,120),(94,98),(98,65),(98,95),(120,65),(120,66)}
skip={tuple(sorted(v)) for v in skip}
def turn(p,a):
 d={'32270.dat','15462.dat','55013.dat'}
 i,n,t,l,h=p
 theta=np.deg2rad(a);u,v=np.cos(theta),np.sin(theta);R=np.array([[u,v,0],[-v,u,0],[0,0,1]])
 p0=np.array([60 if i in (94,98) else -60,0,0]) if i in (93,94,98,120) else np.zeros(3)
 g=(t-p0)@R.T+p0
 return i,n,g,g.min((0,1)),g.max((0,1))
def sweep(q):
 mov=[turn(p,q) for p in rot]; drives=[turn(p,-3*q) for p in dyn]
 cand=0;found=[]
 for left,right in ((mov,fixed),(mov,drives),(drives,fixed)):
  for i,n,t,lo,hi in left:
   for j,n2,s,l,h in right:
    if (np.maximum(lo,l)>=np.minimum(hi,h)-E).any():continue
    cand+=1
    if tuple(sorted((i,j))) in skip:continue
    qq=witness(t,s)
    if qq is not None:found.append([i,n,j,n2,qq])
 return cand,found

for a in (0,1,1.5,2,2.1,2.5,3):
 aset=[]
 for q in range(360):
  z=np.array([0,0,a])
  p=turn(next(v for v in dyn if v[0]==98),-3*q);t=p[2]+z
  for p1 in rot:
   if p1[1]!='6536.dat':continue
   p2=turn(p1,q)
   if (np.maximum(p2[3],p[3]+z)>=np.minimum(p2[4],p[4]+z)-E).any():continue
   w=witness(p2[2],t)
   if w is not None:aset.append([q,p1[0],w]);break
 print(json.dumps({'shaftTravelDownLDU':a,'collisionAngles':len(aset),'first':aset[:1]}),flush=True)
