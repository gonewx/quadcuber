#!/usr/bin/env python3
"""Original retaining pins ride along with each front pad; controlled geometrical park evidence."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

PARENT='440b6d1d1041f16939635f4d2788671c8e820bef37666fb7c2aec8712fcaabfc'
X,Y,Z=np.eye(3)

def load(root):
    d=root/'qc-four-arm-11478-positive-backup-gap'
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(d/'SHA256SUMS')==PARENT
    for ln in (d/'SHA256SUMS').read_text().splitlines():
        h,n=ln.split('  ',1);assert h==sha(d/n)
    spec=importlib.util.spec_from_file_location('lower_gap_parent',d/'audit.py')
    A=importlib.util.module_from_spec(spec);spec.loader.exec_module(A);return A

def maker(B,A,P,S,o,Sh,a,s,c,m,R5,h,d,lower_branch=False):
    F,K,Q,T,f=P.scene(o,Sh,a,s,c,m,R5,h,d)
    M,g=S.mounts(a,o,s,d)
    V,e=A.front(a,s,m,d,'long');C,j=A.column(a,o,s,m,d)
    Z0,z=B.lower_backup(a,o,s,m,d)
    R=F|M|V|C|Z0
    W={};G={};fits=f|g|e|j|z
    for sg in(-1,1):
        t=f'{sg:+}:';u=sg*16;key=f'top-pin{u},16'
        for n in ('short-front-pad','front-cantilever','front-V-2780'):
            label=t+n; W[label]=R.pop(label)
        R[key]=F[key]; fits[key]=f[key]
        fits[t+'front-V-2780']={t+'short-front-pad',t+'front-cantilever'}
        k=t+'carrier-U-43857'; W[k]=a.shape(m,'43857',[sg*20,d+40.,16.],s.BM)
        k2=t+'travelling-eye'; W[k2]=a.shape(m,'15100',[sg*24,d+32.,16.],o.TOV); fits[k2]={k}
        n=t+'moving-upper-2780';W[n]=a.shape(m,'2780',[u,d+44.,16.],s.AX);fits[n]={k,t+'front-cantilever'}
        k=t+'side-guide';kl=t+'lower-32523';kv=t+'lower-anti-pitch-rootlink'
        if not lower_branch:
            G[k]=a.shape(m,'32140',[sg*32,d+32.,40.],np.column_stack([Y,-sg*Z,-sg*X]))
            G[kl]=a.shape(m,'32523',[sg*24,d+48.,40.],o.TOV)
            G[kv]=a.shape(m,'32523',[sg*16,d+40.,48.],o.TOWER)
            for v,aa in ((d+40.,k),(d+48.,kl)):
                kk=t+'rootfit-'+str(v);G[kk]=a.shape(m,'2780',[sg*32,v,36.],o.PINW);fits[kk]={aa,f'key-tower{32*sg:+}-W32'}
            for v,aa in ((d+32.,k),(d+48.,kl)):
                kk=t+'bracefit-'+str(v);G[kk]=a.shape(m,'2780',[sg*16,v,44.],o.PINW);fits[kk]={aa,kv}
        else:
            G[k]=a.shape(m,'32526',[sg*32,d+32.,40.],np.column_stack([-sg*X,sg*Z,Y]))
            for v in(d+40.,d+48.):
                kk=t+'rootfit-'+str(v);G[kk]=a.shape(m,'2780',[sg*32,v,36.],o.PINW);fits[kk]={k,f'key-tower{32*sg:+}-W32'}
        rr=t+'running-axle';G[rr]=a.shape(m,'3705',[sg*24,d+32.,32.],o.PINW);fits[rr]={k,k2}
        cc=t+'park-3713';G[cc]=a.shape(m,'3713',[sg*24,d+32.,32.]);fits[rr].add(cc)
        tail=t+'far-32123a';G[tail]=a.shape(m,'32123a',[sg*24,d+32.,46.]);fits[rr].add(tail)
    return F,K,Q,T,R,W,G,fits,V,C

def pose(o,W,a,b):
    return {k:v for q,d in ((-1,a),(1,b)) for k,v in o.moved(
        {n:p for n,p in W.items() if n.startswith(f'{q:+}:')},d*Z).items()}

def plane_W(a,c,P,Q,w):
    return a.local_face(c,P['tri'][:,:,[0,2,1]],Q['tri'][:,:,[0,2,1]],w)

def stage_paths(B,a,o,c,W,R,G,H,Fits):
    res={}
    compiled=W|R|G|H
    for sg in(-1,1):
        t=f'{sg:+}:'
        n=t+'running-axle';C0=G[n]
        for label,dv in (('farW',Z),('innerW',-Z)):
            events=[]
            for v in np.arange(32.,-.01,-.5):
                q=o.moved({n:C0},float(v)*dv)
                b=a.observe(c,q,compiled,Fits,limit=5)
                if b:events.append(dict(from_final_mm=float(v),contacts=b))
            res[t+label]=dict(steps=65,first_from_far=events[:1],last_before_final=events[-1:],
                count_blocking_poses=len(events),assumes_frame_fitted_and_no_tray=True,
                only_linear_axle_service_trial_not_a_full_install_path=True)
    return res

def scenario(o,a,c,bar,static,T,data,fit):
    yy=pose(o,bar,*data['stops'])
    omit=data.get('failed_detached_pad_only')
    if omit is not None:
        assert yy.pop(f'{omit:+}:short-front-pad')['stock']=='18654.dat'
    if data.get('both_pins_retained',True):
        assert all(f'{sg:+}:front-V-2780' in yy for sg in (-1,1))
    hits=[]
    for v in np.arange(-.4,4.1,.05):
        dv=round(float(v),5)
        B=o.moved(T,dv*Y)
        z=a.observe(c,B,static|yy,fit,limit=8)
        if z:hits.append(dict(first_V_below_normal_mm=dv,strict=z));break
    return dict(data,first_relative_V_sample=hits)

def one(B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,R,W,G,L,V,C=maker(B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
    O=S.ang_keep(a,o,c,m,d,60.)
    key=o.moved(Q,16.4*Z)
    base=R|G|O|key
    stop_hard={}
    stat=a.observe(c,G,base|W,L,limit=20);assert not stat
    signed={}
    static_scene={}
    for lo in (0.,-.4,-.8,-1.2):
        mov=pose(o,W,0.,0.)
        retained=o.moved(T,lo*Y)
        J=S.shoes(a,d,{-1:lo,1:lo})
        fits=L|{f'{sg:+}:piston':{f'{sg:+}:case'}for sg in(-1,1)}
        static_scene[str(lo)]=a.observe(c,mov,base|retained|J|mov,fits,limit=10)
    seat={}
    for sg in (-1,1):
        t=f'{sg:+}:'
        seat[t]=dict(active_front_18654_plane=A.patch(W[t+'short-front-pad'],T['d8'],d+36.),
            original_motionless_direct_compression_column=A.patch(W[t+'front-cantilever'],C[t+'tube-0'],d+52.),
            nominal_W0_mount_eye_to_actual_hinge_tower_plane_mm2=plane_W(a,c,W[t+'travelling-eye'],F[f'keeper-tower{sg:+}'],12.),
            nominal_W8_mount_eye_to_actual_3713_plane_mm2=plane_W(a,c,o.moved({0:W[t+'travelling-eye']},8.*Z)[0],G[t+'park-3713'],28.),
            actual_stop_collar_to_fixed_32140_compression_mm2=plane_W(a,c,G[t+'park-3713'],G[t+'side-guide'],36.),
            minimum_axle_axial_overlap_in_W0_mm=float(W[t+'travelling-eye']['bb'][1,2]-G[t+'running-axle']['bb'][0,2]))
        assert seat[t]['active_front_18654_plane']['area_mm2']>8.3
        assert seat[t]['actual_stop_collar_to_fixed_32140_compression_mm2']>0.1
        assert seat[t]['minimum_axle_axial_overlap_in_W0_mm']==4.
    for sc,(ll,rr) in {'both_work':(0.,0.),'left_park':(8.,0.),'right_park':(0.,8.)}.items():
        quiet=pose(o,W,ll,rr)
        for sg,seq in ((-1,np.arange(-.10,8.101,.10)),(1,np.arange(-.10,8.101,.10))):
            q=[]
            lo=-.4
            tray=o.moved(T,lo*Y);J=S.shoes(a,d,{-1:lo,1:lo})
            fits=L|{f'{s1:+}:piston':{f'{s1:+}:case'}for s1 in(-1,1)}
            # Normal direction stays fixed; this does not interpolate simultaneous actuator histories.
            for value in seq:
                v=round(float(value),6)
                V0=pose(o,W,v,rr) if sg==-1 else pose(o,W,ll,v)
                bad=a.observe(c,V0,base|J|tray|V0,fits,limit=10)
                if bad:q.append(dict(offset_W_mm=v,hard=bad))
            assert q and all(not 0.<=v['offset_W_mm']<=8. for v in q),(sc,sg,q)
            signed[f'{sc}:{sg}']=q
    for v in (-.1,-.05,0.,8.,8.05,8.1):
        vv=pose(o,W,v,v)
        stop_hard[str(v)]=a.observe(c,vv,base|vv,L,limit=10)
    assert stop_hard['-0.05'] and stop_hard['8.05']
    waiting={}
    J=S.shoes(a,d,{-1:-.4,1:-.4})
    for dd in (0.,.4,.8,1.2,1.6,2.,2.4,3.,3.2,3.4,4.,6.,7.6,8.):
        K0=pose(o,W,dd,dd)
        # Negative comparison uses old local 6558 only, as if kept when making the front slides.
        long_back={f'top-pin{16*x},16':V[f'top-pin{16*x},16']for x in (-1,1)}
        waiting[str(dd)]=a.observe(c,K0,base|K0|J|long_back|o.moved(T,-.4*Y),L,limit=8)
    assert waiting['4.0']
    pin_on_pin={}
    for sg in (-1,1):
        n=f'{sg:+}:front-V-2780'
        basepin=f'top-pin{16*sg},16'
        for dp in np.arange(0.,8.01,.05):
            mv=o.moved({n:W[n]},float(dp)*Z)
            b=a.observe(c,mv,{basepin:V[basepin]}, {},limit=1)
            if b:
                pin_on_pin[str(sg)]=dict(first_mm=round(float(dp),6),witness=b)
                break
        assert 'witness' in pin_on_pin[str(sg)]

    railbad=maker(B,A,P,S,o,Sh,a,s,c,m,R5,h,d,True)
    long_reject=a.observe(c,railbad[6],railbad[4]|railbad[5]|railbad[6]|O|key,railbad[7],limit=20)
    assert long_reject
    fault={}
    for name,ds,lost in (('both_stopped_8',(8.,8.),None),('left_not_retracted',(0.,8.),None),
        ('right_not_retracted',(8.,0.),None),('left_pad_fault_residue_unmoved',(0.,8.),-1),
        ('right_pad_fault_residue_unmoved',(8.,0.),1),('both_underthrow_7_0',(7.,7.),None)):
        fault[name]=scenario(o,a,c,W,base,T,dict(stops=ds,failed_detached_pad_only=lost,both_pins_retained=True),L)
    assert fault['both_stopped_8']['first_relative_V_sample'][0]['first_V_below_normal_mm']==4.05
    for sg in ('left','right'):
        assert fault[f'{sg}_pad_fault_residue_unmoved']['first_relative_V_sample'][0]['first_V_below_normal_mm']==.85
    pad8=pose(o,W,8.,8.)
    residuals={k:dict(stock=v['stock'],W_range_mm=v['bb'][:,2].tolist(),
            minimum_full_tray_fore_W_gap_mm=float(v['bb'][0,2]-T['d8']['bb'][1,2]))
        for k,v in pad8.items() if k.endswith('short-front-pad') or k.endswith('front-V-2780')}
    shaft=stage_paths(B,a,o,c,W,R,G,O|key,L)
    return dict(old_unchanged_four_arm_park_h=h, old_R5_same_true_instances_120=len(R5),new_support_frame_hard_hits=stat,
        front_actual_three_piece_retained_and_transforms={k:{'oem':v['stock'],'working_mm':v['xyz'].tolist(),'park_mm':(v['xyz']+8*Z).tolist(),'rotation':v['rot'].tolist()}for k,v in W.items()},
        parked_pad_and_original_V_pin_both_still_present=residuals,
        measured_geometry_contact_interfaces_not_measured_reactions=seat,held_tray_lower_V_cases_contact_test=static_scene,
        finite_pure_W_diagnostic_left_right_sequences_at_independent_held_0_4mm=signed,
        bounded_W_station_hard_stops_directional_probe_only=stop_hard,
        first_need_alternate_support_0_4_up_external_not_an_instruction=True,
        vertical_counterfactual_after_retained_parts_parked_rear_elastic_assemblies_unloaded_or_absent=fault,
        original_long_6558_reused_false_branch_hard_reject=waiting,
        first_strict_contact_between_original_two_distinct_pins_if_long_6558_retained=pin_on_pin,
        rejected_lower_long_side_32526_formal_hard_hits=long_reject,
        guide_axle_placement_assuming_bridges_and_frame_already_in_place=shaft,
        round_single_guide_not_positive_roll_constraint_or_torque_lock=True,
        loaded_custody_and_complete_service_not_verified=True,
        motor_or_sensor_commands=0)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    arg=p.parse_args()
    B=load(arg.root)
    whole=B.setup(arg.root,arg.base,arg.stock)
    _,A,P,S,o,Sh,a,s,c,m,H,R5=whole
    st={str(h):one(B,A,P,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; recovered front pads and residual pins in two complete W-park snapshots, not machine permission',
              parent_manifest_SHA=PARENT,fixed_native_assets=H,original_R5_manifest=a.R5,
              old_original_39790_count=4,hardware_commands=0,stations=st),sort_keys=True,indent=2))
if __name__=='__main__':main()
