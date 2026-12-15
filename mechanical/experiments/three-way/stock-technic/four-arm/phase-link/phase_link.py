"""Native OEM 40/32 mm push-pull reverser and R32 counterexample. Offline only."""
import itertools,json,math,sys
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import numpy as np
from scipy.optimize import brentq
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'sequence'),str(H.parent/'checks')]
import sequence as Q
from sweep_assembly import mesh_cross
A=Q.A; E=np.eye(3); X,Y,W=E
for src in (H/'ldraw').glob('*.zip'):
    with ZipFile(src) as z:
        for n in z.namelist():
            k=n.split('/',1)[1]
            if k not in A.C.files or k==src.stem+'.dat':A.C.files[k]=z.read(n).decode('utf-8-sig').splitlines()
J=Q.CLOSED; WORK=5.5; T0=math.asin(WORK/32)
TWO_SLOTS_MM=2*(8+2*(6.364*.4-2.4))
def axial(t,r):
    h=16-r*math.sin(t);l=math.sqrt(48**2-h*h)
    return -24+r*math.cos(t)+l, -r*math.sin(t)+h*r*math.cos(t)/l
def angle(x,r):return brentq(lambda t:axial(t,r)[0]-x,math.radians(30),math.radians(150))
def ip(t):return 8*math.sin(t)-math.sqrt(32**2-(8*(math.cos(t)-1))**2)
GX,GW=-1.,-28.
for _ in range(40):
    GX=-math.sqrt(32**2-(GW+32)**2)-ip(T0)
    GW=4-math.sqrt(32**2-(32-GX-32*math.cos(T0))**2)
G=np.array([GX,8.,GW])
def constraint(t,p):
    return GX+ip(t)+8*math.sin(p)+math.sqrt(32**2-(GW+24+8*math.cos(p))**2)
END=brentq(lambda p:constraint(-T0,p),.1,.8)
def chain(f):
    p=f*END;t=brentq(lambda t:constraint(t,p),-.4,.4,xtol=1e-14)
    s,c=math.sin(p),math.cos(p)
    root=np.array([0.,16.,-16.]);dj=np.array([8*s,0,8*c]);a,d=root+dj,root-dj
    src=np.array([a[0]+math.sqrt(40**2-(a[2]+8)**2),16.,-8.])
    dst=np.array([GX+ip(t),16.,GW+8.])
    r0=G+[32*math.cos(t),8.,-32*math.sin(t)]
    b=r0[2]+math.sqrt(32**2-(32-r0[0])**2)-4
    return dict(A=a,D=d,S=src,T=dst,a=src[0]-8,B=b,t=t,p=p,r=r0)
def budget(r):
    theta=math.radians(50);u=axial(theta,r)[0];v=axial(math.radians(130),r)[0]
    m=max(abs(16.-r),abs(16.-r*math.sin(theta)));err=r*m*math.cos(theta)/math.sqrt(48**2-m*m)
    g=chain(1)['a']-32
    return dict(radius_mm=r,a50_mm=u,a130_mm=v,raw_50_130_mm=u-v,rear_error_mm=v-8,
      raw_sector_spare_mm=u-v-24-J-g,real_rear8_to_50_spare_mm=u-8-24-J-g,
      target_angles_deg={n:math.degrees(angle(a,r)) for n,a in [('rear_8',8),('front_32',32),('front_and_phase',32+g),('front_phase_and_clamp',32+g+J)]},
      derivative_abs_lower_50_130_mm_per_rad=r*math.sin(theta)-err,derivative_abs_upper_50_130_mm_per_rad=r+err)
def put(n,id,p,r=E,step=9,color=4):
    r=np.asarray(r);assert np.allclose(r.T@r,E) and np.linalg.det(r)>.999
    return dict(part=str(n)+'.dat',id=id,xyz_mm=list(p),rot=r.tolist(),group='phase-link',step=step,color=color)
def beam(n,id,p,q,extension=0):
    d=(q-p)/np.linalg.norm(q-p)
    return put(n,id,(q+p)/2+extension*d,A.R(np.cross(Y,d),Y,d))
def old(phi,r):
    prev=Q.R
    try:
        Q.R=r; rows=Q.stock(phi)
    finally:Q.R=prev
    if r==32:
        for p in rows:
            if p['id'].startswith('twin-hand-crank-'):p['part']='11478.dat'
    return rows
def join(f):
    q=chain(f);t=q['t'];b=q['B'];a=q['a'];theta=math.degrees(angle(a,24)); rows=old(theta,24)
    for p in rows:
        if p['id']=='forward-tie-5L--1':p['part']='3707.dat';p['xyz_mm'][1]=-8.
    mat=np.array([[math.cos(t),0,math.sin(t)],[0,1,0],[-math.sin(t),0,math.cos(t)]])
    i=G+[8*math.sin(t),-8.,8*math.cos(t)];ii=q['T']-[0,16.,0]
    YA=A.R(Y,-X,W);COL=A.R(W,X,Y)
    rows += [
      put('32123a','chain-source-collar',q['S']+[0,6.,0],COL,color=14),
      beam(32524,'chain-source-link40',q['A'],q['S'],4),
      beam(32316,'chain-return-link32',q['T'],q['D']),
      beam(32523,'chain-reverser32523',q['D']+[0,8,0],q['A']+[0,8,0]),
      put(4519,'chain-input-pin',q['A']+[0,4,0],YA,color=0),
      put(4519,'chain-output-pin',q['D']+[0,4,0],YA,color=0),
      put(3705,'chain-unmounted-ground-pin',(0,24,-16),YA,color=0),
      put(32073,'chain-target-pin',ii+[0,4.,0],YA,color=0),
      put('32123a','chain-target-collar',q['T']+[0,6.,0],COL,color=14),
      put(15100,'R4-lower-eye-unmounted',ii-[0,8.,0],E),beam(32316,'R4-input32',ii,i),
      put(4519,'R4-input-into-arm',i+[0,4,0],YA,color=0),
      put(32526,'R4-arm',G+mat@[32,0,0],mat@A.R(W,Y,-X)),
      put(32073,'R4-unmounted-ground-pin',G,YA,color=0),
      put(4519,'R4-output-into-arm',q['r']-[0,4,0],YA,color=0),
      beam(32316,'R4-output32',q['r'],np.array([32,16,b+4])),
      put(32524,'latch-stator-upstream-wall',(-8,-8,16),A.R(-W,Y,X)),
      put(32184,'latch-stator-round-receiver',(32,-8,16),A.R(Y,X,-W)),
      put(43857,'latch-jaw-round-receiver',(20,0,-16),A.R(-Y,W,-X)),
      put(5713,'latch-jaw-key',(24,0,b+12),A.R(-W,Y,X),color=0),
      put(5713,'latch-stator-key',(32,-8,b-12),A.R(W,Y,-X),color=0),
      put(32526,'latch-yoke',(32,8,b-20),np.diag([-1.,-1.,1.])),
      put(2780,'latch-jaw-pin',(24,4,b+12),YA,color=0),
      put(18654,'latch-stator-eye-spacer',(32,0,b-12),E),
      put(6558,'latch-stator-pin',(32,0,b-12),YA,color=0),
      put(32062,'latch-drive-pin',(32,12,b+4),YA,color=0)]
    return rows,q,theta
def intentional(a,b):
    pair={a,b}
    mates={'chain-source-collar':('forward-tie-5L--1',),'chain-source-link40':('forward-tie-5L--1','chain-input-pin'),
      'chain-return-link32':('chain-output-pin','chain-target-pin'),
      'chain-reverser32523':('chain-output-pin','chain-input-pin','chain-unmounted-ground-pin'),
      'chain-target-pin':('chain-target-collar','R4-lower-eye-unmounted','R4-input32'),
      'R4-input-into-arm':('R4-input32','R4-arm'),'R4-output-into-arm':('R4-output32','R4-arm'),
      'R4-unmounted-ground-pin':('R4-arm',),'latch-drive-pin':('R4-output32','latch-yoke'),
      'latch-jaw-pin':('latch-yoke','latch-jaw-key'),
      'latch-stator-pin':('latch-stator-eye-spacer','latch-stator-key','latch-yoke')}
    return Q.intentional(a,b) or ('designed coaxial pin/bore' if any(k in pair and any(n in pair for n in v) for k,v in mates.items()) else None)
def scan(rows,pred):
    ds={p['id']:p for p in rows};T={k:A.world(p) for k,p in ds.items()}
    B={k:(m.reshape(-1,3).min(0),m.reshape(-1,3).max(0)) for k,m in T.items()}
    result=[]
    for a,b in itertools.combinations(T,2):
        if not pred(a,b) or intentional(a,b):continue
        ai,ax=B[a];bi,bx=B[b]
        if np.any(np.maximum(ai-bx,bi-ax)>=-1.e-5):continue
        q=mesh_cross(T[a],T[b])
        if q is not None:result.append(dict(pair=[a,b],parts=[ds[k]['part'] for k in (a,b)],point_mm=q[0].round(6).tolist()))
    return result
def force():
    res=[]
    for f in np.linspace(0,1,1001):
        q=chain(f);u,v=chain(f-1e-5),chain(f+1e-5)
        g=(v['B']-u['B'])/(v['a']-u['a']);s=q['S']-q['A'];z=q['T']-q['D']
        res.append([g,abs(s[2]/s[0]),abs(z[2]/z[0]),*[g*abs(axial(angle(q['a'],r),r)[1]) for r in (24,32)]])
    m=np.array(res);cp,sp=math.cos(END),math.sin(END);e1=8*(1-cp);e2=abs(GW+32)+e1
    min_in=8*cp-e1*8*sp/math.sqrt(40**2-e1**2);max_out=8+e2*8*sp/math.sqrt(32**2-e2**2)
    ct,st=math.cos(T0),math.sin(T0);e=abs(GX)+32*(1-ct)
    min_R4=8*ct-(8*(1-ct))*8*st/math.sqrt(32**2-(8*(1-ct))**2)
    max_R4=32+e*32*st/math.sqrt(32**2-e**2)
    upper=max_out/min_in*max_R4/min_R4
    return dict(sample_names=['dB/dX','source_lateral_per_axial','return_lateral_per_axial','R24 torque Nmm/N','R32 torque Nmm/N'],
      sample_min=m.min(0).tolist(),sample_max=m.max(0).tolist(),continuous_source_derivative_lower_mm_per_rad=min_in,
      continuous_phase_gain_upper=upper,
      torque_Nmm_per_N_bound_before_measured_eta={r:upper*budget(r)['derivative_abs_upper_50_130_mm_per_rad'] for r in (24,32)},
      measured_minimum_force_margin_N=None)
def run():
    names=('chain-','R4-','latch-');out=[];r32=[]
    for f in np.linspace(0,1,9):
        rows,q,theta=join(f)
        hit=scan(rows,lambda a,b:a.startswith(names) or b.startswith(names))
        direct=scan(rows,lambda a,b:('moving-round-through-hole' in a+b and 'stop' in a+b))
        q={k:(v.round(9).tolist() if isinstance(v,np.ndarray) else v) for k,v in q.items()}
        out.append(dict(f=f,theta24_deg=theta,phase=q,hits=hit,old_direct_stop_hits=direct))
        print('joined',f,len(hit),len(direct),hit[:2],flush=True)
        if f in (0.,.5,1.):
            Q.C.mpd(rows,H/('joined-REJECTED-'+{0.:'entry',.5:'mid',1.:'reverse'}[f]+'.mpd'))
    a=budget(32)
    for theta in sorted(set((50.,60.,65.,70.,75.,85.,95.,105.,115.,125.,130.,*list(a['target_angles_deg'].values())[:2],a['target_angles_deg']['front_32']-.25))):
        rows=old(theta,32)
        hit=scan(rows,lambda a,b:any(n in a+b for n in ('twin-hand-crank','twin-48mm-round-link','twin-crank-end-axle','moving-round-through-hole')))
        r32.append(dict(theta=theta,requested_A=axial(math.radians(theta),32)[0],hits=hit))
        print('R32',theta,len(hit),hit[:2],flush=True)
    candidate=next((q for q in reversed(r32) if q['hits'] and 8-1e-8<=q['requested_A']<=32+1e-8),None)
    if candidate is not None:Q.C.mpd(old(candidate['theta'],32),H/'R32-REJECTED-in-stroke.mpd')
    over=next((q for q in reversed(r32) if q['hits'] and q['requested_A']>32+1e-8),None)
    if over is not None:Q.C.mpd(old(over['theta'],32),H/'R32-REJECTED-direct-overtravel.mpd')
    reverse=[]
    for f in (1.,.5):
        rows,q,_=join(f)
        for j in (.05,J):
            next(x for x in rows if x['id']=='latch-jaw-round-receiver')['xyz_mm'][0]=20+j
            hit=scan(rows,lambda a,b:set((a,b))=={'latch-jaw-round-receiver','latch-jaw-key'})
            reverse.append(dict(f=f,B_mm=q['B'],J_unopened_mm=j,hard=hit))
            if hit and j==.05:Q.C.mpd(rows,H/'joined-REJECTED-reverse-jaw-not-open.mpd')
    a=chain(0);b=chain(1)
    data=dict(status='HOLD: joined physical counterexample, no frame-keyed acquisition, no powered release',
      sources={p.name:sha256(p.read_bytes()).hexdigest() for p in (H/'ldraw').glob('*.zip')},
      grounded_stations_mm={'reverser':[0,24,-16],'R4':G.tolist()},
      true_end_joint_gap_at_acquisition_mm=math.dist(a['S'],a['T']),phase_source_motion_mm=b['a']-a['a'],
      phase_reverser_range_deg=[0,math.degrees(END)],total_two_slot_free_length_mm=TWO_SLOTS_MM,
      slots_are_frame_position_keys=False,force=force(),budgets=[budget(r) for r in (24,32)],
      joined_c24_J0=out,r32_native_mesh_samples=r32, r32_inside_hard_stop_contact=candidate,
      r32_direct_overtravel_first_sample=over, reverse_unopened_probe=reverse)
    (H/'audit.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':run()

