"""Full scoped nominal crank/link/pin chain on 635 revised cup parent, HOLD.
Run: python audit-onboard-crank-chain-635.py active-610-revised-rotating-cup-hold.mpd complete.zip geekservo.dat
Use ea3fbcbc6605d1ac476fdf95e208359c9b6864a5 and historical approx shell 3887f080ab6206c47dad8cbb01b113e0c2f7fa39.
Real 11478 crank, 32316 link uses native round holes −40/+20 and full beam envelope.
Old static dock shelves omitted only for proposed alternative. 39 per side scoped mesh against mounted candidate.
A pin first nominal center −192.5 has retention concern; no physical capture or clamp force qualified.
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
models['geekservo.dat']=pathlib.Path(sys.argv[3]).read_text().splitlines()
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



# Use the same 7L carrier plus negative-axis short pickup rather than a long crossbridge.
# Preserve all 20 existing pad and guide joints. Replace old 5L carrier instances only.
for i in [138,139,142,143]:
 w=models['model'][i-1].split();Q=np.array([float(x) for x in w[5:14]]).reshape(3,3)
 new=[p for p in new if p[0]!=i]+[(i,'32524.dat',expand('32524.dat')@Q.T+np.array([float(x) for x in w[2:5]]))]
for side in [-1,1]:
 r0=np.diag([1,side,side])
 i=9950 if side<0 else 9960
 new.append((i,'32523.dat',expand('32523.dat')@r0.T+[-50,side*120,-180]))
 for k,z in enumerate([-200,-160]):
  w=models['model'][(660 if side<0 else 663)-1].split();R0=np.array([float(x) for x in w[5:14]]).reshape(3,3)
  new.append((i+k+1,'2780.dat',expand('2780.dat')@R0.T+[-50,side*110,z]))
 w=models['model'][(666 if side<0 else 667)-1].split();R0=np.array([float(x) for x in w[5:14]]).reshape(3,3)
 new.append((i+3,'15100.dat',expand('15100.dat')@R0.T+[-50,side*140,-180]))
 rotor.update(range(i,i+4));slider.update(range(i,i+4))

# Full genuine 6536 and its circular X pin, new 635 parent, low/high swept with new 7L.
for side in [-1,1]:
 eye=9953 if side<0 else 9963
 R0=np.diag([1,side,side])
 new.append((9971 if side<0 else 9973,'6536.dat',expand('6536.dat')@R0.T+[-70,side*140,-180]))
 # Use frictionless 3673 X axis, not axle-through round holes; 40LDU covers two real20LDU layers.
 new.append((9972 if side<0 else 9974,'3673.dat',expand('3673.dat')+[-60,side*140,-180]))
rotor.update(range(9971,9975));slider.update(range(9971,9975))
own={frozenset([9971,9972]),frozenset([9953,9972]),frozenset([9973,9974]),frozenset([9963,9974])}

# Full drive chain scoped scan incl actual crank+60LDU link+pins, shell and actual fixed installation.
# Z crank−185, thick link−200; direct 3673 joints are only provisional axial seating, not retention.
R0=np.array([[0,1,0],[-1,0,0],[0,0,1]])
R1=np.array([[0,1,0],[0,0,1],[1,0,0]])
for side in [-1,1]:
 Pservo=np.array([[0,0,1 if side>0 else -1],[side,0,0],[0,1,0]])
 S=expand('geekservo.dat')@Pservo.T+[-80,side*220,-140]
 F=[(9900,'approxServo',S),(9901,'servoRail',expand('32316.dat')@R1.T+[-50,side*220,-140])]
 for k,Y0 in enumerate([180,260]):F.append((9910+k,'earPin',expand('6558.dat')+[-70,side*Y0,-140]))
 for k,Y0 in enumerate([220,240]):
  F.append((9920+k,'upright',expand('32316.dat')@R0.T+[-20,side*Y0,-160]))
  F.append((9930+k,'spacer',expand('6632.dat')@R0.T+[-35,side*Y0,-140]))
  F.append((9940+k,'bridgePin',expand('6558.dat')+[-30,side*Y0,-140]))
  F.append((9950+k,'rootPin',expand('6558.dat')+[0,side*Y0,-200]))
 # actual full range open loop geometry, never motor output
 bad=[]
 poses=[(q,0,0) for q in range(0,91,5)]+[(q,d,20) for q in [0,90] for d in [0,10,20,30,41]]+[(q,41,op) for q in [0,90] for op in [0,5,10,15,20]]
 for q,d,op in poses:
  P=np.array([-80,side*230,-185.]);E=np.array([-70,side*(160+op),-200.])
  r=20.;L=60.;dx=10.;yrel=70-op
  a=np.arcsin((dx*dx+yrel*yrel+r*r-L*L)/(2*r*np.hypot(dx,yrel)))-np.arctan2(dx,yrel)
  C=P+[r*np.cos(a),-side*r*np.sin(a),0]
  u=(C-P)/20;v=np.array([0.,0.,1.]);RC=np.column_stack((np.cross(v,u),v,u))
  Cr=expand('11478.dat')@RC.T+P+40*u
  C2=C.copy();C2[2]=-200
  w=(E-C2)/60;RL=np.column_stack((np.cross(v,w),v,w))
  Link=expand('32316.dat')@RL.T+C2+40*w
  PinA=expand('3673.dat')@np.array([[0,1,0],[0,0,1],[1,0,0]]).T+[C[0],C[1],-192.5]
  PinB=expand('3673.dat')@np.array([[0,1,0],[0,0,1],[1,0,0]]).T+[E[0],E[1],-190]
  th=np.radians(q);co,si=np.cos(th),np.sin(th);R=np.array([[co,0,si],[0,1,0],[-si,0,co]])
  def W(U):return (U-pivot)@R.T+pivot+[0,0,d]
  O=[(i,n,trans(i,t,R,d,op)) for i,n,t in old+new if i not in {687,688,689,690,691,692,694,695,696,697,698,699,210 if side<0 else 214}]+[(i+10000,n,W(t))for i,n,t in F]
  N=[(19910,'crank',W(Cr)),(19911,'link',W(Link)),(19912,'pinA',W(PinA)),(19913,'pinB',W(PinB))]
  # expected source hole intersections only. Native axes verified separately.
  own={frozenset([19910,19912]),frozenset([19911,19912]),frozenset([19911,19913]),frozenset([19913,9971 if side<0 else 9973]),frozenset([19910,19900])}
  H=[]
  for k,(i,tag,U) in enumerate(N):
   lo,hi=U.min((0,1)),U.max((0,1))
   for j,n,V in O+N[:k]:
    if frozenset([i,j]) in own:continue
    if(np.maximum(lo,V.min((0,1)))>=np.minimum(hi,V.max((0,1)))).any():continue
    if witness(U,V) is not None:H.append([tag,j,n])
  if H:bad.append([q,d,op,H])
 print(json.dumps(dict(status='HOLD',side=side,poses=len(poses),failed=len(bad),first=bad[:5])),flush=True)
 assert not bad
