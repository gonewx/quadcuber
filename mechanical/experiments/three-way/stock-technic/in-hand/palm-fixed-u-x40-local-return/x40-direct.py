import functools,runpy,json,hashlib,sys,subprocess,pathlib
import numpy as np
p=pathlib.Path(sys.argv[1]); e=pathlib.Path(sys.argv[2]); T='mechanical/experiments/three-way/'
assert hashlib.sha256(e.read_bytes()).hexdigest()=='6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510'
mpd=(p/'mechanical/inputs/baseline-machine-899.mpd').read_bytes()
assert hashlib.sha256(mpd).hexdigest()=='5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56'
def parse(s):
    return {n.lower():b for n,b in (x.split('\n',1) for x in s.decode().replace('\\','/').split('0 FILE ')[1:])}
tab=parse(mpd)
N=runpy.run_path(str(p/(T+'stock-technic/turntable/correction/native_check.py')))
@functools.lru_cache(None)
def raw(k):
    out=[]
    for row in tab[k].splitlines():
        a=row.split()
        if not a: continue
        if a[0]=='1':
            out.extend(raw(' '.join(a[14:]).lower())@np.array(a[5:14],float).reshape(3,3).T+np.array(a[2:5],float))
        if a[0] in ('3','4'):
            t=np.array(a[2:],float).reshape(-1,3);out.append(t[[0,1,2]])
            if a[0]=='4':out.append(t[[0,2,3]])
    return np.asarray(out).reshape(-1,3,3)
def bb(g):return np.array([g.min((0,1)),g.max((0,1))])
E=np.eye(3)
d=json.loads(subprocess.check_output(['node',str(e),str(p),'48']))
q={k['id']:np.array(k['positions']).reshape(-1,3,3) for k in d['inherited']}
cap=sorted(k for k in q if k.startswith('center-cap-'))
assert len(cap)==4 and all(abs(bb(q[k])[1,1]+28)<1.e-6 for k in cap)
def cache(S):return {n:(bb(g),g) for n,g in S.items()}
def cross(a,b):
    aa=bb(a);ab=bb(b)
    return N['crossing'](a,b) if np.maximum(aa[0]-ab[1],ab[0]-aa[1]).max()<1e-8 else None
def against(a,obs):
    aa=bb(a)
    return {k:x for k,(bc,h) in obs.items() if np.maximum(aa[0]-bc[1],bc[0]-aa[1]).max()<1e-8 and (x:=N['crossing'](a,h)) is not None}
A=np.diag([1.,-1.,-1.]);sides=(-1,1)
def geom(name,mat):return raw(name+'.dat')*.4@A@np.array(mat)
F=raw('39790.dat')*.4@np.array([-E[2],E[1],E[0]])+[8.,-56.,0.]
B=geom('32316',[-E[2],E[1],E[0]])
BM=geom('32523',[-E[2],E[1],E[0]])
B15=geom('32278',[-E[2],E[1],E[0]])
R=geom('32316',[-E[0],E[2],E[1]])
C=geom('6536',[E[2],-E[0],-E[1]])
P=geom('2780',[E[1],-E[0],E[2]])
Q=geom('6558',[E[1],-E[0],E[2]])
Dpad=raw('32523.dat')*.4@A+[32.,-32.,0.]
f=p/(T+'stock-technic/turntable/correction/dual-APQ-opposed-12.mpd')
assert hashlib.sha256(f.read_bytes()).hexdigest()=='23461658501f9c891edc58d8441968fe74bbb61b8205489df7af59323457d168'
save=tab;tab={};raw.cache_clear()
for block in f.read_text().replace(chr(92),'/').split('0 FILE ')[1:]:
 n,x=block.split(chr(10),1);tab[n.lower()]=x
H=raw('43093.dat')*.4@A
raw.cache_clear();tab=save
lower={'D_ground_frame':F,'D_pad':Dpad};pin={};cap_parts={}
for s in sides:
 z=8.*s
 for i,y in [('upper',-24.),('lower',-56.)]:
  lower[f'{i}_angle6536_{s}']=C+[40.,y,z]
  pin[f'{i}_pin43093_{s}']=H@np.array([-s*E[2],E[1],s*E[0]])+[40.,y,12.*s]
 lower[f'Upright32316_{s}']=R+[40.,-40.,16.*s]
 lower[f'D_upper_{s}']=B+[48.,-40.,z];lower[f'D_lower_{s}']=B+[48.,-48.,z]
 lower[f'M_32523_{s}']=BM+[40.,-16.,z]
 pin[f'D_inner6558_{s}']=Q+[32.,-32.,z];pin[f'D_central6558_{s}']=Q+[48.,-48.,z];pin[f'D_outer6558_{s}']=Q+[64.,-48.,z]
 pin[f'M_inner2780_{s}']=P+[32.,-12.,z];pin[f'M_outer2780_{s}']=P+[48.,-20.,z]
 cap_parts[s]={'beam':B15+[8.,-64.,s*24.],'stop':H@np.array([E[1],-E[0],E[2]])+[40.,-60.,s*24.],**{f'root{x}':P+[x,-60.,s*24.] for x in(-48.,64.)}}
Parts={k:t for k,t in q.items() if k.startswith(('center-','bottom-shell-','layer-shell-','layer-inner-paddle','layer-ring-base','layer-turntable-ring','x-p-','x-n-','z-p-','z-n-'))}
Caps=[k for k in Parts if k.startswith('center-cap-')];assert len(Caps)==4 and all(abs(bb(Parts[k])[1,1]+28.)<1e-8 for k in Caps)
roll={k:t for k,t in Parts.items() if k.startswith(('layer-shell-','layer-inner-paddle','layer-turntable-ring'))}
new={**lower,**pin};added={f'keeper{s}_{k}':g for s,a in cap_parts.items() for k,g in a.items()}
print('new_U_full_spin_vertical_separation',min(bb(g)[0,1] for g in roll.values())-max(bb(g)[1,1] for g in {**new,**added}.values()))
side={k:t for k,t in Parts.items() if k.startswith(('x-p-','x-n-','z-p-','z-n-'))}
def boxgap(a,b):
 A0,A1=bb(a);B0,B1=bb(b);return float(np.maximum(B0-A1,A0-B1).max())
print('new_vs_q48_side_min_AABB',min((boxgap(g,t),n,k) for n,g in {**new,**added}.items() for k,t in side.items()))
def scan(g,v,O,d,reverse=False):
 ss=np.arange(0,d+.001,.125) if reverse else np.arange(d,-.001,-.125)
 return next(([float(t),w] for t in ss if (w:=against(g+t*v,O))),None)
st=[]
def put(k,v,exp=(),d=24.,extra=()):st.append((k,np.array(v),set(exp),d,tuple(extra)))
put('D_ground_frame',[0,-1,0])
for s in sides:
 put(f'lower_angle6536_{s}',[0,-1,0],d=16.)
 put(f'upper_angle6536_{s}',[1,0,0],d=16.)
for s in sides:put(f'M_32523_{s}',[1,0,0])
for s in sides:
 put(f'M_inner2780_{s}',[0,1,0],(f'M_32523_{s}','bottom-shell-rim1-h-1'),20.)
 put(f'M_outer2780_{s}',[0,-1,0],(f'M_32523_{s}',f'upper_angle6536_{s}'))
for s in sides:put(f'D_upper_{s}',[1,0,0])
put('D_pad',[-1,0,0],d=16.)
for s in sides:put(f'D_inner6558_{s}',[0,-1,0],(f'D_upper_{s}','D_pad','bottom-shell-rim0-h-1'))
for s in sides:put(f'D_lower_{s}',[1,0,0])
for s in sides:
 put(f'D_central6558_{s}',[0,-1,0],(f'lower_angle6536_{s}',f'D_lower_{s}',f'D_upper_{s}'))
 put(f'D_outer6558_{s}',[0,-1,0],('D_ground_frame',f'D_lower_{s}',f'D_upper_{s}'))
for s in sides:put(f'Upright32316_{s}',[0,0,s],d=16.,extra=(f'upper_pin43093_{s}',f'lower_pin43093_{s}'))
u0={k:t for k,t in Parts.items() if k.startswith(('layer-shell','layer-inner-paddle','layer-ring-base','layer-turntable-ring'))}
K={k:t+8*E[1] if k in u0 else t for k,t in Parts.items()}
for k,v,exp,d,grp in st:
 fail={}
 for n in (k,*grp):
  E0=set(exp)
  if n in grp:E0.add(n.replace('pin43093','angle6536'))
  O=cache({j:t for j,t in K.items() if j not in E0})
  W=scan(new[n],v,O,d)
  if not W and n.startswith('M_inner'):W=scan(new[n]+20*E[1],E[0],O,16.)
  if W:fail[n]=W
 print('construction',k,fail)
 for n in (k,*grp):K[n]=new[n]
print('construction-count',len(st),len(new))
Oc=cache({k:t for k,t in K.items() if k not in u0})
for k,g in u0.items():
 hit=scan(g,E[1],Oc,8.)
 if hit:print('upper-service-closing-first',k,hit)
K.update(u0)
for s in sides:
 legName=f'Upright32316_{s}';g=K[legName]
 hybrid=[f'{i}_pin43093_{s}' for i in ('upper','lower')];legset={legName,*hybrid}
 for n in sorted(legset):
  skip=legset|({n.replace('pin43093','angle6536')} if n in hybrid else set())
  print('original no-keeper escape',s,n,scan(K[n],s*E[2],cache({j:t for j,t in K.items() if j not in skip}),8.125,True))
 for n in hybrid:
  C0=K[n.replace('pin43093','angle6536')];p0=K[n]
  print('insertion-depth along actual cross bore',s,n,round(min(bb(p0)[1,2],bb(C0)[1,2])-max(bb(p0)[0,2],bb(C0)[0,2]),6),cross(p0+7.875*s*E[2],C0))
 a=cap_parts[s];hand=E[2]*s
 for n,t in a.items():
  ex={'D_ground_frame'} if n.startswith('root') else set()
  O=cache({j:h for j,h in K.items() if j not in ex})
  print('keeper separate +Y fitting',s,n,scan(t,-E[1],O,16.))
 for dx in(-.5,0,.5):
  for dy in(-.25,0,.25):
   u=scan(g+[dx,dy,0],hand,cache({'real_keeper_43093':a['stop']}),8.125,True)
   print('keeper outward shape challenge not tolerance',s,dx,dy,u)
   if dx==dy==0 and u:
    shift=u[0];print('cross overlap projection, not load capacity',s,7.8-shift)
    for n in hybrid:print('real bore seat at stop',s,n,cross(K[n]+shift*hand,K[n.replace('pin43093','angle6536')]))
 for n,t in a.items():
  if not n.startswith('root'):continue
  for sign,H0 in [(-1,a['beam']),(1,F)]:
   lip=t[np.min(sign*P[:,:,1],axis=1)>=7.19999]
   print('keeper carrier real pin side lip',s,n,sign,cross(lip,H0),cross(lip-.025*sign*E[1],H0),cross(lip+.025*sign*E[1],H0))
 K.update({f'keeper{s}_{n}':t for n,t in a.items()})
print('engineering gates',dict(physical=False,cube_hold=False,support_caps_released=False,medium_motor_new_mount=False,legacy_palm_is_complete=False))
