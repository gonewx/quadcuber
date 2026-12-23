# Stock moving shoe+drive direct-guide candidate; only same-side sampled local geometry, no fixed frame or load. HOLD.
import numpy as np,sys,itertools
sys.path[:0]=['qc-view-run-1032/dd/mechanical','qc-four-arm-main-h-positive-stop'];import candidate as C,geometry as G
def M(n,R,q):return C.mesh(n+'.dat')*.4@R.T+q
R=np.array([[0,1,0],[-1,0,0],[0,0,1.]]);servo=M('geekservo',R,[64,4,0])
Ybar=np.array([[1,0,0],[0,0,1],[0,-1,0]]);Zpin=np.array([[0,0,1],[0,1,0],[1,0,0]]);Xbar=np.array([[0,0,1],[0,1,0],[-1,0,0]]);Ypin=np.array([[0,0,1],[1,0,0],[0,1,0]]);XB=np.array([[0,0,1],[1,0,0],[0,1,0]])
from pathlib import Path
source=Path('qc-view-run-1032/cdd/mechanical/experiments/three-way/stock-technic/four-arm/ldraw')
for pp in source.rglob('*.dat'):
 C.files.setdefault(('s/'if pp.parent.name=='s' else '')+pp.name,pp.read_text().splitlines())

for qd in [35,40,45,55,65,75,85,89,90,91]:
 q=np.deg2rad(qd);sy=16*np.cos(q)+np.sqrt(32**2-(12-16*np.sin(q))**2)
 for sign in [-1,1]:
  parts=[];R=np.array([[0,1,0],[0,0,sign],[sign,0,0.]])
  parts.append(('pad',M('45590',R,[20,sy*sign,-4*sign])))
  for z in [-4,4]:
   parts.append((f'key4519{z}',M('3705',Ypin,[20,(sy+12.4)*sign,z])))
   R=np.array([[0,0,np.sign(z)],[1,0,0],[0,np.sign(z),0.]])
   parts.append((f'key6536{z}',M('6536',R,[20,(sy+16)*sign,z])))
  for z in [-12,12]:parts.append((f'backpin{z}',M('2780',np.eye(3),[24,(sy+16)*sign,z])))
  parts.append(('backplate32316',M('32524',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[28,(sy+16)*sign,4])))

  for zg in [-20,20]:
   parts.append((f'guideEye{zg}',M('15100',np.diag([-1.,1.,-1.]),[36,(sy+16)*sign,zg])))
   parts.append((f'guideAxle{zg}',M('3706',Ypin,[36,52*sign,zg])))
  # New drive bridge use rear-facing pin from back plate spare hole Z±4; move from Ysy+16 via fixed diagonal stacked pins.
  for z in [-4,4]:
   # L-shaped 3L liftarm along Y, X36, thickness X, center Ysy+8, hole stations Ysy/8/16.
   K=np.array([[0,1,0],[0,0,1],[1,0,0.]])
   parts.append((f'drivePlate{z}',M('32523',K,[40 if sign<0 else 44,(sy+8)*sign,z])))
   parts.append((f'drivePlatePin{z}',M('6558',np.eye(3),[36 if sign<0 else 38,(sy+16)*sign,z])))
  # Use true backplate with 15100 output eye integrated through a pair of X-axis pins at Z±4 and a secondary 5L crossbeam. 
  for z in [-4,4]:
   parts.append((f'crossPin{z}',M('2780',np.eye(3),[44 if sign<0 else 48,sy*sign,z])))
  parts.append(('driveCross',M('32316',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[48 if sign<0 else 52,sy*sign,4])))
  for rsg in []:
   R=np.array([[0,1,0],[rsg,0,0],[0,0,-rsg]])
   T=M('6536',R,[44,sy*sign,16*sign]);print('K',sign,rsg,[m for m,U in parts if G.strict(T,U)],flush=True)
  x=34 if sign<0 else 38
  w=np.array([0.,sign*np.cos(q),sign*np.sin(q)]);a=np.array([x,16*w[1],16*w[2]]);b=np.array([x,sy*sign,12*sign]);direction=(b-a)/np.linalg.norm(b-a);dR=np.column_stack((np.cross(np.array([1.,0,0]),direction),[1.,0,0],direction))
  parts.append(('actuatorLink',M('32316',dR,(a+b)/2+[6,0,0])))
  parts.append(('outputPin',M('2780',np.eye(3),[44 if sign<0 else 48,sy*sign,12*sign])))
  forbidden=[]
  allowed=[('backpin','key6536'),('backplate','backpin'),('guideEye','backplate'),('drivePlatePin','backplate'),('drivePlatePin','drivePlate'),('crossPin','drivePlate'),('driveCross','crossPin'),('outputPin','driveCross'),('outputPin','actuatorLink')]
  for i,(nm,T) in enumerate(parts):
   for m,U in parts[:i]:
    hit=G.strict(T,U)
    if hit and not any(nm.startswith(a) and m.startswith(b) for a,b in allowed):forbidden.append((nm,m))
   if G.recthit(T,np.full(3,-28.05),np.full(3,28.05)) and nm!='pad':forbidden.append((nm,'cube'))
  print('DIRECT',qd,sign,'sy',sy,'forbidden',forbidden,flush=True)
  assert not forbidden if qd<=90 else forbidden
  for i,(nm,T) in enumerate([]):
   print('FIT',sign,nm,[m for m,U in parts[:i] if G.strict(T,U)],flush=True)
