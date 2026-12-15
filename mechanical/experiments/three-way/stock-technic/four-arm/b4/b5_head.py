"""B5: OEM 5L jaw backbone on the original pivot; true B4 compact capture shifted radially 8 mm."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import argparse
import json
import math
import numpy as np
import b4_head as A

B,D,F=A.B,A.D,A.F
HERE=Path(__file__).resolve().parent
VARIANT='B5-recessed-5713'
OPEN_STROKE_MM=A.OPEN_STROKE_MM
assets=A.assets

def local_parts():
    return [(tag,n,t+[-8.,0.,0.],r,c,g) for tag,n,t,r,c,g in A.local_parts()]

def pad_at(beta,sy):
    m=B.M.rot_z(beta*sy)@np.diag([1.,sy,sy])
    root=np.array([B.M.PIVOT_X+B.M.MODULE_DX,B.M.JAW_Y*sy,0.])*.4
    row=next(p for p in local_parts() if p[0]=='pressure-dogbone')
    return B._local_mesh(row)@m.T+root

@lru_cache(None)
def closed_angle():
    assets()
    l,h=9.,15.
    for _ in range(34):
        m=(l+h)/2
        if B._pressure(pad_at(math.radians(m),1),1)['gap_mm']>-.30:
            h=m
        else:
            l=m
    return (l+h)/2

def stroke(f):
    f=float(f)
    if not 0<=f<=1:
        raise ValueError('opening fraction')
    c=B.M.cross_x_for_beta(math.radians(closed_angle()))-B.M.CROSS_CLOSED_X
    return c+f*(B.M.OPEN_S-c)

def contact(opening_fraction=0.):
    a=B.M.jaw_beta(stroke(opening_fraction))
    return [B._pressure(pad_at(a,sy),sy) for sy in (-1,1)]

def parts(arm='L',opening_fraction=0.,roll_deg=0.,coord='ldraw',include_fixed=False):
    assets()
    f=stroke(opening_fraction); s0=B._stroke(0.)
    same_frac=(f-s0)/(B.M.OPEN_S-s0)
    old=[p for p in A.parts(arm,same_frac,roll_deg,coord,include_fixed) if p['group']!='stock-front']
    jaw_count=0
    for p in old:
        if p['id'].endswith(('-121','-129')):
            assert p['part_id']=='32524.dat'
            p['part_id']='32316.dat'; p['group']='stock-front'; p['role']=p['note']='OEM jaw backbone replacement'
            p['triangles_mm']=B.C.mesh(p['part_id'])*.4@p['rotation'].T+p['origin_mm']
            p['id']=f"{arm.upper()}-B5-short-backbone-{p['id'][-3:]}"
            jaw_count+=1
    assert jaw_count==2
    yaw=B.M.ARM_ROT[arm.upper()]
    world=B.I if coord=='ldraw' else B.S.VIEW if coord=='viewer' else None
    rr=B.M.rot_x(roll_deg); theta=B.M.jaw_beta(f)
    for sy,side in ((1,'lower'),(-1,'upper')):
        m=B.M.rot_z(theta*sy)@np.diag([1.,sy,sy])
        root=np.array([B.M.PIVOT_X+B.M.MODULE_DX,B.M.JAW_Y*sy,0.])*.4
        for id,n,t,r,c,role in local_parts():
            r=world@yaw@rr@m@r; t=world@yaw@rr@(root+m@t)
            old.append(dict(id=f'{arm.upper()}-B5-{side}-{id}',part_id=n,arm=arm.upper(),
                source='official LDraw mesh of LEGO OEM part',group='stock-front',
                material='rubber' if role=='rubber' else 'hard',origin_mm=t,rotation=r,color=c,
                note=role,rotating=True,role=role,triangles_mm=B.C.mesh(n)*.4@r.T+t))
    return old

def geometry():
    assets()
    indexed={p[0]:B._local_mesh(p) for p in local_parts()}
    ui=lambda z:[float(z[...,0].min()),float(z[...,0].max())]
    cap={tag:ui(indexed[tag]) for tag in ('positive-root-5713','pressure-dogbone','outer-seat','inner-seat')}
    u_pts={}
    for ua,a,b in [(36.,'inner-seat','pressure-dogbone'),(44.,'pressure-dogbone','outer-seat')]:
        x,_=F.planar_face(indexed[a],ua);y,_=F.planar_face(indexed[b],ua)
        u_pts[str(ua)]=[x0 for x0 in [(2.8,0.),(0.,2.8),(2.7,.3),(-2.8,0.)] if F.inside_projection(x,*x0) and F.inside_projection(y,*x0)]
    return dict(variant=VARIANT,release=False,front_module_radially_recessed_mm=8.,
        backbone_change='32524→32316 5L only at original -121/-129 with unchanged articulation pose. Original W pivot U0 and fore-aft link center U−16 remain; U8/U16 are the new distal root mounts.',
        moving_tip_native_U_extrema=cap,
        axis_to_short_backbone_gap_mm=cap['positive-root-5713'][0]-ui(B.C.mesh('32316.dat')*.4@B.RAIL.T)[1],
        all_front_native_W_envelope_mm=A.geometry()['front_U_gt50_max_envelope_W_mm'],
        closed_angle_deg=closed_angle(),closed_stroke_mm=stroke(0.)*.4,closed_contact=contact(),open_contact=contact(1),
        axial_face_shared_points=u_pts,work_constraint='No operational authorization. New W front 2L cross pin transfers U load but may creep along W; release must remain fenced. The 45590 rubber neck can twist. Do not reuse any older PWM or grip cue.',
        operating_edge='Pad radial x projection shifts nearer the cube edge. Test actual block height, chamfer contact footprint, centering pressure and both axes under load before reconsidering.')

def produce(out):
    assets();out.mkdir(parents=True,exist_ok=True)
    p=parts(include_fixed=True)
    g=dict(**geometry(),tip_parts=dict(Counter([z[1] for z in local_parts()]+['32316.dat'])),
           complete_one_arm_instances=len(p),rotating_instances=sum(x['rotating'] for x in p),sources=assets())
    (out/'B5-model.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n')
    keys=list(dict.fromkeys(json.loads((B.S.BASE/'mechanical/inputs/asset-order.json').read_text())+list(assets())))
    for name,f,angle in [('closed',0.,0.),('open',1.,0.),('quarter',0.,90.),('half',0.,180.)]:
        ps=parts(opening_fraction=f,roll_deg=angle,include_fixed=True)
        hdr=['0 FILE B5-recessed-5713.ldr','0 CAD SCREEN ONLY. NO POWER']
        txt=hdr+['1 '+str(p['color'])+' '+' '.join(f'{v:.10g}' for v in np.r_[p['origin_mm']/.4,p['rotation'].ravel()])+' '+p['part_id'] for p in ps]
        for n in keys:txt+=['0 FILE '+n,*B.C.files[n]]
        (out/f'B5-{name}.mpd').write_text('\n'.join(txt)+'\n')
    print(json.dumps({k:g[k] for k in ('axis_to_short_backbone_gap_mm','closed_angle_deg','closed_stroke_mm','closed_contact','open_contact','complete_one_arm_instances','rotating_instances')},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'b5-models')
    a=p.parse_args();produce(a.out)
