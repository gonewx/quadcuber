"""Native R-only original-stock foot splice; no claim about automatic actuation."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import argparse,json,sys
import numpy as np
import compact as N
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(N.H/'two'))
import two_nose_carrier_interface as W
W.N=N; W.D.N=N
BEAM_Y_HOLES_Z=np.array([[-1.,0,0],[0,0,1],[0,1,0]])
AXIS_Z=N.T.BY_Z
REMOVE=frozenset(('bridge pin N-88-80','bridge pin N-88-96','bridge pin P-88-80','bridge pin P-88-96'))
BRIDGE_ASSET_URL='https://library.ldraw.org/library/official/parts/41239.zip'
ASH=HERE/'ldraw'/'41239.zip'
BRIDGE_ASSET_SHA=sha256(ASH.read_bytes()).hexdigest()
with ZipFile(ASH) as f:
    for item in f.namelist():
        name=item.split('/',1)[1]
        if name=='41239.dat' or name not in N.C.files:
            N.C.files[name]=f.read(item).decode('utf-8-sig').splitlines()

def build():
    p=[]
    def add(id,k,xyz,r=np.eye(3),color=71,step=1):
        p.append(dict(id=id,part=k+'.dat',xyz_mm=list(xyz),rot=np.asarray(r).tolist(),group='integrated-R-foot',color=color,step=step))
    for sign,tag,lower,upper in [(1.,'P',32.,48.),(-1.,'N',-48.,-56.)]:
        add(f'R-foot-top-{tag}','41239',[88.,8.,upper],BEAM_Y_HOLES_Z)
        add(f'R-foot-lower-{tag}','41239',[88.,64.,lower],BEAM_Y_HOLES_Z)
        for y in (-40,-32):
            if tag=='P':
                add(f'R-foot-top-key-{tag}-{y}','3705',[88.,y,40.],AXIS_Z,0,2)
                add(f'R-foot-top-spacer-{tag}-{y}-40','3713',[88.,y,40.],step=2)
                xs=(26.,54.)
            else:
                add(f'R-foot-top-key-{tag}-{y}','32073',[88.,y,-44.],AXIS_Z,0,2)
                for z in (-40.,-48.):
                    add(f'R-foot-top-spacer-{tag}-{y}-{z:g}','3713',[88.,y,z],step=2)
                xs=(-26.,-62.)
            for k in xs:
                add(f'R-foot-top-end-{tag}-{y}-{k:g}','32123a',[88.,y,k],step=2)
        for y in (40,56):
            if tag=='P':
                add(f'R-foot-lap-key-{tag}-{y}','3705',[88.,y,40.],AXIS_Z,0,2)
                add(f'R-foot-lap-spacer-{tag}-{y}','3713',[88.,y,40.],step=2)
                for z in (26.,54.):
                    add(f'R-foot-lap-end-{tag}-{y}-{z:g}','32123a',[88.,y,z],step=2)
            else:
                add(f'R-foot-lap-key-{tag}-{y}','2780',[88.,y,-52.],AXIS_Z,0,2)
        for y in (80,96):
            add(f'R-foot-host-key-{tag}-{y}','3705',[88.,y,40.*sign],AXIS_Z,0,3)
            for z in (26.,54.):
                add(f'R-foot-host-end-{tag}-{y}-{z:g}','32123a',[88.,y,z*sign],step=3)
    return p

def lower_platform(d):
    return [(i,n,t) for i,n,t,g in W.E.fixture(d) if i.split(':')[-1].strip() not in REMOVE]

def hardware(rows):
    return [(p['id'],p['part'],N.mesh(p)) for p in rows]

def model_r(s,phi,lock,arm='R'):
    return [(i,n,t) for i,n,t,*_ in W.coupon(s,phi,lock,96.,arm)]

def mate(a,b):
    a=a.split(':')[-1].strip(); b=b.split(':')[-1].strip()
    pair={a,b}
    if len(pair)!=2:return None
    for tag,other in [('N','P'),('P','N')]:
        for y in (80,96):
            axial=f'R-foot-host-key-{tag}-{y}'
            if axial in pair:
                q=(pair-{axial}).pop()
                if q in {f'R-foot-host-end-{tag}-{y}-26',f'R-foot-host-end-{tag}-{y}-54',
                     f'R-foot-lower-{tag}',f'mount bridge {tag}-{y}',f'post crossblock {tag}-96-{y}'}:
                    return 'actual aligned W bearing round holes or outer stop collar'
        for y in (-40,-32):
            axial=f'R-foot-top-key-{tag}-{y}'
            if axial in pair:
                q=(pair-{axial}).pop()
                if q in (f'R-foot-top-{tag}',f'R-dock-side-5L-riser-rear-{other}') or q.startswith((f'R-foot-top-spacer-{tag}-{y}-',f'R-foot-top-end-{tag}-{y}-')):
                    return 'aligned native top rung with all real W spacers and collars'
        for y in (40,56):
            axial=f'R-foot-lap-key-{tag}-{y}'
            if axial in pair:
                q=(pair-{axial}).pop()
                if q in {f'R-foot-top-{tag}',f'R-foot-lower-{tag}',f'R-foot-lap-spacer-{tag}-{y}'} or q.startswith(f'R-foot-lap-end-{tag}-{y}-'):
                    return 'actual coined end W holes of two 13L bodies'
    return None

def contacts(A,B):
    return [dict(**x,reason=mate(*x['pair'])) for x in W.scoped_pairs(A,B) if x['pair'][0]!=x['pair'][1]]

def hole_proof():
    own=[(q['id'],q['part'],N.mesh(q),np.asarray(q['xyz_mm']),np.asarray(q['rot']),q['group']) for q in build()]
    stand=W.coupon(16.,0.,True,96.,'R')
    floor=[(p.note,p.name,N.C.mesh(p.name)*.4@p.rot.T+p.pos*.4,p.pos*.4,p.rot,'base') for p in W.E.B.pivot_parts()]
    holes={id:[(o+rot@v,rot@d) for v,d in W.S.holes(n)] for id,n,mesh,o,rot,g in own+stand+floor}
    out=[]
    def check(y,tag,group,stack,ws):
        for k,w in zip(stack,ws):
            x0=[88.,y,w]
            found=bool([True for p,axis in holes[k] if np.allclose(p,x0,atol=1.e-7) and abs(abs(axis[2])-1)<1.e-7])
            out.append(dict(group=group,part=k,center=x0,native_round_W_bore=found))
    for tag,sg,wlo,wup,other in [('P',1.,32.,48.,'N'),('N',-1.,-48.,-56.,'P')]:
        for y in (-40,-32):
            check(y,tag,'top-mount',[f'R-foot-top-{tag}',f'R-dock-side-5L-riser-rear-{other}'],[wup,32.*sg])
        for y in (40,56):
            check(y,tag,'lap',[f'R-foot-top-{tag}',f'R-foot-lower-{tag}'],[wup,wlo])
        for y in (80,96):
            check(y,tag,'host',[f'R-foot-lower-{tag}',f'mount bridge {tag}-{y}',f'post crossblock {tag}-96-{y}'],
                  [wlo,40.*sg,48. if sg>0 else -32.])
    return out

def run(out):
    feet=hardware(build())
    foot_mates=contacts(feet,feet)
    seen=set()
    results=[]
    neighbor={a:contacts(feet,model_r(16.,0.,True,a)) for a in 'LFB'}
    floor={d:contacts(feet,lower_platform(d)) for d in (0.,24.4,48.8)}
    for s,phi,lk in [(16.,0.,True),(16.,90.,True),(0.,90.,False)]:
        m=contacts(feet,model_r(s,phi,lk))
        for d in (0.,24.4,48.8):
            new=[]
            for rows in [m,floor[d],*neighbor.values(),foot_mates]:
                for hit in rows:
                    pp=tuple(sorted(hit['pair']))
                    if pp in seen:continue
                    seen.add(pp);new.append(hit)
            rec=dict(s_mm=s,roll_deg=phi,dock=lk,tray_mm=d,new_unique_for_crosscheck=new,
                     non_mating_at_pose=[h for h in m+floor[d]+sum(neighbor.values(),[])+foot_mates if not h['reason']])
            results.append(rec)
            print('R bracket',s,phi,d,[(h['pair'],h['point_native_mm']) for h in rec['non_mating_at_pose']],flush=True)
    p=out.with_suffix('.tmp')
    p.write_text(json.dumps(dict(release=False,
        foot_stock_mesh_source={'native_zip_sha256':BRIDGE_ASSET_SHA,'source':BRIDGE_ASSET_URL},
        R_only='The actual platform host posts are asymmetric. No accepted copies of these host bridges on L/F/B.',
        old_platform_substitution_replaced_pins=sorted(REMOVE),parts=build(),holes=hole_proof(),rows=results,
        test_limit='Geometry-only named hard interface. Native 2780/3705 mating does not confirm assembly loads, real play, or side cantilever stiffness.'),indent=2,ensure_ascii=False)+'\n')
    p.replace(out)
    N.CORE.mpd(build(),HERE/'models'/'S1-R-native-foot.mpd')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'models'/'S1-R-mount-audit.json')
    a=p.parse_args();run(a.out)
