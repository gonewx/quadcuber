"""Independent B3 straight-in front hard stop and retained arm sample checks."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import b2_fit as F
import b21_fit as Dfit
import b3_head as A
import b2_head as B

def fits(sweep_tools):
    A.assets()
    g=A.geometry()
    p={r[0]:B._local_mesh(r) for r in A.local_parts()}
    shapes=p['axial-block-56']
    fixed={'rail-cross-56','rail-collar-56-P','rail-collar-56-N','spacer8-56-P','spacer8-56-N','axial-block-56'}
    sys.path.insert(0,str(sweep_tools))
    import sweep_assembly as scan
    intended=[]
    illegal=[]
    for x in np.linspace(16,0,33):
        moving=shapes+np.array([x,0.,0.])
        for id,z in p.items():
            if id in fixed or not Dfit.overlaps(moving,z):
                continue
            r=scan.mesh_cross(moving,z)
            if r:
                row=dict(retracted_U_mm=float(x),body=id,uv_w_mm=r[0].tolist())
                (intended if id=='positive-root-5713' else illegal).append(row)
    g['front_block_axial_ingress']=dict(step_mm=.5,poses=33,blocked_crossings=illegal,intended_axle_bore_surface_witnesses=intended,
        excluded_until_installed=sorted(fixed-{'axial-block-56'}),
        caveat='Expected mating shaft bore virtually crosses in LDraw tessellation; verify fit without forced bending on real pieces. Other strict crossings are disqualifying. Sampling is not continuous.')
    g['same_arm_static_mesh']=F.scan_same_arm(sweep_tools,A)
    g['new_front_seat_true_min_normal_distance_to_nominal_cube_plane_mm_at_L_close']=min(
        float(np.abs(n['triangles_mm'][...,1]).min()-28.) for n in A.parts() if n['id'].endswith('axial-block-56'))
    return g

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sweep-tools',type=Path,default=B.HERE.parent.parent/'two')
    p.add_argument('--out',type=Path,default=B.HERE/'b3-fit-evidence.json')
    a=p.parse_args(); q=a.out.with_suffix('.tmp')
    q.write_text(json.dumps(fits(a.sweep_tools),indent=2,ensure_ascii=False)+'\n'); q.replace(a.out)
