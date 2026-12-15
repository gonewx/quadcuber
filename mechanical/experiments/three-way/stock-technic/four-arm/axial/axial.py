"""OEM Technic 32 mm axial bench candidate, not automatic release."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,math,sys
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
import stock_head as S
C,M=S.C,S.M; S.load_assets()
UPSTREAM={}
for p in sorted((H/'ldraw').glob('*.zip')):
    UPSTREAM[p.stem]={'archive':p.name,'sha256':sha256(p.read_bytes()).hexdigest(),
                     'url':f'https://library.ldraw.org/library/official/parts/{p.name}'}
    with ZipFile(p) as z:
        for k in z.namelist():
            n=k.split('/',1)[1]
            if n not in C.files or n==p.stem+'.dat':
                C.files[n]=z.read(k).decode('utf-8-sig').splitlines()
I=np.eye(3); X,Y,Z=I
R=lambda a,b,c:np.column_stack((a,b,c))
TO_H=R(-Y,X,Z)
TO_X_HOLES_Z=R(Y,Z,X)
TO_W_HOLES_X=R(-Y,X,Z)
UP_HOLES_X=R(Z,X,Y)
TO_X_AXLE=I
BY_Z=R(Z,X,Y)
GEAR_X=R(Y,Z,X)
UP_L=R(-Y,-Z,X)
VERT=R(X,-Z,Y)
PIN_INTO_X_WITH_W_HOLE=R(X,-Z,Y)
RACK_GUIDE_STATOR=R(Y,Z,X)
pitch_plane_y=-18.
pinion_x=-32.
def step(s=0., teeth=12):
    if not 0<=s<=32:raise ValueError('fixture 0..32 mm')
    if teeth!=12:raise ValueError('Only physical 12T bench mounts modeled. Others are coordinate requirements.')
    out=[];a=8+s
    def put(pid,id,p,r=I,group='fixed',nstep=1,color=71):
        r=np.asarray(r);assert np.allclose(r.T@r,I) and np.linalg.det(r)>.9999
        out.append({'part':str(pid)+'.dat','id':id,'xyz_mm':list(p),'rot':r.tolist(),'group':group,'step':nstep,'color':color})
    for u in (0.,48.):
        # Inboard ends of two true 7L beams leave 8.8 mm for moving spindle collars.
        for j in (-1,1):
            put(32524,f'fixed-guide-{u}-{j}',(u,0.,j*32.),TO_W_HOLES_X)
            put(32523,f'fixed-upright-{u}-{j}',(u+8.,8.,j*40.),UP_HOLES_X)
            for y in (0.,16.):
                put(2780,f'fixed-upright-pin-{u}-{j}-{y}',(u+4.,y,j*40.),color=0)
        put(32278,f'fixed-top-tie-{u}',(u,16.,0.),TO_W_HOLES_X)
    for w in (-48.,48.):
        put(3708,f'fixed-structural-tie-12L-{w}',(24.,0.,w),nstep=2,color=0)
        for u in (8.,16.,24.,32.,40.):
            put(3713,f'fixed-structural-tie-spacing-{w}-{u}',(u,0.,w),GEAR_X,nstep=2)
        for u in (-6.,54.):
            put('32123a',f'fixed-tie-collar-{w}-{u}',(u,0.,w),GEAR_X,nstep=2,color=14)
    for w in (-16.,16.):
        put(3707,f'fixed-linear-guide-8L-{w}',(24.,0.,w),nstep=3,color=0)
        for u in (-6.,54.):
            put('32123a',f'linear-guide-physical-end-collar-{w}-{u}',(u,0.,w),GEAR_X,nstep=3,color=14)
    put(14720,'moving-nose-yoke',(a,0.,0.),TO_H,'slide',3,4)
    for u in (a-8.,a+8.):
        put(3713,f'thrust-face-collar-{u-a}',(u,0.,0.),GEAR_X,'slide',3,14)
    put(3708,'coaxial-sliding-key-12L',(a-5.,0.,0.),I,'slide-rotate',3,0)
    put(32270,'axially-stationary-motor-side-torque-key-gear-interface',(-8.,0.,0.),GEAR_X,'interface-fixed',3,72)
    for w in (8.,24.):
        put(32278,f'fixed-rack-cheek-{w}',(-16.,-16.,w),TO_X_HOLES_Z,nstep=4,color=72)
    for w in (0.,32.):
        put(32526,f'fixed-pinion-bearing-L-{w}',(-64.,-16.,w),UP_L,nstep=4,color=71)
        for u in (-56.,-48.):
            put(2780,f'fixed-pinion-bearing-pin-{w}-{u}',(u,-16.,4. if w==0 else 28.),BY_Z,nstep=4,color=0)
    for u in (-8.,40.):
        # Outer bracket keeps its foot outside the linear guides and main spindle.
        put(15100,f'outer-rack-cheek-foot-{u}',(u,0.,24.),PIN_INTO_X_WITH_W_HOLE,nstep=4,color=0)
        put(32523,f'brace-rack-frame-{u}',(u,-8.,32.),VERT,nstep=4,color=71)
        for y in (0.,-16.):
            put(2780,f'brace-rack-pin-{u}-{y}',(u,y,28.),BY_Z,nstep=4,color=0)
    for u in (-24.,-16.):
        put(32316,f'backbone-rack-cross-bridge-{u}',(u,-8.,16.),I,nstep=4,color=72)
        for w in (0.,32.):
            d=1. if w==0. else -1.
            put(15100,f'backbone-rack-hook-{u}-{w}',(u,-16.,w),R(Z*d,Y,-X*d),nstep=4,color=0)
            put(2780,f'backbone-rack-bridge-pin-{u}-{w}',(u,-12.,w),R(Y,-X,Z),nstep=4,color=0)
    put(64781,'moving-oem-rack',(a-56.,-16.,16.),I,'slide',5,4)
    put(15100,'moving-rack-link-hook',(a-8.,-8.,16.),I,'slide',5,0)
    put(2780,'moving-rack-radial-snap',(a-8.,-12.,16.),R(Y,-X,Z),'slide',5,0)
    put(32270,'12T-manual-pinion',(pinion_x,-24.,16.),M.rot_z(-math.degrees(s/6.)+15.),'manual-input',5,14)
    put(3707,'hand-pinion-cross-shaft',(pinion_x,-24.,16.),BY_Z,'manual-input',5,0)
    for w in (-6.,38.):
        put('32123a',f'hand-shaft-collar-{w}',(pinion_x,-24.,w),I,nstep=5,color=71)
    put(60483,'manual-handle-2L',(pinion_x,-24.,44.),VERT,'manual-input',5,14)
    put(2780,'manual-handle-grip',(pinion_x,-16.,48.),BY_Z,'manual-input',5,0)
    put(32278,'fixed-closed-lock-rail',(-16.,8.,-24.),TO_X_HOLES_Z,nstep=6,color=72)
    for u in (-8.,40.):
        put(15100,f'lock-rail-foot-{u}',(u,0.,-24.),PIN_INTO_X_WITH_W_HOLE,nstep=6,color=0)
        put(43857,f'lock-rail-brace-{u}',(u,4.,-32.),VERT,nstep=6,color=71)
        for y in (0.,8.):
            put(2780,f'lock-rail-brace-pin-{u}-{y}',(u,y,-28.),BY_Z,nstep=6,color=0)
    put(15100,'moving-closed-lock-lug',(a-8.,8.,-16.),PIN_INTO_X_WITH_W_HOLE,'slide',6,0)
    if s==32.:
        put(3705,'closed-position-manual-lock-pin',(32.,8.,-20.),BY_Z,'manual-lock',6,14)
        for w in (-38.,-2.):
            put('32123a',f'closed-lock-pin-collar-{w}',(32.,8.,w),I,'manual-lock',6,71)
    # Manual handle may be mounted to protruding w-axis end. No servo/EV3 motor moved by rack.
    return out
def world(q):
    return C.mesh(q['part'])*.4@np.array(q['rot']).T+q['xyz_mm']
def mesh_bounds(q):
    t=world(q).reshape(-1,3);return np.array((t.min(0),t.max(0)))
def rack_report():
    n='64781.dat'
    mesh=C.mesh(n)*.4
    # Standard teeth use repeated eight LDU translations; end tooth has different end module.
    # Tooth crown outside the shoulder/root: y<-2.90 mm in native direction.
    v=mesh.reshape(-1,3);peak=v[v[:,1]<-2.90,:]
    # A tooth module contains one crown at native x offset -4 LDU from its placement.
    # Distinguish true continuous modules from rounded end-eye geometry.
    module_rows=[l.split() for l in C.files[n] if '64781s02.dat' in l]
    module_x=sorted((float(k[2])-4.)*.4 for k in module_rows)
    groups=[]
    for x in sorted(np.unique(peak[:,0].round(5))):
        if not groups or x-groups[-1][-1]>.9:groups.append([x])
        else:groups[-1].append(x)
    xs=[float((q[0]+q[-1])/2) for q in groups]
    return dict(asset=n,overall_xyz_bounds_mm=[v.min(0).tolist(),v.max(0).tolist()],
        tooth_crown_groups_count=len(module_x),tooth_crown_centres_span_mm=[min(module_x),max(module_x)],
        native_tooth_crown_y_mm=float(peak[:,1].min()),native_tooth_step_mm=[float(x) for x in np.unique(np.diff(module_x).round(5))],
        pitch_line_y_mm_assumed=pitch_plane_y,
        pinion_u_contact_in_rack_coordinates_retract_to_deploy_mm=[pinion_x-(-48.),pinion_x-(-16.)],
        extreme_nominal_roll_angles_deg={str(z):dict(radius_mm=z/2,angle_deg=math.degrees(32./(z/2)),
                required_shaft_y_mm=pitch_plane_y-z/2,travel_at_270_mm=(z/2)*math.radians(270),
                mounting='current' if z==12 else 'different vertical bearing centre; current parts do not fit')
                                           for z in (12,16,20)})
def geometry():
    rows0={p['id']:p for p in step(0)}; rows1={p['id']:p for p in step(32)}
    rack=rack_report()
    assert rack['tooth_crown_groups_count']>=20
    guards=rack['tooth_crown_centres_span_mm']
    assert min(rack['pinion_u_contact_in_rack_coordinates_retract_to_deploy_mm'])-min(guards)>12
    assert max(guards)-max(rack['pinion_u_contact_in_rack_coordinates_retract_to_deploy_mm'])>12
    y0,y1=(mesh_bounds(z['moving-nose-yoke']) for z in (rows0,rows1))
    g0=mesh_bounds(rows0['fixed-guide-0.0-1']);g1=mesh_bounds(rows0['fixed-guide-48.0-1'])
    spindle=[mesh_bounds(q['coaxial-sliding-key-12L'])[:,0].tolist() for q in (rows0,rows1)]
    guides=[mesh_bounds(rows0[f'fixed-linear-guide-8L-{c}'])[:,0].tolist() for c in (-16.,16.)]
    assert np.allclose([y0[0,0],y1[1,0]],[g0[1,0],g1[0,0]])
    assert abs(y1[0,0]-y0[0,0]-32.)<1e-7
    aperture=g0[0,2]-mesh_bounds(rows0['fixed-guide-0.0--1'])[1,2]
    assert aperture>7.2
    return dict(status='BENCH CAD / HOLD',station_u_bearing_span_mm=48.,parallel_guides_cross_spacing_mm=32.,
                hard_yoke_stop_planes_mm=[float(g0[1,0]),float(g1[0,0])],mechanical_travel_nominal_mm=32.,
                yoke_u_bounds_retracted_mm=y0[:,0].tolist(),yoke_u_bounds_deployed_mm=y1[:,0].tolist(),
                measured_from_cad_clear_centre_aperture_mm=float(aperture),shaft_u_retract_deploy_mm=spindle,
                stationary_guides_u_bounds_mm=guides,rack=rack, part_counts=dict(Counter(q['part'] for q in rows0.values())),
                sources=UPSTREAM)
def descendants(n,stash):
    k=C.resolve(n)
    if k in stash:return
    stash.add(k)
    for l in C.files[k]:
        p=l.split()
        if p and p[0]=='1':descendants(' '.join(p[14:]),stash)
def mpd(s,path):
    rows=step(s)
    seen=set();lines=['0 FILE axial-bench.ldr','0 AXIAL OEM BENCH / HOLD. Manual only. Cube-free.']
    n=1
    for p in sorted(rows,key=lambda p:p['step']):
        if n!=p['step']:lines.append('0 STEP');n=p['step']
        lines += ['0 '+p['id'],'1 '+str(p['color'])+' '+' '.join(f'{v:.8g}' for v in np.r_[np.array(p['xyz_mm'])/.4,np.array(p['rot']).ravel()])+' '+p['part']]
        descendants(p['part'],seen)
    for k in sorted(seen):
        name=k.removeprefix('p/').removeprefix('parts/')
        lines += ['0 FILE '+name,*C.files[k]]
    path.write_text('\n'.join(lines)+'\n')
def main():
    obj=geometry()
    (H/'axial-dimensions.json').write_text(json.dumps(obj,indent=2)+'\n')
    (H/'axial-parts.json').write_text(json.dumps({'vertices_poses':{str(s):step(s) for s in (0,16,32)}},indent=2)+'\n')
    for s in (0,16,32):mpd(s,H/f'axial-bench-{s:02d}mm.mpd')
    print(json.dumps({k:obj[k] for k in ('hard_yoke_stop_planes_mm','mechanical_travel_nominal_mm','measured_from_cad_clear_centre_aperture_mm','rack')},indent=2))
if __name__=='__main__':main()
