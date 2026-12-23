# HOLD candidate: stock 25-piece servo-on-rotor support (modelled historical user Geekservo housing approx).
# Historical candidate.py and baseline geometry from c5835d; repo parent dac3ff3f. Run with complete official LDraw archive and adjust source paths to recovered historical checkout.
# Tests: 25 stock/servo pieces at x72, root2L 43857, same original 24T and long axle. 49 discrete roll samples no AABB overlap with historical fixed parts (scene excludes old standalone servo and actuating parts 71..95 as listed below). Local intended round hole contacts only. New 6558 root Y20 gives 4mm in 39793 vs original 8mm: NOT a full structural pass; lower roots, axle retention, wires, loaded gripper, cube solve all missing.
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

import io,zipfile
if len(sys.argv)<2:raise SystemExit('usage: python this.py /path/to/complete.zip')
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

add('6632.dat');add('11478.dat');add('32056.dat')




# Reconfigure complete 25-part cage for rearward servo pX72 (grid+8, not +10). Rebuild all front cage pieces shifted+8 while leaving ring anchors X96. Avoid placing X80 branch all the way to X88 where existing rim root begins; use true 43857 ring root at X92 from X88 to96. 
# This is an architectural occupancy search, not yet actuated, preserve real parts IDs.
new=[]
for n,T in common:
 if n.startswith(('outer_root32523','new_ring6558','true_spacer6632')):continue
 new.append((n,T+[8,0,0]))
for y in [-1,1]:
 new += [(f'new_root2L-{y}',M('43857',Xbar,[92,28*y,8])),(f'new_ring6558-{y}',M('6558',Ypin,[96,20*y,8])),(f'true_spacer6632-{y}',M('6632',np.eye(3),[96,22*y,0]))]
for i,(n,T) in enumerate(new):
 hs=[m for m,U in new[:i]+base if G.strict(T,U)];print('CAGE_REAR8',n,hs,flush=True)
fixed=[(n,T)for n,T in base if int(n.split('-')[0])<96]
sf=[(n,T,T.min((0,1)),T.max((0,1)))for n,T in fixed];sc=0;bad=[]
for a in np.arange(-180,180.1,7.5):
 for n,T in new:
  U=T@C.m.rot_x(a).T
  for m,V,ll,hh in sf:
   if np.any(U.min((0,1))>hh)or np.any(ll>U.max((0,1))):continue
   sc+=1
   if h:=G.strict(U,V):bad.append((a,n,m,h['world_mm']))
 print('ROLL_STEP',a,len(bad),flush=True)
print('CAGE_REAR8_FAST_ROLL',len(new),sc,len(bad),bad[:8],flush=True)
