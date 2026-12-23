"""Nominal B mesh diagnosis using true 610 32498 and both 32270.
Run: python audit-610-b-gear-phase.py active-610-fixed-two-pin-dock-shelves.mpd complete.zip
HOLD; never treat a counterfactual center distance as a real stock hole placement, no physical contact/load validation.
"""
import zipfile,collections,itertools,json,pathlib,re,sys
SHELF_OUT="--shelf-out" in sys.argv
CUP_STUDS_REMOVED="--counterfactual-cup" in sys.argv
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
models['model']=pathlib.Path(sys.argv[1]).read_text().splitlines()
main='model'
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



# Real 610 nominal contact diagnosis; center-distance changes are counterfactual, not compatible stock builds.
P={i:(n,t) for i,n,t,_,__ in parts}
p0=P[34][1];a0=P[73][1];i0=P[72][1]
def spin(T,c,q):
 a=np.radians(q);C,S=np.cos(a),np.sin(a);R=np.array([[C,-S,0],[S,C,0],[0,0,1]])
 return (T-c)@R.T+c
for q in [0,.25,.5,.75,1,1.25,1.5,2,2.5,3,4,5,7.5,10]:
 B=spin(p0,[0,0,0],-q)
 A=spin(a0,[60,0,0],3*q)
 I=spin(i0,[-60,0,0],3*q)
 r=[]
 for n,G in [('driven',A),('idler',I)]:
  w=witness(B,G)
  if w is not None:r.append([n,w])
 print(json.dumps(dict(status="HOLD nominal mesh only",angle=q,hits=r)),flush=True)
for phase in [-5,0,5]:
 for extra in [0,0.5,1,2]:
  S=[]
  for q in [0,1,2,3,4,5]:
   B=spin(p0,[0,0,0],-q)
   A=spin(a0,[60,0,0],3*q+phase)+[extra,0,0]
   if witness(B,A) is not None:S.append(q)
  print(json.dumps(dict(status="HOLD_COUNTERFACTUAL",phase=phase,extraLDU=extra,anglesWithCrossing=S)),flush=True)
