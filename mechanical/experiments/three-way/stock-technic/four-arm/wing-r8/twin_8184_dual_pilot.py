"""New real parts candidate, distinct from the frozen 8184 interference audit."""
from pathlib import Path
from itertools import combinations
from zipfile import ZipFile
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S

D=Path(__file__).resolve().parent
BLOB='e8c045908b44e3ed7369b3601cfe5e7fb39ec13e'
AXY=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
AXW=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
BZW=np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])
BWY=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
I=np.eye(3)

def native_part(id,n,v,R=I,colour=71,step=1):
    return dict(id=id,part=n+'.dat',xyz_mm=list(v),rot=np.asarray(R).tolist(),color=colour,step=step,group='true OEM partial R pilot')

def asset(H):
    p=D/'oem'/'50451.zip'
    with ZipFile(p) as z:
        for n in z.namelist():
            v=n.split('/',1)
            name=v[-1]
            if name not in H.N.C.files:H.N.C.files[name]=z.read(n).decode('utf-8-sig').splitlines()
    H.N.C.mesh('50451.dat')
    return dict(official_LDraw='https://library.ldraw.org/library/official/parts/50451.zip',sha256=hashlib.sha256(p.read_bytes()).hexdigest())

def proposed(w2=-8.0):
    new=[]
    def a(*x):new.append(native_part(*x))
    for k,z in enumerate((-32.,w2),1):
        a(f'pilot-{k}-16L-through-Y','50451',[96.,84.,z],AXY,0,2)
        for y in (34.,46.):
            a(f'pilot-{k}-eye-collar-{y:g}','32123a',[96.,y,z],BWY,72,3)
        if k==1:
            for y in (134.,98.):
                a(f'pilot-{k}-bottom-collar-{y:g}','32123a',[96.,y,z],BWY,72,3)
        if k==2:
            for y in (142.,98.):
                a(f'pilot-{k}-bottom-collar-{y:g}','32123a',[96.,y,z],BWY,72,3)
    for y in (102.,106.,134.,138.):
        if w2==-8.:
            a(f'pilot-true-24mm-twin-lap-{y:g}','32449',[96.,y,-20.],I,71,2)
        elif w2==-24.:
            # 2L thin with keyed ends, not a prohibited all-round thin beam.
            a(f'pilot-true-8mm-twin-lap-{y:g}','41677',[96.,y,-32.],AXW,71,2)
        else:raise ValueError(w2)
    for y in (62.,78.,94.):
        # Intermediate stock tube spacers fit each shaft if actual shapes
        # and nearby platform wall do not collide. They aren't posts alone.
        for k,z in enumerate((-32.,w2),1):
            a(f'pilot-{k}-intermediate-shaft-sleeve-{y:g}','62462',[96.,y,z],BWY,72,2)
    a('shifted-wall-receiver-3L','32523',[88.,64.,8.],BZW,71,4)
    for y in (56.,72.):
        a(f'shifted-wall-true-pin-axis-{y:g}','2780',[88.,y,4.],AXW,0,5)
    return new

def cross_all(A,B,H):
    stays=[]
    for a in A:
        for b in B:
            if a[0]==b[0]:continue
            x=H.first([a],[b])
            if x:stays.append(x)
    return stays

def pack(p,H):
    return (p['id'],p['part'],H.N.mesh(p))
def true_holes(Hole,n,R,P,along,XZ,span=None):
    q=[]
    for v,d in Hole.holes(n):
        x=R@v+P;a=R@d
        d0=np.delete(x,along); dd=np.delete(XZ,along)
        if np.allclose(d0,dd,atol=1.e-7,rtol=0.) and abs(a[along])>.99999:
            if span is None or span[0]-1e-7<x[along]<span[-1]+1e-7:q.append(x.tolist())
    return q

def sample(parts,port,H,F,L,drop,w2):
    refs=[x[:3] for x in port]
    new=[pack(q,H) for q in parts]
    b=next(x for x in F.C.core_parts(0.) if x.note=='R_wall55615')
    new_wall=native_part('shifted-wall-integral-55615-on-new-receiver','55615',b.pos*.4+[0.,0.,8.],b.rot,71,5)
    window=[x[:3] for x in F.fixture(drop) if x[0]!='R_wall55615']
    new.append(pack(new_wall,H))
    c=cross_all(new,refs,H)
    e=cross_all(new,window,H)
    i=[]
    for da,db in combinations(new,2):
        p=H.first([da],[db])
        if p:i.append(p)
    def mating_hit(x):
        aa,bb=x['parts']
        for a,b in ((aa,bb),(bb,aa)):
            if '16L-through-Y' in a:
                axial=a.split('-')[1]; ww=-32. if axial=='1' else w2
                if b.startswith(f'pilot-{axial}-') or 'twin-lap-' in b:return 'native coaxial shaft/axle guide'
                if 'R5 frame' in b and ww==-32. and b.endswith(('B4','B51','B63')):return 'verified original three-layer through Y'
                if 'dock-side-5L-riser-rear-P'==b:return 'native 32316 circumferential stock bore'
            if a.startswith('shifted-wall-true-pin-axis-') and b in ('R_outer9L','shifted-wall-receiver-3L'):
                return 'real 2780 pin at coincident native 40490 and 32523 W bores'
            if a=='shifted-wall-integral-55615-on-new-receiver' and b=='shifted-wall-receiver-3L':
                return 'same exact known OEM integral wall pin mating at W+8 before reassembled base validation'
        return None
    groups={}
    for k,g in [('donor',c),('original_floor',e),('new_internal',i)]:
        accepted=[];other=[]
        for v in g:
            rr=mating_hit(v)
            (accepted if rr else other).append(dict(**v,mating=rr))
        groups[k]=dict(named_design_mating=accepted,uncleared_crossings=other)
    arch=[q for q in F.B.frame_parts() if q.note in ('R5 frame B4','R5 frame B51','R5 frame B63')]
    host_ports=[]
    for P in arch:
        hs=true_holes(L,P.name,P.rot,P.pos*.4,1,np.array([96.,0.,-32.]))
        host_ports.append(dict(body=P.note,genuine_coaxial_holes=hs))
    wallplace=[]
    rec=next(p for p in parts if p['id']=='shifted-wall-receiver-3L')
    old_R=next(p for p in F.C.core_parts(0.) if p.note=='R_outer9L')
    for y in (56.,72.):
        at=np.array([88.,y,0.])
        wallplace.append(dict(R_pin_y=y,
            native_datum_old= true_holes(L,old_R.name,old_R.rot,old_R.pos*.4,2,at),
            native_datum_new= true_holes(L,rec['part'],np.asarray(rec['rot']),np.asarray(rec['xyz_mm']),2,at)))
    return dict(tray_drop_mm=drop,groups=groups,verified_original_three_Y_bores=host_ports,wall_load_pins_exact_axis=wallplace),new_wall

def run(repo,root,output):
    H,F,L,_=S.source(repo,root)
    provenance=asset(H)
    raw=(root/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==BLOB
    donor=S.direct(S.pose(raw,H),H,104.,90.)
    ans=dict(status='HOLD_GEOMETRY_ONLY',source_commit=S.COMMIT,OEM_axle=provenance,rows=[])
    for w in (-8.,-24.):
        parts=proposed(w)
        for d in (48.8,0.,24.4):
            p,m=sample(parts,donor,H,F,L,d,w)
            p['second_pilot_world_W_mm']=w
            ans['rows'].append(p)
            temp=output.with_suffix('.tmp'); temp.write_text(json.dumps(ans,indent=2)+'\n');temp.replace(output)
            print(w,d, {k:[x['parts'] for x in v['uncleared_crossings'][:6]] for k,v in p['groups'].items()},flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    p.add_argument('--out',type=Path,default=D/'twin-8184-dual-pilot-first-fit.json')
    a=p.parse_args(); run(a.baseline,a.stock_sources,a.out)
