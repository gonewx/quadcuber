#!/usr/bin/env python3
"""Finite native alternatives for a physically retained parking angle; not a control pose."""
import argparse
import hashlib
import importlib.util
import io
import json
import subprocess
import zipfile
from pathlib import Path

import numpy as np

PARENT='17fb1fe475e6b934456e849712d245ff27ed34223c9231504dcdd588161953b7'
CAMS='mechanical/experiments/three-way/stock-technic/four-arm/phase-spring/ldraw/6575b.zip'
X,Y,Z=np.eye(3)

def load(root):
    p=root/'qc-four-arm-11478-relaxed-roll-roof'
    def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
    assert sha(p/'SHA256SUMS')==PARENT
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,k=row.split('  ',1);assert h==sha(p/k)
    s=importlib.util.spec_from_file_location('held_relaxed_upper_prior',p/'audit.py')
    U=importlib.util.module_from_spec(s);s.loader.exec_module(U)
    return U

def cam_mesh(m,stock,ref):
    b=subprocess.check_output(['git','-C',str(stock),'show',f'{ref}:{CAMS}'])
    with zipfile.ZipFile(io.BytesIO(b))as z:
        for n in z.namelist():m.files.setdefault(n.split('/',1)[1],z.read(n).decode('utf-8-sig').splitlines())
    expected=[ln.split()[2:5]for ln in m.files['6575b.dat'] if ln.rstrip().endswith('axlehol5.dat')]
    assert expected and float(expected[0][1])==-10.
    return hashlib.sha256(b).hexdigest()

def cam_candidates(J,L,o,a,c,m,d,R,F,N,oldfit,Tray):
    ans=[]
    for sg in(-1,1):
        t=f'{sg:+}:'
        for u,vrow in ((24.,(32.,40.,48.,56.)),(32.,(48.,56.))):
            for v in vrow:
                host=f'keeper-tower{sg:+}' if u==24. else f'key-tower{32*sg:+}-W8'
                for wi in (14.,16.,18.):
                    for ang in (0.,90.,180.,270.):
                        RR=c.F.rz(sg*ang);rot=RR
                        # Old LDraw the key origin is local Y=-10 LDU, not its envelope midpoint.
                        # Axle pin projects from W12 into the new candidate cam; trial host is its old tower.
                        K0=np.array([sg*u,d+v,wi])+RR@np.array([0.,4.,0.])
                        key=t+'6575b-native-cam';pin=t+'43093-root-candidate'
                        ax=np.column_stack([-Z,X,-Y])
                        Cam={key:a.shape(m,'6575b',K0,rot),pin:a.shape(m,'43093',[u*sg,d+v,12.],ax)}
                        fit=oldfit|{pin:{host,key}}
                        stat=a.observe(c,Cam,R|Cam|Tray,fit,limit=8)
                        BK=J.guard(a,o,c,m,d,(10.,10.))
                        hard10=a.observe(c,Cam,R|Cam|BK|Tray,fit,limit=8)
                        if not stat:
                            back=[]
                            for theta in np.linspace(10.,0.,41):
                                b=J.guard(a,o,c,m,d,(float(theta),float(theta)))
                                k=a.observe(c,Cam,b|Cam,fit,limit=5)
                                if k:back.append(dict(held_angle_deg=round(float(theta),5),hard=k));break
                        else:back=[]
                        ans.append(dict(half_stud_row_side=sg,U=sg*u,V=d+v,W=wi,
                            actual_key_clock_degrees=ang,true_old_host_body=host,
                            nominal_stationary_intersections=stat,
                            nominal_target_keeper_10deg_hard=hard10,
                            first_reverse_rotation_contact_for_static_pass_only=back,
                            candidate_root_not_certified_torque_holding=True))
    return ans

def tail_try(J,o,a,c,m,d,R,W,fit,T):
    test={}
    for pid,to,bodydir in [('32523',0.,0.),('32316',8.,0.)]:
        for sg in(-1,1):
            t=f'{sg:+}:'
            q0=[]
            start=np.array([32.*sg,d+40.,16.])
            for beta in np.arange(-90.,15.001,.25):
                a0=c.F.rz(sg*float(beta))
                k=t+'parkkeeper'; P=a.shape(m,pid,start+a0@np.array([sg*to,bodydir,0.]),a0@o.TOV)
                bb=a.observe(c,{k:P},R|T|W,fit,limit=8)
                if bb:q0.append(dict(actual_angle_deg=float(beta),contacts=bb))
            test[f'{pid}:{sg:+}']=dict(frozen_axis_U_V_W_mm=start.tolist(),actual_arc_samples=421,
                   first=q0[:1],compatibility_at_close_angle=next((z for z in q0 if z['actual_angle_deg']==10.),None),
                   total_hard_samples=len(q0),last=q0[-1:])
    return test

def test(U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,R,W,G,N,fit=J.build(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:p for k,p in G.items()if 'inner-guide'not in k}
    Roof,rf=U.hood(a,o,m,d);fit|=rf
    reg=R|G|N|Roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q,16.4*Z)
    T0=o.moved(T,-.4*Y)
    Z0=L.pose(o,W,8.,8.)
    V=J.guard(a,o,c,m,d,(10.,10.))
    base=a.observe(c,V,reg|Z0|T0,fit,limit=10)
    assert not base
    tests=cam_candidates(J,L,o,a,c,m,d,reg|Z0,F,N,fit,T0)
    plausible=[p for p in tests if not p['nominal_stationary_intersections'] and not p['nominal_target_keeper_10deg_hard'] and p['first_reverse_rotation_contact_for_static_pass_only']]
    assert not plausible
    tails=tail_try(J,o,a,c,m,d,reg,Z0,fit,T0)
    assert all(tails[k]['first'] for k in tails)
    grav=[]
    for side in(-1,1):
        b=np.deg2rad(10.)
        # For the symmetric homogeneous 43857 nominal body, its centre is a half-hole span.
        # Report torque per unit +V force, not gravity load measured in this assembly.
        cu=-side*4.*np.cos(b)
        grav.append(dict(outer_root_sign=side,nominal_symmetric_body_U_arm_mm=float(cu),
            normalized_gravity_torque_W_per_unit_downward_force_mm=float(cu),
            imposed_closed_angle_rotation_sign=side,
            gravity_opens_instead_of_self_holding_this_hypothetical_unassisted_bare_rocker=True,
            direct_axial_W_block_faces_contribute_no_torque_about_W=True))
    return dict(frozen_original_10_deg_nominal_positive_reference=base,
                normalized_opening_tendency_not_material_force_test=grav,

                original_6575b_cam_real_host_rows_and_native_key_clocks=tests,
                closed_clear_and_reverse_angle_blocks_survivors=plausible,
                alternative_original_longer_keeper_tails_needing_fixed_hard_end= tails,
                actual_new_positive_angular_keeper_complete=False,drive_or_load_not_tested=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    z=p.parse_args();U=load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,A,P,S,o,Sh,a,s,c,m,H,R5=B.setup(z.root,z.base,z.stock)
    H[CAMS]=cam_mesh(m,z.stock or z.root/'five-cad-next/baseline-c5835d',c.P.T0)
    st={str(h):test(U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d) for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; distinct physical angle-retention witnesses were rejected, not a completed lock',
         frozen_parent=PARENT,native_source_hashes=H,no_hardware_commands=0,no_lower_rail_geometry_fused=True,
         independent_held_stations=st),sort_keys=True,indent=2))
if __name__=='__main__':main()
