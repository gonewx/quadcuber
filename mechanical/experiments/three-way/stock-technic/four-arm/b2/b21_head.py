"""Unmodified 5713 cross-pinned B2.1 CAD: a separately frozen, unpowered candidate."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import argparse
import json
import numpy as np
import b2_head as B

HERE=Path(__file__).resolve().parent
VARIANT='B21-cross-pin'
STOCK_CAD='https://library.ldraw.org/library/official/parts/5713.dat'
RX90=np.array([[1.,0,0],[0,0,-1],[0,1,0]])
EXCLUDE=('axial-block-32',
         'main-positive-axle','rear-facing-rigid-stop','stop-load-transfer-4mm','axial-block-72',
         'rail-cross-72','rail-collar-72-','spacer8-72-')
SHA5713='48bc2c7be9c73eaf41c0df4476dbf7e028d093a2540ec8410e3b34d59b46295b'
OPEN_STROKE_MM=B.OPEN_STROKE_MM
closed_angle=B.closed_angle
contact=B.contact

@lru_cache(None)
def assets():
    result=dict(B.assets())
    f=HERE/'b21-assets'/'5713.dat'
    data=f.read_bytes()
    digest=sha256(data).hexdigest()
    if digest!=SHA5713:
        raise RuntimeError('Wrong raw LDraw 5713 revision')
    result['5713.dat']={'source':STOCK_CAD,'sha256':digest}
    B.C.files['5713.dat']=data.decode('utf-8-sig').splitlines()
    B.C.mesh('5713.dat')  # Resolve every recursive stock primitive; no fallback geometry.
    return result

def local_parts():
    rows=[p for p in B.local_parts(1) if not p[0].startswith(EXCLUDE)]
    for tag,name,origin,rot,color,role in [
            ('positive-root-5713','5713.dat',[32,0,0],RX90,19,'cross-captured-axle'),
            ('cross-retention-pin','3705.dat',[32,0,0],B.AZ,0,'cross-retention-pin'),
            ('cross-pin-collar-P','32123a.dat',[32,0,10],B.I,71,'fixed-capture'),
            ('cross-pin-collar-N','32123a.dat',[32,0,-10],B.I,71,'fixed-capture'),
            ('pad-capture-inner-stop','32123a.dat',[54,0,0],B.M.BUSH_X,71,'fixed-capture'),
            ('pad-capture-outer-stop','32123a.dat',[58,0,0],B.M.BUSH_X,71,'fixed-capture')]:
        rows.append((tag,name,np.array(origin,dtype=float),rot,color,role))
    return rows

def parts(arm='L',opening_fraction=0.,roll_deg=0.,coord='ldraw',include_fixed=False):
    assets()
    old=[p for p in B.parts(arm,opening_fraction,roll_deg,coord,include_fixed) if p['group']!='stock-front']
    yaw=B.M.ARM_ROT[arm.upper()]
    world=B.I if coord=='ldraw' else B.S.VIEW if coord=='viewer' else None
    f=B._stroke(opening_fraction); rr=B.M.rot_x(roll_deg); theta=B.M.jaw_beta(f)
    for sy,side in ((1,'lower'),(-1,'upper')):
        m=B.M.rot_z(theta*sy)@np.diag([1.,sy,sy])
        root=np.array([B.M.PIVOT_X+B.M.MODULE_DX,B.M.JAW_Y*sy,0.])*.4
        for id,n,t,r,c,role in local_parts():
            r=world@yaw@rr@m@r; t=world@yaw@rr@(root+m@t)
            old.append(dict(id=f'{arm.upper()}-B21-{side}-{id}',part_id=n,arm=arm.upper(),
                source='official LDraw mesh of LEGO OEM part',group='stock-front',
                material='rubber' if role=='rubber' else 'hard',origin_mm=t,rotation=r,color=c,
                rotating=True,role=role,triangles_mm=B.C.mesh(n)*.4@r.T+t))
    return old

def geometry():
    assets()
    meshes={p[0]:B._local_mesh(p) for p in local_parts()}
    def hard_extent(id,axis=0):
        g=meshes[id][...,axis]
        return [float(g.min()),float(g.max())]
    d={name:hard_extent(name) for name in ['positive-root-5713','cross-retention-pin','axial-block-40',
                 'pressure-dogbone','pad-capture-inner-stop','pad-capture-outer-stop','axial-block-64']}
    return dict(status='CAD candidate, no hardware release',u_intervals_mm=d,
         straight_axis_pin_support_w_mm=hard_extent('cross-retention-pin',2),
         rear_pad_axial_stop_u_mm=d['axial-block-40'][1],
         front_pad_shim_train_u_mm=[d['pad-capture-inner-stop'][0],d['pad-capture-outer-stop'][1]],
         front_rigid_bulkhead_u_mm=d['axial-block-64'][0],
         two_outer_rail_attachment_centers_u_mm=[24.,32.],
         transverse_rail_axis_to_native_5713_min_gap_mm=float(meshes['rail-cross-32'][...,1].min()-meshes['positive-root-5713'][...,1].max()),
         nominal_axial_face_stack_gap_mm=d['axial-block-64'][0]-d['axial-block-40'][1]-
             ((d['pressure-dogbone'][1]-d['pressure-dogbone'][0])+
              (d['pad-capture-inner-stop'][1]-d['pad-capture-inner-stop'][0])+
              (d['pad-capture-outer-stop'][1]-d['pad-capture-outer-stop'][0])),
         load_path='Rubber eye between U40 6536 and paired 32123a compression sleeves, bearing on U64 6536. 5713 dedicated transverse bore is positively cross-pinned by 3705 between original outer ears; W pin end collars still require bench no-walk proof.',
         geometry_only_release=False,
         limitations='No measured LEGO axial tolerances, assembly force, rubber strain, grip, powered operation, whole-machine clearance, or cross-pin stop endurance.')

def export(out):
    assets()
    out.mkdir(parents=True,exist_ok=True)
    ps=parts(include_fixed=True)
    json_out=dict(variant=VARIANT,**geometry(),closed_angle_deg=closed_angle(),contact=contact(),
        unique_tip_count=len(local_parts()),tip_instances_per_finger=dict(sorted(Counter(x[1] for x in local_parts()).items())),
        complete_one_arm_instances=len(ps),rotating_instances=sum(p['rotating'] for p in ps),sources=assets())
    (out/'B21-model.json').write_text(json.dumps(json_out,ensure_ascii=False,indent=2)+'\n')
    keys=list(dict.fromkeys(json.loads((B.S.BASE/'mechanical/inputs/asset-order.json').read_text())+list(assets())))
    for name,f,angle in [('closed',0.,0.),('open',1.,0.),('quarter',0.,90.),('half',0.,180.)]:
        pset=parts(opening_fraction=f,roll_deg=angle,include_fixed=True)
        first=['0 FILE B21-cross-pin.ldr','0 CAD ONLY. THIS MODEL DOES NOT AUTHORIZE MOTION']
        txt=first+['1 '+str(p['color'])+' '+' '.join(f'{v:.10g}' for v in np.r_[p['origin_mm']/.4,p['rotation'].ravel()])+' '+p['part_id'] for p in pset]
        for n in keys:txt+=['0 FILE '+n,*B.C.files[n]]
        (out/f'B21-{name}.mpd').write_text('\n'.join(txt)+'\n')
    print(json.dumps({k:json_out[k] for k in ['u_intervals_mm','nominal_axial_face_stack_gap_mm','unique_tip_count','complete_one_arm_instances','rotating_instances']},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'b21-models')
    export(p.parse_args().out)
