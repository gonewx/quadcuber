"""Combine native signed shaft retainers around both transverse relays. No force/servo release."""
import importlib.util,json,math,subprocess
from itertools import product,combinations
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
P=Path(__file__).resolve().parent
def load(name,path):
    sp=importlib.util.spec_from_file_location(name,P/path);x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x);return x
s=load('inputbearing','turntable-rocker-servo-input-bearing.py')
k=load('radialkeeper','turntable-rocker-radial-keeper.py')
r=s.r;X,Y,Z=r.X,r.Y,r.Z
def layout(q,shift=0.):
    base,jn,fit,removed,proxy=s.layout(q)
    for p0 in base:
        if p0['id']=='aft-root-wall':
            p0['part']='32316.dat';p0['xyz_mm']=p0['xyz_mm']-8*X
        if p0['id'].startswith('aft-shaft-tie-'):
            p0['part']='4519.dat' # spans the true two 8mm seats plus 4mm half bush; no old front protrusion

    old,keeper,known,_,_,_=k.fixture(q,0.,True)
    extra=jn+keeper
    fit|=known
    for role in ('host','input'):
        id=role+'-relay-drive-pin'
        for i,a in enumerate(base):
            if a['id']==id:
                base[i]=next(n for n in old if n['id']==id)
                break
    # Input 7L rear wall mounts to its own journal, not to a fixed/fictional shell.
    c=next(a['xyz_mm'] for a in base if a['id']=='input-relay-5713-spindle')
    def part(id,n,p,Q,color=72):extra.append(dict(id=id,part=str(n)+'.dat',xyz_mm=np.array(p),rot=np.array(Q),color=color))
    def couple(a,b):fit.add(frozenset((a,b)))
    part('input-aft-root-wall',32316,c-12*Z,r.axes(X))
    for side,sg in (('L',-1),('R',1)):
        p=c+8*sg*X+12*Y
        T=np.column_stack((Z,-sg*X,-sg*Y))
        a=f'input-aft-native-tie-front-{side}';b=f'input-aft-native-tie-back-{side}'
        # Real snap of 15100 points toward upper journal (+Y), native ring remains along Z.
        part(a,15100,p+8*sg*X,r.PIN_Y,0)
        part(b,6536,p+8*sg*X-12*Z,T)
        f=f'input-aft-true-root-snap-{side}';t=f'input-aft-tie-shaft-{side}';h=f'input-aft-half-spacer-{side}';g=f'input-aft-retainer-snap-{side}';l=f'input-aft-retainer-stock-thin-spacer-{side}'
        couple(a,'relay-independent-input-journal')
        part(t,4519,p+8*sg*X-6*Z,np.column_stack((Z,X,Y)),0)
        couple(t,a);couple(t,b)
        part(h,'32123a',p+8*sg*X-6*Z,np.eye(3),71)
        couple(t,h)
        part(g,6558,p-6*Y-12*Z,r.PIN_Y,0)
        # A true three-long pin spans the two retained bores and the small intentional gap.
        # Hardware must keep the upper adapter from bending/walking across this gap under pull.
        for j in (b,'input-aft-root-wall'):couple(j,g)
    # Separate actual guide planes by one stock module to cure low relay flex collision.
    link=next(a for a in base if a['id']=='relay-native-top-link')
    link['xyz_mm']=link['xyz_mm']+8*Y
    for role in ('host','input'):
        k0=role+'-relay-drive-pin'
        a=next(a for a in base if a['id']==k0)
        C=np.asarray(a['xyz_mm']).copy()
        a['part']='15462.dat';a['rot']=r.PIN_NEG_Y
        a['xyz_mm']=C+7.2*Y
        sleeve=role+'-relay-lifted-sleeve';clamp=role+'-relay-lifted-halfbush'
        part(sleeve,18654,C+8*Y,np.eye(3),71)
        part(clamp,'32123a',C+22*Y,r.BUSH_Y,71)
        couple(sleeve,k0);couple(clamp,k0)
    # Built-up relay with two genuine inner round pivot holes: no all-round thin 7L.
    RY=np.asarray(link['xyz_mm']).copy()
    link['xyz_mm']=RY+6*Y
    link['part']='32316.dat' # only needs the real +-8 and +-16 inner holes; remove unused interference at +-24
    for sig,role in ((-1.,'host'),(1.,'input')):
        n=f'relay-genuine-thin-ended-{role}'
        part(n,32449,RY+sig*20*X,r.axes(X),4)
        couple(n,role+'-relay-drive-pin')
        for offset,pid in ((16,2780),(8,32062)):
            pn=f'relay-doubled-leaf-pin-{role}-{offset}'
            part(pn,pid,RY+sig*offset*X+4*Y,r.PIN_Y,0)
            couple(pn,n);couple(pn,'relay-native-top-link')
    if shift:
        v=r.phase(q)@X
        for a in base:
            if a['id'] in ('host-relay-transverse','input-relay-transverse'):
                a['xyz_mm']=a['xyz_mm']+shift*v
    return base,extra,fit,removed,proxy

def export(q,path):
    aa,nn,_,removed,_=layout(q,0.)
    base={k:v for k,v in r.assembly().items() if not r.dropped(k,'v3') and k not in removed}
    for a in aa+nn:
        k=a['id'];base[k]=dict(id=k,parent='coupler',meshId=a['part'],partId=a['part'].removesuffix('.dat'),
             position=a['xyz_mm'].tolist(),color=a.get('color',72),includeInBom=True,
             quaternion=Rotation.from_matrix(a['rot']@r.CV).as_quat().tolist())
    todo=set(base);ordered=[]
    def take(k):
        if k not in todo:return
        node=base[k]
        if node.get('parent'):take(node['parent'])
        todo.remove(k);ordered.append(node)
    for k in sorted(base):take(k)
    js="const m=require('./mechanism'); console.log(JSON.stringify(m.geom({...m.initial(),jaw:Number(process.argv[1])})))"
    pose=json.loads(subprocess.check_output(['node','-e',js,str(q)],cwd=r.B.td,text=True))
    files={}
    for part,rows in r.B.ac.RAW.items():
        clean=[f'0 FILE {part}']
        for row in rows:
            a=row.split()
            if row.upper().startswith(('0 FILE ','0 NOFILE')):continue
            if a and a[0]=='1':clean.append(' '.join(a[:14]+[' '.join(a[14:]).replace('\\','/').lower()]))
            else:clean.append(row)
        files[part]=clean
    r.B.b.write_mpd(ordered,r.B.b.joints(),files,path,pose)
    assert '32017.dat' not in Path(path).read_text()
    return sum(bool(n.get('meshId')) for n in ordered)

def audit(q,shift):
    aa,new,wh,removed,proxy=layout(q,shift)
    names={'host-relay-transverse','input-relay-transverse','relay-direct-stock-joiner'}
    n=[s.h.k.m.h.tup(p) for p in new]+[s.h.k.m.h.tup(p) for p in aa if p['id'] in names]
    base=[s.h.k.m.h.tup(p) for p in aa if p['id'] not in names]+[p for p in r.left_right(q,'v3') if p[0] not in removed]
    bad=[];fit=[];box=[]
    N=n+base
    bnd=[r.bounds(p[2]) for p in N]
    lows=np.stack([v[0] for v in bnd]);highs=np.stack([v[1] for v in bnd])
    for i,x in enumerate(n):
        bounds=np.maximum(lows[i]-highs,lows-highs[i]).max(axis=1)
        for j in np.flatnonzero(bounds<-1e-7):
            if j<=i:continue
            y=N[j]
            v=r.crossing(x[2],y[2])
            if v is None:continue
            (fit if frozenset((x[0],y[0])) in wh else bad).append([x[0],y[0],v])
    for p in n:
        d=r.gap(proxy,p[2])
        if d<-1.e-7:box.append([p[0],d,r.crossing(proxy,p[2])])
    return {'q':q,'signed_shift_mm':shift,'native_fit':fit,'strict_nonmating':bad,'vendor_envelope_only':box}
if __name__=='__main__':
    out=[]
    for sh in (0.,2.,-9.):
        for q in (0.,6.,12.):
            a=audit(q,sh);out.append(a);print(sh,q,len(a['native_fit']),len(a['strict_nonmating']),a['strict_nonmating'][:9],flush=True)
    (P/'turntable-rocker-dual-sign-keeper-outboard-v8-short-spine-proof.json').write_text(json.dumps({'scope':'Combined axial sign/stock bearing feasibility; no physical retention or synchronized robot claims. Loaded distortion and servo vendor dimensions unsupported.','rows':out},indent=2)+'\n')
