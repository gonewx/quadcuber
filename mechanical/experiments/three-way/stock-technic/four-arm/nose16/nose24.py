"""Original Technic 16mm manual nose bench. No machine mount, powered or loaded release.

Three's mechanical stroke skeleton is consumed as an external, frozen fixture.
New native parts provide the motor-side roller/station, actual keyed sliding
spindle, travelling nose connector, and independently withdrawable home locks.
"""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
AX=HERE.parent/'axial'
SW=HERE.parent/'checks'
sys.path.insert(0,str(AX))
import axial as T
import axial_core as CORE
C=T.C
I=np.eye(3)
X,Y,Z=I
RXY=np.array([[0.,-1,0],[1,0,0],[0,0,1]])
BEAM_X_HOLES_Y=np.array([[0.,0,1],[0,1,0],[-1,0,0]])
GEAR_X=T.GEAR_X
TOUCH_LIMIT=16.
INPUT_X=-8.
DRIVER_Y=16.
DRIVE_PHASE_DEG=9.

def rX(a):
    q=math.radians(a)
    return np.array([[1.,0,0],[0,math.cos(q),-math.sin(q)],[0,math.sin(q),math.cos(q)]])

def one(stage=0.,phi=0.,docked=False,phase=DRIVE_PHASE_DEG):
    stage=float(stage);phi=float(phi)
    if not 0<=stage<=TOUCH_LIMIT:raise ValueError('Only 16 mm physical-stage envelope modeled')
    if docked and stage!=TOUCH_LIMIT:raise ValueError('Dual locks only align at s=16')
    a=16+stage
    read=CORE.core(stage+8,24)
    pp=[q.copy() for q in read if not(q['id'].startswith(('thrust-face-collar','fixed-upright-')) or q['id']=='coaxial-sliding-key-12L')]
    for piece in pp:
        if piece['id'].startswith('fixed-guide-48.0-'):
            piece['xyz_mm'][2]=math.copysign(40.,piece['xyz_mm'][2])
        if piece['id'].startswith('fixed-guide-0.0-'):
            piece['xyz_mm'][2]=math.copysign(48.,piece['xyz_mm'][2])
        if piece['id'].startswith('fixed-linear-guide-'):
            piece['part']='3708.dat'
            piece['xyz_mm'][0]=16.
        if piece['id'].startswith('linear-guide-physical-end-collar-') and piece['xyz_mm'][0]<0:
            piece['xyz_mm'][0]=-22.
    def add(id,part,p,rot=I,cat='stator',step=5,color=71,note=''):
        if not part.endswith('.dat'):part+='.dat'
        matrix=np.asarray(rot,float)
        assert np.allclose(matrix.T@matrix,I) and np.linalg.det(matrix)>.99
        pp.append(dict(id=id,part=part,xyz_mm=np.asarray(p,float).tolist(),rot=matrix.tolist(),group=cat,step=step,color=color,note=note))

    # The 12T's positive front check now comes from this rectangular round-bearing
    # center bridge (not the intermittent outer plates). Both long genuine X guides
    # capture it between x=-8 spacer faces and the x=8 rear stops.
    add('gear-positive-front-retaining-bearing','32316',[0.,0.,0.],T.TO_W_HOLES_X,'stator',4,72)
    for w in (-16.,16.):
        add(f'gear-front-bearing-spacer-{w:g}','3713',[-8.,0.,w],GEAR_X,'stator',4)
    # Additional rear 8mm hard stop shortens original 24 mm stand to true 16.
    for d in (-1.,1.):
        add(f'16mm-rear-hard-stop-{d:+g}','32523',[8.,0.,24*d],T.TO_W_HOLES_X,'stator',4,4)
        for w in (32.,):
            add(f'16mm-rear-stop-anchor-{d:+g}-{w:g}','2780',[4.,0.,w*d],I,'stator',4,0)
    # The pitch plane of the manual gear pair matches the original 8mm grid.
    # Their axes are parallel. Both gear faces span x=-12..-4.
    for y,name in ((0.,'lower'),(DRIVER_Y,'upper')):
        add('input-back-bridge-'+name,'32524',[-16,y,0],T.TO_W_HOLES_X,step=4)
        for w in (-24.,24.):
            part,x0,edge=('32073',-4.,14.) if name=='lower' else ('3705',-8.,6.)
            add(f'fixed-back-bridge-tie-{name}-{w:g}',part,[x0,y,w],I,step=4,color=0)
            add(f'fixed-back-bridge-spacing-{name}-{w:g}','3713',[-8.,y,w],GEAR_X,step=4)
            for x in (-22.,edge):
                add(f'fixed-back-bridge-end-{name}-{w:g}-{x:g}','32123a',[x,y,w],GEAR_X,step=4)

    add('position-fixed-turning-12T','32270',[INPUT_X,0,0],rX(phi)@GEAR_X, 'roll-input-gear',5,14,
        'Rotates in a fixed 8 mm axial pocket. Cross hole drives sliding output spindle.')
    drive_angle=phase-phi*12/20
    add('working-hand-crank-axle','32073',[-12,DRIVER_Y,0],rX(drive_angle), 'roll-input-driver',5,0)
    add('working-driver-20T','32269',[INPUT_X,DRIVER_Y,0],rX(drive_angle)@GEAR_X,'roll-input-driver',5,72)
    for x in (-22.,6.):
        add('manual-turn-driver-collar-'+str(x),'32123a',[x,DRIVER_Y,0],rX(drive_angle)@GEAR_X,'roll-input-driver')
    add('manual-Crank-2L','41677',[-26,DRIVER_Y,0],rX(drive_angle)@T.TO_W_HOLES_X,'roll-input-driver',6,14)
    pin_coord=np.array([-34.,DRIVER_Y,0.])+rX(drive_angle)@[0.,0.,8.]
    add('manual-crank-turn-grip','32062',pin_coord,rX(drive_angle),'roll-input-driver',6,0,
        'Stock input axle hand lever only; not an EV3 automatically installed.')

    # 55013 nominal length 64. Molded shoulder front face is +32 and inner face +31.2 from datum.
    # With center a-15.2, the inner stop face is a+16; the extreme front +16.8.
    add('moving-8L-stop-spindle','55013',[a-15.2,0,0],rX(phi),'nose-slide-roll',7,19,
        'OEM head end integral; X slip through stationary-in-X 12T key.')
    add('rear-yoke-follow-collar','3713',[a-8.,0,0],rX(phi)@GEAR_X,'nose-slide-roll',7,14,
        'This rear sleeve placement uses clutch, not an independent spindle keep against reverse push.')
    add('front-real-compression-spacer','32123a',[a+6.,0,0],rX(phi)@GEAR_X,'nose-slide-roll',7,14,
        'Actual stock 4 mm span a+4…a+8; front hub compresses it into yoke face.')
    add('front-output-key-bearing','6536',[a+12.,0,0],rX(phi),'nose-slide-roll',7,72,
        '8 mm cross bore a+8…a+16, between two solid faces (spacer and molded shoulder); W port is actual nose torque takeoff.')
    # No wide clevis/radial pointer flies through the throat. The 6536 W eye is the
    # live manual torque port, and remains open here for a later test coupler.
    # Build two lower stator bridges using matching genuine beams/pin joints.
    for u in (0.,48.):
        add(f'dock-lower-fixed-bridge-{u:g}','32278',[u,-16.,0.],T.TO_W_HOLES_X,'dock-stator',9,71)
        for w in (-40.,40.):
            add(f'common-centred-vertical-riser-{u:g}-{w:g}','32316',[u+8.,0.,w],T.UP_HOLES_X,'dock-stator',9,71)
            for y in (-16.,0.,16.):
                add(f'common-centred-riser-pin-{u:g}-{w:g}-{y:g}','2780',[u+4,y,w],I,'dock-stator',9,0)
    add('lower-moving-round-crossbar','32316',[a,-16.,0.],T.TO_W_HOLES_X,'dock-mover',10,4)
    # Two true compression ribs (not pin tension or contact in an abstract hole).
    # Both rigid X faces register with upper/lower yoke plates at x=a-4.
    for w in (-8.,8.):
        add(f'stock-preload-vertical-compression-rib-{w:g}','32523',[a-8.,-8.,w],T.UP_HOLES_X,'dock-mover',10,4)
        for y in (-16.,0.):
            add(f'preload-rib-2780-through-{w:g}-{y:g}','2780',[a-4.,y,w],I,'dock-mover',10,0)
    for w,q in [(-16.,'N'),(16.,'P')]:
        for x,label in ((8.,'rear'),(56.,'front')):
            add(f'lower-dock-fixed-15100-{label}-{q}','15100',[x,-16.,w],np.diag([-1.,1,-1.]),'dock-stator',9,0)
            add(f'lower-dock-fixed-join-{label}-{q}','2780',[x,-20.,w],RXY,'dock-stator',9,0)
        add('lower-dock-7L-rail-'+q,'32524',[32.,-24.,w],BEAM_X_HOLES_Y,'dock-stator',9,14)
        add('lower-moving-dock-eye-'+q,'15100',[a+8.,-16.,w],np.diag([-1.,1,-1.]),'dock-mover',10,0)
        if docked:
            add('LOAD-DUAL-MANUAL-DOCK-PIN-'+q,'2780',[24.,-20.,w],RXY,'manual-dock-lock',11,4,
                'Remove both before axial travel. Real round bore mechanical shear, no physical installation or endurance claim.')
    return pp

def mesh(p):
    return C.mesh(p['part'])*.4@np.asarray(p['rot']).T+p['xyz_mm']

def proof(p):
    a0=one(0.,0.)
    a1=one(16.,0.,True)
    row=lambda aa,id:next(q for q in aa if q['id']==id)
    u=lambda q:[float(mesh(q)[...,0].min()),float(mesh(q)[...,0].max())]
    x0=u(row(a0,'moving-8L-stop-spindle'))
    x1=u(row(a1,'moving-8L-stop-spindle'))
    gear=u(row(a1,'position-fixed-turning-12T'))
    keyed=dict(spindle_axial_bounds_mm=[x0,x1],input_12t_axial_mm=gear,
        full_key_engagement_depth_at_retract_deploy_mm=[min(z[1],gear[1])-max(z[0],gear[0]) for z in (x0,x1)],
        gear_axial_stations_mm=[-16.,0.],front_gear_bearing='real 32316 front center bridge on two 12L guides; captive between rear spacers and real 8mm stop inserts',gear_pitch_centre_distance_mm=16.,
        output_hub_axial_at_extended_mm=u(row(a1,'front-output-key-bearing')),
        fork_mount_true_axis_y_mm=8.)
    return dict(run_status='OEM CAD as-is verification pending; not an assembled robot', release=False,
        constrained_motion=dict(slide_mm=[0.,16.],turn_input='independent 20T→12T',manual_dock_only_at_s_mm=16.,
        physical_body_linkage='Fixed X rails + moving 32316 stator. Input key rotates phi but stays fixed in X. Long 55013 both slides s and rotates phi, driven output key block offers the actual W-axis connection for axial and roll torque.',
        pad_evidence='Not present: bare original 6536 keyed output port only. Off-axis spring compression pilot can load output axle via rear bracket; does not prove actual independent right/left cube-pad precompression. No 56mm cube torque, servo gear or automated nose installed.'),
        keyed_transfer=keyed,
        lock_details=dict(movable_eyes_x_mm=[8.,24.],stationary_lock_x_aliases_mm=[8,16,24,32,40,48,56], fixed_selected_dock_x_mm=24.,
                         axes='Two Y snap pins W±16 at Y−20 at extension, positively block s under ideal intact pin shear while allowing independent spin.',
                         caveat='Fixed rail has many grid holes; fixture-only assemble label both x24 holes. Other positions are not authorized. Safety performance and lip engagement are not proven.'),
        axle_preload_path='For outward load on W output eye, hard key block face→real 32123a compression face→travelling 32316 square rear face→two genuine 32523 vertical compression ribs→original lower moving 32316 (hard registered pair)→6536 hard seats→two Y dock pins through the true round seats→fixed lower beam pair→stator bridges. Axis reverse-service take-up rear collar is friction fit, not a certified shutter.',
        parts=dict(Counter(q['part'] for q in p)),geometry_only_release=False,
        sources=T.UPSTREAM)

def produce(out):
    out.mkdir(parents=True,exist_ok=True)
    pp=one(16,0,docked=True)
    for s,ph,k in [(0,0,False),(8,30,False),(16,0,True),(16,45,True),(16,90,True)]:
        CORE.mpd(one(s,ph,docked=k),out/f'nose16-s{s:02d}-phi{ph:03d}.mpd')
    base=proof(pp)
    (out/'nose16-model.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n')
    (out/'nose16-parts.json').write_text(json.dumps([dict(slide=s,phi=p,docked=d,parts=one(s,p,d)) for s,p,d in [(0,0,False),(8,30,False),(16,0,True),(16,45,True),(16,90,True)]],indent=2)+'\n')
    print(json.dumps(base['keyed_transfer'],ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'models')
    a=p.parse_args()
    produce(a.out)
