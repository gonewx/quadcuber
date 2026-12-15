"""Minimal OEM transverse AND-bolt geometry coupon; proposed guards, no actuator or physical release."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json,sys
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'axial'))
import axial as A
import axial_core as AO
from sweep_assembly import mesh_cross
C=A.C;X,Y,W=np.eye(3);I=np.eye(3);R=A.R
src=H.parent/'pocket_ldraw'/'32184.zip'
with ZipFile(src) as z:
    for n in z.namelist():
        k=n.split('/',1)[1]
        if k not in C.files or k=='32184.dat':C.files[k]=z.read(n).decode('utf-8-sig').splitlines()
BOLT_R=R(W,X,Y)
STATOR_SOCKET_R=R(W,Y,-X)
JAW_R=R(-Y,W,-X) # original end cross hole at (0,0,0), stock round hole points rearward
STATOR_WALL_R=R(-W,Y,X) # holes normal Y, not aligned with transverse bolt W
def fixture(c,j,b,phase=0):
    if not (0<=c<=24 and 0<=j<=4. and -8<=b<=8):raise ValueError((c,j,b))
    out=[]
    def add(n,k,p,r=I,grp='stop',step=1,color=71):
        assert np.allclose(np.asarray(r).T@r,I) and np.linalg.det(r)>0.999
        out.append({'id':k,'part':str(n)+'.dat','xyz_mm':list(p),'rot':r.tolist(),'group':grp,'step':step,'color':color})
    add(32524,'fixed-solid-sidewall-crosswise-holes',(-8.,0.,16.),STATOR_WALL_R,'fixed',1)
    add(32184,'fixed-front-only-cross-socket',(24.,8.,16.),STATOR_SOCKET_R,'fixed',1,4)
    # Real fixed 5x7 frame. Upper 32184 axle and orthogonal radial pin prevent a one-pin hinge.
    add(64179,'fixed-frame-5x7',(8.,0.,24.),R(Y,W,X),'frame',1)
    add(4519,'fixed-socket-upper-W-key',(24.,16.,20.),BOLT_R,'frame',1,0)
    for w in (10.,30.):
        add('32123a',f'fixed-socket-upper-W-key-retainer-{w}',(24.,16.,w),I,'frame',1)
    add(15100,'fixed-socket-orthogonal-X-registration',(32.,8.,16.),R(-X,W,Y),'frame',1,0)
    add(2780,'fixed-socket-orthogonal-to-frame-pin',(32.,8.,20.),BOLT_R,'frame',1,0)
    for x in (-8.,8.):
        add(32316,f'fixed-frame-upright-{x}',(x,0.,32.),R(X,-W,Y),'frame',1)
        for y in (-16.,16.):
            add(2780,f'fixed-frame-upright-pin-{x}-{y}',(x,y,28.),BOLT_R,'frame',1,0)
        add(15100,f'fixed-frame-sidewall-foot-{x}',(x,0.,24.),R(W,Y,-X),'frame',1,0)
        add(43857,f'fixed-frame-sidewall-deck-bridge-{x}',(x,8.,20.),I,'frame',1)
        for w in (16.,24.):
            add(2780,f'fixed-frame-sidewall-deck-pin-{x}-{w}',(x,4.,w),R(Y,-X,W),'frame',1,0)
    add(60483,'jaw-open-only-cross-socket',(c+j,0.,-16.),JAW_R,'jaw',2,4)
    add(60483,'carriage-anti-roll-guide-W0',(c,0.,0.),JAW_R,'carriage',3,72)
    add(60483,'carriage-anti-roll-guide-W8',(c,0.,8.),JAW_R,'carriage',3,72)
    add(2780,'carriage-pair-structural-pin',(c-8.,0.,4.),BOLT_R,'carriage',3,0)
    add(3705,'transverse-32mm-keyed-bolt',(c,0.,b),A.M.rot_z(phase)@BOLT_R,'bolt',4,14)
    return out
def crossings(c,j,b,phase=0,raw=True):
    pp=fixture(c,j,b,phase);bolt=next(p for p in pp if p['group']=='bolt')
    m=A.world(bolt)
    out=[]
    for p in pp:
        if p['group'] not in ('fixed','jaw'):continue
        h=mesh_cross(m,A.world(p))
        if h is not None:out.append({'member':p['id'],'part':p['part'],'point_mm':h[0].round(6).tolist(),'triangles':[h[1],h[2]]})
    return out
def directed_limit(c,j,start,direction,step=.5):
    q=np.arange(start,-start+direction*.001,step*direction)
    for i,b in enumerate(q):
        hits=crossings(c,j,float(b))
        if hits:
            return {'direction':direction,'from_w_mm':start,'first_hit_w_mm':float(b),'last_no_hit_w_mm':None if i==0 else float(q[i-1]),
                    'hits':hits}
    return {'direction':direction,'from_w_mm':start,'end_w_mm':float(q[-1]),'first_hit_w_mm':None}
def load_perturbations():
    out=[]
    pp=fixture(24.,0.,0.)
    d={a['id']:A.world(a) for a in pp}
    bore_ids=['jaw-open-only-cross-socket','fixed-front-only-cross-socket']
    for id in bore_ids:
        for direction in (-1.,1.):
            for dx in (.05,.10,.25):
                r=mesh_cross(d[id]+[dx*direction,0.,0.],d['transverse-32mm-keyed-bolt'])
                out.append(dict(socket=id,attempted_relative_X_motion_mm=dx*direction,
                                mesh_stop_witness=None if r is None else r[0].round(6).tolist()))
    return out
def scan():
    front=[]
    for c in (0.,4.,8.,12.,16.,18.,19.,19.6,20.,20.4,21.,22.,23.,23.5,23.75,23.9,24.):
        lim=directed_limit(c,0.,-8.,1)
        front.append({'carriage_x_mm':c,'jaw_x_mm':0.,**lim})
        print("forward",c,lim['first_hit_w_mm'],[(h['part'],h['point_mm']) for h in lim.get('hits',[])][:1],flush=True)
    reverse=[]
    for j in (0.,.05,.1,.2,.4,.5,1.,2.,3.811):
        lim=directed_limit(24.,j,8.,-1)
        reverse.append({'carriage_x_mm':24.,'jaw_x_mm':j,**lim})
        print("reverse",j,lim['first_hit_w_mm'],[(h['part'],h['point_mm']) for h in lim.get('hits',[])][:1],flush=True)
    trials=[]
    for c,j in [(12.,0.),(20.,0.),(23.5,0.),(23.9,0.),(24.,0.),(24.,.05),(24.,.5),(24.,1.),(24.,3.811)]:
        for b in (-8.,-4.,0.,4.,8.):
            trials.append({'c_mm':c,'j_mm':j,'b_mm':b,'strict':crossings(c,j,b)})
    return {'source':{'path':'pocket_ldraw/32184.zip','url':'https://library.ldraw.org/library/official/parts/32184.zip',
                      'sha256':sha256(src.read_bytes()).hexdigest()},
            'status':'HOLD geometry coupon',
            'design':{'bolt':'3705 original 4L through cross axle','stator-only-front-socket':'32184 upper cross block, sidewall upstream 32524 holes Y',
                      'jaw-only-open-socket':'60483 native Z points back; cross bore only opens in open datum','inner_side_faces_W_mm':[-12.,12.],
                      'W_command_positions_mm':[-8.,8.], 'max_positive_overlap_after_unloaded_face_e_mm':8.,
                      'positive_engagement_relations':'jaw e=4-b, stator e=4+b; cap at physical plate thickness, deduct bevel and real approach play.',
                      'input_spare_R24_mm':3.042724138071037,
                      'required_ideal_switch_transfer_amplification':16./3.042724138071037},
            'forward_motion_c_only_open_j':front,'reverse_lock_test_front_socket_seated':reverse,'strict_trials':trials,
            'nominal_midpoint_both_lock_relative_X_perturbations':load_perturbations(),
            'limits':['Proof scope only sharp surface crossings, not contact pressure or physically measured clearance.',
                      'Real bolt/guide angular key and two receiver stacks need loaded fit.',
                      'Cross-bolt has a distinct passive transverse coordinate; not a second actuator yet, but no mechanically coupled cam has been delivered. No servo, cube, or roller-drive installation.']}
if __name__=='__main__':
    for name,c,j,b in [('travel',12.,0.,-8.),('front-double-engaged',24.,0.,0.),
      ('front-clamped',24.,3.811,8.),('REJECTED-early-toggle',23.5,0.,0.),('REJECTED-early-release',24.,1.,0.)]:
        AO.mpd(fixture(c,j,b),H/('latch-'+name+'.mpd'))
    (H/'and-latch-audit.json').write_text(json.dumps(scan(),indent=2)+'\n')
