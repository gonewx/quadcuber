# HOLD: OEM 55013 inner shoulder + 32526 dual-pin end cap, verified local q35/90 and full 18 mixed adjacent sampled poses zero. Distal single-pin joints still require rigid ties, nominal axis play1.4, no physical/load release claim.
# HOLD: common dual outer 32316 bearing at Y56; paired 15100 roots not yet anchored. q35/90 local, closed +/-90 every22.5 vs open 0/180 all18 strict zero; no retention/load or whole machine clearance claim.
import numpy as np,sys,itertools
sys.path[:0]=['qc-view-run-1032/dd/mechanical','qc-four-arm-main-h-positive-stop'];import candidate as C,geometry as G
D=np.diag([1,-1,-1]);P0=D@C.m.ARM_ROT['R'];CM=D@C.m.ARM_ROT['F']@C.m.rot_x(-90)@P0.T;ff=D@C.m.ARM_ROT['F'];old={i:(str(i)+'-'+p.name,C.world(p)@ff.T@CM) for i,p in enumerate(C.module(0,0))}
base=[old[i] for i in list(range(96))+list(range(114,120)) if i not in (71,72,73,86,87,88,89,90,91,92,93,94,95)]
def M(n,R,q):return C.mesh(n+'.dat')*.4@R.T+q
R=np.array([[0,1,0],[-1,0,0],[0,0,1.]]);servo=M('geekservo',R,[64,4,0])
Ybar=np.array([[1,0,0],[0,0,1],[0,-1,0]]);Zpin=np.array([[0,0,1],[0,1,0],[1,0,0]]);Xbar=np.array([[0,0,1],[0,1,0],[-1,0,0]]);Ypin=np.array([[0,0,1],[1,0,0],[0,1,0]]);XB=np.array([[0,0,1],[1,0,0],[0,1,0]])
common=[('servo',servo)]
for z in [-12,12]:common.append((f'wide_40490-{z}',M('40490',Ybar,[64,4,z])))
for y in [-12,20]:
 for z in [-8,8]:common.append((f'earpin-{y}-{z}',M('2780',Zpin,[64,y,z])))
for y,sg in itertools.product([-28,28],[-1,1]):
 rr=np.array([[0,1,0],[0,0,sg],[sg,0,0.]])
 common.append((f'out_eye-{y}-{sg}',M('15100',rr,[64,y,4*sg])))
 common.append((f'axial6558-{y}-{sg}',M('6558',np.eye(3),[72,y,4*sg])))
for y in [-28,28]:
 common.append((f'Zbridge-{y}',M('43857',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[72,y,0])))
 for sg in [-1,1]:
  RR=np.array([[0,1,0],[np.sign(y),0,0],[0,0,-np.sign(y)]])
  common.append((f'eye2-{y}-{sg}',M('15100',RR,[80,y,4*sg])))

# Candidate inverse servo clock around output X by 180 places cable top and enables direct one-sided upper mounting at Z16 while lower Z12. Verify stock spacer and opposite pin no overlap with asym asym mount. 
# For root choose a single upper side with two Y±28 genuine independent anchors, but reinforce with lower crossbrace returned into upper rigid frame, not separate ring.
common=[('servo',servo)]
for y in [-12,20]:
 common.append((f'upper_spacer-{y}',M('41677',XB,[64,y,10])))
 common.append((f'upper6558-{y}',M('6558',Zpin,[64,y,12])))
 common.append((f'lower2780-{y}',M('2780',Zpin,[64,y,-8])))
common.append(('upper40490',M('40490',Ybar,[64,4,16])))
common.append(('lower40490',M('40490',Ybar,[64,4,-12])))
for y in [-28,28]:
 RR=np.array([[0,1,0],[0,0,1],[1,0,0.]])
 common.append((f'upper_eye-{y}',M('15100',RR,[64,y,8])))
 common.append((f'upper6558_axial-{y}',M('6558',np.eye(3),[72,y,8])))
 # cage to ring root at Y±28 Z8; second eye rotated toward ring and common root on Y32. 3L 6558 axial ends X84 can connect true ring root if perpendicular plate positioned X80, Y32.
 RY=np.array([[0,1,0],[-np.sign(y),0,0],[0,0,np.sign(y)]])
 # integrated pin along -Y towards ring beam at Y24; eye at Y28 axial X.
 common.append((f'upper_side_eye-{y}',M('15100',RY,[80,y,8])))
 for yy in [24,32,36]:
  T=M('32523',Xbar,[88,yy*np.sign(y),8]);print('UPPER_RING3',y,yy,[m for m,U in common+base if G.strict(T,U)],flush=True)


# Actual symmetric outer route with ring-root center at X88,Y±32,Z8, switching original ring 6558 to Y±24 instead of Y16 ONLY on Z8. Original center39793 retained by remaining two Z−8 root pins, not claiming hold until addition independent support.
common=[(n,T) for n,T in common if not n.startswith(('upper6558_axial','upper_side_eye'))]
base=[(n,T)for n,T in base if n not in ('117-6558.dat','119-6558.dat')]
for y in [-1,1]:
 common.append((f'front_pin-{y}',M('2780',np.eye(3),[68,28*y,8])))
 common.append((f'front_Y32523-{y}',M('43857',np.array([[0,1,0],[0,0,1],[1,0,0]]),[72,32*y,8])))
 common.append((f'front_to_outer_pin-{y}',M('2780',np.eye(3),[76,36*y,8])))
 RR=np.array([[0,1,0],[-y,0,0],[0,0,y]])
 common.append((f'outer_eye-{y}',M('15100',RR,[80,36*y,8])))
 common.append((f'outer_root32523-{y}',M('32523',Xbar,[88,28*y,8])))
 common.append((f'new_ring6558-{y}',M('6558',Ypin,[96,20*y,8])))
for i,(n,T) in enumerate(common):
 print('DIRECT_OUTER_MIRROR',n,[m for m,U in common[:i]+base if G.strict(T,U)],flush=True)


# Outer eye centered y36 has pin from Y32 to24. Use original two supports across Y24, not Y32, which avoid X axial pin at Y36, but eye's male section may only reach the near face of inner 32523 (Y28..20), effective 4mm. An extra half spacer pY30 genuine may allow deeper attachment while preserving axial clearance.
for y in [-1,1]:
 eye=next(T for n,T in common if n==f'outer_eye-{y}')
 root=next(T for n,T in common if n==f'outer_root32523-{y}')
 print('END_CAP',y,'eye',eye.min((0,1)),eye.max((0,1)),'root',root.min((0,1)),root.max((0,1)), 'joint',G.strict(eye,root),flush=True)

import subprocess,io,zipfile
zz=zipfile.ZipFile(sys.argv[1])
index={n.removeprefix('ldraw/').lower():n for n in zz.namelist()}
def add(n):
 if n in C.files:return
 for a in (n,'p/'+n,'parts/'+n):
  if a in index:break
 else:raise ValueError(n)
 C.files[n]=zz.read(index[a]).decode('latin1').splitlines()
 for l in C.files[n]:
  q=l.split()
  if len(q)>14 and q[0]=='1':add(' '.join(q[14:]).replace('\\','/').lower())

add('41239.dat');add('32526.dat');add('55013.dat');add('3707.dat');add('6632.dat');add('11478.dat');add('32056.dat');add('3749.dat');add('32002.dat')




# Reconfigure complete 25-part cage for rearward servo pX72 (grid+8, not +10). Rebuild all front cage pieces shifted+8 while leaving ring anchors X96. Avoid placing X80 branch all the way to X88 where existing rim root begins; use true 43857 ring root at X92 from X88 to96. 
# This is an architectural occupancy search, not yet actuated, preserve real parts IDs.
new=[]
for n,T in common:
 if n.startswith(('outer_root32523','new_ring6558','true_spacer6632')):continue
 new.append((n,T+[8,0,0]))
for y in [-1,1]:
 new += [(f'new_root2L-{y}',M('43857',Xbar,[92,28*y,8])),(f'new_ring6558-{y}',M('6558',Ypin,[96,20*y,8])),(f'true_spacer6632-{y}',M('6632',np.eye(3),[96,22*y,0]))]

from pathlib import Path
source=Path('qc-view-run-1032/cdd/mechanical/experiments/three-way/stock-technic/four-arm/ldraw')
for pp in source.rglob('*.dat'):
 C.files.setdefault(('s/'if pp.parent.name=='s' else '')+pp.name,pp.read_text().splitlines())

for qd in [35,90]:
 q=np.deg2rad(qd);sy=16*np.cos(q)+np.sqrt(32**2-(12-16*np.sin(q))**2)
 allparts=[]
 for sign in [-1,1]:
  parts=[];R=np.array([[0,1,0],[0,0,sign],[sign,0,0.]])
  parts.append(('pad',M('45590',R,[20,sy*sign,-4*sign])))
  for z in [-4,4]:
   parts.append((f'key4519{z}',M('4519',Ypin,[20,(sy+8.4)*sign,z])))
   R=np.array([[0,0,np.sign(z)],[1,0,0],[0,np.sign(z),0.]])
   parts.append((f'key6536{z}',M('6536',R,[20,(sy+16)*sign,z])))
  for z in [-12,12]:parts.append((f'backpin{z}',M('2780',np.eye(3),[24,(sy+16)*sign,z])))
  parts.append(('backplate32316',M('32524',np.array([[0,1,0],[1,0,0],[0,0,-1]]),[28,(sy+16)*sign,4])))

  pass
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
  # Reinstate guide group in a far axial plane with two z-hole stations from existing rear crossbar. 
  # True half-width round-hole connection at old cross stations; no extra 15100 pins in same hole. Replace old 2L pin by keyed axle and use 6536 that has round hole displaced 8 mm.
  for z in [-4,4]:
   pz=44 if sign<0 else 48
   parts=[(n,U) for n,U in parts if n!=f'crossPin{z}']
   parts.append((f'newCrossPin{z}',M('3705',np.eye(3),[pz+4,sy*sign,z])))
  xxg=56 if sign<0 else 60
  for z in [-4,4]:
   RR=np.array([[1,0,0],[0,0,1],[0,np.sign(z),0.]])
   parts.append((f'newGuideEye{z}',M('6536',RR,[xxg,sy*sign,z])))
   parts.append((f'newGuideAxle{z}',M('55013',np.array([[0,1,0],[-sign,0,0],[0,0,sign]]),[xxg,47.2*sign,z+8*np.sign(z)])))
  x=34 if sign<0 else 38
  w=np.array([0.,sign*np.cos(q),sign*np.sin(q)]);a=np.array([x,16*w[1],16*w[2]]);b=np.array([x,sy*sign,12*sign]);direction=(b-a)/np.linalg.norm(b-a);dR=np.column_stack((np.cross(np.array([1.,0,0]),direction),[1.,0,0],direction))
  parts.append(('actuatorLink',M('32316',dR,(a+b)/2+[6,0,0])))
  parts.append(('outputPin',M('2780',np.eye(3),[44 if sign<0 else 48,sy*sign,12*sign])))
  allparts.extend([(f'{sign}:{n}',T)for n,T in parts])
  def crankR(q):
   w=np.array([0.,np.cos(q),np.sin(q)]);axis=np.array([1.,0.,0.]);u=np.cross(axis,w);return np.column_stack((u,axis,w))
  R=crankR(q if sign>0 else q+np.pi);w=R[:,2];x=34 if sign<0 else 38
  center=np.array([x,0.,0.])+16*w
  allparts.append((f'{sign}:crank11478',M('6632',R,np.array([x,0.,0.]))))
  allparts.append((f'{sign}:crankPin2780',M('3749',np.diag([-1.,1.,-1.]),a+[2,0,0])))
 add('59443.dat')
 allparts.append(('sleeve',M('59443',Xbar,[48,0,0])@C.m.rot_x(qd-90).T))
 allparts.append(('extension',M('32062',np.eye(3),[39.9,0,0])@C.m.rot_x(qd-90).T))

 seats=[]
 for sign in [-1,1]:
  for zz in [-24,24]:seats.append((f'in43857:{sign}:{zz}',M('43857',np.eye(3),[36,36*sign,zz])))
  seats.append((f'outer40490:{sign}',M('40490',np.eye(3),[36,76*sign,4])))
  for zz in [-28,28]:
   for yy in [44,68]:
    R=np.array([[0,1,0],[(-1 if yy==44 else 1)*sign,0,0],[0,0,1.]])
    seats.append((f'eye:{sign}:{zz}:{yy}',M('15100',R,[36,yy*sign,zz])))
    seats.append((f'railpin:{sign}:{zz}:{yy}',M('2780',np.eye(3),[40,yy*sign,zz])))
   seats.append((f'rail:{sign}:{zz}',M('32524',np.array([[0,1,0],[0,0,1],[1,0,0.]]),[44,52*sign,zz])))
 # All new head components in local X axis; adjacent arm rotated +90 around world Y. Both identical parts as proposed, existing body C.module is still separate.
 def rotY(a):
  a=np.deg2rad(a);return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
 seats2=[]
 for sign in [-1,1]:
  xxg=56 if sign<0 else 60
  for yy in [20,56]:
   for z in [-12,12]:seats2.append((f'newBearing:{sign}:{yy}:{z}',M('43857',np.eye(3),[xxg,yy*sign,z-4*np.sign(z) if yy==20 else z+4*np.sign(z)])))
 own=allparts+new+seats2
 # test positive-Y upper route on its real half-grid with actual 6536 replacing one inner seat. 
 if True:
  cand=[]
  R=np.array([[0,0,1],[1,0,0],[0,1,0.]])
  cand.append(('keyedSeat6536',M('6536',R,[60,20,12])))
  cand.append(('asymPin32002',M('32002',np.eye(3),[64,20,20])))
  V=np.array([[0,1,0],[-1,0,0],[0,0,1.]])
  cand.append(('upThin11478',M('11478',V,[66,20,28])))
  cand.append(('reverse32002',M('32002',np.diag([-1.,1.,-1.]),[68,20,28])))
  cand.append(('up6536',M('6536',np.array([[0,0,1],[0,1,0],[1,0,0.]]),[72,12,28])))
  # Actual 3L axle from stock upper beam bore to keyed upper adapter. 41677 used only as keyed spacing, not radial bearing.
  cand.append(('upKeyAxle4519',M('4519',Zpin,[72,12,22])))
  # 6632 native Z0 and40 key, Ybar maps +Z→Y. start at Y12, reaches Y28, hits old pin20. Flip direction to −Y so middle key station Y4 and other end−4.
  cand.append(('gap6632flip',M('6632',Ybar@np.diag([-1.,1.,-1.]),[72,12,22])))
  cand.append(('rootPin32002',M('32002',Zpin,[72,4,20])))
  # negative-Y lower return: matching double thin beam, full 8+4+4 pin, old lower frame thin bridge.
  R=np.array([[0,0,1],[1,0,0],[0,-1,0.]])
  cand.append(('negKeyedSeat6536',M('6536',R,[56,-20,-12])))
  cand.append(('negPin2780',M('2780',np.eye(3),[60,-20,-20])))
  V=np.array([[0,1,0],[-1,0,0],[0,0,1.]])
  cand.append(('negThin1',M('11478',V,[62,-20,-28])))
  cand.append(('negThin2',M('11478',V,[66,-20,-28])))
  cand.append(('negPin2',M('2780',np.eye(3),[68,-20,-28])))
  cand.append(('neg6536',M('6536',np.array([[0,0,1],[0,1,0],[-1,0,0.]]),[72,-28,-28])))
  cand.append(('negAxle4519',M('4519',Zpin,[72,-28,-22])))
  cand.append(('negSpacer41677',M('41677',XB,[72,-28,-22])))
  cand.append(('negHorizontal11478',M('11478',Ybar,[72,-12,-18])))
  cand.append(('negRootPin32002',M('32002',Zpin@np.diag([-1,1,-1]),[72,-20,-16])))
  # Insert both demonstrated return branches in paired head, replacing their original short inner bearings (not duplicates).
  own=[(m,U) for m,U in own if m not in ('newBearing:1:20:12','newBearing:-1:20:-12')]+cand
  # Radical rethink: one widened fixed rear crossmember under both outer seats on same side, instead of four branches. Replace two outer 43857 with original 5L32316 at Y56, centreZ4. Then direct roots through spare Z−4/+4 Y holes.
  own=[(m,U) for m,U in own if not (m.startswith('newBearing') and ':56:' in m)]
  xtra=[]
  for sign in [-1,1]:
   xxg=56 if sign<0 else 60
   for zz in [0,4]:
    T=M('32316',np.eye(3),[xxg,60*sign,4]); print('OUT_CROSS',qd,sign,zz,[m for m,U in own+base if G.strict(T,U)],flush=True)
   xtra.append((f'outerCross:{sign}',T))
   for zz in [-4,4]:
    R=np.array([[0,1,0],[-sign,0,0],[0,0,1.]])
    T=M('15100',R,[xxg,68*sign,zz]);print('OUT_CROSS_ROOT',qd,sign,zz,[m for m,U in own+base+xtra if G.strict(T,U)],flush=True)
    xtra.append((f'outerCrossEye:{sign}:{zz}',T))
  own+=xtra

  own=[(m,U)for m,U in own if not m.startswith('outerCrossEye')]
  own=[(m,U)for m,U in own if m!='lower40490']+[('lower41239',M('41239',Ybar,[72,4,-12]))]
  add('3707.dat')
  for sign in [-1,1]:
   X=56 if sign<0 else 60
   for z in [-4,4]:
    T=M('32316',Xbar,[X+16,68*sign,z]);pin=M('2780',Ypin,[X,64*sign,z])
    print('LONG',qd,sign,z,[m for m,U in own+base if G.strict(T,U)],flush=True)
    own += [(f'branch{sign}:{z}',T),(f'branchPin{sign}:{z}',pin)]
   x=X+24
   for z in [-4,4]:
    R=np.array([[0,0,1],[sign,0,0],[0,1,0.]])
    E=M('15100',R,[x,60*sign,z])
    print('CORRECT_EYE',qd,sign,x,z,[m for m,U in own+base if G.strict(E,U)],flush=True)
    own.append((f'returnEye:{sign}:{z}',E))
   own.append((f'lowerRet:{sign}',M('32316',Ybar,[x,44*sign,-12])))
   own.append((f'commonVerticalPin:{sign}',M('6558',Zpin,[x,60*sign,-4])))
   pass
   for n,T in own:
    if 'newGuideAxle' in n:print('AXLE',qd,n,[m for m,U in base+new if G.strict(T,U)],flush=True)

   for y in [36,44]:
    R=np.array([[0,1,0],[0,0,1],[1,0,0.]])
    for xx in [72,x]:
     E=M('15100',R,[xx,y*sign,-20]);print('ROOTPAIR',qd,sign,y,xx,[m for m,U in own+base if G.strict(E,U)],flush=True);own.append((f'lowRootEye:{sign}:{y}:{xx}',E))
    if sign<0:
     p=M('2780',np.eye(3),[76,y*sign,-20])
    else:
     p=M('6558',np.eye(3),[80,y*sign,-20])
    print('ROOTPAIR_PIN',qd,sign,y,[m for m,U in own+base if G.strict(p,U)],flush=True)
    own.append((f'lowRootPin:{sign}:{y}',p))

   if sign>0:
    T=M('11478',np.array([[0,1,0],[0,0,1],[1,0,0.]]),[78,36,-20])
    own.append(('truePositiveGap',T))
    T=M('11478',np.array([[0,1,0],[0,0,1],[1,0,0.]]),[90,36,-20]);own.append(('truePositiveOuter',T))
  n,T=next((n,T)for n,T in own if n=='lower41239');print('LOW13',qd,[(m,G.strict(T,U))for m,U in own+base if m!=n and G.strict(T,U)],flush=True)



  for sign in [-1,1]:
   X=56 if sign<0 else 60
   for z in [-4,4]:
    R=np.array([[0,1,0],[-sign,0,0],[0,0,1.]])
    T=M('15100',R,[X+8,76*sign,z]);own.append((f'capRearEye:{sign}:{z}',T))
    T=M('2780',np.eye(3),[X+12,76*sign,z]);own.append((f'capRearPin:{sign}:{z}',T))
    T=M('32523',np.array([[0,1,0],[0,0,1],[1,0,0.]]),[X+16,84*sign,z]);own.append((f'capRearY3:{sign}:{z}',T))



   # Use two parallel pY84/92 eyes and common L-shaped 3x5 32526 in plane XY, holes Z. Long leg along X spanning Xg..Xg+16 at Y84; short leg along Y at Xg+8.
   add('32526.dat')
   from itertools import permutations,product
   for z in [-4,4]:
    for yy in [84,92]:
     R=np.array([[1,0,0],[0,0,1],[0,1,0.]])
     T=M('15100',R,[X+8,yy*sign,z]);own.append((f'cap2Turn:{sign}:{z}:{yy}',T))
     T=M('2780',Zpin,[X+8,yy*sign,2*z]);own.append((f'cap2Zpin:{sign}:{z}:{yy}',T))

   # L part true native longZ (0..80LDU) and shortX at Z80, hole axisY. orient longZ world X, short X along Y, thickness mapped Z. Corner at Xg+8,Y84, long extends negativeX 32, short extends positiveY16. 
   for z in [-4,4]:
    for invert in [1]:
     R=np.array([[0,0,1],[invert*sign,0,0],[0,1,0.]])
     p=np.array([X+8-32,84*sign,3*z])
     T=M('32526',R,p);print('CAP_L',qd,sign,z,invert,[m for m,U in own+base if G.strict(T,U)],flush=True);own.append((f'capTrueL:{sign}:{z}',T))
  for sign in [-1,1]:
   X=56 if sign<0 else 60
   for z in [-12,12]:
    n,T=next((n,T)for n,T in own if n==f'capTrueL:{sign}:{z//3}');print('CAP_BOUNDS',qd,n,T.min((0,1)),T.max((0,1)),flush=True)
   for n,T in own:
    if n.startswith(('cap2Turn','cap2Zpin','capRearEye','capRearPin','capRearY3')):print('CAP_ALL',qd,n,[m for m,U in own+base if m!=n and G.strict(T,U)],flush=True)
  if qd==35:opened=own
  else:closed=own
 if qd==35:continue
 for a in [-90,-67.5,-45,-22.5,0,22.5,45,67.5,90]:
  for b in [0,180]:
   A=[(n,T@C.m.rot_x(a).T) for n,T in closed];B=[(n,T@C.m.rot_x(b).T@rotY(90).T) for n,T in opened];h=[]
   for n,T in A:
    for m,U in B:
     if np.any(T.max((0,1))<=U.min((0,1))) or np.any(U.max((0,1))<=T.min((0,1))):continue
     if G.strict(T,U):h.append((n,m))
   print('ADJ_L',a,b,len(h),h[:10],flush=True)
