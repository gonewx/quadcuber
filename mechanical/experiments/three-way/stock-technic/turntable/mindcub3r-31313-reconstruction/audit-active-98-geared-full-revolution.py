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
main='active-ev3-side-ear-base-offset-compact-32523.ldr'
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
def rz(deg):
 q=np.deg2rad(deg);c,s=np.cos(q),np.sin(q)
 return np.array([[c,-s,0],[s,c,0],[0,0,1]])
assert len(parts)==98
primary={i for i,n,*_ in parts[:47]+parts[49:52] if i}
primary.update(i for i,n,*_ in parts if n=='32140.dat' or (n=='2780.dat' and 90<=i<=102))
secondary={i for i,n,*_ in parts if n in ('32270.dat','15462.dat')}
report=collections.defaultdict(list); checks=collections.Counter()
for deg in range(360):
 placed=[]
 for i,n,t,lo,hi in parts:
  if i in primary:a=t@rz(deg).T;g='primary'
  elif i in secondary:
   pivot=np.array([np.sign((lo[0]+hi[0])/2)*60,0,0]);a=(t-pivot)@rz(-3*deg).T+pivot;g='secondary'
  else:a=t;g='fixed'
  placed.append((i,n,a,a.min((0,1)),a.max((0,1)),g))
 for (i,n,a,lo,hi,g),(j,m,b,w0,w1,h) in itertools.combinations(placed,2):
  if g==h:continue
  if (np.maximum(lo,w0)>=np.minimum(hi,w1)-E).any():continue
  checks['boxes']+=1
  q=witness(a,b)
  if q is None:continue
  if {n,m}=={'32498.dat','32270.dat'}: label='gear_surface_crossing'
  elif {i,j} in ({41,65},{41,66},{110,65},{110,107}):label='nominated_bearing_or_spline'
  else:label='other_strict_crossing'
  checks[label]+=1
  if len(report[label])<16:report[label].append([deg,[i,n],[j,m],q])
print(json.dumps(dict(poses=360,moving=dict(primary=len(primary),secondary=len(secondary)),fixed=len(parts)-len(primary)-len(secondary),categoryCounts=checks,examples=report,missing=sorted(miss),status='HOLD')))
