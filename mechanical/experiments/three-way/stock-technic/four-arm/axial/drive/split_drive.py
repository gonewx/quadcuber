"""24 mm OEM axial hand-crank direct connection. Passive fixture only. HOLD."""
from pathlib import Path
from itertools import combinations
import json,math,sys
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
import axial as A
import axial_core as core
from sweep_assembly import mesh_cross
X,Y,Z=np.eye(3)
WAX=A.BY_Z
START=(-36.,-8.)
OUTPUT_Y=-16.
R,L=16.,48.
def kinematics(deg):
    if not 45<=deg<=135:raise ValueError('only chosen hand-crank sector')
    t=math.radians(deg)
    p=np.array([START[0]+R*math.cos(t),START[1]-R*math.sin(t),0.])
    q=np.array([p[0]+math.sqrt(L**2-(p[1]-OUTPUT_Y)**2),OUTPUT_Y,0.])
    return p,q,q[0]+8.
def line_axes(d,r=None):
    d=np.asarray(d);d=d/np.linalg.norm(d);N=Z if r is None else r
    return np.column_stack((np.cross(N,d),N,d))
def make(theta):
    P,Q,a=kinematics(theta)
    rows=core.core(a-8.,24)
    # Move stationary tie stacks one Technic pitch outward on existing half beams;
    # both w=48 bores then become available for the new aft pivot bearings.
    for part in rows:
        if part['id'].startswith(('fixed-structural-tie','fixed-tie-collar')):
            part['xyz_mm'][2]=float(np.sign(part['xyz_mm'][2])*56.)
    def add(n,id,p,r=np.eye(3),group='drive-motion',step=5,color=71):
        assert np.allclose(np.array(r).T@r,np.eye(3)) and np.linalg.det(r)>.999
        rows.append(dict(part=str(n)+'.dat',id=id,xyz_mm=list(p),rot=np.array(r).tolist(),group=group,step=step,color=color))
    # Rear half-pitch datum from real thicknesses, not a floating motor.
    # 6536 lower round sockets transmit into two spaced holes of each 32524.
    # x=-12 mount on 4mm collar at w32; x=-20 mount on 4+8mm stack at w48.
    for s in (-1,1):
        add(32524,f'pivot-aft-bearing-rail-{s}',[-36.,-8.,40.*s],A.TO_X_HOLES_Z,'drive-fixed',5)
        for x,w,pinx,pinpart,axis_x in [(-12.,32.,36.,3705,-6.),(-20.,48.,44.,3706,-10.)]:
            tw=w*s
            add(6536,f'pivot-mount-6536-{s}-{x}',[x,0.,tw],np.diag([1.,-1.,-1.]),'drive-fixed',5)
            add(pinpart,f'pivot-mount-tie-axle-{s}-{x}',[axis_x,0.,tw],group='drive-fixed',step=5,color=0)
            add(2780,f'pivot-mount-radial-pin-{s}-{x}',[x,-8.,pinx*s],WAX,'drive-fixed',5,color=0)
            add('32123a',f'pivot-mount-4mm-spacer-{s}-{x}',[-6.,0.,tw],A.GEAR_X,'drive-fixed',5)
            add('32123a',f'pivot-mount-tail-retainer-{s}-{x}',[x-6.,0.,tw],A.GEAR_X,'drive-fixed',5,color=14)
            add('32123a',f'pivot-mount-forward-retainer-{s}-{x}',[6.,0.,tw],A.GEAR_X,'drive-fixed',5,color=14)
            if x==-20.:
                add(3713,f'pivot-mount-8mm-spacer-{s}-{x}',[-12.,0.,tw],A.GEAR_X,'drive-fixed',5)
        if s<0:
            add('32123a',f'pivot-shaft-retainer-{s}',[-36.,-8.,46.*s],group='drive-motion')
    add(3708,'common-rotating-hand-crank-shaft',[-36.,-8.,0.],WAX,step=5,color=0)
    d=np.array([-math.sin(math.radians(theta)),-math.cos(math.radians(theta)),0.])
    add(41677,'outer-manual-crank-handle',[-36.,-8.,46.],line_axes(d),step=5,color=14)
    add(32062,'outer-manual-crank-hand-pin',np.array([-36.,-8.,52.])+8*d,WAX,step=5,color=71)
    # Axial output stays separate from the central roll spindle: secondary crossbar y=-16.
    add(32316,'lower-output-crossbar',[a,-16.,0.],A.TO_W_HOLES_X,step=6,color=4)
    for s in (-1,1):
        # Forward-facing symmetric ties: pressing/pulling normal to the x pins is a
        # bench-only condition until insert/pull forces or mechanical captures are proven.
        for y in (-16.,0.):
            add(15100,f'forward-coupler-{s}-{y}',[a+8.,y,s*8.],np.diag([-1.,1.,-1.]),step=6,color=0)
        add(18654,f'forward-coupler-8mm-spacer-{s}',[a+8.,-8.,s*8.],step=6)
        add(6558,f'forward-coupler-pin-{s}',[a+8.,-8.,s*8.],A.R(Y,-X,Z),step=6,color=0)
    add(15100,'output-eye-W-fixed-to-lower-crossbar',Q,A.R(X,Z,-Y),step=6,color=0)
    for s in (-1,1):
        add(32056,f'twin-hand-crank-{s}',[-36.,-8.,10.*s],line_axes(P-[*START,0.]),step=7,color=4)
        add(32524,f'twin-48mm-round-hole-link-{s}',(P+Q)/2+[0.,0.,16.*s],line_axes(Q-P),step=7)
        add(4519,f'twin-crank-end-axle-{s}',P+[0.,0.,14.*s],WAX,step=7,color=0)
        add(3713,f'output-axle-W-8mm-spacer-{s}',Q+[0.,0.,8.*s],step=7,color=71)
        add('32123a',f'output-axle-W-collar-{s}',Q+[0.,0.,22.*s],step=7,color=14)
    add(3706,'shared-output-pivot-W',Q,WAX,step=7,color=0)
    return rows
def approved_fit(k,m):
    # Explicit label pairs: standard friction-pin insertion or deliberate keyed shaft fit.
    xs=(k,m); names=set(xs)
    if 'coaxial-sliding-key-12L' in names and any(t.startswith('thrust-face-collar-') for t in xs):return 'original push collar press fit'
    if 'shared-output-pivot-W' in names and any(t.startswith(('output-axle-W-collar-','output-axle-W-8mm-spacer-')) for t in xs):return 'keyed output spacers / collars'
    if 'shared-output-pivot-W' in names and ('output-eye-W-fixed-to-lower-crossbar' in names or any(t.startswith('twin-48mm-round-hole-link-') for t in xs)):return 'round eye axle seat (verify molded fit at table)'
    if {'outer-manual-crank-handle','outer-manual-crank-hand-pin'}==names:return 'keyed manual handle peg'
    if {'outer-manual-crank-handle','common-rotating-hand-crank-shaft'}==names:return 'keyed manual handle socket'
    if 'common-rotating-hand-crank-shaft' in names and any(t.startswith(('twin-hand-crank-','pivot-shaft-retainer-')) for t in xs):return 'keyed crank or external collar'
    for s in (-1,1):
        for u in (-12.,-20.):
            if f'pivot-mount-tie-axle-{s}-{u}' in names and any(t in names for t in
                    (f'pivot-mount-6536-{s}-{u}',f'pivot-mount-4mm-spacer-{s}-{u}',f'pivot-mount-8mm-spacer-{s}-{u}',
                     f'pivot-mount-tail-retainer-{s}-{u}',f'pivot-mount-forward-retainer-{s}-{u}')):
                return 'intended original keyed anchor stack'
            if {f'fixed-guide-0.0-{s}',f'pivot-mount-tie-axle-{s}-{u}'}==names:
                return 'stock cross axle through intended 32524 round bearing bore (bench fit required)'
            if f'pivot-mount-radial-pin-{s}-{u}' in names and (
                    f'pivot-mount-6536-{s}-{u}' in names or f'pivot-aft-bearing-rail-{s}' in names):
                return 'round bearing-rail snap fitting'
        if {f'common-rotating-hand-crank-shaft',f'pivot-aft-bearing-rail-{s}'}==names:return 'round hand-crank bearing'
        if {f'twin-crank-end-axle-{s}',f'twin-hand-crank-{s}'}==names:return 'keyed crank-pin interface'
        if {f'twin-crank-end-axle-{s}',f'twin-48mm-round-hole-link-{s}'}==names:return 'round link on crank-end axle'
        if {f'forward-coupler-8mm-spacer-{s}',f'forward-coupler-pin-{s}'}==names:return '3L snap pin through original round spacer'
        for y in (-16.,0.):
            if f'forward-coupler-{s}-{y}' in names and any(t in names for t in (f'forward-coupler-pin-{s}','lower-output-crossbar' if y<0 else 'moving-round-through-hole-crossbar')):
                return 'stock snap seat'
    if {'output-eye-W-fixed-to-lower-crossbar','lower-output-crossbar'}==names:return 'stock snap seat'
    return None
def examine(theta):
    rows=make(theta)
    d={p['id']:p for p in rows}; mesh={k:A.world(p) for k,p in d.items()}
    b={}
    for i,t in mesh.items():
        f=t.reshape(-1,3);b[i]=(f.min(0),f.max(0))
    strict=[];contact=[];minsep=1.e10
    # Restrict to candidate moving assembly or its bearings vs installed geometry;
    # old-old static baseline contacts have been reviewed in the hand-push study.
    for a,c in combinations(mesh,2):
        if not any(d[k]['group'] in ('drive-motion','drive-fixed','slide','slide-rotate') for k in (a,c)):continue
        lo,hi=b[a];ql,qh=b[c]
        g=float(np.maximum(lo-qh,ql-hi).max())
        if g>-.0001:continue
        q=mesh_cross(mesh[a],mesh[c])
        if q is None:continue
        expected=approved_fit(a,c)
        row=dict(pair=[a,c],parts=[d[a]['part'],d[c]['part']],point_mm=q[0].tolist(),expectation=expected)
        (contact if expected else strict).append(row)
    return {'theta_deg':theta,'stroke_mm':float(kinematics(theta)[2]-8.),'noncontact_strict':strict,'intentional_strict_insertions':contact}
def run():
    ss=[]
    for angle in [45,55,65,75,85,90,95,105,115,125,135]:
        v=examine(angle);ss.append(v)
        print(angle,[(p['pair'],np.round(p['point_mm'],3).tolist()) for p in v['noncontact_strict']],flush=True)
    closest={str(a):kinematics(a)[2] for a in (45,135)}
    data={'status':'HOLD (offline, no force proof)', 'scope':__doc__,
          'hand_fixture':'Rear pivot mounts to the bench guides using fixed 4 and 4+8mm native stacks and two round-pin joins to each 32524 bearing rail. Not the EV3 frame.',
          'positive_stops':[8.,32.],'yoke_centers_at_sector_ends':closest,
          'architecture':'Twin 32056 keyed cranks / 32524 lever links at W ±16; shared 3706 pivot via 15100 lower eye; twin 15100 / 18654 / 6558 forward ties join two 32316 crossbars at y=0 and y=-16; fixed round-guide pair, independent roll shaft.',
          'results':ss}
    rotor=A.C.mesh('3708.dat').reshape(-1,3)*.4
    rr=float(np.max(np.linalg.norm(rotor[:,1:],axis=1)))
    data['rotor_radius_mm']=rr
    data['all_phase_roll_to_crank_y_clearance_lower_bound_mm']=8.-2.*rr
    data['non_bearing_intersection_count']=sum(len(r['noncontact_strict']) for r in ss)
    (H/'split-drive-audit.json').write_text(json.dumps(data,indent=2)+'\n')
    (H/'split-drive-parts.json').write_text(json.dumps({str(i):make(i) for i in (45,90,135)},indent=2)+'\n')
    for angle in (45,90,135):
        core.mpd(make(angle),H/f'split-drive-{angle:03}.mpd')
if __name__=='__main__':run()
