#!/usr/bin/env python3
"""Original full-footprint four-arm front and rear pressure reactions, no load release."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

SOURCE='624194a68519c17a6e8a4e71711c3683fbc1dc3cc56140ae9e21cd89ff1d75b5'
X,Y,Z=np.eye(3)

def parent(root):
    d=root/'qc-four-arm-11478-series-bearing-feet'
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(d/'SHA256SUMS')==SOURCE
    for row in (d/'SHA256SUMS').read_text().splitlines():
        h,k=row.split('  ',1);assert sha(d/k)==h
    spec=importlib.util.spec_from_file_location('parent_series_bearing_feet',d/'audit.py')
    v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    return v

def setup(root,base=None,stock=None):
    S=parent(root);P=S.open_parent(root)
    o,Sh,a,s,c,m,H,R5=P.setup(root,base,stock);a.M=m
    sha,_=S.spring_native(m,stock or root/'five-cad-next/baseline-c5835d',c.P.T0)
    H[S.ASSET]=sha
    return P,S,o,Sh,a,s,c,m,H,R5

def front(a,s,m,d,typ):
    F={};fit={}
    for z in (-1,1):
        u=z*16
        tag=f'{z:+}:'
        F[tag+'short-front-pad']=a.shape(m,'18654',[u,d+40.,8.])
        F[tag+'front-cantilever']=a.shape(m,'43857',[u,d+48.,12.])
        F[tag+'front-V-2780']=a.shape(m,'2780',[u,d+44.,8.],s.AX)
        fit[tag+'front-V-2780']={tag+'short-front-pad',tag+'front-cantilever'}
        key=f'top-pin{u},16'
        for n in (key,):fit[n]={tag+'front-cantilever','cross16',f'top-eye{u},16'}
        if typ=='long':
            F[key]=a.shape(m,'6558',[u,d+56.,16.],s.AX)
        else:
            F[key]=a.shape(m,'2780',[u,d+60.,16.],s.AX)
    return F,fit

def column(a,o,s,m,d,wide=False):
    C={};f={}
    w=8.
    y=d+52.
    C['front-W+8-base']=a.shape(m,'32524' if wide else '32316',[0,120.,w],s.BM)
    for side in (-1,1):
        tag=f'{side:+}:'
        u=16*side
        levels=(('62462',16.),('62462',16.)) if d==32. else (('62462',16.),('62462',16.),('3713',8.),('32123a',4.))
        fit=set()
        p=y
        for i,(n,l) in enumerate(levels):
            key=f'{tag}tube-{i}'
            C[key]=a.shape(m,n,[u,p+l/2.,w],s.AX if n=='62462' else o.SP)
            fit.add(key);p+=l
        assert p==116.
        key=tag+'full-V-key'
        C[key]=a.shape(m,'3706' if d==32. else '3707',[u,(132. if d==32. else 136.)/2.+y/2.,w],s.AX)
        f[key]=fit|{'front-W+8-base',f'under-eye-U{u:+}'}
    return C,f
def fmt(q):
    return {k:dict(stock=v['stock'],xyz=v['xyz'].tolist(),rot=v['rot'].tolist(),bb=v['bb'].tolist()) for k,v in q.items()}

def patch(n1,n2,level):
    """Area-weighted contact on cotangent real horizontal CAD triangles (pair clips)."""
    def a2(x):
        return sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(x,x[1:]+x[:1]))
    def cut(x,y):
        if a2(y)<0:y=y[::-1]
        for u,v in zip(y,y[1:]+y[:1]):
            z=[]
            for ra,rb in zip(x,x[1:]+x[:1]):
                a,b=(float(np.linalg.det(np.array([v-u,k-u])))for k in (ra,rb))
                if a>=0:z.append(ra)
                if a*b<0:z.append(ra+(rb-ra)*a/(a-b))
            x=z
            if not x:break
        return x
    F,G=(P['tri'][np.all(np.abs(P['tri'][...,1]-level)<1e-8,axis=1)][:,:,[0,2]] for P in (n1,n2))
    area=0.;A=[];w=0.;u=0.
    for f in F:
        for g in G:
            k=cut(list(f),list(g));z=a2(k)
            if abs(z)<1e-7:continue
            A.extend(k)
            t=np.array([(p[0]*q[1]-p[1]*q[0])*(p+q) for p,q in zip(k,k[1:]+k[:1])]).sum(axis=0)/(3*z)
            z=abs(z)/2.;area+=z;u+=t[0]*z;w+=t[1]*z
    return dict(area_mm2=area,pressure_centroid_U_W_mm=[u/area,w/area]if area else None,
                actual_support_patch_U_W_bounds_mm=[np.array(A).min(axis=0).tolist(),np.array(A).max(axis=0).tolist()]if area else None)

def tip(o,c,T,d,angle,off=0.):
    W=np.array([0.,d+36.,0.])
    theta=np.deg2rad(angle);cs,ss=np.cos(theta),np.sin(theta)
    R=np.array([[1.,0.,0.],[0.,cs,-ss],[0.,ss,cs]])
    P={}
    for k,v in T.items():
        t=(v['tri']-W)@R.T+W+off*Y
        P[k]=dict(v,tri=t,bb=np.array([t.min((0,1)),t.max((0,1))]))
    return P

def feed(a,c,o,name,obj,full,opts,offvec,maxd):
    R={}
    for dist in np.arange(maxd,-.001,-.5):
        mv=o.moved({name:obj},float(dist)*offvec)
        v=a.observe(c,mv,full,opts,limit=6)
        if v:R[str(dist)]=v
    return dict(step_mm=.5,approach_from_offset_mm=maxd,steps=int(maxd*2+1),unexpected_hard=R)

def one(P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,f=P.scene(o,Sh,a,s,c,m,R5,h,d)
    N,g=S.mounts(a,o,s,d);J=S.shoes(a,d,{-1:0.,1:0.})
    V,j=front(a,s,m,d,'long')
    C,hc=column(a,o,s,m,d)
    Vbad,jbad=column(a,o,s,m,d,True)
    fit=f|g|j|hc
    for zg in (-1,1):
        fit[f'{zg:+}:upper-pin']={f'{zg:+}:case',f'{zg:+}:shoe'}
        fit[f'{zg:+}:piston']={f'{zg:+}:case'}
    qp=o.moved(Q,16.4*Z)
    fixed=F|N|V|C
    feet=V|C
    bad=a.observe(c,Vbad,F|N|V|Vbad|K|qp,jbad|fit,limit=12)
    assert bool(bad)==(h==0.)
    uncl=a.observe(c,feet,fixed|K|T|J|qp,fit,limit=20)
    assert not uncl
    centers={};forcepaths={};stackproof={}
    for sg in(-1,1):
        u=16*sg;z=f'{sg:+}:'
        A=patch(V[z+'short-front-pad'],T['d8'],d+36.)
        B=patch(J[z+'shoe'],T['d-8'],d+36.)
        D=patch(V[z+'front-cantilever'],C[z+'tube-0'],d+52.)
        E=patch(V[z+'front-cantilever'],F['cross16'],d+52.)
        C0=patch(C[z+('tube-1'if d==32. else 'tube-3')],C['front-W+8-base'],116.)
        C1=patch(C['front-W+8-base'],F[f'under-eye-U{u:+}'],124.)
        no_direct_example=E['actual_support_patch_U_W_bounds_mm'][0][1]-A['actual_support_patch_U_W_bounds_mm'][1][1]
        assert A['area_mm2']>8.3 and B['area_mm2']>6.9 and no_direct_example>.79
        forcepaths[z]=dict(front_shoe_tray=A,rear_shoe_tray=B,front_bridge_to_on_line_tube=D,
             toe_to_outer_cross_only_insufficient_without_retainer=dict(patch=E,
               minimum_short_prying_arm_mm=no_direct_example),
             tube_to_own_base=C0,base_to_known_R5_under=C1)
        centers[z+'front']=A['pressure_centroid_U_W_mm']
        centers[z+'rear']=B['pressure_centroid_U_W_mm']
        k=f'top-pin{u},16'
        stackproof[z]=dict(new_long_6558_end_span_V=V[k]['bb'][:,1].tolist(),
                           old_short_2780_end_span_V=F[k]['bb'][:,1].tolist(),
                           all_three_actual_component_V_spans=[v['bb'][:,1].tolist()for v in
                             (V[z+'front-cantilever'],F['cross16'],F[f'top-eye{u},16'])],
                           nominal_clippair_mesh_witnesses=a.observe(c,{k:V[k]},
                              {n:p for n,p in F.items()if n!=k}|V,{},limit=10),
                           no_pull_strength_assumption=True)
    mass=np.array(list(centers.values()))
    # Rear/front equal normal shares within each row (zero left/right moment by symmetry).
    # Calculate supporting reactions for normalized vertical demand: not measured or allocated N.
    w0=mass[[1,3],1].mean();w1=mass[[0,2],1].mean()
    assert w0<0 and w1>0
    sf=-w0/(w1-w0); sr=1.-sf
    r=np.array([sf/2.,sr/2.,sf/2.,sr/2.])
    assert np.linalg.norm(r@mass)<1e-6
    ty={}
    for angle in (-1.,-.25,-.1,-.05,0.,.05,.1,.25,1.):
        t=tip(o,c,T,d,angle)
        front_only={k:v for k,v in V.items()if k.endswith(':short-front-pad')}
        rear_only={k:v for k,v in J.items()if k.endswith(':shoe')}
        old_only={f'land{u}':F[f'land{u}']for u in(-8,8)}
        ty[str(angle)]=dict(front=a.observe(c,t,front_only,{},limit=8),
                            rear=a.observe(c,t,rear_only,{},limit=8),
                            baseline_backup=a.observe(c,t,old_only,{},limit=8))
    assert ty['-0.1']['front'] and not ty['-0.1']['rear'] and ty['0.1']['rear'] and not ty['0.1']['front']
    guard={}
    for angle in np.arange(0.,60.01,2.5):
        H=S.ang_keep(a,o,c,m,d,float(angle))
        guard[str(float(angle))]=a.observe(c,feet,feet|fixed|H|qp,fit,limit=16)
    assert not any(guard.values())
    minW=min(float(v['bb'][0,2])for v in C.values() if v['xyz'][1]<115.)
    front_only_parts={k:v for k,v in V.items() if k.endswith((':short-front-pad',':front-cantilever'))}
    front_keep_bound=min(float(v['bb'][0,2]) for v in front_only_parts.values())-max(float(v['bb'][1,2])for v in K.values())
    tray_guards={}
    for dv in(-3.7,-3.6,-1.,-.4,0.,.02):
        aT=o.moved(T,dv*Y)
        tray_guards[str(dv)]=a.observe(c,aT,feet,{},limit=12)
    assert not tray_guards['-0.4'] and tray_guards['0.02']
    # Service order only; existing original wings, R5, all old/new grounded fixture stays.
    # Long pins and coaxial shaft runs start above and pass the assigned hard lobe interfaces.
    Hopen=S.ang_keep(a,o,c,m,d,60.)
    free=S.shoes(a,d,{-1:-3.6,1:-3.6})
    staged={}
    for sg in(-1,1):
        zp=f'{sg:+}:';u=16*sg
        k=f'top-pin{u},16'
        staged[zp+'6558-after-front-cantilever']=feed(a,c,o,k,V[k],fixed|Hopen|qp|free,fit,-Y,24.)
        ip=zp+'front-V-2780'
        staged[zp+'2780-after-ring-to-cantilever']=feed(a,c,o,ip,V[ip],fixed|Hopen|qp|free,fit,-Y,16.)
        ax=zp+'full-V-key'
        # New pad, clip, pair of tubular stacks are slid down the shaft after this shaft/base insertion.
        imposed={k:p for k,p in fixed.items()if k not in (zp+'short-front-pad',zp+'front-cantilever',zp+'front-V-2780',ax)
                 and not k.startswith(zp+'tube-')}
        staged[zp+'shaft-before-new-front-foot']=feed(a,c,o,ax,C[ax],imposed|Hopen|qp|free,fit,-Y,40.)
        # True sleeve-centre alignment on the native straight shaft and with each lower sleeve in place.
        tubes=sorted(k for k in C if k.startswith(zp+'tube-'))
        for i,n in enumerate(tubes):
            stagefit=fit
            base=imposed|Hopen|qp|free|{ax:C[ax]}|{m:C[m]for m in tubes[i+1:]}
            staged[n+'-above-own-stack']=feed(a,c,o,n,C[n],base,stagefit,-Y,12.)
    compression='No pallet removal, no simultaneous transfer, no calibrated force. Positive means upward normal only; neither front foot pulls.'
    return dict(new_front_geometry_mm=fmt(feet),no_unintended_static_contacts=uncl,
      rear_parent_pose_retained=True,front_pressure_path_geometry=forcepaths,native_extended_pin_alignment=stackproof,
      real_support_patch_wrench_for_centered_normalized_unit_load=dict(unit_force_shares=dict(zip(centers,r)),
          w_moment_per_direction_rows_mm=[w0,w1],planar_centers_mm=centers,fit_center_residual_U_W_mm=(r@mass).tolist(),
          not_a_measured_or_guaranteed_load_split=True),
      signed_pitch_U_geom_diagnosis_no_external_torque=ty,
      held_keeper_angle_samples_vs_front=guard,minimum_W_separating_bound_front_pad_and_cantilever_vs_keep_all_pitch_about_W_mm=front_keep_bound,
      true_front_points_with_floating_tray_still_cannot_support=tray_guards,
      tested_install_order_new_parts_only_and_bolt_parked=staged,
      rejected_wider_32524_lower_bridge_native_hits=bad,
      compression_only_no_Hold_or_positive_keeper_permission=compression,
      plain_full_V_key_no_bilateral_antipull_certified=True,no_new_part_below_V140=all(float(v['bb'][1,1])<=140. for v in feet.values()))

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    args=p.parse_args()
    P,S,o,Sh,a,s,c,m,H,R5=setup(args.root,args.base,args.stock)
    st={str(h):one(P,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    out=dict(status='HOLD; four geometric normal points rear/front, fixed front compression branches, no demonstrated load transfer or lock',
      frozen_parent=SOURCE,pinned_NATIVE_sources=H,fixed_R5_SHA=a.R5,unchanged_original_39790=4,
      no_power_or_sensor=True,hardware_commands=0,
      stages_are_independent_held_h_setups=st)
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
