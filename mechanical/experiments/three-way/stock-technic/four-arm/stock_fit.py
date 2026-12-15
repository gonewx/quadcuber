"""Nominal stock-head geometry and assembly interface checks. No physical release."""
import json
from pathlib import Path
import numpy as np
import stock_head as S

VARS=S.VARIANTS
EPS=1.e-8

def cube_cut(mesh,lo,hi):
    use=np.ones(len(mesh),dtype=bool)
    for i in range(3):
        use&=(mesh[...,i].max(1)>=lo[i]-EPS)&(mesh[...,i].min(1)<=hi[i]+EPS)
    evidence=[]
    for t in mesh[use]:
        poly=list(t)
        for i in range(3):
            poly=S.poly_clip(poly,i,lo[i],-1)
            poly=S.poly_clip(poly,i,hi[i],1)
        evidence.extend(poly)
    return np.asarray(evidence)

def joint_local(part,sign,beta):
    r=S.M.rot_z(beta*sign)@np.diag([1.,sign,sign])
    root=np.array([S.M.PIVOT_X+S.M.MODULE_DX,sign*S.M.JAW_Y,0.])*.4
    t=(part['triangles_mm']-root)@r
    q=(part['origin_mm']-root)@r
    return t,q

def extent(x):
    t=x.reshape(-1,3)
    return [t.min(0).tolist(),t.max(0).tolist()]

def pretty(v):return np.around(v,8).tolist()

def model_checks():
    results={}
    for var in VARS:
        q=S.parts(var)
        beta=np.radians(S.closed_angle(var))
        half=[p for p in q if p['group']=='stock-front' and p['origin_mm'][1]>0]
        rows=[]
        for p in half:
            geom,origin=joint_local(p,1,beta)
            rows.append(dict(id=p['id'],part=p['part_id'],material=p['material'],orientation=p['rotation'].tolist(),
                             local_origin_mm=pretty(origin),local_bounds_mm=pretty(extent(geom))))
        clamp=S.pad_contact(var)
        inspect={}
        for f in np.linspace(0.,1.,11):
            p=S.parts(var,opening_fraction=float(f))
            unions={m:[] for m in ('hard','rubber')}
            for z in p:
                if z['group']!='stock-front':continue
                c=cube_cut(z['triangles_mm'],[-28]*3,[28]*3)
                if len(c):unions[z['material']].append(dict(id=z['id'],part=z['part_id'],witness_bounds=pretty(extent(c))))
            inspect[str(round(float(f),2))]=unions
        results[var]=dict(local_lower_half_stock_parts=rows,nominal_contact=clamp,modeled_positions=inspect,
                          local_press_face_gap_open_mm=S.pad_contact(var,1.)[0]['gap_mm'],
                          has_hard_pad_overlap_in_nominal_open_close=any(z['hard'] for z in inspect.values()),
                          measured_force=False,measured_axial_pull_out=False,physical_release=False)
    # B crossed axle and projecting axle are orthogonal separated as real
    # stock mating orientation, not simply using coincident bounding boxes.
    b=results['B-dogbone']['local_lower_half_stock_parts']
    axle_cross=next(x for x in b if x['part']=='4519.dat' and abs(x['local_origin_mm'][0]-32.)<1e-7)
    axle_along=next(x for x in b if x['part']=='32062.dat' and abs(x['local_origin_mm'][0]-44.)<1e-7)
    dense=[[p['local_bounds_mm'][0][0],p['local_bounds_mm'][1][0]] for p in (axle_cross,axle_along)]
    g=dense[1][0]-dense[0][1]
    assert g>1.45,(dense,g)
    # OEM mounting surfaces in local u; no claim of a full axial hold loop.
    results['B-dogbone']['local_axial_stack']={
        'crossing_axle_axes':'transverse w at u32, long u at v=w=0',
        'native_cross_bounding_u_mm':dense[0],
        'axle_along_bounding_u_mm':dense[1],
        'cross_axles_min_nominal_u_separation_mm':g,
        'OEM_elbow_blind_conforming_length_mm':4.,
        'rubber_upper_eye_u_mm':[40.,48.],
        'stock_reduced_half_bush_u_mm':[48.,52.],
        'axial_retain_grade':'friction; no positive closure; HOLD',
        'lower_eye':'unoccupied; loaded flexible bridge can twist and shear without free hard wheel rotation',
        'positive_stop_swap_prohibited':'A 24316 pushed back to u25 while shoulder stays at rubber face u48 would trespass the current transverse W axle at u32. Changing to it requires relocation and a real tail catch.'
    }
    # Nominal closure has rubber intersection by design, no hard triangle in the
    # ideal cube at these eleven attachment endpoints. Dynamic layer rotation is two's work.
    assert not any(z['has_hard_pad_overlap_in_nominal_open_close'] for z in results.values())
    return dict(result=results,assumptions=['Unmodified OEM parts; black elastomer idealized rigid mesh.',
        'Eleven opening samples at zero roll; exact three-axis clipping of front triangles to nominal 56mm cube.',
        'Never use no hard overlap here as continuous or tilted hardware pass. Both assemblies remain HOLD.'])

if __name__=='__main__':
    f=Path(__file__).resolve().with_name('stock-fit.json')
    f.write_text(json.dumps(model_checks(),ensure_ascii=False,indent=2)+'\n')
    print(f)
