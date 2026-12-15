"""Frozen dd9887f four-arm rotating head with nominal LDraw triangles in mm.

Static rectangle/prism study only. This module does not run a collision scan of
a rotating cube layer and does not supply a measured part tolerance.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/'mechanical'))
import candidate as C

M=C.m
FROZEN_REF='dd9887f89cb694b91a218a5c93368be3f4a5aa34'
FROZEN_DRIVER_SOURCE_SHA256='3a694d83966e61914265a09652c120293c828bbc552818889a21f73a5c2a7ec0'
SOURCE_HASHES={
 'mechanical/candidate.py':'baf5e297204ca7de2b6621e18612da60790d041573e4c79bf4d5e8a8117115d0',
 'mechanical/inputs/baseline_model.py':'ed1b9d8d71aed8f34e93dce32fcb35a33a16203360bfdbd1064282600c72d7fc',
 'mechanical/inputs/baseline-machine-899.mpd':'5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56',
 'mechanical/parts/23948.dat':'7c8833a4a283f1eeab15ccb16c1f03f33f98bfc5578240a66aac3850329dee28',
 'mechanical/parts/60483.dat':'e9642b7d24f816f62a37ef798e2a7a21377febec2e857ce0ecc4eceb907ca47c',
 'mechanical/parts/60483s01.dat':'19502854a4f0a692bdf46cf90f901fbdf443aa96221fe8436965c6bd97d0b803',
 'mechanical/parts/6538s01.dat':'30b6df05538ec96ff07697f1b32ad6063bcce63a9d9a4d6a3ac16559f6378101',
}
LDU_MM=0.4
BETA_CLOSED_DEG=math.degrees(M.CLAMP_BETA)
BETA_OPEN_DEG=math.degrees(M.OPEN_BETA)
OPEN_STROKE_MM=M.OPEN_S*LDU_MM
NAMES=tuple(M.ARMS)
VIEW=np.diag([1.,-1.,-1.])
SOURCE_AXIS={'R':(1.,0.,0.),'L':(-1.,0.,0.),'F':(0.,0.,1.),'B':(0.,0.,-1.)}
FORK_NOTES=frozenset(('压头支承薄梁','薄梁固定轴','薄梁固定轴限位','薄梁固定挡套销',
                     '轮毂贯穿轴','轮毂','橡胶胎'))
CUBE_EDGE_MM=M.CUBE_HALF*LDU_MM*2
AX='xyz'

def basis(coord):
    if coord=='ldraw':return np.eye(3)
    if coord=='viewer':return VIEW.copy()
    raise ValueError('coord must be ldraw or viewer')

def arm_face(arm,coord='viewer'):
    return basis(coord)@np.asarray(SOURCE_AXIS[arm.upper()])

def finite(v):
    v=float(v)
    if not math.isfinite(v):raise ValueError('expected a finite number')
    return v

def xyz(v):
    if len(v)!=3:raise ValueError('expected exactly three coordinates')
    return np.asarray([finite(x) for x in v],dtype=float)

def rotation_xyz_deg(angles):
    """Right-handed rotations applied about global X, then Y, then Z."""
    x,y,z=np.radians(xyz(angles))
    a=np.array([[1,0,0],[0,np.cos(x),-np.sin(x)],[0,np.sin(x),np.cos(x)]])
    b=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
    c=np.array([[np.cos(z),-np.sin(z),0],[np.sin(z),np.cos(z),0],[0,0,1]])
    return c@b@a

def stroke_for(opening_deg=None,stroke_mm=None):
    if opening_deg is not None and stroke_mm is not None:raise ValueError('choose opening_deg or stroke_mm')
    if opening_deg is not None:
        q=finite(opening_deg)
        if q==0:q=BETA_CLOSED_DEG
        if not BETA_CLOSED_DEG-1e-9<=q<=BETA_OPEN_DEG+1e-9:raise ValueError('opening angle outside nominal mechanism range')
        return (M.cross_x_for_beta(math.radians(q))-M.CROSS_CLOSED_X)*LDU_MM
    q=0. if stroke_mm is None else finite(stroke_mm)
    if not 0.<=q<=OPEN_STROKE_MM+1e-9:raise ValueError('stroke outside nominal mechanism range')
    return q

@lru_cache(maxsize=24)
def _poses(arm,stroke_mm,roll_deg):
    state={a:(0.,0.) for a in NAMES}
    state[arm]=(max(0.,stroke_mm/LDU_MM),roll_deg)
    whole=C.state_parts(state)
    rows=[p for p in whole if p.arm==arm]
    assert len(rows)==167
    return tuple((i,p) for i,p in enumerate(rows,1) if p.head)

def head_parts(arm='L',opening_deg=None,roll_deg=0.,coord='viewer',*,stroke_mm=None):
    """All 73 rotating instances, authorized rack state; same IDs at each pose.

    opening_deg=0 aliases the nominal clamped jaw angle (~3.84 degrees).
    opening_deg=25 reaches the source's fully open pose. For intermediate
    cases, opening_deg is the source's actual jaw angle, not a servo PWM.
    roll_deg is the source's positive C.module head command, i.e. positive
    clockwise seen from outside that physical arm.
    """
    arm=arm.upper()
    if arm not in NAMES:raise ValueError('unknown physical arm')
    stroke=stroke_for(opening_deg,stroke_mm);roll=finite(roll_deg)
    b=basis(coord)
    rows=[]
    for i,p in _poses(arm,stroke,roll):
        world=C.world(p)@b.T
        rows.append(dict(id=f'{arm}-{i:03d}',part_id=p.name,arm=arm,index_1=i,
                         group='fork-front' if p.note in FORK_NOTES else 'remaining-head',
                         material='rubber' if p.name=='50945_nominal.dat' else 'hard',
                         note=p.note,translation_mm=b@(p.pos*LDU_MM),
                         rotation_native_mesh_to_analysis=b@p.rot,
                         rotation_converted_mesh_to_analysis=b@p.rot@b.T,
                         triangles_mm=world))
    assert len(rows)==73 and sum(p['group']=='fork-front' for p in rows)==18
    return rows

def transform_parts(parts,*,head_translation_mm=(0,0,0),head_tilt_deg=(0,0,0),
                    head_tilt_pivot_mm=(0,0,0),cube_center_mm=(0,0,0),
                    cube_angles_deg=(0,0,0)):
    """Map head meshes into cube coordinates for one declared sensitivity case.

    First tilt around supplied world pivot, next translate the head, finally
    express the already posed mesh in the translated/rotated cube frame.
    Components are rigid; there is no simulated sag, friction or elasticity.
    """
    r=rotation_xyz_deg(head_tilt_deg);p=xyz(head_tilt_pivot_mm)
    t=xyz(head_translation_mm);c=xyz(cube_center_mm)
    inverse=rotation_xyz_deg(cube_angles_deg)
    out=[]
    for s in parts:
        vertices=((s['triangles_mm']-p)@r.T+p+t-c)@inverse
        o=dict(s,triangles_mm=vertices)
        if 'translation_mm' in s:
            o['translation_mm']=((s['translation_mm']-p)@r.T+p+t-c)@inverse
            for key in ('rotation_native_mesh_to_analysis','rotation_converted_mesh_to_analysis'):
                o[key]=inverse.T@r@s[key]
        out.append(o)
    return out

def _clip(poly,axis,direction,bound):
    out=[]
    if not len(poly):return out
    a=poly[-1]
    fa=direction*a[axis]-bound
    for b in poly:
        fb=direction*b[axis]-bound
        if (fa<=1e-9)!=(fb<=1e-9):
            t=fa/(fa-fb)
            out.append(a+(b-a)*t)
        if fb<=1e-9:out.append(b)
        a=b;fa=fb
    return out

def static_envelope(parts,cube_edge_mm=CUBE_EDGE_MM,axis='z'):
    """Native triangle clipping to stationary cube footprint; no swept path.

    Finds the extreme signed layer-normal coordinate only where material
    projects inside the square perpendicular to the neighbor's turn axis.
    Signed margin + means within the center layer on that side. A negative
    result is a nominal geometric intrusion into an adjacent-layer slab,
    not necessarily a physical blocked turn.
    """
    if axis not in AX or len(axis)!=1:raise ValueError('neighbor turn axis must be x, y or z')
    n=AX.index(axis); h=finite(cube_edge_mm)/2.
    if h<=0:raise ValueError('cube edge must be positive')
    footprint=[a for a in range(3) if a!=n]
    outside={m:{'negative':None,'positive':None} for m in ('hard','rubber')}
    n_surfaces={m:0 for m in outside}
    for q in parts:
        t=q['triangles_mm']
        use=np.ones(len(t),dtype=bool)
        inside=np.ones(len(t),dtype=bool)
        for a in footprint:
            use&=(t[...,a].min(axis=1)<=h)&(t[...,a].max(axis=1)>=-h)
            inside&=(t[...,a].min(axis=1)>=-h)&(t[...,a].max(axis=1)<=h)
        points=[t[inside].reshape(-1,3)]
        for triangle in t[use&~inside]:
            poly=list(triangle)
            for a in footprint:
                for s in (-1.,1.):poly=_clip(poly,a,s,h)
            if poly:points.append(np.asarray(poly))
        points=np.concatenate(points)
        if not len(points):continue
        mat=q['material'];n_surfaces[mat]+=1
        for name,s in [('negative',-1.),('positive',1.)]:
            point=points[int(np.argmax(s*points[:,n]))]
            p=float(s*point[n]); old=outside[mat][name]
            if old is not None and p<=old['extent_toward_side_mm']+1e-12:continue
            outside[mat][name]=dict(instance_id=q['id'],part_id=q['part_id'],group=q['group'],
                                       extent_toward_side_mm=p,witness_cube_point_mm=point.tolist(),
                                       signed_margin_mm=h/3.-p)
    out=dict(axis=axis,cube_edge_mm=2*h,center_layer_bounds_mm=[-h/3.,h/3.],
             method='exact clipping of nominal triangles to the two-axis static face footprint')
    for m,sides in outside.items():
        out[m]={'instances_reaching_footprint':n_surfaces[m]}
        for key,x in sides.items():
            out[m][key+'_margin_mm']=None if x is None else x['signed_margin_mm']
            out[m][key+'_witness']=x
    return out

def _touch_section(triangles,axis,plane,h):
    points=[]
    for tri in triangles:
        if not tri[:,axis].min()-1e-9<=plane<=tri[:,axis].max()+1e-9:continue
        poly=_clip(list(tri),axis,1.,plane)
        poly=_clip(poly,axis,-1.,-plane)
        for a in range(3):
            if a!=axis:
                poly=_clip(poly,a,1.,h)
                poly=_clip(poly,a,-1.,h)
        points.extend(poly)
    return np.asarray(points)

def pad_contact(parts,cube_edge_mm=CUBE_EDGE_MM,pressure_axis='y'):
    """Nominal contact with top/bottom cube surfaces for a vertical holder.

    Actual loading is at the near edges of these pad faces, not a presumed
    force through the held arm's own side-face normal. Negative gap is a
    nominal mesh overlap. Positive gap cannot be repaired by more commanded
    grip until the assembly and unloaded tilt are understood.
    """
    if pressure_axis not in AX or len(pressure_axis)!=1:raise ValueError('pressure_axis x/y/z')
    axis=AX.index(pressure_axis);h=finite(cube_edge_mm)/2.
    out=[]
    for p in parts:
        if p['group']!='fork-front' or p['material']!='rubber':continue
        t=p['triangles_mm'];sign=1 if t[...,axis].mean()>0 else -1
        side='negative' if sign>0 else 'positive'
        x=static_envelope([p],cube_edge_mm,pressure_axis)['rubber'][side+'_witness']
        if x is None:
            out.append(dict(instance_id=p['id'],part_id=p['part_id'],pressure_normal_axis=pressure_axis,
                pressure_face_sign=sign,signed_gap_to_pad_face_mm=None,witness_cube_point_mm=None))
            continue
        d=x['extent_toward_side_mm'];section=_touch_section(t,axis,sign*h,h)
        out.append(dict(instance_id=p['id'],part_id=p['part_id'],pressure_normal_axis=pressure_axis,
            pressure_face_sign=sign,signed_gap_to_pad_face_mm=-d-h,
            witness_cube_point_mm=x['witness_cube_point_mm'],
            intersection_patch_aabb_mm=[section.min(0).tolist(),section.max(0).tolist()] if len(section) else None))
    return out

def raw_fork_width(parts,arm,coord='viewer'):
    """Bounding dimensions before rectangle clipping; never motion clearance."""
    front=[q for q in parts if q['group']=='fork-front']
    normal=arm_face(arm,coord);n=int(np.argmax(abs(normal)));layer=2 if n==0 else 0
    out={}
    for name,rows in [('support_thin_beams',[p for p in front if p['part_id']=='32449.dat']),
                      ('all_hard_front',[p for p in front if p['material']=='hard']),
                      ('nominal_rubber',[p for p in front if p['material']=='rubber'])]:
        v=np.concatenate([p['triangles_mm'].reshape(-1,3) for p in rows])
        lo=float(v[:,layer].min());hi=float(v[:,layer].max())
        depth=CUBE_EDGE_MM/2.-float((v@normal).min())
        out[name]=dict(layer_axis=AX[layer],min_mm=lo,max_mm=hi,peak_to_peak_mm=hi-lo,
                       deepest_projection_past_held_side_plane_mm=depth)
    return out

def check_frozen_sources():
    actual={path:sha256((ROOT/path).read_bytes()).hexdigest() for path in SOURCE_HASHES}
    if actual!=SOURCE_HASHES:
        raise ValueError('Mechanical source drift: '+', '.join(k for k in actual if actual[k]!=SOURCE_HASHES[k]))
    return actual

def make_report():
    src=check_frozen_sources()
    dims=dict(nominal_cube_mm=CUBE_EDGE_MM,nominal_layer_width_mm=CUBE_EDGE_MM/3.,
              two_support_beam_outer_width_mm=16.,nominal_if_centered_box_slack_per_side_mm=(CUBE_EDGE_MM/3.-16.)/2.,
              closed_jaw_angle_deg=BETA_CLOSED_DEG,fully_open_jaw_angle_deg=BETA_OPEN_DEG,open_stroke_mm=OPEN_STROKE_MM,
              scope='16/18.67 is only stock fork side width Arithmetic; all remaining head and path may govern.')
    res=dict(schema='quadcuber.native-head.static/v1',frozen_commit=FROZEN_REF,
         source_files=src,frozen_driver_entry=dict(path='mechanical/experiments/three-way/four-arm/build.py',sha256=FROZEN_DRIVER_SOURCE_SHA256),
         part_instances_per_head=73,fork_instances_per_head=18,
         coordinates=dict(primary='RH_Y_UP',native='RH_LDRAW_Y_DOWN',native_to_primary=[1,-1,-1],
             physical_arm_normals={a:arm_face(a).tolist() for a in NAMES},
             source_positive_roll='CW looked at from outside of the physical arm; ± graphics and deviation signs explicitly tracked',
             supports_orientation='No payload revision from dd9887f; native LDraw assets, as opposed to remeshing. 50945_nominal is synthetic 14 × 6 mm, not measurement.'),
         nominal_dimensions=dims,poses={},scenarios=[])
    for arm in NAMES:
        normal=arm_face(arm)
        for jaw,opening in [('clamped',0),('fully_open',25)]:
            parts=head_parts(arm,opening)
            rows=[]
            for p in parts:
                v=p['triangles_mm'].reshape(-1,3)
                rows.append(dict(id=p['id'],part_id=p['part_id'],group=p['group'],material=p['material'],note=p['note'],
                    triangle_count=int(len(p['triangles_mm'])),origin_mm=p['translation_mm'].tolist(),
                    native_mesh_rotation=p['rotation_native_mesh_to_analysis'].tolist(),
                    bounds_mm=[v.min(axis=0).tolist(),v.max(axis=0).tolist()]))
            res['poses'][f'{arm}.{jaw}']=dict(arm=arm,jaw=jaw,roll_deg=0,parts=rows,
                mate_axis_normal=normal.tolist(),
                turntable_reference_pivot_mm=(normal*abs(M.TT_C[0]+M.MODULE_DX)*LDU_MM).tolist(),
                raw_front_width=raw_fork_width(parts,arm),
                pad_faces_static=pad_contact(parts))
    scenarios=(
        ('nominal',0.,(0,0,0),(0,0,0),0.),
        ('cube_z_plus_2_mm',0.,(0,0,2),(0,0,0),0.),
        ('cube_z_minus_2_mm',0.,(0,0,-2),(0,0,0),0.),
        ('cube_z_plus_2_and_holder_plus_3_deg',3.,(0,0,2),(0,0,0),0.),
        ('cube_y_plus_half_mm',0.,(0,.5,0),(0,0,0),0.),
        ('bias_from_turntable_1deg_about_y',0.,(0,0,0),(0,1,0),0.),
        ('jaw_fully_open_nominal',0.,(0,0,0),(0,0,0),25.))
    for name,roll,cp,tilt,opening in scenarios:
        p=head_parts('L',opening,roll)
        pivot=(-104.,0.,0.)
        local=transform_parts(p,cube_center_mm=cp,head_tilt_deg=tilt,head_tilt_pivot_mm=pivot)
        res['scenarios'].append(dict(id=name,arm='L',cube_center_mm=cp,holder_roll_deg=roll,
             head_tilt_deg=tilt,head_tilt_pivot_mm=pivot,opening_deg=opening,
             state='fully_open' if opening==25. else 'clamped',
             static=static_envelope(local,axis='z'),pad_faces_static=pad_contact(local),physical_trial=False))
    res['mesh_asset_notes']={n:C.files[C.resolve(n)][0] for n in sorted(set(p['part_id'] for p in head_parts('L')))}
    res['front_bom_per_arm']=dict(sorted(Counter(p['part_id'] for p in head_parts('L') if p['group']=='fork-front').items()))
    res['limitations']=[
        'Sensitivities are analyst-selected geometric perturbations, not measured LEGO tolerances, probabilities, assembly acceptance, material properties, or printability.',
        'Nominal clipping is static; a negative margin is a candidate adjacent-layer intrusion only, not a swept clearance result.',
        'No forearm compliance, unmodeled clamp/contact forces, backlash, irregular cube dimensions, tape/shims, print or motor routing are measured.',
        'Static nominal open/closed are CAD stroke endpoints, not servo pulse widths or an instruction to energize the machine.']
    return res

def _main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    data=json.dumps(make_report(),ensure_ascii=False,indent=2 if a.out is None else None,
                    separators=None if a.out is None else (',',':'),allow_nan=False)+'\n'
    if a.out is None:sys.stdout.write(data)
    else:
        tmp=a.out.with_suffix(a.out.suffix+'.tmp')
        tmp.write_text(data,encoding='utf-8')
        tmp.replace(a.out)
if __name__=='__main__':_main()
