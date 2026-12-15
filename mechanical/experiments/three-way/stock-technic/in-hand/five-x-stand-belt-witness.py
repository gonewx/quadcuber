#!/usr/bin/env python3
"""Independent up-stand rejection plus native belt-routing/short-shaft coupon. Not a release."""
import argparse, hashlib, importlib.util, itertools, json, math, subprocess
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('geometry',HERE/'five-x-module-audit.py')
g=importlib.util.module_from_spec(sp);sp.loader.exec_module(g)
WEST_Z=[-.5,0,.5]

def signed_stand(objects):
    rows=[]
    for x,y,z in itertools.product(WEST_Z,[-.25,0,.25],WEST_Z):
        w=[]
        for ident,obj in objects.items():
            if ident.endswith('.dat'):continue
            m=obj['mesh']
            w0=g.cube_intrusion(m,np.array([x,y,z]),56)
            if w0 is not None:w.append({'id':ident,'part':obj['dat'],'point_mm':w0})
        rows.append(dict(cube_center_mm=[x,y,z],strict_fixed_stand=w,
            support_at_center_height='UNKNOWN_UNMEASURED' if y==0 else
            'FIXED_STAND_INTERFERENCE' if y<0 else 'IDEAL_CUBE_ABOVE_NOMINAL_CAP'))
    assert all(len(r['strict_fixed_stand'])==(8 if r['cube_center_mm'][1]<0 else 0) for r in rows)
    return rows

def loop(r0,r1,anchor,moving):
    d=math.dist(anchor,moving);q=r1-r0
    if not d>abs(q):raise ValueError('pulleys nest: no exterior tangent')
    return 2*math.sqrt(d*d-q*q)+math.pi*(r0+r1)+2*q*math.asin(q/d)

def cross_profile(mesh,axial):
    # Clip triangles at the local spindle plane z = 0 (all stock parts below use native Z-axis).
    values=[]
    for tri in mesh:
        points=[]
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            if abs(a[2]-axial)<1e-9:points.append(a[:2])
            if (a[2]-axial)*(b[2]-axial)<0:points.append((a+(b-a)*(axial-a[2])/(b[2]-a[2]))[:2])
        for p,q in itertools.combinations(points,2):
            d=q-p
            t=np.clip(-p@d/(d@d),0,1) if d@d>1e-10 else 0
            values.append((float(np.linalg.norm(p+t*d)),float(max(np.linalg.norm(p),np.linalg.norm(q)))))
    assert values
    return max(x[0] for x in values),max(x[1] for x in values)

def engineering_coupons(objects):
    profiles={p:cross_profile(objects[p]['mesh'],0) for p in ('3713.dat','42610.dat')}
    # Native line uses 7 LDU and 10 LDU nominal outer circles at z=0; option (b)
    # reproduces the formed LDraw belt centre radii (8.5 and 11.5 LDU),
    # not a fit law, tolerance or assertion about material.
    assert math.isclose(profiles['3713.dat'][1],2.8,abs_tol=.01),profiles
    assert math.isclose(profiles['42610.dat'][1],4,abs_tol=.01),profiles
    anchor=(-48.,16.); moving=(-40.,24.)
    ldraw={'two_bushes':(3.4,3.4),'bush_and_grooved_rim':(3.4,4.6)}
    free=math.pi*15
    belt={n:{'effective_radii_mm':rs,'centreline_mm':round(loop(*rs,anchor,moving),6),
             'length_minus_nominal_free_mm':round(loop(*rs,anchor,moving)-free,6)}
          for n,rs in ldraw.items()}
    assert belt['two_bushes']['length_minus_nominal_free_mm']<0 < belt['bush_and_grooved_rim']['length_minus_nominal_free_mm']
    # 3706 and 3707 local axle meshes (native X axis), same trial hub centre.
    axle={}
    for id in ('3706.dat','3707.dat'):
        a=objects[id]['mesh'][:,:,0]+36
        limits=[float(a.min()),float(a.max())]
        axle[id]={'x_extent_mm':np.round(limits,6).tolist(),'intersects_belt_plane_x64':limits[0]<64<limits[1],
                  'gap_to_nearest_side_of_1p6_mm_belt_at_x64_mm':round(64-.8-limits[1],6)}
    assert not axle['3706.dat']['intersects_belt_plane_x64'] and axle['3707.dat']['intersects_belt_plane_x64'],axle
    return {'status':'LOCAL_ONLY_UNASSEMBLED', 'groove_triangle_radius_mm':profiles,
        'free_belt_id':'85543.dat','ldraw_free_belt_reference':'https://library.ldraw.org/parts/12935',
        'ldraw_grooved_mixed_reference':'https://library.ldraw.org/parts/12934',
        'setup_yz_mm':{'anchor':anchor,'moving':moving},'free_15mm_centre_diameter_length_mm':round(free,6),
        'direct_external_tangents':belt,'stock_axle_x_bounds_at_36_mm':axle,
        'not_proved':['axis seating in whole palm','guide clearance','pulleys and stops mounted to the full assembly',
                      'real force, friction, life, torsion and load transfer','manual installation access','continuous motion']}

def run(root):
    o=json.loads(subprocess.check_output(['node',str(HERE/'five-x-stand-belt-witness.cjs'),str(root)]))
    objects={obj['id']:{**obj,'mesh':np.asarray(obj.pop('verts')).reshape(-1,3,3)} for obj in o['objects']}
    return {'status':'HOLD_NO_LOWER_NO_POWER_NO_LAYER','geometric_coordinates':'V4 viewer xyz mm (+Y up), ideal sharp-sided 56 cube',
     'published_v4_mpd_sha256':hashlib.sha256((HERE/'five-x-direct-v4.mpd').read_bytes()).hexdigest(),
     'no_network_requests':o['external']==0,'stand_at_original_height_mm':0,'stand_motion_mm':0,'layer_commits':0,
     'nominal_force_n':None,'stand_reaction_n':None,'torque_n_mm':None,'signed_stand':signed_stand(objects),
     'native_stock_local_coupons':engineering_coupons(objects)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path,nargs='?',default=HERE.parents[4])
    p.add_argument('--output',type=Path,default=HERE/'five-x-stand-belt-witness.json');a=p.parse_args()
    report=run(a.root); text=json.dumps(report,indent=2)+'\n'
    t=a.output.with_suffix('.tmp');t.write_text(text);t.replace(a.output)
    print('HOLD: nine negative-Y fixed-stand clashes; local strap length / true native shaft extents independently reproduced.')
