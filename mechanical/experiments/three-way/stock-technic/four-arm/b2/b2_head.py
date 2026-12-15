"""B2 stock-only cage CAD candidate. Dedicated captive axis; no powered release."""
from __future__ import annotations
import argparse
from collections import Counter
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import json
import math
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import stock_head as S
C,M=S.C,S.M
VARIANT='B2-cage'
OPEN_STROKE_MM=S.OPEN_STROKE_MM
I=np.eye(3)
ELBOW=np.array([[-1,0,0],[0,0,1],[0,1,0]]) # native X->-u, Z->v, local through y->w
RAIL=np.array([[0,0,1],[1,0,0],[0,1,0]]) # native z->u, throughhole y->w
AZ=np.array([[0,0,-1],[0,1,0],[1,0,0]]) # native stock axle x->w
REVERSE=np.diag([-1,1,-1])
PAD=np.array([[0,0,1],[-1,0,0],[0,-1,0]]) # 45590 second eye toward -v
NARROW_PRESS_MIN=-56./6

@lru_cache(None)
def assets():
    inherited=S.load_assets()
    out={}
    source=json.loads((HERE/'ldraw/sources.json').read_text())
    for x in source['files']:
        name=Path(x['asset']).name
        fn=HERE/'ldraw'/name
        data=fn.read_bytes(); digest=sha256(data).hexdigest()
        if digest!=x['sha256']:raise RuntimeError('wrong upstream byte fingerprint for '+name)
        if name not in C.files or name=='24316.dat':
            C.files[name]=data.decode('utf-8-sig').splitlines()
            out[name]={'origin':source['origin'],'sha256':digest}
    return dict(inherited)|out

def local_parts(side):
    rows=[]
    def add(id,name,p,rot=I,color=71,role='frame'):
        rows.append((id,name,np.array(p,float),rot,color,role))
    for sign,tag in ((1,'P'),(-1,'N')):
        add(f'L-inner-{tag}','32056.dat',[32,0,6*sign],ELBOW,4)
        add(f'L-outer-{tag}','32056.dat',[24,0,10*sign],ELBOW,4)
        add(f'7L-cage-{tag}','32524.dat',[48,8,16*sign],RAIL,72)
    for u in (16.,24.):
        add(f'back-cross-{u:g}','3705.dat',[u,0,0],AZ,0)
        for sign,tag in ((1,'P'),(-1,'N')):
            add(f'back-collar-{u:g}-{tag}','32123a.dat',[u,0,14*sign])
    for u in (24.,32.,40.,64.,72.):
        add(f'rail-cross-{u:g}','3706.dat',[u,8,0],AZ,0)
        for sign,tag in ((1,'P'),(-1,'N')):
            add(f'rail-collar-{u:g}-{tag}','32123a.dat',[u,8,22*sign])
            if u==32.:add(f'spacer4-{u:g}-{tag}','32123a.dat',[u,8,10*sign])
            if u in (40.,64.,72.):add(f'spacer8-{u:g}-{tag}','3713.dat',[u,8,8*sign])
    for u in (32.,40.,64.,72.):
        add(f'axial-block-{u:g}','6536.dat',[u,0,0],I,72,'fixed-capture')
    add('main-positive-axle','24316.dat',[40.8,0,0],I,19,'captured-axle')
    add('pressure-dogbone','45590.dat',[48.,0,0],PAD,0,'rubber')
    add('rear-facing-rigid-stop','24316.dat',[67.2,0,0],REVERSE,19,'fixed-capture')
    add('stop-load-transfer-4mm','32123a.dat',[58.,0,0],S.M.BUSH_X,71,'fixed-capture')
    return rows

def _local_mesh(v):
    id,n,t,r,c,g=v
    return C.mesh(n)*.4@r.T+t

def _rubber_at(beta,sy=1):
    axes=M.rot_z(beta*sy)@np.diag([1.,sy,sy])
    root=np.array([M.PIVOT_X+M.MODULE_DX,M.JAW_Y*sy,0.])*.4
    v=next(r for r in local_parts(sy) if r[0]=='pressure-dogbone')
    return _local_mesh(v)@axes.T+root

def _pressure(mesh,sign):
    witness=[]
    for tri in mesh[(mesh[...,0].max(axis=1)>=-28.)&(mesh[...,0].min(axis=1)<=NARROW_PRESS_MIN)]:
        p=list(tri)
        for a,o,d in [(0,-28.,-1.),(0,NARROW_PRESS_MIN,1.),(2,-56/6,-1.),(2,56/6,1.)]:
            p=S.poly_clip(p,a,o,d)
        witness.extend(p)
    if not witness:return None
    q=min(witness,key=lambda x:float(sign*x[1]))
    return dict(gap_mm=float(sign*q[1]-28.),point_mm=q.tolist(),side=sign)

@lru_cache(None)
def closed_angle():
    assets()
    l,h=6.,15.
    for _ in range(34):
        m=(l+h)/2
        gap=_pressure(_rubber_at(math.radians(m)),1.)['gap_mm']
        if gap>-.30:h=m
        else:l=m
    return (l+h)/2

def _stroke(f):
    f=float(f)
    if not 0.<=f<=1.:raise ValueError('opening fraction must be [0,1]')
    c=M.cross_x_for_beta(math.radians(closed_angle()))-M.CROSS_CLOSED_X
    return float(c+f*(M.OPEN_S-c))

def contact(opening_fraction=0.):
    a=M.jaw_beta(_stroke(opening_fraction))
    return [_pressure(_rubber_at(a,sy),sy) for sy in (-1,1)]

def parts(arm='L',opening_fraction=0.,roll_deg=0.,coord='ldraw',include_fixed=False):
    assets()
    arm=arm.upper();yaw=M.ARM_ROT[arm]
    world=I if coord=='ldraw' else S.VIEW if coord=='viewer' else None
    if world is None:raise ValueError('coord')
    f=_stroke(opening_fraction);a=float(roll_deg)
    if not math.isfinite(a):raise ValueError('non-finite roll')
    old=[(i,p) for i,p in enumerate(C.module(f,a),1) if p.note not in S.FORK_NOTES and (include_fixed or p.head)]
    res=[]
    for i,p in old:
        r=world@yaw@p.rot;t=world@yaw@(p.pos*.4)
        res.append(dict(id=f'{arm}-{i:03d}',part_id=p.name,arm=arm,source='frozen-stock-native',group='old-support',
                    material='hard',origin_mm=t,rotation=r,color=p.color,rotating=bool(p.head),
                    triangles_mm=C.mesh(p.name)*.4@r.T+t))
    rr=M.rot_x(a);theta=M.jaw_beta(f)
    for sy,side in ((1,'lower'),(-1,'upper')):
        m=M.rot_z(theta*sy)@np.diag([1.,sy,sy])
        root=np.array([M.PIVOT_X+M.MODULE_DX,M.JAW_Y*sy,0.])*.4
        for id,name,off,rot,color,role in local_parts(sy):
            r=world@yaw@rr@m@rot
            t=world@yaw@rr@(root+m@off)
            res.append(dict(id=f'{arm}-B2-{side}-{id}',part_id=name,arm=arm,source='official native LDraw geometry',
                    group='stock-front',material='rubber' if role=='rubber' else 'hard',
                    origin_mm=t,rotation=r,color=color,rotating=True,role=role,
                    triangles_mm=C.mesh(name)*.4@r.T+t))
    return res

def capture():
    assets()
    index={v[0]:v for v in local_parts(1)}
    def interval(a,i):return [float(a[...,i].min()),float(a[...,i].max())]
    m=_local_mesh(index['main-positive-axle'])
    s=_local_mesh(index['rear-facing-rigid-stop'])
    axle=interval(m,0); stopper=interval(s,0)
    # Old 32524's +u face at -64+27.6 placed on the same articulated jaw.
    p=C.mesh('32524.dat')*.4
    rear=float(p[...,2].max())
    # Active axle cap at u52..52.8, limit pad moves relative to retained root.
    rear_travel=axle[0]-rear;forward_travel=stopper[0]-axle[1]
    # u32 seat spans [28,36]; remaining cylinder integration after worst migration.
    return dict(active24316_u_mm=axle, secondary24316_u_mm=stopper,rear_solid_face_u_mm=rear,
                rear_wall='original stock 32524 front convex nose; common jaw frame',
                forward_wall='secondary reversed 24316 shoulder, native reduced half bush u56..60 in compression against 6536 u60 face; the auxiliary axle does not act via axial friction',
                upper_axles_orthogonal_y_offset_mm=8.,
                transverse_noninterference_y_mm=8.-2.4001-2.4001,
                max_backward_motion_mm=rear_travel,max_forward_motion_mm=forward_travel,
                max_captive_end_play_total_mm=rear_travel+forward_travel,
                min_forward_capture_seat_overlap_mm=36.-max(28.,axle[0]+forward_travel),
                second_capture_seat_overlap_mm=8.,nominal_outward_inner_support_force_path='Positive shoulder axial load into captive spacer, native cross-block face, W pins, two U-spaced rail roots; rear load into original jaw nose.',
                no_tooling='Unmodified parts only, front cage lifts sideways after transverse W axles are removed.',
                rear_attachment_gate='Requires exact coiled assembly and independent whole-arm intersection audit; do not treat ideal axial kinematics as physical retention acceptance.',
                pad_retention='Main shoulder blocks rubber motion forward; stock 6536 end face at u44 blocks rubber moving back relative to shaft socket; unacceptable free pad motion relative to nominal tile location is a separate gate.',
                geometry_only_release=False)

def mpd(path,opening_fraction=0.,roll_deg=0.):
    rows=parts(opening_fraction=opening_fraction,roll_deg=roll_deg,include_fixed=True)
    line=lambda p:'1 '+str(p['color'])+' '+' '.join(f'{v:.10g}' for v in np.r_[p['origin_mm']/.4,p['rotation'].ravel()])+' '+p['part_id']
    raw=json.loads((S.BASE/'mechanical/inputs/asset-order.json').read_text())
    raw=list(dict.fromkeys(raw+list(assets())))
    lines=['0 FILE B2-cage.ldr','0 NOMINAL OEM CAPTURE CONCEPT - DO NOT POWER']
    lines.extend(line(x) for x in rows)
    for n in raw:lines+=['0 FILE '+n,*C.files[n]]
    path.write_text('\n'.join(lines)+'\n')

def produce(out):
    out.mkdir(parents=True,exist_ok=True)
    ps=parts(include_fixed=True)
    info=dict(variant=VARIANT,geometry_only_release=False,stock_tip_per_finger=dict(sorted(Counter(x[1] for x in local_parts(1)).items())),
              closed_angle_deg=closed_angle(),absolute_stroke_at_closed_mm=_stroke(0.)*.4,
              fully_open_stroke_mm=OPEN_STROKE_MM,pad_contact=contact(),open_contact=contact(1),
              moving_instances=sum(x['rotating'] for x in ps),one_arm_instances=len(ps),capture=capture(),assets=assets())
    (out/'B2-model.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
    for key,f,r in [('closed',0,0),('open',1,0),('quarter',0,90),('half',0,180)]:
        mpd(out/f'B2-{key}.mpd',f,r)
    print(json.dumps({k:info[k] for k in ('closed_angle_deg','one_arm_instances','capture')},ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE/'models')
    produce(parser.parse_args().out)
