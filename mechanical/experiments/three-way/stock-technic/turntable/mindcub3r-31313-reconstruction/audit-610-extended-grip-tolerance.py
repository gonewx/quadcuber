"""Bottom-layer swept volume against actual extended moving stock wrists, HOLD.
Run: python audit-610-extended-grip-tolerance.py active-610-fixed-two-pin-dock-shelves.mpd complete.zip
Only moving wrists are queried; not fixed floor/cup or closed transmission.
No actuator, load, elastic deformation, physical trial, continuous proof.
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


# Test extended 5L carrier in real motion.
def placed(line,n,R,t):
 a=expand(n); a=a@np.array(R).reshape(3,3).T+t
 return (line,n,a)
new=[]
for i,j in [(138,136),(139,137),(142,140),(143,141)]:
 w=models['model'][i-1].split()
 new.append(placed(i,'32316.dat',[float(x) for x in w[5:14]],np.array([float(x) for x in w[2:5]])+[20,0,0]))
 w=models['model'][j-1].split()
 new.append(placed(1000+j,'45590.dat',[float(x) for x in w[5:14]],np.array([float(x) for x in w[2:5]])+[40,0,0]))
 for k,x in enumerate([30,50]):
  y=np.sign(float(w[3]));z=float(w[4])
  new.append(placed(2000+j*10+k,'32062.dat',[[0,1,0],[1,0,0],[0,0,1]],[x,y*90,z]))
for i in [659,660,661,662,663,664,666,667]:
 w=models['model'][i-1].split()
 new.append(placed(i,w[-1],[float(x) for x in w[5:14]],np.array([float(x) for x in w[2:5]])+[40,0,0]))
replace={i for i,*_ in new}
old=[(i,n,t) for i,n,t,*_ in parts if i not in replace and not(CUP_STUDS_REMOVED and i in {104,112})]
if SHELF_OUT:
 old=[(i,n,t+[40 if i in {694,697} else 20 if i in {695,696,698,699} else 0,0,0]) for i,n,t in old]
 print(json.dumps(dict(caution='HOLD: original X100 beams unchanged; shelves outward X120; pin centers X110; optional cup-stud removal is counterfactual only',counterfactualCup=CUP_STUDS_REMOVED)),flush=True)
rotor=set([*range(136,150),*range(182,228),*range(659,668),*replace]);slider={*range(136,144),*range(659,665),666,667,*replace}
# new entries share local transform; geometric contacts with intended guide own shafts only.
own=set()
for i,j,axes in [(138,136,[182,183]),(139,137,[194,195]),(142,140,[184,185]),(143,141,[196,197])]:
 for a in axes:own.add(frozenset([i,a]))
 # original rubber on same expected axle(s) stays unchanged; new 5L body merely contacts old rubber
 own.add(frozenset([i,j]))
 for a in [2000+10*j,2000+10*j+1]:
  own.add(frozenset([i,a]));own.add(frozenset([1000+j,a]))
for a,b,c in [(659,660,138),(659,661,142),(662,663,139),(662,664,143)]:
 own.add(frozenset([a,b]));own.add(frozenset([b,c]))
own.add(frozenset([666,659]));own.add(frozenset([667,662]))
pivot=np.array([0,0,-180])
def trans(i,t,R,d,op):
 if i in rotor:
  Y=op*np.sign(t[:,:,1].mean()) if i in slider else 0
  return (t-pivot)@R.T+pivot+[0,Y,d]
 return t

# Real moving wrist only, closed q90 at 3 sizes, roll ±1 deg, Z ±0.5mm,
# horizontal world x/y error ±0.5mm mapped conservatively by sqrt(2) into rotated box.
def inside(T,lo,hi):
 for t in T[(np.maximum(T.min(1),lo)<np.minimum(T.max(1),hi)+1e-8).all(1)]:
  p=t
  for k in range(3):
   for sign,c in [(1,lo[k]),(-1,hi[k])]:
    r=[]
    for a,b in zip(p,np.roll(p,-1,axis=0)):
     ap=(a[k]-c)*sign;bp=(b[k]-c)*sign
     if ap>=0:r.append(a)
     if (ap>=0)!=(bp>=0):r.append(a+ap/(ap-bp)*(b-a))
    p=np.array(r)
    if not len(p):break
   if not len(p):break
  if len(p):return p.mean(0)
total=0
for mm in [55.9,56,56.1]:
 a=mm/.8; d=111-a
 for q in [89,90,91]:
  th=np.radians(q);co,si=np.cos(th),np.sin(th);R=np.array([[co,0,si],[0,1,0],[-si,0,co]])
  grip=[]
  for i,n,t in old+new:
   if i not in rotor:continue
   x=trans(i,t,R,d,a-70)
   grip.append((i,n,x))
  hits=[]
  for dz in [-1.25,0,1.25]:
   for phi in range(0,91,5):
    total+=1
    ph=np.deg2rad(phi);c0,s0=np.cos(ph),np.sin(ph);RB=np.array([[c0,-s0,0],[s0,c0,0],[0,0,1]])
    e=np.sqrt(2)*1.25
    lo=np.array([-a-e,-a-e,a/3+1e-5]);hi=np.array([a+e,a+e,a-1e-5])
    for i,n,x in grip:
     T=(x-[0,0,-69-a+dz])@RB
     w=inside(T,lo,hi)
     if w is not None:hits.append([q,dz,phi,i,n,w.tolist()])
  print(json.dumps(dict(status='HOLD_MOVING_WRIST_ONLY',mm=mm,roll=q,counts=len(hits),first=hits[:3])),flush=True)
  assert not hits
assert total==513
print(json.dumps(dict(status='HOLD_MOVING_WRIST_ONLY',sampled=total,unverified=['physical compliance and force','cup and ground frame','actual actuator calibration','continuous sweep','whole solve'])))
