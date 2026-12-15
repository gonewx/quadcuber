"""B4: narrow original 4L cheeks, no outer 5L cage; only a CAD study."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2'))
import b2_head as B
import b2_fit as F
import b21_head as D

VARIANT='B4-narrow-cheeks'
assets=D.assets
OPEN_STROKE_MM=D.OPEN_STROKE_MM
closed_angle=D.closed_angle
contact=D.contact
def local_parts():
    rows=[]
    def add(tag,n,t,r=B.I,c=71,g='structure'):
        rows.append((tag,n,np.asarray(t,dtype=float),r,c,g))
    for sw,s in [(1,'P'),(-1,'N')]:
        add(f'root-ear-{s}','32056.dat',[32,0,10*sw],B.ELBOW,4)
        add(f'4L-cheek-{s}','32449.dat',[44,8,6*sw],B.RAIL,4)
    for u in (16,24,32):
        add(f'root-cross-{u}','3705.dat',[u,0,0],B.AZ,0,'root-through-pin')
        for sw,s in [(1,'P'),(-1,'N')]:
            add(f'root-spacer-{u}-{s}','32123a.dat',[u,0,6*sw])
            add(f'root-end-{u}-{s}','32123a.dat',[u,0,14*sw])
    add('cheek-cross-at-32','3705.dat',[32,8,0],B.AZ,0)
    add('cheek-center-at-32','3713.dat',[32,8,0],B.I,71)
    add('cheek-cross-at-40','4519.dat',[40,8,0],B.AZ,0)
    for sw,s in [(1,'P'),(-1,'N')]:
        add(f'cheek-retain32-{s}','32123a.dat',[32,8,14*sw])
        add(f'cheek-retain40-{s}','32123a.dat',[40,8,10*sw])
    add('front-flush-through-W','32062.dat',[56,8,0],B.AZ,0,'W-clutch-needs-independent-retention')
    add('outer-seat','6536.dat',[56,0,0],B.I,72,'axial-pad-stop')
    add('inner-seat','6536.dat',[40,0,0],B.I,72,'axial-pad-stop')
    add('positive-root-5713','5713.dat',[32,0,0],D.RX90,19,'cross-captured-axle')
    add('pressure-dogbone','45590.dat',[48,0,0],B.PAD,0,'rubber')
    return rows

def parts(arm='L',opening_fraction=0.,roll_deg=0.,coord='ldraw',include_fixed=False):
    assets()
    old=[p for p in D.parts(arm,opening_fraction,roll_deg,coord,include_fixed) if p['group']!='stock-front']
    yaw=B.M.ARM_ROT[arm.upper()]
    world=B.I if coord=='ldraw' else B.S.VIEW if coord=='viewer' else None
    f=B._stroke(opening_fraction); rr=B.M.rot_x(roll_deg); theta=B.M.jaw_beta(f)
    for sy,side in ((1,'lower'),(-1,'upper')):
        m=B.M.rot_z(theta*sy)@np.diag([1.,sy,sy])
        root=np.array([B.M.PIVOT_X+B.M.MODULE_DX,B.M.JAW_Y*sy,0.])*.4
        for id,n,t,r,c,role in local_parts():
            r=world@yaw@rr@m@r; t=world@yaw@rr@(root+m@t)
            old.append(dict(id=f'{arm.upper()}-B4-{side}-{id}',part_id=n,arm=arm.upper(),
                source='official LDraw mesh of LEGO OEM part',group='stock-front',
                material='rubber' if role=='rubber' else 'hard',origin_mm=t,rotation=r,color=c,
                note=role,rotating=True,role=role,triangles_mm=B.C.mesh(n)*.4@r.T+t))
    return old

def geometry():
    assets()
    a={p[0]:B._local_mesh(p) for p in local_parts()}
    vals=[]
    for k,g in a.items():
        if float(g[...,0].max())>50:
            vals.append((k,float(g[...,2].min()),float(g[...,2].max())))
    pts={}
    for a_id,b_id,u in [('inner-seat','pressure-dogbone',44.),('pressure-dogbone','outer-seat',52.)]:
        x,_=F.planar_face(a[a_id],u); y,_=F.planar_face(a[b_id],u)
        pts[str(u)]=[vw for vw in [(2.8,0.),(0.,2.8),(2.7,.3),(-2.8,0.)] if F.inside_projection(x,*vw) and F.inside_projection(y,*vw)]
    return dict(status='nominal, not staffed for any powered motion',
        front_U_gt50_true_native_W_extrema_by_part_mm=vals,
        front_U_gt50_max_envelope_W_mm=max(x[2] for x in vals)-min(x[1] for x in vals),
        nominal_stack_mm=[44.,52.],actual_face_points_in_common_vw_mm=pts,
        contact=contact(),closed_angle_deg=closed_angle(),
        root_geometry='Original jaw and two U-spaced connections U16/U24; fork ear at U32 supports genuine W through-pin in 5713. The narrowed 32449 cheeks start U32 V+8; the U40 keyed seat coupled to 5713 gives a second non-collinear anti-pivot path. The U56 6536 seat directly captures the rubber eye against the rear U40 seat. No claim about real stiffness or practical insertion.',
        caveat='32062 front W-axis is flush, engaging the actual keyholes in both thin cheeks. Axial U loads are carried in W cross-pin shear; along W the pin is friction held, not independently positively captive. If it backs out the front seat can fail. Production stop is not offered.',
        release=False)

def produce(out):
    assets();out.mkdir(parents=True,exist_ok=True)
    p=parts(include_fixed=True)
    g=dict(model=VARIANT,**geometry(),tip_parts=dict(Counter(z[1] for z in local_parts())),
           complete_one_arm_instances=len(p),rotating_instances=sum(x['rotating'] for x in p),sources=assets())
    (out/'B4-model.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n')
    keys=list(dict.fromkeys(json.loads((B.S.BASE/'mechanical/inputs/asset-order.json').read_text())+list(assets())))
    for name,f,angle in [('closed',0.,0.),('open',1.,0.),('quarter',0.,90.),('half',0.,180.)]:
        ps=parts(opening_fraction=f,roll_deg=angle,include_fixed=True)
        hdr=['0 FILE B4-narrow-cheeks.ldr','0 CAD SCREEN ONLY. NO POWER']
        txt=hdr+['1 '+str(p['color'])+' '+' '.join(f'{v:.10g}' for v in np.r_[p['origin_mm']/.4,p['rotation'].ravel()])+' '+p['part_id'] for p in ps]
        for n in keys:txt+=['0 FILE '+n,*B.C.files[n]]
        (out/f'B4-{name}.mpd').write_text('\n'.join(txt)+'\n')
    print(json.dumps({k:g[k] for k in ('front_U_gt50_max_envelope_W_mm','complete_one_arm_instances','rotating_instances')},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'models')
    a=p.parse_args();produce(a.out)
