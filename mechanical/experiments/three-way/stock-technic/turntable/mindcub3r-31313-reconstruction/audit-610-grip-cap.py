"""Nominal OEM 45590 cap-face audit of 610 grip. HOLD: no load or actuator validation.
Usage: python audit-610-grip-cap.py active-610-fixed-two-pin-dock-shelves.mpd complete.zip
Use a separately obtained official LDraw library (not redistributed).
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

def clip(poly,k,t,sgn=1):
 out=[]
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  ap=(a[k]-t)*sgn;bp=(b[k]-t)*sgn
  if ap>=-1e-10:out.append(a)
  if (ap>=0)!=(bp>=0):out.append(a+ap/(ap-bp)*(b-a))
 return np.array(out)
def ar(t):
 return np.linalg.norm(sum(np.cross(t[i]-t[0],t[i+1]-t[0]) for i in range(1,len(t)-1)))/2 if len(t)>=3 else 0
# Includes cap from complete resolved stock part; all grip components have their nominal mesh.
assert not missing_parts,missing_parts
for mm in [55.9,56.,56.1]:
 a=mm/.8;d=111-a
 for q in [0,90]:
  W=np.array([[0,0,1],[0,1,0],[-1,0,0]]) if q==90 else np.eye(3)
  # Cube side face; jaw slides to actual nominal pad contact, no elasticity assumed.
  out=[]
  for line,name,T,_,__ in parts:
   if line not in [136,137,140,141]:continue
   s=np.sign(T[:,:,1].mean());T=(T-[0,0,-180])@W.T
   T[:,:,1]+=s*(a-70)
   cap=T[np.all(abs(T[:,:,1]-s*a)<1e-8,axis=1)]
   A=sum(ar(t) for t in cap)*.16
   D=sum(ar(clip(t,2,a/3)) for t in cap)*.16
   U=sum(ar(clip(t,2,-a/3,-1)) for t in cap)*.16
   out.append(dict(line=line,totalCap=round(A,8),bottom=round(D,8),top=round(U,8),z=[round(x,6) for x in [cap[:,:,2].min(),cap[:,:,2].max()]]))
  assert len(out)==4
  if q==0: assert out[2]['bottom']>20 and out[3]['bottom']>20
  else: assert all(x['bottom']==0 and x['top']==0 and x['z']==[-19,19] for x in out)
  print(json.dumps(dict(status='HOLD',cube=mm,q=q,pads=out)),flush=True)
  if q==90:
   extra=[]
   for line,name,T,_,__ in parts:
    if line not in [136,137,140,141]:continue
    s=np.sign(T[:,:,1].mean());T=(T+[40,0,0]-[0,0,-180])@W.T
    T[:,:,1]+=s*(a-70)
    cap=T[np.all(abs(T[:,:,1]-s*a)<1e-8,axis=1)]
    A=sum(ar(t) for t in cap)*.16
    D=sum(ar(clip(t,2,a/3)) for t in cap)*.16
    U=sum(ar(clip(t,2,-a/3,-1)) for t in cap)*.16
    assert D==0 and U>57 and U<A
    extra.append(dict(line=line,totalCap=round(A,8),bottom=round(D,8),top=round(U,8),z=[round(x,6) for x in [cap[:,:,2].min(),cap[:,:,2].max()]]))
   print(json.dumps(dict(status='HOLD_EXTENSION_CANDIDATE',cube=mm,q=q,pads=extra)),flush=True)
