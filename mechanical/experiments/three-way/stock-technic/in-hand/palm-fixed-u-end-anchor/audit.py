import functools,runpy,json,hashlib,sys,subprocess,pathlib,io
from contextlib import redirect_stdout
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
old_g=('z-guide-1--1','z-guide-1-1')
def cache(S):return {n:(bb(g),g) for n,g in S.items()}
def cross(a,b):
    aa=bb(a);ab=bb(b)
    return N['crossing'](a,b) if np.maximum(aa[0]-ab[1],ab[0]-aa[1]).max()<1e-8 else None
def against(a,obs):
    aa=bb(a)
    return {k:x for k,(bc,h) in obs.items() if np.maximum(aa[0]-bc[1],bc[0]-aa[1]).max()<1e-8 and (x:=N['crossing'](a,h)) is not None}
core=raw('32278.dat')*.4
pool={'rail_A':core+[64.,-56.,-56.],'rail_B':core+[64.,-56.,64.], 'under_joint':raw('32524.dat')*.4+[64.,-64.,0.]}
peg=raw('2780.dat')@np.array([E[1],-E[0],E[2]])*.4
for z in [-24,-16,16,24]:pool[f'seam_pin_{z}']=peg+[64.,-60.,z]
pool['front_root_pin']=peg+[64.,-52.,48.]
p2=p/(T+'stock-technic/four-arm/wing-r8/front-reviews/mpd/R8-bare-24316-rear-stop.mpd')
assert hashlib.sha256(p2.read_bytes()).hexdigest()=='4d62e8c61e4f7c123fa5a669db68ec4100f3c0a2f60bbe188d1cfcbfca76306f'
raw.cache_clear();tab=parse(p2.read_bytes());S24316=raw('24316.dat').copy();raw.cache_clear();tab=parse(mpd)
A=np.diag([1.,-1.,-1.])
pool.update({
 'corner_6536':raw('6536.dat')*.4@A@np.array([-E[1],E[0],E[2]])+[56.,-60.,-40.],
 'under_43857':raw('43857.dat')*.4@A@np.array([-E[2],E[1],E[0]])+[60.,-68.,-40.],
 'spacer_32123a':raw('32123a.dat')*.4@A@np.array([E[0],-E[2],E[1]])+[64.,-62.,-40.],
 'wrist_pin':raw('2780.dat')*.4@A@np.array([E[2],E[1],-E[0]])+[48.,-60.,-44.]})
for k,x in [('inner_24316_Y',56.),('outer_24316_Y',64.)]:
    pool[k]=S24316*.4@A@np.array([-E[1],E[0],E[2]])+[x,-60.8,-40.]
B0=raw('32316.dat')*.4@A@np.array([-E[2],E[1],E[0]])
pad=raw('32523.dat')*.4@A+[32.,-32.,0.]
port=raw('2780.dat')*.4@A@np.array([E[1],-E[0],E[2]])
ps=raw('6558.dat')*.4@A@np.array([E[1],-E[0],E[2]])
stage={k:v for k,v in q.items() if k not in old_g}; st=[]
def put(k,g,v,d=24.,m=()):
    st.append((k,np.array(v),d,set(m)));pool[k]=g
def pick(k,v,d=24.,m=()):put(k,pool[k],v,d,m)
pick('rail_A',[1,0,0]);pick('rail_B',[1,0,0])
pick('front_root_pin',[0,-1,0],24.,('rail_B','x-guide-1-1'))
pick('corner_6536',[0,0,1]);pick('under_43857',[1,0,0]);pick('spacer_32123a',[1,0,0])
pick('wrist_pin',[0,0,1],24.,('corner_6536','wrist-column48--48'))
pick('inner_24316_Y',[0,-1,0],24.,('corner_6536','under_43857'))
pick('outer_24316_Y',[0,-1,0],24.,('rail_A','under_43857','spacer_32123a'))
for z in (-8,8):put(f'upper_{z}',B0+[48.,-40.,z],[1,0,0])
put('pad_32523',pad,[-1,0,0],16.)
for z in (-8,8):
    put(f'inner6558_{z}',ps+[32.,-32.,z],[0,-1,0],24.,('bottom-shell-rim0-h-1','pad_32523',f'upper_{z}'))
for z in (-8,8):put(f'lower_{z}',B0+[48.,-48.,z],[1,0,0])
for z in (-8,8):
    put(f'central2780_{z}',port+[48.,-44.,z],[0,-1,0],24.,(f'upper_{z}',f'lower_{z}'))
for z in (-8,8):
    put(f'outer6558_{z}',ps+[64.,-48.,z],[0,-1,0],24.,(f'upper_{z}',f'lower_{z}','rail_A' if z<0 else 'rail_B'))
pick('under_joint',[1,0,0])
for z in (-24,-16,16,24):
    pick(f'seam_pin_{z}',[0,-1,0],24.,('under_joint','rail_A' if z<0 else 'rail_B'))
def first(g,vector,dist,obs,reverse=False):
    d=np.arange(0,dist+.001,.125) if reverse else np.arange(dist,-.001,-.125)
    for n in d:
        z=against(g+n*vector,obs)
        if z:return [float(n),{k:np.asarray(v).round(6).tolist() for k,v in z.items()}]
    return None
report=[]
for k,v,d,expected in st:
    g=pool[k]
    z=first(g,v,d,cache({n:t for n,t in stage.items() if n not in expected}))
    mates=against(g,cache({n:t for n,t in stage.items() if n in expected}))
    report.append(dict(name=k,travel_mm=d,expected_native_contacts_found=sorted(mates),first_nonmate=z))
    stage[k]=g
exit_witness={}
for k,v,d,expected in st:
    if '6558' not in k and k!='outer_24316_Y':continue
    O=cache({n:t for n,t in stage.items() if n!=k and n not in expected})
    exit_witness[k]={str(s):first(pool[k],s*E[1],24,O,True) for s in (-1,1)}
assert len(st)==25 and all(not n['first_nonmate'] for n in report)
assert sum(len(n['expected_native_contacts_found']) for n in report)==28
assert exit_witness['outer_24316_Y']['-1'] is None
print(json.dumps(dict(scope='OEM only CAD, one side, standing fixed U, true withdrawn side-cup pose only, original cube support fixed.',
   ordered_assembly=report,first_nonmate_exits=exit_witness,physical_pass=False,loaded=False),indent=2))
