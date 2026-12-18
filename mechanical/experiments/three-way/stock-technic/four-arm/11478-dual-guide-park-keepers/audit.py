#!/usr/bin/env python3
"""Additional native W guide and a separately hinged parking blocker; no hardware permission."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

PARENT='51634dc897ba1a42ad2bee445663f898ee8fab773f28527ef5c50e64dcdf08c2'
X,Y,Z=np.eye(3)

def parent(root):
    p=root/'qc-four-arm-11478-recoverable-front-cassettes'
    def sha(q):return hashlib.sha256(q.read_bytes()).hexdigest()
    assert sha(p/'SHA256SUMS')==PARENT
    for line in (p/'SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ',1);assert h==sha(p/n)
    s=importlib.util.spec_from_file_location('recoverable_native_parent',p/'audit.py')
    L=importlib.util.module_from_spec(s);s.loader.exec_module(L)
    return L

def build(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,R,W,G,fit,V,C=L.maker(B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
    D={}
    for sg in(-1,1):
        t=f'{sg:+}:'
        # Preserve the exact old U16 cross joint and own front residual pin. Shift no arm/root.
        W[t+'carrier-U-43857']=a.shape(m,'32523',[16*sg,d+40.,16.],s.BM)
        W[t+'inner-moving-eye']=a.shape(m,'15100',[8*sg,d+32.,16.],o.TOV)
        fit[t+'inner-moving-eye']={t+'carrier-U-43857'}
        G[t+'inner-guide-shaft']=a.shape(m,'3705',[8*sg,d+32.,32.],o.PINW)
        fit[t+'inner-guide-shaft']={t+'inner-moving-eye',t+'side-guide',t+'inner-guide-clip'}
        G[t+'inner-guide-clip']=a.shape(m,'32123a',[8*sg,d+32.,46.])
        k=t+'parkkeeper-hinge'
        D[k]=a.shape(m,'2780',[sg*32,d+40.,12.],o.PINW)
        fit[k]={t+'parkkeeper',f'key-tower{32*sg:+}-W8'}
    return F,K,Q,T,R,W,G,D,fit

def guard(a,o,c,m,d,pair):
    F={}
    for sg,th in zip((-1,1),pair):
        R=c.F.rz(sg*th)
        name=f'{sg:+}:parkkeeper'
        F[name]=a.shape(m,'43857',np.array([sg*32,d+40.,16.])+R@np.array([-sg*4.,0.,0.]),R@o.TOV)
    return F

def rollpart(p,rz,pt):
    T=(p['tri']-pt)@rz.T+pt
    return dict(p,tri=T,bb=np.array([T.min((0,1)),T.max((0,1))]))

def rolls(o,a,c,G,Y0,sn,park,d):
    P=L0(o,Y0,park,sn)
    point=np.array([sn*24,d+32.,0.])
    n=f'{sn:+}:inner-moving-eye';r=f'{sn:+}:inner-guide-shaft'
    events={}; first={}
    for direction in(-1,1):
        li=[]
        for angle in np.arange(0.,8.001,.1):
            ang=round(direction*float(angle),5)
            v=rollpart(P[n],c.F.rz(ang),point)
            b=a.observe(c,{n:v},{r:G[r]}, {},limit=4)
            if b:li.append(dict(angle_deg=ang,hard_hits=b))
        assert li
        first[str(direction)]=li[0]
        events[str(direction)]=len(li)
    assert not a.observe(c,{n:P[n]},{r:G[r]}, {},limit=4)
    return dict(first_strict_native_journal_to_own_second_guide_by_direction=first,colliding_samples=events,
                removed_force_model_not_contact_shape=True,outer_guide_axis_U_V_mm=[sn*24,d+32.],
                inner_guide_spacing_mm=16.,
                yaw_sliding_not_rigidly_zero_roll=True)

def L0(o,W,d,sg):
    return o.moved({k:x for k,x in W.items()if k.startswith(f'{sg:+}:')},d*Z)

def test(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,R,W,G,D,fit=build(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
    O=S.ang_keep(a,o,c,m,d,60.)
    A0=R|G|D|O|o.moved(Q,16.4*Z)
    stop0=guard(a,o,c,m,d,(-90.,-90.))
    false_open_zero=guard(a,o,c,m,d,(0.,0.))
    false_open=a.observe(c,false_open_zero,A0|W|false_open_zero,fit,limit=12)
    assert false_open
    stop10=guard(a,o,c,m,d,(10.,10.))
    r0=a.observe(c,G|D,A0|W|stop0,fit,limit=18)
    assert not r0
    double=[]
    for lift in(0.,.4):
        tray=o.moved(T,-lift*Y)
        for which,other in ((-1,0.),(1,0.),(-1,8.),(1,8.)):
            samples=[]
            for declared in np.arange(0.,8.01,.1):
                w=round(float(declared),5)
                q=L.pose(o,W,w,other) if which<0 else L.pose(o,W,other,w)
                h0=a.observe(c,q,A0|tray|q|stop0,fit,limit=8)
                if h0:samples.append(dict(W=w,contacts=h0))
            double.append(dict(lift=lift,moving_side=which,other_side_W=other,samples=81,unexpected=samples))
    assert not any(e['unexpected']for e in double)
    rr={}
    for p in(0.,4.,8.):
        rr[str(p)]={str(sg):rolls(o,a,c,G,W,sg,p,d)for sg in(-1,1)}
    face={}
    Y8=L.pose(o,W,8.,8.)
    for sg in(-1,1):
        k=f'{sg:+}:parkkeeper';n=f'{sg:+}:travelling-eye'
        face[str(sg)]=L.plane_W(a,c,stop10[k],Y8[n],20.)
        assert face[str(sg)]>.01,face
    datum={}
    for travel in (0.,4.,8.):
        V0=L.pose(o,W,travel,travel)
        for sg in(-1,1):
            t=f'{sg:+}:';nk=t+'inner-guide-shaft';ek=t+'inner-moving-eye'
            for label,axis in (('U',X),('V',Y)):
                proof={}
                for ov in(-.4,-.1,-.05,0.,.05,.1,.4):
                    A1=o.moved({nk:G[nk]},ov*axis)
                    proof[str(ov)]=a.observe(c,A1,{ek:V0[ek]}, {},limit=2)
                assert not proof['0.0'] and proof['-0.05'] and proof['0.05']
                datum[f'{travel}:{sg}:{label}']=proof
    axial={}
    rim_rej={}
    for sg in(-1,1):
        t=f'{sg:+}:';k=t+'parkkeeper';tr=f'key-tower{32*sg:+}-W8'
        axial[str(sg)]=L.plane_W(a,c,stop10[k],F[tr],12.)
        assert axial[str(sg)]>10.
        ring=t+'angle-stop-native-42610'
        turn=np.column_stack([Y,sg*Z,sg*X])
        rim={ring:a.shape(m,'42610',[sg*24,d+48.,16.],turn)}
        shaft=t+'captured-witness-U-3705';mount=t+'stationary-6536-rim-root';snap=t+'fixed-2780-rim-rootpin'
        mount_f={shaft:a.shape(m,'3705',[sg*32,d+48.,16.]),
            mount:a.shape(m,'6536',[sg*32,d+48.,16.]),
            snap:a.shape(m,'2780',[sg*32,d+56.,12.],o.PINW)}
        allow=fit|{shaft:{mount,ring},snap:{mount,tr}}
        r=a.observe(c,rim,A0|Y8|stop10|mount_f,allow,limit=8)
        aa=a.observe(c,mount_f,A0|Y8|stop10|mount_f,allow,limit=8)
        assert r and aa
        rim_rej[str(sg)]=dict(native_angle_backstop_vs_frozen_host=r,native_support_and_rod_attempt=aa,
            all_shapes_retained_in_W_park_scene=True,no_claim_the_stop_was_ever_installed=True)
    ang=[]
    for beta in np.arange(0.,18.01,.25):
        beta=round(float(beta),5)
        V=guard(a,o,c,m,d,(beta,beta))
        both=L.pose(o,W,8.,8.)
        near=L.pose(o,W,7.95,7.95)
        a8=a.observe(c,V,V|A0|both,fit,limit=8)
        a7=a.observe(c,V,V|A0|near,fit,limit=8)
        ang.append(dict(held_angle_deg=beta,at_actual_park_hard=a8,
                        return_005_before_park_hard=a7,
                        both_families_separate_contradiction=not a8 and len(a7)==2))
    range_good=[p['held_angle_deg']for p in ang if p['both_families_separate_contradiction']]
    assert 10. in range_good
    asserted_park={}
    for ws in ((8.,8.),(7.95,8.),(8.,7.95),(0.,8.),(8.,0.),(0.,0.)):
        Yq=L.pose(o,W,*ws)
        for hold in(0.,.4):
            tray=o.moved(T,-hold*Y)
            q=a.observe(c,stop10,A0|Yq|tray|stop10,fit,limit=10)
            asserted_park[f'{hold}:{ws}']=q
            assert bool(q)!=(ws==(8.,8.))
    reverse={}
    for sg in(-1,1):
        for b in(-90.,0.,5.,10.,15.):
            q=guard(a,o,c,m,d,((b,-90.)if sg<0 else(-90.,b)))
            rows=[]
            for r in np.arange(8.,-.001,-.05):
                rr0=round(float(r),5)
                VV=L.pose(o,W,rr0,8.) if sg<0 else L.pose(o,W,8.,rr0)
                u=a.observe(c,VV,A0|q|VV|o.moved(T,-.4*Y),fit,limit=8)
                s0=a.observe(c,q,A0|q|VV|o.moved(T,-.4*Y),fit,limit=8)
                if u or s0:rows.append(dict(W=rr0,roving_hard=u,keeper_hard=s0));break
            reverse[f'{sg}:{b}']=rows
        assert not reverse[f'{sg}:-90.0'] and reverse[f'{sg}:10.0'][0]['W']==7.95
    lower={}
    for k,st,omit in (('normal_park',(8.,8.),None),('left_failed_still_W0',(0.,8.),None),
                        ('left_pad_missing_pin_retained',(0.,8.),-1),('right_pad_missing_pin_retained',(8.,0.),1)):
        # Lower catches reviewed with both keeper angles at 0 so the false-state failure
        # is independent of installation of the PARK BLOCKER or its detection.
        lower[k]=L.scenario(o,a,c,W,A0|stop0,T,dict(stops=st,failed_detached_pad_only=omit,both_pins_retained=True),fit)
    assert lower['normal_park']['first_relative_V_sample'][0]['first_V_below_normal_mm']==4.05
    assert lower['left_pad_missing_pin_retained']['first_relative_V_sample'][0]['first_V_below_normal_mm']==.85
    rotpath={}
    for side in(-1,1):
        p=-.4;Z0=o.moved(T,p*Y);V8=L.pose(o,W,8.,8.)
        for state in ('parked_both','one_false_7_9'):
            mm=V8 if state=='parked_both' else (L.pose(o,W,7.9,8.)if side<0 else L.pose(o,W,8.,7.9))
            for ang in np.arange(-90.,10.001,.25):
                iv=round(float(ang),5)
                Vq=guard(a,o,c,m,d,(iv,-90.)if side<0 else(-90.,iv))
                z=a.observe(c,Vq,A0|Z0|mm|Vq,fit,limit=8)
                if z:
                    rotpath[f'{side}:{state}']=dict(first_deg=iv,mesh=z)
                    break
    assert sorted(rotpath)==['-1:one_false_7_9','1:one_false_7_9']
    return dict(native_fixed_guide_and_parking_hinges_unintended_hits=r0,real_R5_unchanged=len(R5)==120,
      complete_old_front_V_2780_exists_both_sides=all(f'{sg:+}:front-V-2780'in W for sg in(-1,1)),
      paired_GUIDE_translation_with_no_assumed_external_force=double,
      second_native_guide_opposite_signed_roll_results=rr,
      native_park_face_to_moving_eye_W20_mm2=face,
      actual_reverse_bearing_to_stationary_tower_at_W12_mm2=axial,
      genuine_42610_candidate_angular_retention_negative=rim_rej,
      nominal_dual_round_guides_bind_for_signed_hypothetical_positional_offset=datum,
      wrong_open_zero_degree_obstructs_real_travel=false_open,
      sampled_guard_lock_window_deg=range_good,separate_actual_park_vs_005_retracted_scan=ang,
      assumed_parked_truth_table=asserted_park,normal_reverse_at_park_minus90_vs_hypothesis_10=reverse,
      independent_lowering_geometry_faults_do_not_grant_permission=lower,witness_arm_mesh_along_latch_angle_minus90_to_10=rotpath,
      lock_has_no_positive_angular_keeper_or_temperature_load_validity=True,
      cylinder_support_does_not_prove_no_roll_of_workpiece_under_load=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    args=p.parse_args();L=parent(args.root);B=L.load(args.root)
    _,A,P,S,o,Sh,a,s,c,m,H,R5=B.setup(args.root,args.base,args.stock)
    f={str(h):test(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; native dual transverse journals limit roll and a held parking keeper blocks reverse, no angular retention proof',
       frozen_parent_manifest_SHA=PARENT,known_native_asset_SHA=H,private_fixed_R5_sha=a.R5,original_39790_count=4,
       no_hardware_commands=0,no_sensed_or_powered_transfer_authorization=True,held_stations=f),indent=2,sort_keys=True))
if __name__=='__main__':main()
