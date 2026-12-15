"""Native transverse head input for two paired 5713 spindles, no servo housing assumed."""
import importlib.util,json,math
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('p',P/'turntable-rocker-integrated-low.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
r=p.r;X,Y,Z=r.X,r.Y,r.Z

def extra(q,L=48.,side=1,offset=24.,head=None):
    a=math.radians(r.angle(q))
    v=math.cos(a)*X+math.sin(a)*Z
    u=-math.sin(a)*X+math.cos(a)*Z
    # Raw 6536: keyed bore native X at origin, round second bore native Z at native Y=+8 mm.
    frame=np.column_stack((v,u,-Y))
    axle=np.column_stack((-v,u,Y))
    ph=r.phase(q)
    if head is None: head=next(rw for rw in p.layout(q,2)[0] if rw['id']=='mounted-full-crank-axle')
    base=np.asarray(head['xyz_mm']).copy()
    def row(k,n,o,A):return dict(id=k,part=str(n)+'.dat',xyz_mm=np.array(o),rot=A)
    out=[]
    for mark,d in (('host',np.zeros(3)),('input',float(side)*L*X)):
        c=base+d
        out += [row(mark+'-relay-transverse',15462,c+16*v,axle),
                row(mark+'-relay-oem-right-angle',6536,c+offset*v,frame),
                row(mark+'-relay-drive-pin',2780,c+offset*v+8*u+4*Y,r.PIN_Y)]
        if mark=='input':
            out.append(row(mark+'-relay-5713-spindle',5713,c,ph@r.PIN_NEG_Y))
    out.append(row('relay-native-top-link',32524 if L==48 else 40490,base+float(side)*L/2*X+offset*v+8*u+8*Y,r.axes(X)))
    return out

def tup(x):return x['id'],x['part'],r.mesh(x)

def geometry(q,L=48,side=1,offset=24,spacer='old'):
    old,wh=p.layout(q,2)
    if spacer!='old':
        if spacer=='tube':
            with ZipFile(P/'ldraw'/'18654.zip') as z:
                for n in z.namelist():
                    sub=n.partition('/')[2]
                    if n.endswith('.dat') and sub not in r.B.ac.RAW:r.B.ac.RAW[sub]=z.read(n).decode('utf-8-sig').splitlines()
        for n in old:
            if not n['id'].startswith('crosshead-cap-thickness-'):continue
            if spacer=='tube':
                n['part']='18654.dat'
                # raw main sleeve round hole axis +Y
                n['rot']=np.eye(3)
            else:
                n['part']='43857.dat';n['xyz_mm']=n['xyz_mm']+np.array([4.*np.sign(n['xyz_mm'][0]),0.,0.]);n['rot']=r.axes(X)
    r.model(q,'mount-head')  # load the original 15462 and dependencies only
    head=next(row for row in old if row['id']=='mounted-full-crank-axle')
    new=extra(q,L,side,offset,head)
    del_ids={'crosshead-captured-pin','fixed-3191-L--24','fixed-3191-L-24'}
    old=[a for a in old if a['id'] not in del_ids]
    for w in ('host','input'):
        collar=w+'-relay-oem-right-angle';stem=w+'-relay-transverse';pin=w+'-relay-drive-pin'
        head='mounted-full-crank-axle' if w=='host' else 'input-relay-5713-spindle'
        wh|={frozenset((a,b)) for a,b in ((collar,stem),(collar,pin),(pin,'relay-native-top-link'),(stem,head))}
    return old,new,wh,del_ids

def audit(q,L=48,side=1,offset=24,spacer='old'):
    old,new,wh,del_ids=geometry(q,L,side,offset,spacer)
    others=[tup(a) for a in old]+[a for a in r.left_right(q,'v3') if a[0] not in del_ids]
    xx=[tup(a) for a in new];bad=[];fit=[]
    changed=[x for x in others if x[0].startswith('crosshead-cap-thickness-')] if spacer!='old' else []
    for a,b in [(a,b) for a in xx for b in others]+list(combinations(xx,2))+[(a,b) for a in changed for b in others if b[0] not in [z[0] for z in changed]]:
        if r.gap(a[2],b[2])>=-1e-7:continue
        v=r.crossing(a[2],b[2])
        if v is None:continue
        (fit if frozenset((a[0],b[0])) in wh or r.intended(a[0],b[0],'mount-crosshead') else bad).append([a[0],b[0],v])
    return {'aperture':q,'input_side':side,'span':L,'offset':offset,'spacer':spacer,'fits':fit,'strict_crossings':bad}
if __name__=='__main__':
    rows=[]
    for spacer in ('tube','beam'):
        for q in (0,.5,6,9,10,11,12):
            a=audit(q,48,1,24,spacer);rows.append(a)
            print(spacer,q,len(a['strict_crossings']),a['strict_crossings'][:8],flush=True)
    (P/'turntable-rocker-head-relay-short-standoff.json').write_text(json.dumps({'scope':'Only native transverse drive and linkage, no servo, positive radial retention not demonstrated; never a combined capture release.', 'results':rows},indent=2)+'\n')
