"""OEM connected mounting gauge for above-spindle candidate, no measured servo fit."""
import importlib.util,json,math,subprocess
from itertools import combinations,product
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('m',P/'turntable-rocker-servo-datum.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
r=m.r;X,Y,Z=r.X,r.Y,r.Z
def geometry(q):
    aa,wh,proxy,removed,meta=m.grow(q,1,'above')
    new=[]
    def part(k,n,p,A,col=72):new.append(dict(id=k,part=str(n)+'.dat',xyz_mm=np.array(p),rot=A,color=col))
    def ok(a,b):wh.add(frozenset((a,b)))
    y0=math.sqrt(455.)+16.
    wrap=np.column_stack((-X,Z,Y))
    pz=np.column_stack((Z,Y,-X));px=np.eye(3)
    normx=np.column_stack((Y,X,-Z))
    part('GEK-upper-true-5x7-riser',64179,[48.,y0+72,-76.],wrap)
    for x in (40.,56.):
        i='GEK-riser-foot-%g'%x
        part(i,2780,[x,y0+48.,-72.],pz,0)
        ok(i,'GEK-upper-true-5x7-riser');ok(i,'closure-wall-R')
    for x,tag in ((32.,'L'),(64.,'R')):
        for yy,label in ((y0+96.,'top'),(y0+88.,'lower')):
            i=f'GEK-port-{tag}-{label}'
            part(i,15100,(x,yy,-68.),r.RING_Z_BACK,0)
            ok(i,'GEK-upper-true-5x7-riser')
            d=1. if tag=='L' else -1.
            w=f'GEK-side-gauge-cross-ended-{tag}-{label}'
            part(w,11478,(x+6*d,yy,-52.),normx,71)
            a=f'GEK-side-gauge-keyed-axle-{tag}-{label}'
            # End bore is genuinely cross, not the old pin fit. Centre datum stays on the round 15100 sleeve
            # to end flush at the nominal case face; OEM half bush locates outboard without penetrating the case.
            part(a,32062,(x,yy,-68.),px,0)
            ok(a,w);ok(a,i)
            f=f'GEK-gauge-axle-external-halfbush-{tag}-{label}'
            part(f,'32123a',(x-6*d,yy,-68.),np.column_stack((Y,Z,X)),71)
            ok(f,a)
    return aa,new,wh,proxy,removed,meta
def export(q,path):
    aa,new,_,_,removed,_=geometry(q)
    old={k:v for k,v in r.assembly().items() if not r.dropped(k,'v3') and k not in removed}
    for a in aa+new:
        k=a['id']
        old[k]=dict(id=k,parent='coupler',meshId=a['part'],partId=a['part'].removesuffix('.dat'),
             position=a['xyz_mm'].tolist(),color=a.get('color',72),includeInBom=True,
             quaternion=Rotation.from_matrix(a['rot']@r.CV).as_quat().tolist())
    todo=set(old);ordered=[]
    def take(k):
        if k not in todo:return
        n=old[k];p=n.get('parent')
        if p:take(p)
        todo.remove(k);ordered.append(n)
    for k in sorted(old):take(k)
    js="const m=require('./mechanism');console.log(JSON.stringify(m.geom({...m.initial(),jaw:Number(process.argv[1])})))"
    pose=json.loads(subprocess.check_output(['node','-e',js,str(q)],cwd=r.B.td,text=True))
    # LDraw downloads are single DATs and often don't include MPD wrappers.
    # Add true named definitions, and canonicalise external dependency separators without changing part IDs.
    files={}
    for part,rows in r.B.ac.RAW.items():
        cleaned=[f'0 FILE {part}']
        for row in rows:
            t=row.split()
            if row.upper().startswith(('0 FILE ','0 NOFILE')):
                continue
            if t and t[0]=='1':
                cleaned.append(' '.join(t[:14]+[' '.join(t[14:]).replace('\\','/').lower()]))
            else:cleaned.append(row)
        files[part]=cleaned
    r.B.b.write_mpd(ordered,r.B.b.joints(),files,path,pose)
    assert '32017.dat' not in Path(path).read_text()
    return len([n for n in ordered if n.get('meshId')])
def test(q):
    aa,new,wh,proxy,remove,meta=geometry(q)
    t=[m.h.tup(x) for x in aa]+[x for x in r.left_right(q,'v3') if x[0] not in remove]
    n=[m.h.tup(x) for x in new];bad=[];fits=[];scope=[]
    for x,y in list(product(n,t))+list(combinations(n,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        a=r.crossing(x[2],y[2])
        if a is not None:
            (fits if frozenset((x[0],y[0])) in wh else bad).append([x[0],y[0],a])
    for p in n:
        if r.gap(proxy,p[2])>=-1e-7:continue
        c=r.crossing(proxy,p[2]);scope.append([p[0],r.gap(proxy,p[2]),c])
    return {'q':q,'strict_nonmating':bad,'declared_fit':fits,'nominal_shell_proxy_candidates':scope}
if __name__=='__main__':
    rows=[]
    for q in (0,6,12):
        a=test(q);rows.append(a)
        a['full_station_stock_mesh_instances']=export(q,P/f'rocker-servo-stock-cross-ended-q{int(q):02}.mpd')
        print(q,len(a['strict_nonmating']),a['strict_nonmating'][:8],a['nominal_shell_proxy_candidates'][:4],flush=True)
    (P/'turntable-rocker-servo-riser-stock-cross-ended-proof.json').write_text(json.dumps({'scope':'Mounting gauge touched to a manufacturer outline. Not a measured body or mounting-retention path.','rows':rows},indent=2)+'\n')
