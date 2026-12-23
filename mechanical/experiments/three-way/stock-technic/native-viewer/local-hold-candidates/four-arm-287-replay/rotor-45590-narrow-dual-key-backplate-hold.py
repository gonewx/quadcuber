import numpy as np,sys,itertools
sys.path[:0]=['qc-view-run-1032/dd/mechanical','qc-four-arm-main-h-positive-stop'];import candidate as C,geometry as G
def M(n,R,q):return C.mesh(n+'.dat')*.4@R.T+q
R=np.array([[0,1,0],[-1,0,0],[0,0,1.]]);servo=M('geekservo',R,[64,4,0])
Ybar=np.array([[1,0,0],[0,0,1],[0,-1,0]]);Zpin=np.array([[0,0,1],[0,1,0],[1,0,0]]);Xbar=np.array([[0,0,1],[0,1,0],[-1,0,0]]);Ypin=np.array([[0,0,1],[1,0,0],[0,1,0]]);XB=np.array([[0,0,1],[1,0,0],[0,1,0]])
from pathlib import Path
source=Path('qc-view-run-1032/cdd/mechanical/experiments/three-way/stock-technic/four-arm/ldraw')
for pp in source.rglob('*.dat'):
 C.files.setdefault(('s/'if pp.parent.name=='s' else '')+pp.name,pp.read_text().splitlines())
for qd in [35,40,90,91]:
 q=np.deg2rad(qd);sy=16*np.cos(q)+np.sqrt(32**2-(16-16*np.sin(q))**2)
 for sign in [-1,1]:
  parts=[];R=np.array([[0,1,0],[0,0,sign],[sign,0,0.]])
  parts.append(('pad',M('45590',R,[20,sy*sign,-4*sign])))
  for z in [-4,4]:
   parts.append((f'key4519{z}',M('4519',Ypin,[20,(sy+8.4)*sign,z])))
   R=np.array([[0,0,np.sign(z)],[1,0,0],[0,np.sign(z),0.]])
   parts.append((f'key6536{z}',M('6536',R,[20,(sy+12)*sign,z])))
  for z in [-12,12]:parts.append((f'backpin{z}',M('2780',np.eye(3),[24,(sy+12)*sign,z])))
  parts.append(('backplate32316',M('32316',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[28,(sy+12)*sign,4])))
  for z in [-4,4]:
   parts.append((f'attachEye{z}',M('15100',np.diag([-1.,1.,-1.]),[36,(sy+12)*sign,z])))
   parts.append((f'attachRod{z}',M('4519',Ypin,[36,(sy+4)*sign,z])))
   R=np.array([[0,0,np.sign(z)],[1,0,0],[0,np.sign(z),0.]])
   parts.append((f'bridgeKey{z}',M('6536',R,[36,(sy+4)*sign,z])))
  for z in [-12,12]:parts.append((f'bridgePin{z}',M('2780',np.eye(3),[40,(sy+4)*sign,z])))
  parts.append(('bridge32316',M('32316',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[44,(sy+4)*sign,4])))
  for i,(nm,T) in enumerate(parts):
   hits=[m for m,U in parts[:i] if G.strict(T,U)]
   if hits:print('FIT',qd,sign,nm,hits,flush=True)
   if G.recthit(T,np.full(3,-28.05),np.full(3,28.05)):print('CUBE',qd,sign,nm,flush=True)

# HOLD: geometry only, bridge is not tied to the slider and has no positive axial stops. The next integration check finds hard intersections with front 3706, so it is not frozen. No load, neighboring arms, or hardware claims.
