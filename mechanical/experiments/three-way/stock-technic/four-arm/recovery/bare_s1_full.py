"""Published native bare S1-4F at X96, + actual 48.8 low tray.

All four ports exhaust signed quarter/half-turn, unlocked retract, empty
angle return, align and advance. Neighbor ports stationary extended.
No cubie, pad, W24/R3 upper drive bridge, real extraction sweep, powered
actuator or permission. This intentionally does not replace lost R3 checks.
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
from functools import lru_cache
from itertools import product
import numpy as np
from r3_pin_local import upcoming_c, strict, BASE, REF

HERE=Path(__file__).resolve().parent
MODEL='mechanical/experiments/three-way/stock-technic/four-arm/compact/models/S1-4F-foundation-bare-review.mpd'
SLIDE=('moving-round-through-hole-crossbar','lower-moving-round-crossbar',
       'stock-preload-vertical-compression-rib-','preload-rib-2780-through-','moving-dock-hard-seat-',
       'moving-dock-seat-guiding-axle-')
SPIN_SLIDE=('moving-8L-stop-spindle','rear-yoke-follow-collar',
            'front-real-compression-spacer','front-output-key-bearing')
SPIN=('turning-stock-60483-manual-key',)
RETIRE={'R_end112','L_end112','R_endpin72_112','R_endpin88_112','L_endpin72_112','L_endpin88_112'}
SHORT_DROP={'x_locator_middle_spacer','x_locator_left_lower_longpin','x_locator_bar_to_thinLs_pin','x_locator_native32140'}
ORIGIN=np.array([96.,0.,0.])
R_RIGHT=np.diag([-1.,1.,-1.])
EPS=1e-7

def load_scene(C,base=BASE):
    raw=subprocess.check_output(['git','-C',str(base),'show',f'{REF}:{MODEL}'])
    groups={};key=''
    for rawline in raw.decode('utf-8-sig').splitlines():
        line=rawline.strip()
        if line.startswith('0 FILE '):
            key=line[7:].casefold().replace('\\','/');groups[key]=[]
        elif key:groups[key].append(line)
    for name,lines in list(groups.items())[1:]:C.files[name]=lines
    C.mesh.cache_clear()
    lab=''
    top=[]
    for line in next(iter(groups.values())):
        if line.startswith('0 '):lab=line[2:]
        if line.startswith('1 '):
            p=line.split()
            n=' '.join(p[14:]).casefold()
            pos=np.array(p[2:5],float)*.4; r=np.array(p[5:14],float).reshape(3,3)
            top.append((lab,n,(C.mesh(n)*.4)@r.T+pos))
    return top,hashlib.sha256(raw).hexdigest()

def low_tray(C,base=BASE):
    sys.path.insert(0,str(base/'mechanical'/'experiments'/'three-way'/'four-arm'))
    import build as B
    out=[]
    d=48.8
    core={p.note:p for p in C.core_parts()}
    for id,p in core.items():
        r=B.ROLE[id]
        if id in RETIRE|SHORT_DROP or r=='lever':continue
        t=p.pos*.4
        if r=='moving':t=t+[0.,d,0.]
        n='32523.dat' if id=='x_locator_upper_bar' else p.name
        out.append((id,n,(C.mesh(n)*.4)@p.rot.T+t))
    for p in B.lever(d):out.append(('lever:'+p.note,p.name,C.world(p)))
    for side,H in [('R',np.eye(3)),('L',np.diag([-1.,1.,-1.]))]:
        A=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
        p=B.native('32140.dat',H@[72.,96.,-8.],H@A,side+'_low48_L32140',14)
        out.append((p.note,p.name,C.world(p)))
        old=core[side+'_endpin72_112']
        for y in [104.,112.]:
           at=old.pos*.4;at[1]=y
           pp=B.native(old.name,at,old.rot,side+f'_low48_pin72_{y:g}',old.color)
           out.append((pp.note,pp.name,C.world(pp)))
    assert any(x[0].startswith('x_locator') for x in out)
    assert sum('_low48_L32140' in x[0] for x in out)==2
    return out

def worldmap(C,arm):
    A=C.m.ARM_ROT[arm]@C.m.ARM_ROT['R'].T
    return A@ORIGIN,A@R_RIGHT

def native_x_motion(C,arm,pose,world,style):
    u,phi=pose;o,T=worldmap(C,arm)
    Q=(world-o)@T
    if style.startswith('spin'):
        a=np.radians(phi);c,s=np.cos(a),np.sin(a)
        A=np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
        Q=Q@A.T
    if style.endswith('slide'):Q[...,0]+=u-16.
    return Q@T.T+o

def classify(id,arm):
    if not id.startswith(arm+'-'):return 'fixed'
    k=id[2:]
    if k.startswith(SPIN_SLIDE):return 'spin-slide'
    if k.startswith(SLIDE):return 'slide'
    if k.startswith(SPIN):return 'spin'
    return 'fixed'

def candidate_pass(C,arm,source,tray):
    active=[]
    targets=[]
    for id,n,t in source:
        style=classify(id,arm)
        is_lock=id.startswith(arm+'-LOAD-DUAL-MANUAL-DOCK-PIN-')
        if style!='fixed':
            active.append((id,n,t,style))
            continue
        if is_lock:continue
        # Own stationary carrier components are not included. The frozen
        # geometry evidence focuses on neighbors, feet and tray.
        if id.startswith(arm+'-'):continue
        block='foot' if re.match(r'^[RLFB]::',id) else 'neighbor' if re.match(r'^[RLFB]-',id) else 'published_stationary_floor'
        # Remove the old copy of lever, tray and supports; reconstruct from
        # frozen sources to the declared 48.8 configuration.
        if block=='published_stationary_floor' and not id.startswith(('R5 frame ','mount ','post ','bridge pin','split pivot','positive keeper','negative keeper')):continue
        targets.append((block,id,n,t))
    targets += [('48.8 OEM tray and lever',*z) for z in tray]
    for x in ('spin-slide','spin','slide'):
        assert any(y[3]==x for y in active),x
    return active,targets

def interval(vertices,phi0,phi1,oprm):
    # Entire part swept AABB exact in the active native coordinates for fixed
    # translation or fixed rotation, conservative for their simultaneous sum.
    o,T=oprm;q=(vertices-o)@T
    v=q[...,1]; w=q[...,2]
    a=np.arctan2(w,v);r=np.hypot(v,w)
    Sl,Sh=sorted([np.radians(phi0),np.radians(phi1)])
    mate=[]
    for offset in [0.,np.pi/2.]:
       p=a+Sl-offset;b=a+Sh-offset
       pc=np.cos(p);bc=np.cos(b)
       cmin=np.minimum(pc,bc)
       cmax=np.maximum(pc,bc)
       mi=np.floor((b-np.pi)/(2*np.pi))>=np.ceil((p-np.pi)/(2*np.pi))
       mx=np.floor(b/(2*np.pi))>=np.ceil(p/(2*np.pi))
       mate.append((np.min(np.where(mi,-r,cmin*r)),np.max(np.where(mx,r,cmax*r))))
    u=q[...,0]
    return np.array([u.min(),mate[0][0],mate[1][0]]),np.array([u.max(),mate[0][1],mate[1][1]])

def protect(start,end,Tcache,oprm):
    a,b=start,end
    o,T=oprm
    if a[1]==b[1]:
        a=np.array(a[2]);b=np.array(b[2]);return np.minimum(a.min((0,1)),b.min((0,1))),np.maximum(a.max((0,1)),b.max((0,1)))
    l,h=interval(Tcache,a[1],b[1],oprm)
    l[0]+=min(a[0],b[0])-16.; h[0]+=max(a[0],b[0])-16.
    pts=np.array(list(product(*zip(l,h))))@T.T+o
    return pts.min(0),pts.max(0)

def path(k):
    deg=np.linspace(0.,k,int(np.ceil(abs(k)/5))+1)
    for p in deg:yield ('extended_manual_bare_roll',16.,p)
    for s in np.linspace(16.,0.,9):yield ('unlocked_retract',s,k)
    for p in deg[::-1]:yield ('bare_empty_return',0.,p)
    for s in np.linspace(0.,16.,9):yield ('bare_unlocked_approach',s,0.)

def trial(C,arm,scene,platform,angles):
    active,target=candidate_pass(C,arm,scene,platform)
    ra=np.array([z[3].min((0,1)) for z in target])
    rb=np.array([z[3].max((0,1)) for z in target])
    oT=worldmap(C,arm)
    cnt=dict(arms=arm,active_parts=len(active),targets=len(target),groups={k:sum(z[0]==k for z in target) for k,_,_,_ in target})
    pose_cache={};moves=[]
    for angle in angles:
        frames=[];prev=None;minpad=None
        for ph,s,p in path(angle):
            key=(s,p)
            if key not in pose_cache:
                bad=[];worlds=[]
                for id,n,t,style in active:
                    z=native_x_motion(C,arm,(s,p),t,style);worlds.append(z)
                    lo,hi=z.min((0,1)),z.max((0,1))
                    jjs=np.flatnonzero(np.all(np.minimum(hi,rb)-np.maximum(lo,ra)>EPS,axis=1))
                    for j in jjs:
                        cat,b,k,m=target[j]
                        w=strict(z,m)
                        if w:bad.append(dict(**w,category=cat,part_ids=[id,b],ldraw=[n,k]))
                pose_cache[key]=(bad,worlds)
            bad,worlds=pose_cache[key]
            unc={}
            if prev:
                _,s0,p0,old=prev
                for i,(id,n,t,style) in enumerate(active):
                    angular=p0 if style.startswith('spin') else 0.
                    beta=p if style.startswith('spin') else 0.
                    ax0=s0 if style.endswith('slide') else 16.
                    ax1=s if style.endswith('slide') else 16.
                    l,h=protect([ax0,angular,old[i]],[ax1,beta,worlds[i]],t,oT)
                    sep=np.max(np.maximum(ra-h,l-rb),axis=1)
                    jx=int(np.argmin(sep))
                    if minpad is None or sep[jx]<minpad['signed_AABB_Linf_bound_mm']:
                        cat,b,k,m=target[jx]
                        minpad=dict(signed_AABB_Linf_bound_mm=float(sep[jx]),parts=[id,b],ldraw=[n,k],category=cat,
                                    arc_s_phi_start=[float(s0),float(p0)],arc_s_phi_end=[float(s),float(p)])
                    jj=np.flatnonzero(sep< -EPS)
                    for j in jj:
                        cat,b,k,m=target[j]
                        unc[(id,b)]=cat
            frames.append(dict(stage=ph,s_mm=float(s),phi_deg=float(p),strict=bad,
                nearby_pairs_uncertified_between_this_and_previous_sample=len(unc),continuous_AABB_exclusions=(len(active)*len(target)-len(unc)) if prev else None,
                nearby_pair_examples=[dict(ids=pair,type=k) for pair,k in list(unc.items())[:2]]))
            prev=(ph,s,p,worlds)
        by={}
        uiv=0
        for v in frames:
            if v['strict'] and v['stage'] not in by:by[v['stage']]=v
            uiv+=bool(v['nearby_pairs_uncertified_between_this_and_previous_sample'])
        result=dict(command_deg=angle,first_strict=by,total_frames=len(frames),
                    intervals_where_all_external_pairs_proved_separated=len(frames)-1-uiv,intervals_unresolved=uiv,smallest_external_sep_bound=minpad,frames=frames)
        print(arm,angle,len(frames),'strict',sum(bool(q['strict']) for q in frames),'continuous unresolved',uiv,flush=True)
        moves.append(result)
    return dict(parts=cnt,commands=moves)

def save_atomic(out,v):
    a=out.with_suffix('.writing')
    a.write_text(json.dumps(v,indent=2)+'\n')
    a.replace(out)

def main():
    p=argparse.ArgumentParser();p.add_argument('-o','--output',type=Path,default=HERE/'bare-stock-s1-full.json')
    p.add_argument('--arms',default='RLFB');p.add_argument('--angles',type=float,nargs='+',default=[90.,-90.,180.,-180.])
    p.add_argument('--base',type=Path,default=BASE);a=p.parse_args()
    C=upcoming_c(a.base);sc,sha=load_scene(C,a.base);tray=low_tray(C,a.base)
    z=dict(fail_closed=True,base=REF,published_scene_sha256=sha,source=MODEL,scope=__doc__,
        tested_clearance='external groups only; excludes active-module internal edge mates and pin insertion extraction action',
        angular_sample_step_deg=5,axial_step_mm=2,drop_mm=48.8,results={})
    save_atomic(a.output,z)
    for arm in a.arms:
        z['results'][arm]=trial(C,arm,sc,tray,a.angles);save_atomic(a.output,z)

if __name__=='__main__':main()

