"""True four-piece floating docking connector (4274,6632,3673,32523) sampled vs revised cup parent.
Run: python audit-revised-cup-dock-elbow.py active-610-revised-rotating-cup-hold.mpd complete.zip
HOLD: independent floating assembly, no grounded slide/actuator/load validation.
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
offset=next((n for n in (0,3) if models['model'][135+n].startswith('1 0 -10 -80 -200') and models['model'][658+n].startswith('1 4 30 -120 -180')),None)
assert offset is not None, 'Unsupported parent line order'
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
  parts.append((i+1-offset,name,t,t.min((0,1)),t.max((0,1))))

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
 w=models['model'][i+offset-1].split()
 new.append(placed(i,'32316.dat',[float(x) for x in w[5:14]],np.array([float(x) for x in w[2:5]])+[20,0,0]))
 w=models['model'][j+offset-1].split()
 new.append(placed(1000+j,'45590.dat',[float(x) for x in w[5:14]],np.array([float(x) for x in w[2:5]])+[40,0,0]))
 for k,x in enumerate([30,50]):
  y=np.sign(float(w[3]));z=float(w[4])
  new.append(placed(2000+j*10+k,'32062.dat',[[0,1,0],[1,0,0],[0,0,1]],[x,y*90,z]))
for i in [659,660,661,662,663,664,666,667]:
 w=models['model'][i+offset-1].split()
 new.append(placed(i,w[-1],[float(x) for x in w[5:14]],np.array([float(x) for x in w[2:5]])+[40,0,0]))
replace={i for i,*_ in new}
old=[(i,n,t+[40 if i in {694,697} else 20 if i in {695,696,698,699} else 0,0,0]) for i,n,t,*_ in parts if i not in replace]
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

# True four-piece floating dock feeder: verify every sampled intermediate.
Rbeam=np.array([[0,1,0],[-1,0,0],[0,0,1]])
Rblock=np.array([[0,1,0],[0,0,1],[1,0,0]])
total=0
for q in [0,90]:
 th=np.radians(q);co,si=np.cos(th),np.sin(th);R=np.array([[co,0,si],[0,1,0],[-si,0,co]])
 for sign in [-1,1]:
  for op in [0,5,10,15,20]:
   P0=np.array([70,sign*(140+op),-180])
   O=[(i,n,trans(i,t,R,41,op)) for i,n,t in old+new]
   def F(t):return (t-pivot)@R.T+pivot+[0,0,41]
   fail=[];n=0
   for dd in range(0,23,2):
    n+=1;total+=1
    A=F(expand('4274.dat')@np.diag([-1,-1,1]).T+P0+[-20-dd,0,0])
    B=F(expand('6632.dat')@Rbeam.T+P0+[-20-dd,0,0])
    D=F(expand('3673.dat')+P0+[-25-dd,0,40])
    E=F(expand('32523.dat')@Rblock.T+P0+[-35-dd,0,40])
    N=[(9001,'pin',A),(9002,'thin',B),(9003,'linkPin',D),(9004,'beam',E)]
    own={(9001,9002),(9002,9003),(9003,9004)}
    for k,(i,tag,U) in enumerate(N):
     lo,hi=U.min((0,1)),U.max((0,1))
     for j,m,V in O+N[:k]:
      if (np.maximum(lo,V.min((0,1)))>=np.minimum(hi,V.max((0,1)))).any():continue
      if (min(i,j),max(i,j)) in own or i==9001 and j in [666,667]:continue
      if witness(U,V) is not None:fail.append([dd,tag,j,m])
   print(json.dumps(dict(q=q,sign=sign,op=op,samples=n,fail=fail[:4],totalFail=len(fail))),flush=True)
   assert not fail
assert total==240
print('HOLD total',total)
