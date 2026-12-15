"""OEM opposed 9L soft spring preload fixture/CAD only. No cube release."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from itertools import combinations
from zipfile import ZipFile
import json,sys,math
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'axial'))
import axial as A
import axial_core as AO
from sweep_assembly import mesh_cross
from stock_head import poly_clip
C=A.C;I=np.eye(3);X,Y,W=I
R=A.R
for p in sorted((H/'ldraw').glob('*.zip')):
    with ZipFile(p) as z:
        for n in z.namelist():
            k=n.split('/',1)[1]
            if k not in C.files or k==p.stem+'.dat':
                C.files[k]=z.read(n).decode('utf-8-sig').splitlines()
# Actual source rays: 2909 horizontal (native Z) cross bore centre Y=-40 LDU,
# native piston-eye centre Y=0. The two stock shortcuts translate these subparts.
def eye_pitch(n):
    rows=[l.split() for l in C.files[n] if l.startswith('1 ')]
    cy=next(float(l[3])-40 for l in rows if l[-1]=='2909.dat')
    py=next(float(l[3]) for l in rows if l[-1]=='2910.dat')
    return (py-cy)*.4
D_MAX=eye_pitch('74741-f1.dat');D_MIN=eye_pitch('74741-f2.dat')
pad_v=C.mesh('45590.dat').reshape(-1,3)*.4
reaches=float(pad_v[:,0].max())
BASE_ROOT=28.+reaches
ANCHOR=112.
STATOR_STATIONS=(-120.,-76.,-52.,52.,76.,120.)
def build(delta=0., limits=None):
    out=[]
    def add(n,id,pos,rot=I,role='fixed',step=1,color=71):
        rot=np.asarray(rot)
        assert abs(np.linalg.det(rot)-1.)<1e-6 and np.allclose(rot.T@rot,I)
        out.append(dict(part=str(n)+'.dat',id=id,xyz_mm=list(pos),rot=rot.tolist(),group=role,step=step,color=color))
    def fixed_bridge(x,y):
        add(32278,f'bridge-{x}-{y}',(x,y,0.),A.TO_W_HOLES_X)
    for x in STATOR_STATIONS:
        s=int(np.sign(x)); fixed_bridge(x,24.)
        if abs(x) in (52.,76.):
            for w in (-24.,24.):
                add(43857,f'linear-fixed-hard-stop-{x}-{w}',(x,8.,w),A.TO_W_HOLES_X)
        else:
            fixed_bridge(x,8.)
        for w in (-28.,28.):
            add(32523,f'station-upright-8-24-{x}-{w}',(x+s*8.,16.,w),A.UP_HOLES_X)
            for y in (8.,24.):add(2780,f'station-upright-pin-{x}-{w}-{y}',(x+s*4.,y,w),color=0)
    for w in (-40.,40.):
        add(50450,f'32L-closed-stator-tie-{w}',(0.,24.,w),step=2,color=0)
        for lo,hi in zip(STATOR_STATIONS,STATOR_STATIONS[1:]):
            u=lo+4.
            for length,n,o in [(16,62462,I),(8,3713,A.GEAR_X),(4,'32123a',A.GEAR_X)]:
                while u+length<=hi-4.+1.e-7:
                    add(n,f'fixed-spacer-w{w}-u{u}',(u+length/2.,24.,w),o,step=2)
                    u+=length
            assert abs(u-(hi-4.))<1.e-6
        for x in (-126.,126.):add('32123a',f'32L-stator-tie-collar-{x}-{w}',(x,24.,w),A.GEAR_X,step=2)
    for sign in (-1,1):
        tag='L' if sign<0 else 'R'
        root=sign*BASE_ROOT+delta if limits is None else sign*(limits[sign]-24.)
        piston=root+sign*16.
        center=root+sign*24.
        toward=-sign*X
        tail=-toward
        padrot=R(toward,-sign*Y,W)
        forkrot=R(np.cross(W,tail),W,tail)
        # Cylinder is fixed at actual main W-axis eye, native body eye y=-16mm.
        spring_R=R(sign*Y,toward,W)
        cyl_at=np.array([sign*ANCHOR,0,0])+spring_R@np.array([0.,16.,0.])
        add(2909,f'{tag} spring-cylinder-9L',cyl_at,spring_R,'spring-fixed',3,72)
        # Each moving piston is rigid native CAD; compressed steel coil is not fabricated
        # into an arbitrary re-scaled component. Source endpoints are embedded separately.
        add(2910,f'{tag} spring-piston-9L',(piston,0.,0.),spring_R,'spring-slider',4,0)
        add(45590,f'{tag} original-dry-shoe',(root,0.,0.),padrot,'rubber',5,0)
        for w in (-6.,6.):
            add(32056,f'{tag} pad-fork-double-cheek-{w}',(root,0.,w),forkrot,'slider',4,4)
        add(4519,f'{tag} keyed-45590-through-axle',(root,0.,0.),A.BY_Z,'slider',4,0)
        for w in (-10.,10.):
            add('32123a',f'{tag} key-45590-through-axle-collar-{w}',(root,0.,w),I,'slider',4,color=14)
        add(3706,f'{tag} slider-tail-piston-axle',(piston,0.,0.),A.BY_Z,'slider',4,0)
        add(3706,f'{tag} stationary-spring-eye-axle',(sign*ANCHOR,0.,0.),A.BY_Z,'fixed',3,0)
        for w in (-16.,16.):
            add(6536,f'{tag} spring-fixed-eye-flank-{w}',(sign*ANCHOR,0.,w),R(W,Y,-X),'fixed',3)
            add(2780,f'{tag} spring-fixed-eye-flank-mount-pin-{w}',(sign*116.,8.,w),I,'fixed',3,color=0)
        for w in (-22.,22.):
            add('32123a',f'{tag} stationary-spring-eye-collar-{w}',(sign*ANCHOR,0.,w),I,'fixed',3,color=14)
            add('32123a',f'{tag} slider-tail-piston-axle-collar-{w}',(piston,0.,w),I,'slider',4,color=14)
        for j in (-1,1):
            add(6536,f'{tag} slide-crossblock-{j}',(piston,0.,12.*j),R(W,Y,-X),'slider',4)
            add(2780,f'{tag} slide-crossblock-mount-pin-{j}',(piston+sign*4.,8.,12.*j),I,'slider',4,color=0)
            add(43857,f'{tag} slide-main-guide-block-{j}',(center,8.,16.*j),A.TO_W_HOLES_X,'slider',4,4)
            add(3706,f'{tag} fixed-linear-rail-{j}',(64.*sign,8.,20.*j),I,'fixed',3,0)
            for x in (46.,82.):add('32123a',f'{tag} fixed-guide-collar-{j}-{x}',(x*sign,8.,20.*j),A.GEAR_X,'fixed',3)
    return out
def sec_value(delta):
    pp=build(delta);out={}
    for sign,t in [(-1,'L'),(1,'R')]:
        root=sign*BASE_ROOT+delta
        cx=root+sign*24.
        px=root+sign*16.
        domain=np.array([[-28.+delta,-28.,-28.],[28.+delta,28.,28.]])
        rr=next(p for p in pp if p['id']==t+' original-dry-shoe')
        mesh=A.world(rr).reshape(-1,3)
        plane=delta+sign*28.
        d=sign*(mesh[:,0]-plane)
        point=mesh[np.argmin(d)]
        assert abs(float(d.min()))<.00001
        eye=abs(sign*ANCHOR-px);c=D_MAX-eye
        assert 0<c<D_MAX-D_MIN
        out[t]={'raw_shoe_tangent_gap_mm':float(d.min()),'contact_witness_mm':point.tolist(),
          'lens_axes_nominal_distance_mm':eye,'spring_compression_geometry_mm':c,
          'hard_stop_slide_body_center_signed_u_mm':cx,'mechanical_stop_gaps_mm':[sign*cx-60.,68.-sign*cx],
          'both_contacts_require_actual_spring_positive_force_and_freely_sliding_GUIDE':True}
    return out
if __name__=='__main__':
    rows={str(delta):sec_value(delta) for delta in (-1.,-.5,0.,.5,1.)}
    out={'status':'HOLD','axes':'mm: signed +X right, Y up, W across layers',
      'source_9L_eyes_mm':[D_MIN,D_MAX],
      'full_hard_carriage_center_abs_x_mm':[60.,68.],
      'hard_stop_order_eye_distance_mm':[52.,60.],
      'pad_native_true_radial_reach_mm':reaches,'anchor_abs_x_mm':ANCHOR,
      'signed_cases':rows,'stock_bom':dict(Counter(p['part'] for p in build())),
      'sources':[{ 'name':p.name,'sha256':sha256(p.read_bytes()).hexdigest(),
                   'url':f'https://library.ldraw.org/library/official/parts/{p.name}'} for p in sorted((H/'ldraw').glob('*.zip'))]}
    for delta in (-1.,0.,1.):AO.mpd(build(delta),H/f'preload-station-{delta:+.0f}mm.mpd')
    (H/'preload-geometric.json').write_text(json.dumps(out,indent=2)+'\n')
    print(rows)
