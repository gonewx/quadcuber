"""B3: OEM-only shorter 5713 capture, independent from frozen B2/B2.1."""
from collections import Counter
import argparse
import json
from pathlib import Path
import numpy as np
import b2_head as B
import b21_head as D
import b2_fit as F

HERE=Path(__file__).resolve().parent
VARIANT='B3-short-cross-pin'
OPEN_STROKE_MM=D.OPEN_STROKE_MM
closed_angle=D.closed_angle
assets=D.assets
contact=D.contact

def local_parts():
    result=[]
    for tag,n,t,r,k,g in D.local_parts():
        if tag.startswith('pad-capture-'):
            continue
        if tag.startswith('7L-cage-'):
            tag=tag.replace('7L','5L')
            n='32316.dat'
            t=t+[-8.,0.,0.]
        elif tag.endswith('-64') or '-64-' in tag:
            tag=tag.replace('-64','-56')
            t=t+[-8.,0.,0.]
        result.append((tag,n,t,r,k,g))
    return result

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
            old.append(dict(id=f'{arm.upper()}-B3-{side}-{id}',part_id=n,arm=arm.upper(),
                source='official LDraw mesh of LEGO OEM part',group='stock-front',
                material='rubber' if role=='rubber' else 'hard',origin_mm=t,rotation=r,color=c,
                rotating=True,role=role,triangles_mm=B.C.mesh(n)*.4@r.T+t))
    return old

def geometry():
    assets()
    a={p[0]:B._local_mesh(p) for p in local_parts()}
    original={p[0]:B._local_mesh(p) for p in D.local_parts()}
    meshes=[a['axial-block-40'],a['axial-block-56'],a['pressure-dogbone'],a['positive-root-5713']]
    im=lambda x:[float(x[...,0].min()),float(x[...,0].max())]
    intervals=dict(zip(('rear_seat','front_seat','pad','5713'),(im(z) for z in meshes)))
    front_face,area=F.planar_face(a['axial-block-56'],52.)
    rubber_face,ra=F.planar_face(a['pressure-dogbone'],52.)
    candidates=[(2.8,0.),(2.7,.3),(0.,2.8),(-2.8,0.)]
    return dict(model=VARIANT,ready=False,fit_geometry_only=True,
        axial_intervals_mm=intervals,original_b21_rail_tip_u_mm=im(original['7L-cage-P'])[1],
        b3_rail_tip_u_mm=im(a['5L-cage-P'])[1],
        axial_pad_cage_nominal_gap_mm=intervals['front_seat'][0]-intervals['rear_seat'][1]-
          (intervals['pad'][1]-intervals['pad'][0]),
        remaining_front_support_engagement_mm=intervals['5713'][1]-intervals['front_seat'][0],
        native_front_stop_join=dict(from_parts=['45590','6536'],plane_u_mm=52.,
            planar_face_area_mm2=[ra,area],shared_points_vw_mm=[x for x in candidates if F.inside_projection(rubber_face,*x) and F.inside_projection(front_face,*x)]),
        root_notes="Keep 5713 W cross pin and V+8 two attachment stations U24/U32. B3 removes B2.1's two 32123a axial sleeves, replacing them with a directly contacted front 6536 body. Its central bore has real U-axis overlap, so slide the front block along U over the axle, never insert from W; install closure W axle and side rail last.",
        installation_fail_closed="Axial capture faces are nominally coincident. Unforced physical seating and W cross-pin retention are unknown. No whole-rig, force, friction, pressure or durability passed by this file.")
 
def export(out):
    assets()
    out.mkdir(parents=True,exist_ok=True)
    ps=parts(include_fixed=True)
    j=dict(**geometry(),closed_angle_deg=closed_angle(),contact=contact(),
        unique_tip_count=len(local_parts()),tip_instances_per_finger=dict(sorted(Counter(x[1] for x in local_parts()).items())),
        complete_one_arm_instances=len(ps),rotating_instances=sum(p['rotating'] for p in ps),sources=assets())
    (out/'B3-model.json').write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
    keys=list(dict.fromkeys(json.loads((B.S.BASE/'mechanical/inputs/asset-order.json').read_text())+list(assets())))
    for name,f,angle in [('closed',0.,0.),('open',1.,0.),('quarter',0.,90.),('half',0.,180.)]:
        ps=parts(opening_fraction=f,roll_deg=angle,include_fixed=True)
        hdr=['0 FILE B3-short-cross-pin.ldr','0 CAD ONLY. THIS MODEL DOES NOT AUTHORIZE MOTION']
        txt=hdr+['1 '+str(p['color'])+' '+' '.join(f'{v:.10g}' for v in np.r_[p['origin_mm']/.4,p['rotation'].ravel()])+' '+p['part_id'] for p in ps]
        for n in keys:txt+=['0 FILE '+n,*B.C.files[n]]
        (out/f'B3-{name}.mpd').write_text('\n'.join(txt)+'\n')
    print(json.dumps({k:j[k] for k in ['axial_intervals_mm','original_b21_rail_tip_u_mm','b3_rail_tip_u_mm','native_front_stop_join','unique_tip_count','complete_one_arm_instances','rotating_instances']},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'b3-models')
    export(p.parse_args().out)
