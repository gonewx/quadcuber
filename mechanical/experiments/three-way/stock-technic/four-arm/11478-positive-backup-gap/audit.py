#!/usr/bin/env python3
"""Keep R5/active supports and lower only the two hard catches using OEM thin axle-end pieces."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import numpy as np

SHA='0455b8df58bbae2dc38951e069aacbec83ff941307abd794300edb19ee15ba5e'
NATIVE='mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/'
X,Y,Z=np.eye(3)

def parent(root):
    p=root/'qc-four-arm-11478-front-load-bypass'
    def sha(q):return hashlib.sha256(q.read_bytes()).hexdigest()
    assert sha(p/'SHA256SUMS')==SHA
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1); assert h==sha(p/n)
    spec=importlib.util.spec_from_file_location('prior_front_load_bypass',p/'audit.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def axlepin(m,stock,ref):
    rows=subprocess.check_output(['git','-C',str(stock),'ls-tree','-r',ref,'--name-only',NATIVE]).decode().splitlines()
    files={}
    for p in rows:
        if p.endswith('.dat'):files[p.split('native/',1)[1].split('/',1)[-1]]=p
    H={}
    def add(n,force=False):
        if not force and n in m.files:return
        p=files[n]
        b=subprocess.check_output(['git','-C',str(stock),'show',f'{ref}:{p}'])
        H[p]=hashlib.sha256(b).hexdigest()
        m.files[n]=b.decode('utf-8-sig').splitlines()
        for row in m.files[n]:
            j=row.split()
            if j and j[0]=='1':
                f=j[-1].lower().replace('\\','/')
                if f in files:add(f)
    add('43093.dat',True)
    return H

def setup(root,base=None,stock=None):
    B=parent(root);A=B.load(root)
    P,S,o,Sh,a,s,c,m,H,R5=A.setup(root,base,stock)
    HA=axlepin(m,stock or root/'five-cad-next/baseline-c5835d',c.P.T0)
    return B,A,P,S,o,Sh,a,s,c,m,H|HA,R5

def lower_backup(a,o,s,m,d,add_collar=True,raw_round=False):
    P={};fit={}
    for u in(-8,8):
        P[f'land{u}']=a.shape(m,'11478',[u,d+50.,0.])
        for w in(-16,16):
            n=f'landpin{u},{w}'
            P[n]=a.shape(m,'2780' if raw_round else '43093',[u,d+52.,w],s.AX)
            fit[n]={f'land{u}',f'cross{w}'}
            if add_collar:
                cap=f'backup-outer-32123a{u},{w}'
                P[cap]=a.shape(m,'32123a',[u,d+46.,w],o.SP)
                fit[n].add(cap)
    return P,fit

def genuine_shift(T,u,v,w,angle,d):
    ct=np.array([0.,d+36.,0.]); rr=np.deg2rad(angle)
    sv,cv=np.sin(rr),np.cos(rr)
    R=np.array([[1.,0.,0.],[0.,cv,-sv],[0.,sv,cv]])
    out={}
    for k,p in T.items():
        t=(p['tri']-ct)@R.T+ct+np.array([u,v,w])
        out[k]=dict(p,tri=t,bb=np.array([t.min((0,1)),t.max((0,1))]))
    return out

def rec(a,c,o,label,part,world,fit,v,ds):
    R=[]
    for dist in ds:
        q=o.moved({label:part},float(dist)*v)
        h=a.observe(c,q,world,fit,limit=6)
        if h:R.append(dict(offset_mm=float(dist),hits=h))
    return R

def setup_step(P,S,A,o,a,s,c,m,scene,front,columns,back,fit,d,park):
    source={k:q for k,q in scene.items() if not k.startswith(('land','landpin'))}
    staged={};negative={}
    # Stage round segments into open crossbeam holes FIRST; a round body cannot
    # be fed through a 4 mm cross hole from above.
    keyseq=[k for k in back if k.startswith('landpin')]
    bseq=[k for k in back if k.startswith('land') and not k.startswith('landpin')]
    capseq=[k for k in back if k.startswith('backup-outer')]
    G=source|front|columns|park
    for n in keyseq:
        q=back[n]; G[n]=q
        staged[n]=rec(a,c,o,n,q,G,fit,-Y,np.arange(16.,-.01,-.5))
        base=G|{k:back[k]for k in bseq}
        f=dict(fit);f[n]={k for k in fit[n]if k.startswith('cross')}
        negative[n]=rec(a,c,o,n,q,base,f,-Y,np.arange(16.,.001,-.5))[:1]
    for n in bseq:
        q=back[n];G[n]=q
        staged[n]=rec(a,c,o,n,q,G,fit,-Y,np.arange(16.,-.01,-.5))
    for n in capseq:
        q=back[n];G[n]=q
        staged[n]=rec(a,c,o,n,q,G,fit,-Y,np.arange(8.,-.01,-.5))
    assert all(negative.values())
    return staged,negative

def one(B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,f=P.scene(o,Sh,a,s,c,m,R5,h,d)
    M,g=S.mounts(a,o,s,d);J=S.shoes(a,d,{-1:0.,1:0.})
    V,e=A.front(a,s,m,d,'long');C,j=A.column(a,o,s,m,d)
    Z0,z=lower_backup(a,o,s,m,d)
    ft=f|g|e|j|z
    for sg in(-1,1):
        ft[f'{sg:+}:upper-pin']={f'{sg:+}:case',f'{sg:+}:shoe'}
        ft[f'{sg:+}:piston']={f'{sg:+}:case'}
    allfix=F|M|V|C|Z0
    qp=o.moved(Q,16.4*Z)
    stat=a.observe(c,Z0,allfix|T|K|qp|J,ft,limit=16)
    assert not stat
    primary={k:p for k,p in V.items()if k.endswith(':short-front-pad')}
    springs={k:p for k,p in J.items()if k.endswith(':shoe')}
    axisedge=a.observe(c,T,allfix|K|J|qp,ft,limit=16)
    assert not axisedge
    seats={}
    for u in(-8,8):
        w=f'land{u}'
        seats[str(u)]=dict(normal_backup_mm=Z0[w]['bb'][0,1],
            nominal_active_positive_V_gap_mm=Z0[w]['bb'][0,1]-T[f'b{u}']['bb'][1,1],
            verified_true_backup_area_mm2=A.patch(Z0[w],o.moved({u:T[f'b{u}']},4.*Y)[u],d+48.)['area_mm2'],
            real_unchanged_lower_cross_arm_patches_mm2={str(k):A.patch(Z0[w],F[f'cross{k}'],d+52.)['area_mm2'] for k in (-16,16)})
        assert seats[str(u)]['verified_true_backup_area_mm2']>46.
    cap_bound=min(v['bb'][0,2]-T['b8']['bb'][1,2]for n,v in Z0.items()if n.endswith(',16') and n.startswith('backup'))
    assert cap_bound>.79
    signed=[]
    for u in(-.4,0.,.4):
        for w in(-.4,0.,.4):
            for v in(-.4,0.,.4):
                for theta in(-.4,0.,.4):
                    tr=genuine_shift(T,u,v,w,theta,d)
                    b0=a.observe(c,tr,Z0,{},limit=12)
                    front=a.observe(c,tr,primary,{},limit=12)
                    rear=a.observe(c,tr,springs,{},limit=12)
                    signed.append(dict(relative_U_V_W_mm=[u,v,w],relative_pitch_U_deg=theta,
                        piece_lower_to_backup_V_AABB_bound_mm=min(d+48.-tr[f'b{u0}']['bb'][1,1]for u0 in (-8,8)),
                        actual_backup_or_exposed_outer_pin_hits=b0,active_front_hard_sample=front,active_rear_hard_sample=rear))
    assert not any(q['actual_backup_or_exposed_outer_pin_hits']for q in signed)
    fail_scens={}
    # Compare a broken pad alone with both pad and own pin separately out of the sweep.
    # The latter is a counterfactual, not an installed retraction/gravity command.
    for name,delkeys in (('pads_only_absent',set(primary)),
                         ('pads_and_their_V2780_also_absent',set(primary)|{k for k in V if k.endswith(':front-V-2780')})):
        X0={k:p for k,p in allfix.items()if k not in delkeys}
        for dv in np.linspace(0.,5.,101):
            d0=round(float(dv),5)
            tr=o.moved(T,d0*Y)
            z0=a.observe(c,tr,X0|K|qp,ft,limit=16)
            if z0:
                fail_scens[name]=dict(first_discrete_mm=d0,hit=z0)
                break
    assert fail_scens['pads_only_absent']['first_discrete_mm']==.85
    ab=fail_scens['pads_and_their_V2780_also_absent']
    assert ab['first_discrete_mm']==4.05 and {'land-8','land8'}<={q['b']for q in ab['hit']}
    controlled_raise={}
    for dv in np.linspace(0.,4.,81):
        d1=round(float(dv),6)
        qp0=o.moved(T,-d1*Y)
        h0=a.observe(c,qp0,allfix|S.ang_keep(a,o,c,m,d,60.)|qp,ft,limit=12)
        if h0:controlled_raise[str(d1)]=h0
    # In the real operating assembly the new fronts have not been replaced by a fold/retract actuator.
    removal={}
    for sg in(-1,1):
        n=f'{sg:+}:short-front-pad';q=V[n]
        surroundings={k:p for k,p in (allfix|T|K|Q).items() if k!=f'{sg:+}:front-V-2780'}
        for nm,v in (('plus_V',Y),('minus_V',-Y),('plus_W',Z),('minus_W',-Z),('out_U',sg*X)):
            z0=rec(a,c,o,n,q,surroundings,{},v,np.array([.05,.4,.8,1.6,4.,8.]))
            removal[f'{sg:+}:{nm}']=z0[:1]
    assert all(removal[f'{sg:+}:{n}']for sg in(-1,1)for n in ('plus_V','minus_V'))
    # Rotation around the actual fixed V pin is not a degree of freedom that withdraws the bearing:
    # it preserves the annular footprint, with actual footprint samples checked separately.
    roll_ring={}
    for sg in(-1,1):
        k=f'{sg:+}:short-front-pad';P0=V[k]
        for angle in (0.,15.,30.,45.,90.):
            b=np.deg2rad(angle);ss,cc=np.sin(b),np.cos(b)
            RR=np.array([[cc,0.,ss],[0.,1.,0.],[-ss,0.,cc]])
            t=(P0['tri']-P0['xyz'])@RR.T+P0['xyz']
            B0=dict(P0,tri=t,bb=np.array([t.min((0,1)),t.max((0,1))]))
            q=A.patch(B0,T['d8'],d+36.)['area_mm2']
            assert q>6.
            roll_ring[f'{sg:+}:{angle}']=q

    bom={
        'two_replaced_only_new_backup_beams':{'remove_32524':2,'add_11478':2},
        'four_substituted_for_two_trial_rail_attachments':{'remove_2780':4,'add_43093':4,'add_32123a':4}}
    # The two support routes are now geometrically separated, but only aggregate front load
    # is a necessary result of centred weight under the exclusive-contact hypothesis.
    rear={z: A.patch(springs[f'{z:+}:shoe'],T['d-8'],d+36.) for z in(-1,1)}
    z='-1:short-front-pad';p=primary[z]
    pts=[]
    for sign in (-1,1):
        for name,sample,dt,limits in [
          ('front',primary[f'{sign:+}:short-front-pad'],T['d8'],(10.4,11.55)),
          ('rear',springs[f'{sign:+}:shoe'],T['d-8'],(-9.4,-8.02))]:
            q=dict(sample,tri=B.clip(sample['tri'],*limits))
            patch=A.patch(q,dt,d+36.)
            assert patch['area_mm2']>0.
            pts.append(dict(name=name,sign=sign,patch=patch))
    # Existence witness of BOTH +V rear normals and exactly one front normal.
    # This is not the same as saying identical matched, known springs would allocate it.
    ids=(1,2,3)
    C0=np.array([pts[k]['patch']['pressure_centroid_U_W_mm'] for k in ids])
    r1=np.linalg.solve(np.vstack([np.ones(3),C0.T]),np.array([1.,0.,0.]))
    assert np.min(r1)>0.,r1
    convex=dict(loaded_patches=[pts[k]for k in ids],one_front_foot_has_zero_force_sign=-1,
              normal_fractions=r1.tolist(),calculated_unit_weight_load_only_not_observed=True)
    stages,wrong=setup_step(P,S,A,o,a,s,c,m,F|M,V,C,Z0,ft,d,qp|S.ang_keep(a,o,c,m,d,60.))
    return dict(exact_native_R5_and_both_pair_working_feet_unchanged=True,hypothetical_base_working_dimensions={'h':h,'d':d},
      local_BOM=bom,backup_seats=seats,
      declared_outer_cap_has_positive_W_gap_to_foot_mm=cap_bound,
      strict_nominal_unexpected_hard_hits=stat,
      signed_relative_quadbox_diagnostic_only=signed,
      two_counterfactuals_straight_lower_rear_shoes_omitted_unchanged_wings_and_R5=fail_scens,
      controlled_raise_4mm_only_real_open_keep_geometry_rear_not_modelled=controlled_raise,
      fixed_front_pad_local_direction_trials_for_diagnostic_with_own_attachment_pin_omitted=removal,
      simple_rotation_about_actual_V_axis_keeps_true_front_pressure_area_mm2=roll_ring,

      only_three_compressive_patch_centroids_can_equilibrate_centered_unit_weight=convex,
      stage_round_axlepins_before_lowered_rail_and_collars_then_reverse=stages,
      rejected_wrong_feed_round_pin_through_cross_hole_already_present=wrong,
      force_N_not_measured_front_or_rear=True,
      anti_pull_axle_cap_or_clutch_not_certified=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    q=p.parse_args()
    B,A,P,S,o,Sh,a,s,c,m,H,R5=setup(q.root,q.base,q.stock)
    st={str(h):one(B,A,P,S,o,Sh,a,s,c,m,R5,h,d) for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; positive isolation from the fixed backup and independently grounded catch are demonstrated nominally; pressure transfer and retraction not certified',
       immediate_parent_manifest=SHA,frozen_native_assets=H,R5_native_sha=a.R5,original_39790_qty=4,
       passive_model_only_no_hardware_commands=0,fully_separate_held_model_configurations=st),indent=2,sort_keys=True))
if __name__=='__main__':main()
