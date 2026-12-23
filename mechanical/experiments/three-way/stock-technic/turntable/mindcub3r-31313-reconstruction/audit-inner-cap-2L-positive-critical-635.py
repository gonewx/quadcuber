"""HOLD: actual compact inboard cap, live 635 positive bank complete-other-part sweep across previously failed LA interval. Seven samples with no strict non-pair crossing. Run python audit-inner-cap-2L-positive-critical-635.py active-610-revised-rotating-cup-hold.mpd complete.zip geekservo.dat. No loaded, continuous or physical certification."""
import zipfile,collections,itertools,json,pathlib,re,sys
import numpy as np
Z=zipfile.ZipFile(pathlib.Path(sys.argv[2])); zmap={x.lower():x for x in Z.namelist()}; models={}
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


def Latch(side,dd):
 Rz=np.array([[0,0,1],[1,0,0],[0,1,0]])
 Rx=np.array([[0,0,1],[0,1,0],[-1,0,0]])
 Ry=np.array([[0,1,0],[0,0,1],[1,0,0]])
 F=[]
 def add(i,n,R,t):F.append(placed(i,n+'.dat',R,t))
 # original roots at X20/Y200,220 hold new X-directed rear rails. 
 for k,Y in enumerate([200,220]):
  add(11000+k,'40490',Rz,[ -60,side*Y,-260])
  add(11010+k,'6558',Ry,[20,side*Y,-240])
 # cross rails at Z−280, longitudinal Y direction, true Z holes
 Q=np.array([[1,0,0],[0,0,1],[0,-1,0]])
 for k,X in enumerate([-120,-40]):
  add(11020+k,'32316',Q,[X,side*200,-240])
  add(11030+k,'6558',Ry,[X,side*200,-260])
  add(11040+k,'6558',Ry,[X,side*220,-260])
  # orthogonal eye independently supported via keyed Y shaft.
  R=np.array([[0,0,1],[side,0,0],[0,side,0]])
  add(11050+k,'15100',np.array([[0,1,0],[0,0,-1],[-1,0,0]]),[X,side*160,-220])


 for k,X in enumerate([-120,-40]):
  add(11300+k,'32316',Q,[X,side*200,-280])

  add(11330+k,'15100',np.array([[0,1,0],[0,0,-1],[-1,0,0]]),[X,side*160,-260])
 L=[placed(12000,'32316.dat',np.eye(3),[-80-dd,side*180,-200]),placed(12001,'6536.dat',np.array([[1 if side<0 else -1,0,0],[0,0,side],[0,1,0]]),[-80-dd,side*160,-220]),placed(12002,'2780.dat',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[-80-dd,side*170,-200]),placed(12003,'3707.dat',np.eye(3),[-85-dd,side*160,-220]),placed(12004,'6536.dat',np.array([[1 if side<0 else -1,0,0],[0,0,side],[0,1,0]]),[-80-dd,side*160,-260]),placed(12005,'2780.dat',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[-80-dd,side*170,-240]),placed(12006,'3707.dat',np.eye(3),[-85-dd,side*160,-260])]
 return F,L
R0=np.array([[0,1,0],[-1,0,0],[0,0,1]])
R1=np.array([[0,1,0],[0,0,1],[1,0,0]])
def Servo(side,q,d,op):
 Pservo=np.array([[0,0,1 if side>0 else -1],[side,0,0],[0,1,0]])
 S=expand('geekservo.dat')@Pservo.T+[-80,side*220,-140]
 F=[(9900,'approxServo',S),(9901,'servoRail',expand('32316.dat')@R1.T+[-50,side*220,-140])]
 for k,Y0 in enumerate([180,260]):F.append((9910+k,'earPin',expand('6558.dat')+[-70,side*Y0,-140]))
 for k,Y0 in enumerate([220,240]):
  F.append((9920+k,'upright',expand('32316.dat')@R0.T+[-20,side*Y0,-160]))
  F.append((9930+k,'spacer',expand('6632.dat')@R0.T+[-35,side*Y0,-140]))
  F.append((9940+k,'bridgePin',expand('6558.dat')+[-30,side*Y0,-140]))
  F.append((9950+k,'rootPin',expand('6558.dat')+[0,side*Y0,-200]))

 P=np.array([-80,side*230,-185.]);E=np.array([-70,side*(160+op),-200.])
 r=20.;L=60.;dx=10.;yrel=70-op
 a=np.arcsin((dx*dx+yrel*yrel+r*r-L*L)/(2*r*np.hypot(dx,yrel)))-np.arctan2(dx,yrel)
 C=P+[r*np.cos(a),-side*r*np.sin(a),0]
 u=(C-P)/20;v=np.array([0.,0.,1.]);RC=np.column_stack((np.cross(v,u),v,u))
 Cr=expand('11478.dat')@RC.T+P+40*u
 C2=C.copy();C2[2]=-200
 w=(E-C2)/60;RL=np.column_stack((np.cross(v,w),v,w))
 Link=expand('32316.dat')@RL.T+C2+40*w
 PinA=expand('32002.dat')@np.array([[0,1,0],[0,0,1],[1,0,0]]).T+[C[0],C[1],-190]
 PinB=expand('3673.dat')@np.array([[0,1,0],[0,0,1],[1,0,0]]).T+[E[0],E[1],-190]
 th=np.radians(q);co,si=np.cos(th),np.sin(th);R=np.array([[co,0,si],[0,1,0],[-si,0,co]])
 def W(U):return (U-pivot)@R.T+pivot+[0,0,d]
 O=[(i,n,trans(i,t,R,d,op)) for i,n,t in old+new if i not in {687,688,689,690,691,692,694,695,696,697,698,699,210 if side<0 else 214}]+[(i+10000,n,W(t))for i,n,t in F]
 N=[(19910,'crank',W(Cr)),(19911,'link',W(Link)),(19912,'pinA',W(PinA)),(19913,'pinB',W(PinB))]
 return F,[(19910,'crank',Cr),(19911,'link',Link),(19912,'pinA',PinA),(19913,'pinB',PinB)]


for side in [1]:
 F=[]
 def add(i,n,R,t):F.append(placed(i,n+'.dat',R,t))
 R=np.array([[0,0,1],[1,0,0],[0,1,0]])
 Q=np.array([[1,0,0],[0,0,1],[0,-1,0]])
 Pv=np.array([[0,1,0],[0,0,1],[1,0,0]])
 add(12500,'32316',R,[80,side*180,-200])
 add(12501,'32316',R,[80,side*180,-220])
 for k,X in enumerate([60,80]):
  add(12510+k,'40490',Q,[X,side*140,-240]) if X==60 else add(12510+k,'32523',Q,[X,side*200,-240])
  add(12520+k,'6558',Pv,[X,side*180,-220])
  add(12530+k,'2780',Pv,[X,side*220,-230])


 # independent guide brackets to existing fixed cheek and backside via actual layered holes
 for k,X in enumerate([40]):
  add(12700+k,'32524',Q,[X,side*160,-240])
  add(12740+k,'32316',Q,[X,side*180,-280])
  add(12750+k,'15100',np.array([[0,1,0],[0,0,-1],[-1,0,0]]),[X,side*140,-260])
  add(12760+k,'6558',Pv,[X,side*200,-260])
  add(12710+k,'15100',np.array([[0,1,0],[0,0,-1],[-1,0,0]]),[X,side*140,-220])
  add(12720+k,'6558',Pv,[X,side*180,-220])
 add(12780,'32316',R,[60,side*200,-260])
 add(12800,'32017',np.array([[0,1,0],[0,0,side],[side,0,0]]),[115,side*120,-220])
 add(12809,'32063',np.array([[0,1,0],[0,0,side],[side,0,0]]),[115,side*90,-260])
 add(12801,'32316',np.array([[0,1,0],[0,0,side],[side,0,0]]),[100,side*80,-220])
 add(12850,'15100',np.array([[0,1,0],[0,0,-1],[-1,0,0]]),[80,side*40,-220])
 add(12855,'15100',np.array([[0,1,0],[0,0,-1],[-1,0,0]]),[80,side*60,-220])
 add(12856,'2780',np.eye(3),[90,side*60,-220])
 add(12851,'2780',np.eye(3),[90,side*40,-220])
 add(12810,'32316',np.array([[0,1,0],[0,0,side],[side,0,0]]),[100,side*80,-260])
 add(12853,'15100',np.array([[0,1,0],[0,0,1],[1,0,0]]),[80,side*80,-260])
 add(12857,'15100',np.array([[0,1,0],[0,0,1],[1,0,0]]),[80,side*100,-260])
 add(12858,'2780',np.eye(3),[90,side*100,-260])
 add(12854,'2780',np.eye(3),[90,side*80,-260])
 add(12852,'32316',Q,[80,side*80,-240])
 add(12870,'32523',R,[60,side*120,-220])
 
 add(12891,'2780',Pv,[60,side*120,-230])
 add(12871,'2780',Pv,[80,side*120,-230])
 add(12872,'2780',Pv,[40,side*120,-230])
 add(12802,'32002',np.eye(3),[110,side*120,-220])
 add(12863,'32002',np.eye(3),[110,side*100,-220])
 add(12811,'32002',np.eye(3),[110,side*40,-260])
 add(12864,'32002',np.eye(3),[110,side*60,-260])
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 add(12900,'6632',np.array([[0,1,0],[0,0,side],[side,0,0]]),[15,side*110,-220])
 add(12901,'6632',np.array([[0,1,0],[0,0,side],[side,0,0]]),[15,side*110,-260])
 add(12910,'6536',np.array([[1,0,0],[0,side,0],[0,0,side]]),[0,side*150,-220])
 add(12912,'6536',np.array([[1,0,0],[0,-side,0],[0,0,-side]]),[0,side*150,-260])
 add(12911,'32062',np.eye(3),[0,side*150,-220])
 add(12913,'32062',np.eye(3),[0,side*150,-260])
 add(12914,'32316',Q,[0,side*150,-240])
 add(12915,'2780',Pv,[0,side*170,-230])
 add(12916,'2780',Pv,[0,side*130,-250])
 add(12917,'15100',np.array([[0,1,0],[0,0,1],[1,0,0]]),[0,side*190,-260])
 add(12918,'43857',np.array([[0,1,0],[0,0,side],[side,0,0]]),[-20,side*180,-260])
 add(12919,'2780',np.eye(3),[-10,side*190,-260])
 add(12922,'15100',np.array([[0,1,0],[0,0,-1],[-1,0,0]]),[-40,side*170,-260])
 add(12923,'2780',np.eye(3),[-30,side*170,-260])
 add(12924,'32523',Q,[-40,side*150,-280])
 add(12930,'15100',np.array([[0,0,-1],[0,1,0],[1,0,0]]),[-40,side*130,-300])
 add(12931,'32002',np.array([[0,1,0],[-side,0,0],[0,0,side]]),[-40,side*120,-300])
 add(12932,'32017',np.eye(3),[-40,side*115,-280])
 add(12933,'32316',np.eye(3),[-40,side*100,-280])
 add(12935,'15100',np.array([[0,0,side],[side,0,0],[0,1,0]]),[-40,side*80,-300])
 add(12936,'32316',R,[0,side*80,-280])
 add(12938,'32524',Q,[40,side*140,-300])
 add(12939,'2780',Pv,[40,side*80,-290])
 add(12940,'2780',Pv,[40,side*180,-290])
 add(12941,'2780',Pv,[40,side*160,-290])
 add(12937,'2780',Pv,[-40,side*80,-290])
 add(12934,'32002',np.array([[0,1,0],[side,0,0],[0,0,-side]]),[-40,side*110,-260])

 for q,d,d0,op in [(0,0,0,0),(20,0,0,0),(40,0,0,0),(50,0,0,0),(60,0,0,0),(70,0,0,0),(90,41,10,20)]:
  A,B=Servo(side,q,d,op); co,si=np.cos(np.radians(q)),np.sin(np.radians(q));Rq=np.array([[co,0,si],[0,1,0],[-si,0,co]])
  def W(t):return (t-pivot)@Rq.T+pivot+[0,0,d]
  O=[(i,n,trans(i,t,Rq,d,op))for i,n,t in old+new if i not in {687,688,689,690,691,692,694,695,696,697,699,698,210,214}]+[(i,n,W(t))for i,n,t in A+B+F if i<12900]
  L=[placed(12600,'32524.dat',np.eye(3),[80+d0,side*160,-220]),placed(12601,'15100.dat',np.array([[0,1,0],[side,0,0],[0,0,-side]]),[80+d0,side*140,-220]),placed(12603,'15462.dat',np.eye(3),[72,side*140,-220]),placed(12604,'15100.dat',np.array([[0,1,0],[side,0,0],[0,0,-side]]),[80+d0,side*140,-260]),placed(12606,'15462.dat',np.eye(3),[72,side*140,-260])]
  O +=[(i,n,W(t))for i,n,t in L]
  H=[]
  for i,n,t in F:
   if i<12900:continue
   U=W(t)
   for j,m,V in O:
    if (i,j) in {(12940,12740),(12941,12740)}:continue
    if(np.maximum(U.min((0,1)),V.min((0,1)))>=np.minimum(U.max((0,1)),V.max((0,1)))).any():continue
    w=witness(U,V)
    if w is not None:H.append([i,j,m])
  print(side,q,d,d0,op,H,flush=True)
