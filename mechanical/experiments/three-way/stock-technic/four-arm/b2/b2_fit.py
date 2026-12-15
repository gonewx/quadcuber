"""Reproduce B2 captive-axis edge cases from native OEM LDraw meshes.

Rigid geometry, sampled moves, zero production/physical authorization.
Use --same-arm to run the independent source tree triangle comparator.
"""
from __future__ import annotations
import argparse
from itertools import combinations
import json
from pathlib import Path
import sys
import numpy as np
import b2_head as B

def pressure_shift(delta):
    a=np.deg2rad(B.closed_angle())
    results=[]
    for sy in (-1,1):
        unit=np.array([np.cos(a),sy*np.sin(a),0.])
        verts=B._rubber_at(a,sy)+float(delta)*unit
        record=B._pressure(verts,sy)
        footprints=[]
        for tri in verts[(verts[...,0].max(axis=1)>=-28)&(verts[...,0].min(axis=1)<=B.NARROW_PRESS_MIN)&(np.min(sy*verts[...,1],axis=1)<=28)]:
            q=list(tri)
            for axis,edge,side in [(0,-28,-1),(0,B.NARROW_PRESS_MIN,1),(2,-56/6,-1),(2,56/6,1),(1,sy*28,sy)]:
                q=B.S.poly_clip(q,axis,edge,side)
            footprints.extend(q)
        q=np.asarray(footprints)
        record['ideal_intersection_contact_box_mm']=None if not len(q) else {
            'u_world_x_minmax': [float(q[:,0].min()),float(q[:,0].max())],
            'w_world_z_minmax': [float(q[:,2].min()),float(q[:,2].max())],
            'target_layer_covers_pressure_projection': True,
        }
        results.append(record)
    return results

def planar_face(mesh,center):
    mask=np.all(abs(mesh[...,0]-center)<1e-7,axis=1)
    q=mesh[mask]
    return q, float(0.5*np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1).sum())

def inside_projection(poly,u,w):
    yz=poly[:,:,1:]
    c=np.array([u,w])-yz
    e=np.roll(yz,-1,axis=1)-yz
    vals=e[:,:,0]*c[:,:,1]-e[:,:,1]*c[:,:,0]
    return bool(np.any(np.all(vals>=-1e-8,axis=1)|np.all(vals<=1e-8,axis=1)))

def geometry():
    B.assets()
    c=B.capture()
    down=-c['max_backward_motion_mm']; up=c['max_forward_motion_mm']
    alpha=np.sin(np.deg2rad(B.closed_angle()))
    pressure_base=pressure_shift(0.)[0]['gap_mm']
    positive_no_contact=-pressure_base/alpha
    positive_margin=(-.15-pressure_base)/alpha
    stock={v[0]:B._local_mesh(v) for v in B.local_parts(1)}
    faces=[]
    planes=(('two-nominal-front-cap-faces','main-positive-axle',52.8,'rear-facing-rigid-stop',55.2),(
        'reverse-cap-to-compression-spacer','rear-facing-rigid-stop',56.,'stop-load-transfer-4mm',56.),(
        'compression-spacer-to-retaining-seat','stop-load-transfer-4mm',60.,'axial-block-64',60.))
    for label,left,u,right,v in planes:
        a,aa=planar_face(stock[left],u); b,bb=planar_face(stock[right],v)
        # Noncenter samples avoid the cross bore of the annular faces.
        sample=[2.8,0.]
        faces.append(dict(join=label,from_id=left,to_id=right,uplanes_mm=[u,v],individual_area_mm2=[aa,bb],
                          overlap_point_vw_mm=sample,in_both_faces=inside_projection(a,*sample) and inside_projection(b,*sample)))
    return dict(status='captive but loses grip at allowed forward end; never powered',nominal_closed_angle_deg=B.closed_angle(),
                capture=c,axial_only_geometric_stop_faces=faces,nominal_max_forward_to_first_separation_mm=positive_no_contact,
                nominal_max_forward_for_0p15mm_overlap_mm=positive_margin,
                shifts=[dict(shift_plus_U_mm=float(d),faces=pressure_shift(d)) for d in (down,0.,.9,1.4,positive_no_contact,up)],
                partial_stock_shim_rejection={
                    'stock_part':'32123a.dat','original_nominal_axial_width_mm':4.,'total_clear_gap_mm':up-down,
                    'front_only_axial_interference_mm':4.-up,'rear_only_axial_interference_mm':4.+down,
                    'minimum_overconstraint_if_any_placement_split_mm':4.-(up-down),
                    'required_front_stop_min_advance_mm':up-positive_margin,
                },
                limitations=['Rigid registered triangle meshes; overlap is virtual compression and not force.',
                    'Models the worst permitted co-translation of axle and rubber, not the probability of this motion.',
                    'Full-machine clearances and assembly ingress are distinct.',
                    'The near-tip 45590 cross-lobe key does not establish rubber neck torque, shear, fatigue or pull-out.',
                    'No sensor proof, play under load, strength, effective pressure, friction or LEGO article dimensions measured.'])

def scan_same_arm(sweep_tools,model=B):
    family=sweep_tools/'sweep_assembly.py'
    if not family.is_file():
        raise FileNotFoundError('sweep_assembly.py at path: '+str(family))
    sys.path.insert(0,str(family.parent))
    sys.path.insert(0,str(Path(B.S.BASE)/'mechanical'))
    import sweep_assembly as tree
    shapes=[]
    pin_mates=[]
    for frac in np.linspace(0.,1.,21):
        ps=model.parts(opening_fraction=frac,include_fixed=True)
        q=[(v,v['triangles_mm'].min(axis=(0,1)),v['triangles_mm'].max(axis=(0,1))) for v in ps]
        for (a,x,y),(b,p,r) in combinations(q,2):
            if a['group']==b['group'] or float(np.min(np.minimum(y,r)-np.maximum(x,p)))<=1e-5:
                continue
            ids=[a['id'],b['id']]
            if pair:=tree.mesh_cross(a['triangles_mm'],b['triangles_mm']):
                pt,i,j=pair
                shapes.append(dict(parts=ids,sample=float(frac),witness_mm=pt.tolist(),triangles=[int(i),int(j)]))
            if a['part_id']=='32524.dat' and b['id'].endswith(('back-cross-16','back-cross-24')) and ids not in pin_mates:
                pin_mates.append(ids)
    return dict(samples=21,phase='nominal jaw transition only, canonical L, fixed roll 0',
        type='strict native surface crossing after AABB; excludes between nominal samples and nested solids',
        crossings=shapes,expected_back_pins=pin_mates,readiness=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--same-arm',action='store_true')
    p.add_argument('--sweep-tools',type=Path,default=B.HERE.parent.parent/'two')
    p.add_argument('-o','--out',type=Path)
    a=p.parse_args()
    x=geometry()
    if a.same_arm:
        x['same_arm_static_mesh']=scan_same_arm(a.sweep_tools)
    doc=json.dumps(x,indent=2,ensure_ascii=False)+'\n'
    if a.out:
        dest=a.out.with_suffix('.tmp')
        dest.write_text(doc)
        dest.replace(a.out)
    else:
        print(doc,end='')
