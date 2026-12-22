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
main='simplified-stock-two-storey-centre-bridge.ldr' # actual MPD section name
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
# Four 3708 shafts are inserted from +X. Their own two endpoint bushes removed.
# Intended OEM lip crosses classified ONLY at the actual driven seat's line and finite span.
# Always keep the other three shafts, centre drive, shell and all nonmoving bushes present.
def station_local(t):
 return np.round((t.min((0,1))+t.max((0,1)))/2,3)
report=[]
for idx,name,a,lo,hi in parts:
 if name!='3708.dat':continue
 _,y,z=station_local(a); hits=[];planned=collections.Counter(); boxes=0
 for off in range(220,-1,-4):
  d=np.array([off,0,0]); q=a+d; low=lo+d;high=hi+d
  for j,id,b,mn,mx in parts:
   if idx==j:continue
   ctr=station_local(b)
   if id=='32123a.dat' and abs(ctr[1]-y)<.15 and abs(ctr[2]-z)<.15:continue
   if (np.maximum(low,mn)>=np.minimum(high,mx)-E).any():continue
   boxes+=1; h=witness(q,b)
   if h is None:continue
   if id in ('40490.dat','60483.dat','6536.dat') and abs(h[1]-y)<=8.01 and abs(h[2]-z)<=8.01 and (id!='40490.dat' or abs(z+60)<.15) and (id!='6536.dat' or abs(z+40)<.15):
    planned[id]+=1
   else:hits.append([off,j,id,h])
 report.append(dict(idx=idx,y=y,z=z,steps=56,boxes=boxes,strictCrossingsInSpecifiedBoreZones=planned,firstNonmatingWitnesses=hits[:4],nonMatingCount=len(hits)))
print(json.dumps(dict(partCount=len(parts),missing=sorted(miss),axles=report,status='HOLD'),separators=(',',':')))
