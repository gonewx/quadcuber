"""Machinable narrow fixed-pad finger candidate; nominal solids, not release.

Local custom axes u=forward, v=outward from cube centre, w=across layers.
Default assembled coordinates are source LDraw (+Y down) millimetres.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from functools import lru_cache
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys

os.environ.setdefault('XDG_CACHE_HOME','/tmp/qc-head-cad-cache')
import cadquery as cq
import numpy as np
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/'mechanical'))
import candidate as C
M=C.m
BASE='8fae5d01e771249f2f22b389a0b8a240e8675a07'
D=np.diag([1.,-1.,-1.])
IDENT=np.eye(3)
ARMS=tuple(M.ARMS)
OPEN_STROKE_MM=float(M.OPEN_S*.4)
CLOSED_DEG=math.degrees(M.CLAMP_BETA)
OPEN_DEG=math.degrees(M.OPEN_BETA)
LDU=.4
FINGER='nh-finger.dat'
PAD='nh-pad.dat'
FORK_NOTES={'压头支承薄梁','薄梁固定轴','薄梁固定轴限位','薄梁固定挡套销',
            '轮毂贯穿轴','轮毂','橡胶胎'}
BODY_ROOT_PROFILE=(
    (-20.,-2.60,2.60,3.80),(-18.,-3.55,3.55,4.00),
    (10.,-3.55,3.55,4.00),(16.,-4.725,4.25,3.50),
    (46.50,-4.725,4.25,3.50),(47.,-4.15,3.75,3.25),
)
ROOT_PIVOT_U=0.
LINK_U=-16.
AXLE_BORE_D=4.92
PIN_SEATS=((-4.,-3.04,2.70),(-3.04,3.04,AXLE_BORE_D/2.),(3.04,4.,3.30))
BUTTON_X=(39.25,44.25)
BUTTON_HOLE_D=3.15
BUTTON_NECK_D=2.90
BUTTON_HEAD_D=4.30
PAD_W=5.
PAD_U0=36.75
PAD_U1=46.50
PAD_BED_V=-4.725
PAD_FACE_Y=27.70
COLORS={FINGER:19,PAD:27}

def pad_surface(u:float)->float:
    # In the source clamped rigid geometry, y_out=32+sin(beta)*u+cos(beta)*v.
    # Fixed mould wedge keeps the pad locus parallel to the cube face at beta.
    beta=M.CLAMP_BETA
    return (PAD_FACE_Y-32.-float(u)*math.sin(beta))/math.cos(beta)

def _loft(profiles):
    wires=[cq.Wire.makePolygon([(x,lo,-h),(x,hi,-h),(x,hi,h),(x,lo,h)],close=True)
           for x,lo,hi,h in profiles]
    return cq.Solid.makeLoft(wires,True)

def _cyl(d,length,at,axis=(0,1,0)):
    return cq.Solid.makeCylinder(d/2,length,at,axis)

@lru_cache(maxsize=1)
def solids():
    """Physical positive geometry. Bore shoulders are not decorative markings."""
    finger=_loft(BODY_ROOT_PROFILE)
    for x in (ROOT_PIVOT_U,LINK_U):
        finger=finger.cut(_cyl(AXLE_BORE_D,14.,(x,0.,-7.),(0,0,1)))
    # 3673 rim enters nominally ~0.8 mm on both ends in the frozen model.
    # Its shoulder faces +w on BOTH mirrored fitments; don't swap seats.
    finger=finger.cut(_cyl(2*PIN_SEATS[0][2],1.02,(LINK_U,0,-4.06),(0,0,1)))
    finger=finger.cut(_cyl(2*PIN_SEATS[2][2],1.02,(LINK_U,0,3.04),(0,0,1)))
    for x in BUTTON_X:
        finger=finger.cut(_cyl(BUTTON_HOLE_D,15.,(x,-7.,0.)))
    # Flat bearing interface. Nose chamfers are only in the rigid body.
    pad=_loft([(x,pad_surface(x),PAD_BED_V,PAD_W/2) for x in (PAD_U0,PAD_U1)])
    for x in BUTTON_X:
        stem=_cyl(BUTTON_NECK_D,9.13,(x,-4.85,0.))
        latch=_cyl(BUTTON_HEAD_D,.53,(x,4.25,0.))
        taper=cq.Solid.makeCone(BUTTON_HEAD_D/2,BUTTON_NECK_D/2,.56,(x,4.78,0.),(0,1,0))
        pad=pad.fuse(stem,latch,taper)
    finger=finger.clean()
    pad=pad.clean()
    if not (finger.isValid() and pad.isValid() and len(finger.Solids())==len(pad.Solids())==1):
        raise RuntimeError('The custom solids are not valid single bodies.')
    return finger,pad

def exact_bounds(solid):
    box=Bnd_Box()
    BRepBndLib.AddOptimal_s(solid.wrapped,box,False,False)
    return np.array(box.Get()).reshape(2,3)

def triangle_mesh(solid):
    v,f=solid.tessellate(.035,.075)
    return np.asarray([k.toTuple() for k in v],dtype=float)[np.asarray(f,dtype=int)]

@lru_cache(maxsize=1)
def custom_meshes():
    return dict(zip((FINGER,PAD),map(triangle_mesh,solids())))

@lru_cache(maxsize=1)
def removed_index():
    before=C.module(0.,0.)
    todo={}
    for i,p in enumerate(before,1):
        # Locate the whole 7L jaws by their root, not by colour or all 32524 instances.
        root=np.allclose([p.pos[0],abs(p.pos[1]),p.pos[2]],[M.PIVOT_X+M.MODULE_DX,M.JAW_Y,0.])
        if p.note in FORK_NOTES or (p.head and p.name=='32524.dat' and root):
            todo[i]=p.name
    if len(todo)!=20 or sum(p=='32524.dat' for p in todo.values())!=2:
        raise RuntimeError('The frozen 20-part former clamp-finger set diverged.')
    return todo

def _b(coord):
    if coord=='ldraw':return IDENT
    if coord=='viewer':return D
    raise ValueError('coord ldraw or viewer')

def _state(stroke_mm,roll_deg):
    s,a=float(stroke_mm),float(roll_deg)
    if not math.isfinite(a) or not 0.<=s<=OPEN_STROKE_MM+1e-9:
        raise ValueError('nominal stroke extent 0 through 25° only')
    return s/.4,a

def _case(arm,stroke_mm,roll_deg,coord,include_fixed):
    arm=arm.upper()
    yaw=M.ARM_ROT[arm]
    b=_b(coord)
    s,a=_state(stroke_mm,roll_deg)
    old=C.module(s,a)
    absent=removed_index()
    for i,p in enumerate(old,1):
        if i in absent or (not include_fixed and not p.head):continue
        r=b@yaw@p.rot;t=b@yaw@(p.pos*.4)
        yield dict(id=f'{arm}-{i:03d}',arm=arm,part_id=p.name,material='hard',color=p.color,
                   is_rotating=bool(p.head),source='native LDraw',note=p.note,
                   origin_mm=t,rotation_native_mesh_to_analysis=r,
                   rotation_viewer_mesh_to_analysis=r@D,
                   triangles_mm=C.mesh(p.name)*.4@r.T+t)
    for side in (-1,1):
        beta=M.jaw_beta(s)
        pre=M.rot_z(beta*side)@np.diag([1.,side,side])
        roll=M.rot_x(a)
        yy=float(M.JAW_Y*side)
        r=b@yaw@roll@pre
        t=b@yaw@roll@(np.array([M.PIVOT_X+M.MODULE_DX,yy,0.])*LDU)
        suffix='upper' if side<0 else 'lower'
        for name,mesh in custom_meshes().items():
            hard=name==FINGER
            yield dict(id=f'{arm}-{suffix}-{"finger" if hard else "pad"}',arm=arm,part_id=name,
                       material='hard' if hard else 'rubber',color=COLORS[name],
                       is_rotating=True,source='candidate OCC solid',
                       note='machined mechanical finger' if hard else 'replaceable twin snap-lock pad',
                       origin_mm=t,rotation_native_mesh_to_analysis=r,
                       rotation_viewer_mesh_to_analysis=r@D,
                       triangles_mm=mesh@r.T+t)

def parts(arm='L',stroke_mm=0.,roll_deg=0.,coord='ldraw',include_fixed=False):
    """Real meshes for one arm. 57 rotating or 151 including fixed, at a given pose."""
    return list(_case(arm,stroke_mm,roll_deg,coord,include_fixed))

def _band_clip(poly,plane,sign):
    if not len(poly):return []
    out=[];p=poly[-1];a=sign*(p[2]-plane)
    for q in poly:
        b=sign*(q[2]-plane)
        if (a<=1e-10)!=(b<=1e-10):out.append(p+(q-p)*a/(a-b))
        if b<=1e-10:out.append(q)
        p,a=q,b
    return out

def mounting_evidence():
    baseline={p['id']:p for p in parts('L',include_fixed=True)}
    fits=[]
    for side,shaft,pin,old_supports,physical_y in (
          ('upper','L-130','L-162',['L-99','L-109'],-32.),
          ('lower','L-122','L-160',['L-100','L-108'],32.)):
        # source IDs use complete 167 positions with the same zero padding as output.
        shaft='L-'+shaft.split('-')[-1].zfill(3)
        pin='L-'+pin.split('-')[-1].zfill(3)
        finger=baseline['L-'+side+'-finger']
        rot=finger['rotation_native_mesh_to_analysis'];origin=finger['origin_mm']
        for key,u,bands in (
                (shaft,ROOT_PIVOT_U,((-4.,4.,AXLE_BORE_D/2.),)),
                (pin,LINK_U,PIN_SEATS)):
            conn=baseline[key]
            t=(conn['triangles_mm']-origin)@rot
            t=t[(t[...,2].min(1)<=4.)&(t[...,2].max(1)>=-4.)]
            fit=[]
            for low,high,r in bands:
                p=[]
                for tri in t[(t[...,2].min(1)<=high)&(t[...,2].max(1)>=low)]:
                    p+=_band_clip(_band_clip(list(tri),high,1),low,-1)
                pp=np.asarray(p)
                rr=float(np.hypot(pp[:,0]-u,pp[:,1]).max())
                fit.append(dict(w_band_mm=[low,high],bore_radius_mm=r,maximum_pin_mesh_radius_mm=rr,
                                radial_margin_mm=r-rr))
            fits.append(dict(side=side,instance_id=key,part_id=conn['part_id'],hole_u_mm=u,bands=fit))
    wide_lower_limit=64.-math.hypot(16.,4.725)
    return dict(frozen_root_pin_supports={
        'upper':{'native_instances':['L-099','L-109'],'port_centres_ldraw_mm':[[-64.,-32.,16.],[-64.,-32.,-16.]]},
        'lower':{'native_instances':['L-100','L-108'],'port_centres_ldraw_mm':[[-64.,32.,16.],[-64.,32.,-16.]]}},
        native_port_center_spacing_mm=32.,original_main_turntable_support_unchanged=True,connector_fits=fits,
        rigid_root_demo={'scope':'nominal centered any roll and jaw opening, only width>7 root of custom finger',
        'minimum_absolute_holder_normal_mm':wide_lower_limit,'neighbor_cube_rotation_radius_mm':28.*math.sqrt(2.),
        'min_nominal_radial_reserve_mm':wide_lower_limit-28.*math.sqrt(2.),
        'proof':'C-clamp root x=-64, wide profiles end by u=16, |v|<=4.725; x is unchanged by holder roll.',
        'other_parts_or_real_tolerances_certified':False})

def contact_patch():
    beta=M.CLAMP_BETA
    loc=np.array([[u,pad_surface(u),w] for u in (PAD_U0,PAD_U1) for w in (-PAD_W/2,PAD_W/2)])
    origin=np.array([-64.,32.,0.])
    world=loc@M.rot_z(beta).T+origin
    bed=np.array([[u,PAD_BED_V,w] for u in (PAD_U0,PAD_U1) for w in (-3.5,3.5)])@M.rot_z(beta).T+origin
    cube_border=56./6
    xlo,xhi=float(world[:,0].min()),float(world[:,0].max())
    return dict(source='ideal flat model surface, L lower finger at designed closed endpoint',corners_ldraw_mm=world.tolist(),
                pad_span_z_mm=float(np.ptp(world[:,2])),relative_section_cross_axis_width_mm=PAD_W,
                xy=world[:,:2].tolist(),nominal_area_mm2=(PAD_U1-PAD_U0)*PAD_W/math.cos(beta),
                nominal_near_face_intrusion_mm=28.-PAD_FACE_Y,
                held_outer_slice_x_mm=[-28.,-cube_border],
                minimum_margin_to_target_slice_side_mm=min(xlo+28.,-cube_border-xhi),
                outer_cube_edge_margin_mm=xlo+28.,inner_layer_seam_margin_mm=-cube_border-xhi,
                hard_closed_margin_to_cube_pressure_faces_mm=float(bed[:,1].min())-28.,
                pressure_direction='at closure fixed upper/lower surfaces press normal to ±Y; no freely spinning wheel',
                force_or_tolerance_certificate=False)

def scene_meshes():
    return {name:dict(positions=np.round(mesh@D.T,5).reshape(-1).tolist(),
                      nominal_solid=True,partId=name) for name,mesh in custom_meshes().items()}

def _mpd_line(p):
    r=p['rotation_native_mesh_to_analysis']
    t=p['origin_mm']/.4
    return '1 '+str(p['color'])+' '+' '.join(f'{x:.9g}' for x in np.r_[t,r.ravel()])+' '+p['part_id']

def write_mpd(path,rows,name='next-head'):
    # For new CAD pieces the mesh coordinates already use mm; LDraw faces use LDU.
    lines=[f'0 FILE {name}.ldr','0 NOMINAL CAD CANDIDATE - NO PHYSICAL ACCEPTANCE']
    lines.extend(_mpd_line(p) for p in rows)
    for name,mesh in custom_meshes().items():
        lines+=['0 FILE '+name,'0 Custom next head; see source STEP and material assumptions',
                '0 Name: '+name,'0 BFC CERTIFY CCW']
        lines.extend('3 16 '+' '.join(f'{x:.8g}' for x in tri.ravel()/.4) for tri in mesh)
    order=json.loads((ROOT/'mechanical/inputs/asset-order.json').read_text(encoding='utf-8'))
    for asset in order:lines+=['0 FILE '+asset,*C.files[asset]]
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')

def write_assets(out):
    out.mkdir(parents=True,exist_ok=True)
    bodies=solids()
    for stem,solid in zip(('head-finger','head-pad'),bodies):
        cq.exporters.export(solid,str(out/(stem+'.step')))
        cq.exporters.export(solid,str(out/(stem+'.stl')),tolerance=.035,angularTolerance=.075)
    all_clamp=parts('L',include_fixed=True)
    write_mpd(out/'head-clamped.mpd',all_clamp)
    write_mpd(out/'head-open.mpd',parts('L',OPEN_STROKE_MM,include_fixed=True))
    with (out/'head-bom.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['part_id','one_complete_arm','four_arms_not_chassis','origin'])
        for p,n in sorted(Counter(p['part_id'] for p in all_clamp).items()):
            w.writerow([p,n,4*n,'custom' if p in (FINGER,PAD) else 'native LDraw'])
    pose_specs=(('closed',0,0),('partly_open',OPEN_STROKE_MM/2,0),('open',OPEN_STROKE_MM,0),
                ('closed_R90',0,90),('closed_L90',0,-90),('closed_180',0,180))
    states={}
    for title,s,a in pose_specs:
        states[title]=[dict(id=p['id'],partId=p['part_id'],color=p['color'],material=p['material'],
                           position=p['origin_mm'].tolist(),rotation=p['rotation_viewer_mesh_to_analysis'].tolist(),
                           rotating=p['is_rotating']) for p in parts('L',s,a,'viewer',True)]
    report=dict(schema='quadcuber.next-head/one',base=BASE,source={'model':str(Path(__file__).name),
                'candidate_py_sha256':sha256((ROOT/'mechanical/candidate.py').read_bytes()).hexdigest()},
                local_custom_axes='u forward, v away from opposing pad, w across adjacent layers',
                pose_coord='RH_Y_UP (viewer), physical R+x L-x F-z B+z',states=states,
                fields=dict(closed_jaw_angle_deg=CLOSED_DEG,open_jaw_angle_deg=OPEN_DEG,
                            open_stroke_mm=OPEN_STROKE_MM,hard_nose_width_mm=7.,toe_pad_width_mm=PAD_W,
                            axially_translating_actuator=False,rotating_instance_count=57,
                            complete_single_arm_count=len(all_clamp),removed_native_instance_count=20,
                            custom_per_arm={FINGER:2,PAD:2},precise_blank_bounds_mm={k:exact_bounds(s).tolist() for k,s in zip((FINGER,PAD),bodies)}),
                contact=contact_patch(),mounts=dict(root_u=ROOT_PIVOT_U,link_u=LINK_U,axle_bore_diameter=AXLE_BORE_D,
                           pad_button_u=BUTTON_X,button_bore_diameter=BUTTON_HOLE_D,study=mounting_evidence()),
                manufacturing=dict(finger='POM or tough PA6 machined prototype; precision bores, measure existing axle and pin',
                                   pad='aliphatic TPU/TPE moulded elastomer candidate; shear, pull-off and wear to qualify',
                                   step_files=['head-finger.step','head-pad.step'],all_dimensions_nominal=True))
    (out/'head-model.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
    (out/'head-meshes.json').write_text(json.dumps(scene_meshes(),separators=(',',':'),allow_nan=False)+'\n')
    print(json.dumps({'one_arm_instances':len(all_clamp),'pad':contact_patch(),'output':str(out)},ensure_ascii=False))

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--out',type=Path,default=HERE/'head-assets')
    write_assets(arg.parse_args().out)
