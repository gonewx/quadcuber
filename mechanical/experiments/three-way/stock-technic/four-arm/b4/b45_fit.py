"""Nominal true-stock triangle collision and B5 near-edge sensitivity (not release)."""
import argparse
import json
from pathlib import Path
import math
import sys
import numpy as np
from scipy.spatial import ConvexHull
import b4_head as Q
import b5_head as P

HERE=Path(__file__).resolve().parent
def envelope(tri):
    return tri.min(axis=(0,1)),tri.max(axis=(0,1))

def interarm(model,sweep_tools):
    sys.path.insert(0,str(sweep_tools))
    import sweep_assembly as tree
    selected={u:[(p,*envelope(p['triangles_mm'])) for p in model.parts(u,0.,0.)] for u in 'RLFB'}
    report=[]
    for left,right in ['RF','RB','LF','LB']:
        cross=[]
        for a,lo,hi in selected[left]:
            for b,l,h in selected[right]:
                if a['group']!='stock-front' and b['group']!='stock-front':
                    continue
                if np.min(np.minimum(h,hi)-np.maximum(l,lo))<=1e-5:
                    continue
                w=tree.mesh_cross(a['triangles_mm'],b['triangles_mm'])
                if w:
                    cross.append(dict(parts=[a['id'],b['id']],ldraw_world_mm=w[0].tolist(),
                         part_args=[a['part_id'],b['part_id']],triangle_pair=[int(i) for i in w[1:]]))
        report.append(dict(pair=left+right,mesh_crossings=cross))
    return report

def pressure():
    P.assets()
    b=math.radians(P.closed_angle())
    out=[]
    for sx in (-1.,0.,1.):
        for tilt in (-2.,0.,2.):
            a=math.radians(tilt)
            r=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])
            tris=(P.pad_at(b,1)-[sx,0.,0.])@r
            for margin in (0.,1.):
                use=[]
                for tri in tris[(tris[...,0].max(axis=1)>=-28.+margin)&(tris[...,0].min(axis=1)<=-56./6)&(tris[...,1].min(axis=1)<=28.)]:
                    poly=list(tri)
                    for axis,limit,side in [(0,-28.+margin,-1),(0,-56./6,1),(1,28.,1),(2,-56./6,-1),(2,56./6,1)]:
                        poly=Q.B.S.poly_clip(poly,axis,limit,side)
                    if poly:
                        use.extend(poly)
                xy=np.array(use)
                if len(xy)<3:
                    out.append(dict(cube_translation_local_X_mm=sx,cube_yaw_about_Y_deg=tilt,assumed_nominal_edge_exclusion_mm=margin,
                        local_X_projection_mm=None,nominal_penetration_mm=0.,projected_hull_mm2=0.))
                else:
                    area=ConvexHull(xy[:,[0,2]]).volume
                    out.append(dict(cube_translation_local_X_mm=sx,cube_yaw_about_Y_deg=tilt,assumed_nominal_edge_exclusion_mm=margin,
                        local_X_projection_mm=[float(xy[:,0].min()),float(xy[:,0].max())],
                        nominal_penetration_mm=float(28.-xy[:,1].min()),projected_hull_mm2=float(area)))
    return out

def produce(out,sweep,full):
    proof=dict(status='CAD fit only. Both heads remain blocked from powered motion.',b4_geometry=Q.geometry(),b5_geometry=P.geometry(),
        all_closed_adjacent=dict(scope='four orthogonal pairs, roll zero and jaw closed, new stock tips versus any rotating instance of the orthogonal arm; strict crossings excluding CAD tangency', B4=interarm(Q,sweep),B5=interarm(P,sweep)),
        B5_pressure_projection_sensitivity=dict(only='Tangential X shifts and yaw about Y. No normal offset, deformation or measured cube chamfer. Hull is projected clipping evidence, not a real patch area. The optional 1 mm exclusion strip is not an OEM dimension.',cases=pressure()))
    if full:
        proof['local_B5_same_arm']=Q.F.scan_same_arm(sweep,P)
    t=out.with_suffix('.tmp');t.write_text(json.dumps(proof,indent=2,ensure_ascii=False)+'\n');t.replace(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sweep-tools',type=Path,default=HERE.parent.parent/'two')
    p.add_argument('--out',type=Path,default=HERE/'B4-B5-evidence.json')
    p.add_argument('--full',action='store_true')
    a=p.parse_args();produce(a.out,a.sweep_tools,a.full)
