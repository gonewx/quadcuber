"""Validate real part-plane witness and sampled unpowered ingress for B2.1."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import b2_fit as F
import b2_head as B
import b21_head as D

def overlaps(a,b):
    return float(np.min(np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))-
                        np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)))))>1e-5

def fits(sweep_tools=None):
    D.assets()
    index={r[0]:B._local_mesh(r) for r in D.local_parts()}
    g=D.geometry()
    records=[]
    for u,a,b in [(44.,'axial-block-40','pressure-dogbone'),
                  (52.,'pressure-dogbone','pad-capture-inner-stop'),
                  (56.,'pad-capture-inner-stop','pad-capture-outer-stop'),
                  (60.,'pad-capture-outer-stop','axial-block-64')]:
        x,xa=F.planar_face(index[a],u)
        y,ya=F.planar_face(index[b],u)
        examples=[(2.8,0.),(2.7,.3),(0.,2.8),(-2.8,0.)]
        records.append(dict(u_mm=u,ids=[a,b],mesh_face_areas_mm2=[xa,ya],
                            shared_solid_projections_vw_mm=[vw for vw in examples if F.inside_projection(x,*vw) and F.inside_projection(y,*vw)]))
    g['clamped_face_mesh_witnesses']=records
    g['axle_tip_to_front_seat_nominal_mm']=g['front_rigid_bulkhead_u_mm']-g['u_intervals_mm']['positive-root-5713'][1]
    g['thresholds']={'max_forward_retract_for_preliminary_nominal_contact_mm':F.geometry()['nominal_max_forward_for_0p15mm_overlap_mm'],
                     'nominal_coplanar_fit_is_not_a_physical_acceptance':True}
    if sweep_tools:
        g['same_arm_static_mesh']=F.scan_same_arm(sweep_tools,D)
        sys.path.insert(0,str(sweep_tools))
        import sweep_assembly as sphere
        moving=index['axial-block-64']
        # This is a removable last stage: plus rail, spacers, collars and rail axle
        # are deliberately not installed while the front block is inserted.
        remove=('7L-cage-P','spacer8-64-P','rail-cross-64','rail-collar-64-P','rail-collar-64-N')
        hits=[]
        for s in np.linspace(24,0,49):
            t=moving+np.array([0.,0.,s])
            for z,q in index.items():
                if z in remove or z=='axial-block-64' or not overlaps(t,q):
                    continue
                w=sphere.mesh_cross(t,q)
                if w:
                    hits.append(dict(w_move_mm=float(s),opposite=z,witness_mm=w[0].tolist()))
        g['side_assembly_ingress_sampling']=dict(part='axial-block-64',axis='W',plus_side_initial_retraction_mm=24.,
             sample_spacing_mm=.5,absent=list(remove),crossings=hits,
             enforces_native_axle_tip_to_mount_gap_mm=g['axle_tip_to_front_seat_nominal_mm'],
             scope='Nominal hard surface screening of only front cap insertion with right rail removed; neither a continuous proof nor a guarantee about manufacturing fit.')
    return g

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sweep-tools',type=Path)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    body=json.dumps(fits(a.sweep_tools),indent=2,ensure_ascii=False)+'\n'
    if a.out:
        t=a.out.with_suffix('.tmp')
        t.write_text(body)
        t.replace(a.out)
    else:
        print(body,end='')
