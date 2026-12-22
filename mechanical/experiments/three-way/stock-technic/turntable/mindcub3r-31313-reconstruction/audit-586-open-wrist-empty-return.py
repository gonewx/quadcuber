"""Statically expand true LDraw OEM triangle closures and flag strict crossings.
Usage: python audit-586-open-wrist-empty-return.py active-586-restored-saddle-and-dock-interface.mpd complete.zip
HOLD even if no strict crossings: method excludes coplanarity, containment, elastic snap and fixtures.
"""
import zipfile,collections,itertools,json,pathlib,re,sys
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
main=next(iter(models))
def find(name):
 for a in ['ldraw/parts/'+name,'ldraw/p/'+name,'ldraw/'+name]:
  if a in zmap:return Z.read(zmap[a]).decode(errors='replace').splitlines()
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

rotor=set([*range(135,149),*range(181,227),*range(658,667)])
slider={*range(135,143),*range(658,664),665,666}
z0=np.array([0,0,-180.])
def clip(pol,c,k,sgn):
 out=[]
 if not len(pol):return out
 p=pol[-1]; dp=(p[k]-c)*sgn
 for x in pol:
  dx=(x[k]-c)*sgn
  if (dx>=0)!=(dp>=0):out.append(p+(x-p)*dp/(dp-dx))
  if dx>=0:out.append(x)
  p,dp=x,dx
 return out
def intr(T,lo,hi):
 A=T[(np.maximum(T.min(1),lo)<np.minimum(T.max(1),hi)+E).all(1)]
 for t in A:
  g=list(t)
  for k in range(3):
   g=clip(g,lo[k],k,1);g=clip(g,hi[k],k,-1)
   if not g:break
  if g:return np.mean(g,0).tolist()
assert not missing_parts, missing_parts
for mm in (55.9,56,56.1):
 a=mm/.8; dd=111-a
 lo=np.array([-a,-a,-69-2*a])+1e-6;hi=np.array([a,a,-69])-1e-6
 hits=[];n=0
 for q,d,op,t in [(90,dd,k,'open') for k in np.arange(.125,20.001,.125)]+[(90,k,20,'empty_lift') for k in np.arange(0,dd+.001,1).tolist()+[dd]]+[(k,0,20,'empty_reverse') for k in range(90,-1,-1)]+[(0,k,20,'empty_lower') for k in np.arange(0,dd+.001,1).tolist()+[dd]]:
  th=np.deg2rad(q);co,si=np.cos(th),np.sin(th);R=np.array([[co,0,si],[0,1,0],[-si,0,co]])
  n+=1
  for i,id,x,l,h in parts:
   if i not in rotor:continue
   v=[0,op*np.sign(x[:,:,1].mean()) if i in slider else 0,d]
   T=(x-z0)@R.T+z0+v
   if (np.maximum(T.min((0,1)),lo)>=np.minimum(T.max((0,1)),hi)).any():continue
   w=intr(T,lo,hi)
   if w:hits.append([t,q,d,op,i,id,w])
 print(json.dumps(dict(size=mm,poses=n,hitCount=len(hits),first=hits[:4],missing=missing_parts)),flush=True)
