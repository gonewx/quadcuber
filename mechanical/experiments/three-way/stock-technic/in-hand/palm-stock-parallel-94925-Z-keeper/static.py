import functools,runpy,json,math,hashlib,sys,subprocess,pathlib
import numpy as np
p=pathlib.Path(sys.argv[1]);e=pathlib.Path(sys.argv[2]);T='mechanical/experiments/three-way/'
assert hashlib.sha256(e.read_bytes()).hexdigest()=='6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510'
mpd=(p/'mechanical/inputs/baseline-machine-899.mpd').read_bytes()
assert hashlib.sha256(mpd).hexdigest()=='5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56'
tab={}
for s in mpd.decode().replace('\\','/').split('0 FILE ')[1:]:
 n,b=s.split('\n',1);tab[n.lower()]=b
N=runpy.run_path(str(p/(T+'stock-technic/turntable/correction/native_check.py')))
@functools.lru_cache(None)
def raw(k):
 out=[]
 for row in tab[k].splitlines():
  a=row.split()
  if not a: continue
  if a[0]=='1':out.extend(raw(' '.join(a[14:]).lower())@np.array(a[5:14],float).reshape(3,3).T+np.array(a[2:5],float))
  if a[0] in ('3','4'):
   t=np.array(a[2:],float).reshape(-1,3);out.append(t[[0,1,2]])
   if a[0]=='4':out.append(t[[0,2,3]])
 return np.asarray(out).reshape(-1,3,3)
pt=lambda x:np.asarray(x).round(8).tolist()
bb=lambda g:np.array([g.min((0,1)),g.max((0,1))])
E=np.eye(3)
d=json.loads(subprocess.check_output(['node',str(e),str(p),'48']))
q={k['id']:np.array(k['positions']).reshape(-1,3,3) for k in d['inherited']}
cap=sorted(k for k in q if k.startswith('center-cap-'))
assert len(cap)==4 and all(abs(bb(q[k])[1,1]+28)<1.e-6 for k in cap)
leg=raw('32523.dat')[:,:,[2,1,0]]*.4
gpin=raw('6558.dat')@np.array([E[1],-E[0],E[2]])*.4
print('pin local bbox',pt(bb(gpin)),'plate bbox',pt(bb(leg)))
print('raw source main references',[l for l in tab['6558.dat'].splitlines() if l.startswith('1 ')])
print('axis radius outline actual pin from vertices',[(float(y),round(float(np.linalg.norm(gpin.reshape(-1,3)[abs(gpin.reshape(-1,3)[:,1]-y)<1e-8][:,[0,2]],axis=1).max()),6)) for y in np.unique(gpin.reshape(-1,3)[:,1].round(8))])
old_g=('z-guide-1--1','z-guide-1-1')
from itertools import combinations
def cache(S):return {n:(bb(g),g) for n,g in S.items()}
def cross(a,b):
 aa=bb(a);bB=bb(b)
 return N['crossing'](a,b) if np.maximum(aa[0]-bB[1],bB[0]-aa[1]).max()<1e-8 else None
def against(a,obs):
 aa=bb(a)
 return {k:x for k,(bc,h) in obs.items() if np.maximum(aa[0]-bc[1],bc[0]-aa[1]).max()<1e-8 and (x:=N['crossing'](a,h)) is not None}
print('old_overlapping_roots',[pt(bb(q[k])) for k in old_g],cross(q[old_g[0]],q[old_g[1]]))


from native_palm_geometry import Rays
from collections import defaultdict
import zipfile
def ray(g,a,b):return Rays({'target_native':{'mesh':g}}).hit(a,b)
A=np.diag([1.,-1.,-1.])
def cut(g,y,t):
 A=[]
 for i,j in [(0,1),(1,2),(2,0)]:
  a=g[:,i];b=g[:,j];q=np.where((a[:,1]-y)*(b[:,1]-y)<0)[0]
  u=(y-a[q,1])/(b[q,1]-a[q,1])
  A.extend((int(i),x[[0,2]]-t) for i,x in zip(q,a[q]+u[:,None]*(b[q]-a[q])))
 A.sort(key=lambda m:m[0])
 return np.array([v[1] for v in A]).reshape(-1,2,2)
def rt(s,d):
 a=s[:,0];u=s[:,1]-a
 c=lambda x,y:x[...,0]*y[...,1]-x[...,1]*y[...,0]
 k=c(d,u); ok=np.abs(k)>1e-11
 t=np.divide(c(a,u),k,out=np.zeros_like(k),where=ok);l=np.divide(c(a,d),k,out=np.zeros_like(k),where=ok)
 return t[ok&(t>1e-7)&(l>=-1e-9)&(l<=1+1e-9)]
def ry(a):
 a=math.radians(a);return np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])

F=raw('39790.dat')*.4@np.array([-E[2],E[1],E[0]])+[8.,-56.,0.]
B=raw('32316.dat')*.4@A@np.array([-E[2],E[1],E[0]])
BM=raw('32523.dat')*.4@A@np.array([-E[2],E[1],E[0]])
R=raw('32316.dat')*.4@A@np.array([-E[0],E[2],E[1]])
C=raw('6536.dat')*.4@A@np.array([E[2],-E[0],-E[1]])
P=raw('2780.dat')*.4@A@np.array([E[1],-E[0],E[2]])
Q=raw('6558.dat')*.4@A@np.array([E[1],-E[0],E[2]])
Dpad=raw('32523.dat')*.4@A+[32.,-32.,0.]
fp=p/(T+'stock-technic/turntable/correction/dual-APQ-opposed-12.mpd')
assert hashlib.sha256(fp.read_bytes()).hexdigest()=='23461658501f9c891edc58d8441968fe74bbb61b8205489df7af59323457d168'
raw.cache_clear()
tab={}
for s in fp.read_text().replace('\\','/').split('0 FILE ')[1:]:
 n,b=s.split('\n',1);tab[n.lower()]=b
P43=raw('43093.dat')*.4@A
L0={'D_geometry_plate':F,'D_pad':Dpad};G={}
for s in (-1,1):
 Z=8.*s;oldz=str(int(Z));U=E[2]*s
 for i,y in [('upper',-24.),('lower',-56.)]:
  L0[f'{i}_angle6536_{s}']=C+[40.,y,Z]
  G[f'{i}_pin43093_{s}']=P43@np.array([-s*E[2],E[1],s*E[0]])+[40.,y,Z+4*s]
 L0[f'Upright32316_{s}']=R+[40.,-40.,Z+8*s]
 L0[f'D_upper_{s}']=B+[48.,-40.,Z]
 L0[f'D_lower_{s}']=B+[48.,-48.,Z]
 L0[f'M_32523_{s}']=BM+[40.,-16.,Z]
 G[f'D_inner6558_{s}']=Q+[32.,-32.,Z]
 G[f'D_central6558_{s}']=Q+[48.,-48.,Z]
 G[f'D_outer6558_{s}']=Q+[64.,-48.,Z]
 G[f'M_inner2780_{s}']=P+[32.,-12.,Z]
 G[f'M_outer2780_{s}']=P+[48.,-20.,Z]
parts={k:q[k] for k in q if k.startswith(('center-','bottom-shell-','layer-shell-','layer-inner-paddle','layer-ring-base','layer-turntable-ring','x-p-','x-n-','z-p-','z-n-'))}
side=set(k for k in parts if k.startswith(('x-p-','x-n-','z-p-','z-n-')))
layers={k for k in parts if k.startswith(('layer-shell-','layer-inner-paddle','layer-turntable-ring'))}
cap=[k for k in parts if k.startswith('center-cap-')]
assert len(cap)==4 and all(bb(q[k])[1,1]==-28. for k in cap)
def run(g,v,O,d,start_on_target=False):
 grid=np.arange(0,d+.001,.125) if start_on_target else np.arange(d,-.001,-.125)
 return next(([float(t),W] for t in grid if (W:=against(g+t*v,O))),None)

# Single staged variant. The only added roots are the exact single D frame.
oldN={**parts,**L0,**G}
B15=raw if False else None
# Return to frozen long-beam stock source (the live table currently contains 43093 library).
raw.cache_clear();tab={}
for sec in mpd.decode().replace('\\','/').split('0 FILE ')[1:]:
 sn,sb=sec.split('\n',1);tab[sn.lower()]=sb
baseBeam=raw('32278.dat')*.4@A@np.array([-E[2],E[1],E[0]])


# G2 only: original parked cups + new single D plate, NOT the fixed-U twin low seats or clamps.
Koriginal={k:t for k,t in parts.items()}
M7=raw('32524.dat')*.4@A@np.array([-E[2],E[1],E[0]])
Mt={}
Pin={}
SZ={}
for side in(-1,1):
 zones=(8.*side,24.*side);endx=-48. if side<0 else 64.
 SZ[f'crossed_root32523_{side}']=raw('32523.dat')*.4@A+[endx,-48.,16.*side]
 for z in zones:
  k=f'{side}/{z}'
  Mt[f'toe32316_{k}']=B+[32.*side,-32.,z]
  Mt[f'mid_{k}']=(B+[-32.,-40.,z]) if side<0 else (M7+[40.,-40.,z])
  for x0 in(32.,40.):Pin[f'toe_pin_{k}/{x0}']=P+[side*x0,-36.,z]
  Pin[f'base6558_{k}']=Q+[endx,-48.,z]
allp={'D_geometry_plate':F,**SZ,**Mt,**Pin}
Tip=baseBeam+[8.,-128.,-48.]
Guide=baseBeam+[8.,-128.,48.]
P15=raw('15100.dat')*.4@A
P9=raw('40490.dat')*.4@A
B7=raw('32278.dat')*.4@A
low={'tip_X_seat':Tip,'second_X_low_guide':Guide}
mount={};fasteners={};geometry_specs=[]
for sx,x in [(-1,-48.),(1,64.)]:
 bar=B7+[x,-136.,0.];low[f'folded_low_Zfoot_{sx}']=bar
 for z in (-48.,48.):
  c=np.array([x,-132.,z]);fasteners[f'footP2780_{sx}_{z}']=P+c
  host=Tip if z<0 else Guide
  print('ground paired real Y mouths',sx,z,ray(host,c-8.1*E[1],c+8.1*E[1]),ray(bar,c-8.1*E[1],c+8.1*E[1]),ray(host,c-8.1*E[1]+3.4*E[0],c+8.1*E[1]+3.4*E[0]),ray(bar,c-8.1*E[1]+3.4*E[0],c+8.1*E[1]+3.4*E[0]))
 for sz in (-1,1):
  z=40.*sz;label=f'{sx}/{sz}'
  normal=E[0] if sx!=sz else E[2]
  # Z-axis links go inward in Z; X-axis links go outward in X.
  travel=sx*E[0] if sx!=sz else -sz*E[2]
  ctr=np.array([x,-96.,z]);location=ctr+8*travel
  B0=P9@np.array([E[2],E[0],E[1]]) if sx!=sz else P9@np.array([-E[0],E[2],E[1]])
  mount[f'long_40490_{label}']=B0+location
  geometry_specs.append((x,z,normal))
  for u,y,C0,host in [(1,-64.,F,F),(-1,-128.,bar,bar)]:
   k=f'{u}/15100/{label}'
   c=np.array([x,y,z]);m=P15@np.array([u*E[1],normal,np.cross(u*E[1],normal)])+c
   mount[k]=m
   supportFace=c+4*u*E[1]
   frame=ray(host,supportFace-8.1*E[1],supportFace+8.1*E[1])
   off=ray(host,supportFace-8.1*E[1]+3.4*E[0],supportFace+8.1*E[1]+3.4*E[0])
   ob=c+8*travel
   print('real round right-angle port',k,'host Y',frame,off,'15100 round',ray(m,c-4.1*normal,c+4.1*normal),'post true bore',ray(mount[f'long_40490_{label}'],ob-4.1*normal,ob+4.1*normal))
   mid=c+4*travel
   fasteners[f'crossP2780_{u}_{label}']=raw('2780.dat')*.4@A@np.array([normal,E[1],np.cross(normal,E[1])])+mid
cape={**low,**mount,**fasteners}

# Independent G2 moving cassette: original caps/3708/32123 do not move in the
# assembly baseline. A named redesign relocates only bare 64179 from -116 to -112.
# Extreme -24 travel is a distinct read-only clearance probe.
ids0={k:t for k,t in q.items() if k.startswith('center-')}
upper0=ids0['center-crossmember']
upper=upper0+4*E[1]
bottom=upper0-20*E[1]
tray={'relocated_original_64179':upper,'additional_lower_64179':bottom}
Dirs={'x-':-E[0],'x+':E[0],'z-':-E[2],'z+':E[2]}
X=raw('32316.dat')*.4@A@np.array([E[2],E[0],E[1]])
Z=raw('32316.dat')*.4@A@np.array([-E[0],E[2],E[1]])
longX=raw('32524.dat')*.4@A@np.array([-E[2],E[1],E[0]])
pins={}
relations={}
nlines={}
for label,u in Dirs.items():
 radius=20. if label.startswith('x') else 28.
 g=X if label.startswith('x') else Z
 stand=f'vertical_32316_{label}'
 tray[stand]=g+(radius+4)*u-120*E[1]
 for i,y,host,hostid in [('top',-112.,upper,'relocated_original_64179'),('base',-136.,bottom,'additional_lower_64179')]:
  k=f'X_or_Z_2780_{i}_{label}';c=radius*u+y*E[1]
  P0=raw('2780.dat')*.4@A@np.array([u,E[1],np.cross(u,E[1])])
  pins[k]=P0+c
  nlines[k]=u
  relations[k]=(hostid,stand)
  oldpath=ray(tray[stand],c-8.2*u,c+8.2*u)
  truehost=ray(host,c-8.2*u,c+8.2*u)
  hostoff=ray(host,c-8.2*u+3.4*E[1],c+8.2*u+3.4*E[1])
  standoff=ray(tray[stand],c-8.2*u+3.4*E[1],c+8.2*u+3.4*E[1])
  print('true side horizontal bores',label,i,oldpath,truehost,hostoff,standoff)
  if i=='top':
   print('old -116 undeclared axis comparison (not modified)',label,ray(tray[stand],c-4*E[1]-8.2*u,c-4*E[1]+8.2*u))
for s in(-1,1):
 z=8.*s;k0=f'seat_real_32524_{s}'
 tray[k0]=longX+[0.,-128.,z]
 for x in(-16.,16.):
  k=f'Y_seat_keeper_{s}_{x}';u=E[1];c=np.array([x,-132.,z])
  pins[k]=P+c
  nlines[k]=u
  relations[k]=('additional_lower_64179',k0)
  print('true low seat bridge Y bores',s,x,ray(bottom,c-8.2*u,c+8.2*u),ray(tray[k0],c-8.2*u,c+8.2*u),ray(bottom,c-8.2*u+3.4*E[2],c+8.2*u+3.4*E[2]),
       ray(tray[k0],c-8.2*u+3.4*E[2],c+8.2*u+3.4*E[2]))

A8=p/(T+'stock-technic/four-arm/axial/narrow-root/four-stators-horizontal-both.mpd')
assert hashlib.sha256(A8.read_bytes()).hexdigest()=='6e1ecf56589b9263e2a631f41d43210eb1933497dd690cfb06f437af9e49ce2f'
small=raw('43857.dat')*.4@A@np.array([-E[2],E[1],E[0]])
cache0=tab;tab={};raw.cache_clear()
for s in A8.read_text().replace('\\','/').split('0 FILE ')[1:]:
 n,body=s.split('\n',1);tab[n.lower()]=body
Q0=raw('55013.dat')*.4@A
Q1=Q0@np.array([-E[1],E[0],E[2]])
tmp=Q1[np.min(Q0[:,:,0],axis=1)>=31.19999]

# One OEM separate short-head architecture. Retained old crowns keep original world Y and XZ.
# New half-grid closure ring is explicitly a candidate at x+4,z+4, not the signed-off G2 moving cage.
U0=upper+4*(E[0]+E[2])
J={'halfgrid_64179_4_-112_4':U0}
m4=longX
Z7=None
raw.cache_clear(); tab=cache0
Z7=raw('32524.dat')*.4@A
Q6=raw('6558.dat')*.4@A@np.array([E[1],-E[0],E[2]])
Q2=raw('2780.dat')*.4@A@np.array([E[1],-E[0],E[2]])
parents={}
Gnew={}; Gcap={};RP={}
for s in(-1,1):
 z=4.*s
 Gcap[f'crown_seat_32523_{s}']=BM+[-z,-32.,z]
 for y,name in [(-88.,'hold_up'),(-96.,'hold_down')]:
  Gnew[f'{name}_32524_{s}']=(raw('40490.dat')*.4@A@np.array([-E[2],E[1],E[0]])+[-4.,y,z] if s==1 and name=='hold_up' else m4+[4.,y,z])
for x in(-12.,20.):
 name=f'cross_oem_32524_{x}'
 Gnew[name]=Z7+[x,-104.,4.]
 for s in(-1,1):
  z=4.*s
  key=f'through6558_{x}_{z}'
  RP[key]=Q6+[x,-96.,z]
  parents[key]=(name,f'hold_up_32524_{s}',f'hold_down_32524_{s}')
 for z in(-20.,28.):
  k=f'root2780_{x}_{z}'
  RP[k]=Q2+[x,-108.,z]
  parents[k]=(name,'halfgrid_64179_4_-112_4')
newase={}
oldcrown={}
for x in(-4,4):
 for z in(-4,4):
  newase[f'sh55013_{x}_{z}']=Q1+[float(x),-60.,float(z)]
  k=f'center-cap-{x}-{z}'
  # This alternative has no loose original 3713 crowns.
O={**{k:g for k,g in q.items() if not k.startswith('center-')},**allp,**cape}
for k,g in {**J,**Gnew,**Gcap,**RP,**newase}.items():
 own=set(parents.get(k,()))
 obs={n:v for n,v in {**J,**Gnew,**Gcap,**RP}.items() if n!=k and n not in own and k not in parents.get(n,())}
 L0=against(g,cache(O))
 L1=against(g,cache(obs))
 print('q48 original G2 with new fixed-in-cassette item',k,pt(bb(g)),'existing accidental',L0,'candidate accidental',L1)
# Could move the relevant OEM parts along Y from open underside without the square rods getting demoted to pins.
for key,pin in sorted(RP.items()):
 p0=pins if False else None
 print('real pin channels of new cassette',key,[
  [m,ray(({**J,**Gnew})[m],bb(pin).mean(0)-16*E[1],bb(pin).mean(0)+16*E[1]),
     ray(({**J,**Gnew})[m],bb(pin).mean(0)-16*E[1]+3.45*E[0],bb(pin).mean(0)+16*E[1]+3.45*E[0])]
  for m in parents[key]])
print('Local empty candidate only. No upper-to-base linkage nor operational check. Keep original signed-off G2 geometry as separate baseline.')
for x in(-4.,4.):
 for z in(-4.,4.):
  H=tmp+[x,-60.,z];Ax0=Q1+[x,-60.,z];s=int(np.sign(z))
  lo=Gnew[f'hold_down_32524_{s}']; hi=Gnew[f'hold_up_32524_{s}']
  actual=[]
  for d,b in [(-1.,lo),(1.,hi)]:
   first=next(([float(a),w] for a in np.arange(0,1.5001,.025) if (w:=cross(H+d*a*E[1],b))),None)
   actual.append(first)
  cold=next(([float(a),w] for a in np.arange(65.,-0.0001,-.125) if (w:=cross(Ax0,hi+a*E[1]))),None)
  print('bounded preassembly stop travel probe and headless-top axial sleeve path',x,z,'down then up',actual,'upper sleeve insertion over bare axle only',cold)
# Minimum aperture tops: every upper stop has three simultaneous pieces, but crown shoes still have no independent fixed root in this coupon.
for x in(-12.,20.):
 for z in(-4.,4.):
  p=RP[f'through6558_{x}_{z}']; s=int(np.sign(z))
  for d,b,n in [(-1.,Gnew[f'cross_oem_32524_{x}'],'lowest crossbar'),(1.,Gnew[f'hold_up_32524_{s}'],'highest round plate')]:
   P0=p[np.min(d*(p[:,:,1]+96.),axis=1)>11.1999]
   print('real snap facing out',x,z,n, bool(len(P0)),cross(P0,b),cross(P0-d*.025*E[1],b),cross(P0+d*.025*E[1],b))

RUN={};rel={}
Q15=raw('15100.dat')*.4@A
QPin=raw('2780.dat')*.4@A
JV=raw('32524.dat')*.4@A@np.array([E[2],E[0],E[1]])
for s in(-1,1):
 x=12.*s;z=-4.*s
 name=f'carrier_return_32316_{s}'
 RUN[name]=JV+[x+8.*s,-56.,z]
 for y,sg,tag0,host in[(-40.,1.,'upper','crown_seat_32523_'+str(-s)),(-80.,-1.,'lower',f'hold_up_32524_{-s}')]:
  a=sg*E[1];x2=x if (s>0 or sg>0) else -28.; n=(1. if (s<0 and sg<0) else s)*E[0]
  k=f'carrier_right_angle_{s}_{tag0}'
  RUN[k]=Q15@np.array([a,n,np.cross(a,n)]) +[x2,y,z]
  rel[k]=(host,)
  pin=f'carrier_X2780_{s}_{tag0}'
  RUN[pin]=QPin@np.array([n,E[1],np.cross(n,E[1])])+np.array([x2,y,z])+4.*n
  rel[pin]=(name,k)
  c=np.array([x2,y,z])+4*a
  active=({**Gcap,**Gnew})[host]
  L0=RUN[k];body=RUN[name]
  print('exact proposed crown-to-cassette open pin lines',s,y,
    ray(active,c-8.1*a,c+8.1*a),ray(active,c-8.1*a+3.4*n,c+8.1*a+3.4*n),
    ray(L0,[x2-4.1,y,z],[x2+4.1,y,z]),ray(body,[x+8.*s-4.1,y,z],[x+8.*s+4.1,y,z]))
# Neutral valid old contacts are included unchanged; only explicit new nominal mating pairs excluded.
for n,g in RUN.items():
 excl=set(rel.get(n,()))
 env={k:v for k,v in {**O,**J,**Gnew,**Gcap,**RP,**newase,**oldcrown,**RUN}.items() if k!=n and k not in excl and n not in rel.get(k,())}
 print('isolated crown tie no hidden overlaps false?',n,against(g,cache(env)))


B=pathlib.Path(sys.argv[1])
rd=B/(T+'stock-technic/four-arm/wing-r8/narrow-contact/R8-stock-narrow-pad-B-s16-closed.mpd')
D0=rd.read_bytes()
td={a.split('\n',1)[0].lower():a.split('\n',1)[1] for a in D0.decode().replace(chr(92),'/').split('0 FILE ')[1:]}
print('official 6632 BFC replay container',str(rd.relative_to(B)),hashlib.sha256(D0).hexdigest(),
 hashlib.sha256(td['6632.dat'].encode()).hexdigest(),flush=True)
oldtab=tab;tab={**oldtab,**td};raw.cache_clear()
RK=raw('6632.dat')*.4@A@np.array([E[1],E[2],E[0]])
tab=oldtab;raw.cache_clear()
S=lambda i,j:np.array([i,j,np.cross(i,j)])
F={}
P0={}
F['rigid_outer_static_64179']=raw('64179.dat')*.4@A@np.array([E[1],-E[0],E[2]])+[56.,-144.,0.]
h0=low['folded_low_Zfoot_1']
for z in(-24.,24.):
 c=np.array([64.,-128.,z])
 n=f'top_15100_fixed_{z}';F[n]=Q15@S(-E[1],-E[0])+c;P0[n]=('folded_low_Zfoot_1',)
 r=f'top_X2780_tie_{z}';F[r]=QPin@S(-E[0],E[1])+c-4.*E[0];P0[r]=(n,'rigid_outer_static_64179')
 print('true stationary dual Y/X footholes distinct from other G2 fasteners',z,
   ray(h0,c-12.1*E[1],c+4.1*E[1]),ray(h0,c-12.1*E[1]+3.4*E[0],c+4.1*E[1]+3.4*E[0]),
   ray(F['rigid_outer_static_64179'],c-12.1*E[0],c-3.9*E[0]),
   ray(F['rigid_outer_static_64179'],c-12.1*E[0]+3.4*E[2],c-3.9*E[0]+3.4*E[2]),flush=True)
for z in(-8.,8.):
 c=np.array([48.,-128.,z])
 n=f'upper_output_dual_Z_bearing_15100_{z}';F[n]=Q15@S(E[0],E[2])+c;P0[n]=('rigid_outer_static_64179',)
 print('true independently supported Z bore, new frame through pin real X',z,
   ray(F[n],c-4.1*E[2],c+4.1*E[2]),ray(F[n],c-4.1*E[2]+3.4*E[1],c+4.1*E[2]+3.4*E[1]),
   ray(F['rigid_outer_static_64179'],c-4.1*E[0],c+12.1*E[0]),
   ray(F['rigid_outer_static_64179'],c-4.1*E[0]+3.4*E[2],c+12.1*E[0]+3.4*E[2]),flush=True)
dock={'new_drive_receiver_32524':longX+[4.,-120.,12.]}
for x in(-12.,20.):dock[f'new_drive_receiver_2780_{x}']=Q2+[x,-116.,12.]
C34={**J,**Gnew,**Gcap,**RP,**newase,**RUN,**dock};assert len(C34)==34
for n,g in F.items():
 X0={k:v for k,v in {**O,**C34,**F}.items() if k!=n and k not in P0.get(n,()) and n not in P0.get(k,())}
 print('neutral actual top-hung fixed supports',n,pt(bb(g)),against(g,cache(X0)),flush=True)
axnative=lambda n:raw(n)*.4@A@np.array([E[2],E[1],-E[0]])
P=np.array([48.,-128.,0.]);ax=axnative('3706.dat');ax=ax-bb(ax).mean(0)+P
OUT= axnative('4519.dat');OUT=OUT-bb(OUT).mean(0)+P-16.*E[0]
print('gearless keyed rotation interface raw inverse at 0/-8/-16',pt(bb(RK)),pt(bb(ax)),pt(bb(OUT)),flush=True)
E0={'keyed_single_branch_6632':RK+P,'shared-nothing-output_4519':OUT,'remote_fixed_3706':ax}
ZP=list(k for k in F if k.startswith('upper_output_dual_'))
mounted=cache({**O,**F})
def Rz(a):
 t=math.radians(a);return np.array([[math.cos(t),-math.sin(t),0],[math.sin(t),math.cos(t),0],[0,0,1.]])
ad=math.degrees(math.asin(12./16.))
angles=np.r_[-ad,np.arange(-48.5,48.51,.25),ad]
for a in(-.125,0.,.125):
 h=RK@Rz(a).T+P
 print('idle shaft locked clock rocked OEM 6632 alone',a,cross(h,ax),flush=True)

# The retained previous top-hung fixture is a separate existing obstruction, not used to transmit.
BASE={**O,**C34,**F}
NN={}; PP={}
RF=raw('64179.dat')*.4@A@np.array([E[1],-E[0],E[2]])
NN['new-outward-upper-64179']=RF+[72.,-72.,8.]
NN['new-outward-lower-64179']=RF+[72.,-144.,8.]
for zz in(-16.,32.):
 n=f'new-upper-flange-X2780-{zz}';NN[n]=QPin+ [68.,-56.,zz];PP[n]=('D_geometry_plate','new-outward-upper-64179')
 zl=0. if zz==32. else zz
 m=f'new-lower-Y15100-{zl}';NN[m]=Q15@S(-E[1],E[0])+[64.,-128.,zl];PP[m]=('folded_low_Zfoot_1',)
 m1=f'new-lower-flange-X2780-{zl}';NN[m1]=QPin+[68.,-128.,zl];PP[m1]=(m,'new-outward-lower-64179')
for y,z,d,n in [(-56.,16.,E[1],'outward_upper_Y_bearing'),(-128.,16.,E[1],'outward_lower_Y_bearing'),
                 (-88.,-16.,E[2],'outward_innerZ_bearing0'),(-88.,0.,E[2],'outward_innerZ_bearing1')]:
 C=np.array([80.,y,z]); NN[n]=Q15@S(-E[0],d)+C
 f='new-outward-lower-64179' if y==-128. else 'new-outward-upper-64179'
 PP[n]=(f,)
 H=NN[f]
 a=C-8*E[0]
 rim=3.4*(E[2] if d[1] else E[1])
 print('outside orthogonal individual bore + actual host normal-X mount',n,pt(C),
   ray(NN[n],C-4.1*d,C+4.1*d),ray(NN[n],C-4.1*d+rim,C+4.1*d+rim),
   ray(H,a-4.1*E[0],a+4.1*E[0]),ray(H,a-4.1*E[0]+3.4*E[1],a+4.1*E[0]+3.4*E[1]),flush=True)
for n,g in NN.items():
 o={k:h for k,h in {**BASE,**NN}.items() if k!=n and k not in PP.get(n,()) and n not in PP.get(k,())}
 w=against(g,cache(o))
 print('complete external frame nominal unaffected source parts',n,pt(bb(g)),w,flush=True)
for z in(-16.,32.):
 c=np.array([64.,-56.,z]);D=allp['D_geometry_plate']
 print('upper rigid new outer frame mounts actually reach two existing X holes',z,
       ray(D,c-4.1*E[0],c+4.1*E[0]),
       ray(D,c-4.1*E[0]+3.4*E[2],c+4.1*E[0]+3.4*E[2]),flush=True)

# Replace the rejected x80 output-bearing subassembly with a new one, only in this CAD variant.
# Keep both upper and both lower fixed anchors; no run on an original machine.
NN={n:g for n,g in NN.items() if not n.startswith('outward_')}
PP={n:v for n,v in PP.items() if n in NN}
NN['outer-opposed-64179']=RF+[104.,-72.,8.]
for y,z in [(-56.,0.),(-56.,16.),(-88.,-16.),(-88.,32.)]:
 h=1. if y==-56. else -1.
 group=f'{int(y)}_{int(z)}'
 k0=f'opposed_32523_bridge_{group}'
 NN[k0]=BM+[88.,y+8.*h,z]
 for sx in(-1,1):
  x=88.+8.*sx
  k=f'opposed_15100_{group}_{sx}'
  NN[k]=Q15@S(sx*E[0],E[1])+[x,y,z]
  PP[k]=('new-outward-upper-64179' if sx<0 else 'outer-opposed-64179',)
  a=f'opposed_Y2780_{group}_{sx}'
  NN[a]=Q2+[x,y+4.*h,z]
  PP[a]=(k,k0)
for n,g in NN.items():
 if n not in BASE:
  o={k:h for k,h in {**BASE,**NN}.items() if k!=n and k not in PP.get(n,()) and n not in PP.get(k,())}
  v=against(g,cache(o))
  print('true stock parallel support frame final nonmating',n,v,flush=True)
# Actual two shafts: check cuts at old and outboard facing positions. A rocking motion is not inferred solely from nominal holes.
shafts={}
for z in(0.,16.):
 for x,fr in [(72.,NN['new-outward-upper-64179']),(104.,NN['outer-opposed-64179'])]:
  c=np.array([x,-88.,z])
  rr=ray(fr,c-4.1*E[0],c+4.1*E[0]);wall=ray(fr,c-4.1*E[0]+3.4*E[1],c+4.1*E[0]+3.4*E[1])
  print('four true paired stock X shaft apertures',x,z,rr,wall,flush=True)
 A0=raw('3706.dat')*.4@A
 shafts[z]=A0-bb(A0).mean(0)+[88.,-88.,z]
obs=cache({**BASE,**NN})
bores=('new-outward-upper-64179','outer-opposed-64179')
for z,g in shafts.items():
 for a in(-12.125,0.,12.125):
  vv=g+a*E[0]
  h={n:x for n,x in obs.items() if n not in bores}
  w=against(vv,h)
  print('plain axial shaft leaves support vs true frame, only intended X bores omitted',z,a,pt(bb(vv)),w,flush=True)
from zipfile import ZipFile
pgear=B/(T+'stock-technic/four-arm/axial/ldraw/94925.zip')
print('exact OEM asset',str(pgear.relative_to(B)),hashlib.sha256(pgear.read_bytes()).hexdigest(),flush=True)
with ZipFile(pgear) as zp:
 btb={n.split('/',1)[-1].lower():zp.read(n).decode('utf-8-sig').replace(chr(92),'/') for n in zp.namelist() if n.endswith('.dat')}
oldt=tab;tab=btb;raw.cache_clear()
G16=raw('94925.dat')*.4@A
tab=oldt;raw.cache_clear()
def rz(a):
 a=math.radians(a);return np.array([[math.cos(a),-math.sin(a),0.],[math.sin(a),math.cos(a),0.],[0.,0.,1.]])
M0=np.array([E[1],E[2],E[0]])
gA=np.array([88.,-88.,0.]);gB=np.array([88.,-88.,16.])
boundR=np.linalg.norm(G16[:,:,:2],axis=2).max()
def GA(a):return G16@rz(a).T@M0+gA
def GB(a):return G16@rz(a).T@M0+gB
gobs=cache({**BASE,**NN})
g1={}
for z,c in [(0.,gA),(16.,gB)]:
 lo=c-[4.1,boundR,boundR];up=c+[4.1,boundR,boundR]
 g1[z]={k:h for k,h in gobs.items() if np.maximum(lo-h[0][1],h[0][0]-up).max()<1.e-9}



# True horizontal service: one 14720 H outboard frame per gear, facing original bridges.
# Keep all old mounting pieces; neither top nor bottom bridge nor foot is removed.
MQ=np.array([E[0],E[2],-E[1]])
Hraw=raw('14720.dat')*.4@A@MQ
C2=raw('43857.dat')*.4@A@MQ
C5=raw('32316.dat')*.4@A@MQ
P15=raw('15100.dat')*.4@A@np.array([-E[1],E[2],-E[0]])
LP=raw('6558.dat')*.4@A@np.array([E[2],-E[0],-E[1]])
FD={};MATE={}
refs={**BASE,**NN,'gear0':GA(0.),'gear16':GB(0.),'shaft0':shafts[0.],'shaft16':shafts[16.]}
for z,sg in ((0.,-1),(16.,1)):
 zs=z+16.*sg;zh=z+24.*sg;zc=z+8.*sg
 h=f'H14720/gear{z}';FD[h]=Hraw+[88.,-88.,zh]
 a=f'new15100/shared-original-lower-bridge-middle/gear{z}'
 FD[a]=P15+[88.,-88.,zs]
 p=f'central2780/H-side/gear{z}'
 q0=raw('2780.dat')*.4@A@np.array([E[2],-E[0],-E[1]])
 FD[p]=q0+[88.,-88.,(zs+zh)/2.]
 MATE[a]=(f'opposed_32523_bridge_-88_{int(zs)}',)
 MATE[p]=(a,h)
 # First check why the proposed short 43857 cap cannot be pinned to the H using the prescribed pair.
 for x in (80.,96.):
  o=f'long-spanning-32316/{x}/{z}'
  FD[o]=C5+[x,-88.,zc]
  for y in (-104.,-96.,-88.,-80.,-72.):
   Q=np.array([x,y,zh])
   rr=ray(FD[h],Q-4.1*E[2],Q+4.1*E[2]);edges=[ray(FD[h],Q+n+4.1*E[2],Q+n-4.1*E[2])
     for n in (3.4*E[0],-3.4*E[0],3.4*E[1],-3.4*E[1])]
   print('sidecar H exact true horizontal drill gated',x,y,z,rr,edges,flush=True)
  for y in (-104.,-72.):
   pp=f'through-long-6558/{x}/{y}/{z}'
   FD[pp]=LP+[x,y,zs]
   MATE[pp]=(o,h)


# One OEM cross-shield between separate already-fixed x72 and x104 64179 roots.
# Original 3706 and existing stop cassette remain real; no axis retaining barrel is invented.
RSH=raw('14720.dat')*.4@A@np.array([E[1],E[2],E[0]])
RP=raw('6558.dat')*.4@A@np.array([E[2],-E[0],-E[1]])
AUG={};TIE={}
boxes=['new-outward-upper-64179','outer-opposed-64179']
for z,sg in ((0.,-1),(16.,1)):
 b=f'outer_cross_shield14720/{z}'
 AUG[b]=RSH+[88.,-72.,z+32.*sg]
 for x,old in zip((72.,104.),boxes):
  p=f'outer_6558/{x}/{z}'
  AUG[p]=RP+[x,-72.,z+24.*sg]
  TIE[p]=(old,b)
  c=np.array([x,-72.,z+16.*sg])
  o=NN[old]
  target=(ray(o,c-4.1*E[2],c+4.1*E[2]),
   [ray(o,c-4.1*E[2]+3.4*d,c+4.1*E[2]+3.4*d)for d in (E[0],-E[0],E[1],-E[1])])
  print('Z-catcher true previous independent fixed root',z,old,pt(c),target,flush=True)
fixed={**refs,**FD}
for k,m in AUG.items():
 test=cache({n:g for n,g in {**fixed,**AUG}.items() if n!=k and n not in TIE.get(k,()) and k not in TIE.get(n,())})
 w=against(m,test)
 print('Z-catcher full candidate nominal nonmate',k,pt(bb(m)),w,flush=True)
for z,sg in ((0.,-1),(16.,1)):
 b=f'outer_cross_shield14720/{z}'
 others={n:m for n,m in AUG.items() if n!=b and b not in TIE.get(n,())}
 v0=run(AUG[b],sg*E[2],cache({**fixed,**others}),24.)
 print('Z-catcher gross outer frame real approach and reverse same path rest retained',z,v0,flush=True)
 for x in (72.,104.):
  p=f'outer_6558/{x}/{z}'
  e={n:m for n,m in {**fixed,**AUG}.items() if n!=p and n not in TIE[p]}
  print('Z-catcher individual horizontal long pin nonmate approach',p,run(AUG[p],sg*E[2],cache(e),20.),flush=True)
 members={n:g for n,g in FD.items() if n==f'H14720/gear{z}' or (n.endswith(f'/{z}') and n.startswith(('long-spanning','through-long')))}
 hold={f'inner_ref_{z}':FD[f'new15100/shared-original-lower-bridge-middle/gear{z}'],
       f'independent_shield_{z}':AUG[b]}
 st={k:t for k,t in {**refs,**AUG,**hold}.items()if not k.startswith(('gear','shaft'))}
 for s in (-1.,1.):
  obs=cache(st)
  for mm in (0.,.025,.125,.375,.4,.425,.5,.8,1.,2.):
   h={n:w for n,nat in members.items() if (w:=against(nat+s*mm*E[2],obs))}
   core={n:w for n,nat in members.items() if (w:=against(nat+s*mm*E[2],cache(hold)))}
   print('Z-catcher actual signed translation with no mate friction',z,s,mm,h,core,flush=True)
