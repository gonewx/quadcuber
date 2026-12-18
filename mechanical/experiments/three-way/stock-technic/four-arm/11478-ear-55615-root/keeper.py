#!/usr/bin/env python3
"""OEM dual-cross-eye, aft shoulder capture. Separate steady closure from gross opening."""
import argparse,json
from pathlib import Path
import numpy as np
import preload as P
import flat as F
import geometry as G
from faces import face_area
X,Y,Z=np.eye(3)

def keys(m,q=0.):
    A=P.parts(m,q);new={}
    for s in (-1,1):
        b=f'{s:+d}:'
        rot=np.column_stack([-s*Z,s*Y,X])
        ring=rot@np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
        for tie,guide,start in ((48,56,48),(96,88,88)):
            del A[b+f'fixed-wall-tie-spacing-U{tie}-V92']
            for name,o,R in (('41677',[start,s*90.,0.],rot),('32123a',[tie,s*94.,0.],ring)):
                new[b+name+f'-aft-keeper-U{guide}']=dict(tri=m.mesh(name+'.dat')*.4@R.T+np.asarray(o),
                   origin=np.asarray(o),rotation=R,name=name+'.dat',group='keeper')
    return A,new

def ata(x,s):
    return np.stack((x[...,0],x[...,2],s*x[...,1]),axis=-1)

def surface(A,B,y):
    q=face_area(A,B,y)
    q['plane_abs_V_mm']=q.pop('axial_W_face_plane_mm')
    return q

def ray_parity(T,p,d):
    e,f=T[:,1]-T[:,0],T[:,2]-T[:,0]
    x=np.cross(d,f);z=np.einsum('ij,ij->i',e,x);valid=abs(z)>1.e-10
    z=np.where(valid,z,1.);delta=p-T[:,0];quad=np.cross(delta,e)
    u=np.einsum('ij,ij->i',delta,x)/z;v=quad@d/z;t=np.einsum('ij,ij->i',f,quad)/z
    return bool(np.count_nonzero(valid&(u>1.e-8)&(v>1.e-8)&(u+v<1.-1.e-8)&(t>1.e-8))%2)

def joint_volume_probe(part1,part2,w):
    # Small signed open neighborhood probing on the exact crossing; three rays per part.
    # A finite no-hit is not a proof of compatible solid insertion.
    pt=np.array(w['world_mm']); side=1. if pt[1]>0. else -1.
    d=np.array([[1.,.023,.017],[.019,1.,.073],[.083,.057,1.]])
    vals=(-.02,-.008,-.002,.002,.008,.02)
    for dx in vals:
        for dz in vals:
            a=pt+[dx,.3*side,dz]
            if all(ray_parity(T,a,h)for T in (part1,part2)for h in d):
                return dict(sampled_shared_interior_world_mm=a.tolist(),strict_parity_support_three_each=True)
    return dict(sampled_shared_interior_world_mm=None,finite_grid_only_counts=36,
                offsets_mm=list(vals),signed_forward_V_probe_mm=.3)

def local_axial(m):
    A,K=keys(m);out={}
    for s in (-1,1):
        b=f'{s:+d}:'
        for u,tie,x848 in [(56,48,52),(88,96,92)]:
            key=b+f'guide-V-55013-U{u}';S=A[key]['tri']
            kj=b+f'41677-aft-keeper-U{u}';H=K[kj]['tri']
            bj=b+f'fixed-guide-beam-V84-U{x848}';J=A[bj]['tri']
            rear=A[b+f'fixed-guide-beam-V100-U{u}']['tri']
            tieA=A[b+f'fixed-wall-V-short-tie-U{tie}']['tri']
            Xr={}
            head_inds=np.flatnonzero((s*S[...,1]).min(1)>=94.)
            head=S[head_inds]
            assert len(head)==64
            for d in np.arange(-4.5,1.501,.05):
                hits={}
                for id,T in [('plain_stem_or_head_at_keeper',H),('OEM_head_flange_only_at_keeper',H),
                             ('OEM_head_flange_only_at_V84',J),('OEM_head_flange_only_at_V100',rear)]:
                    flange=id.startswith('OEM_head')
                    w=P.strict((head if flange else S)+s*d*Y,T)
                    if w:
                        if flange:
                            w['new_triangle']=int(head_inds[w['new_triangle']])
                        hits[id]=w
                if hits:Xr[str(round(float(d),6))]=hits
            quant=[]
            for side,obj in [(-1,'OEM_head_flange_only_at_keeper'),(1,'OEM_head_flange_only_at_V100')]:
                d=min(abs(float(d))for d,v in Xr.items()if side*float(d)>0 and obj in v)
                quant.append([float(d),Xr[str(round(side*d,6))][obj]])
            assert quant[0][0]==3.25 and quant[1][0]==.85
            ab=surface(ata(H,s),ata(J,s),88.)
            cap=surface(ata(head-s*3.2*Y,s),ata(H,s),92.)
            assert ab['triangle_patch_area_sum_mm2']>26. and cap['triangle_patch_area_sum_mm2']>17.
            sw=P.strict(S,H);tw=P.strict(tieA,H)
            assert sw and tw
            compat={}
            for q in (-.75,0.,1.):
                z,_=keys(m,q)
                row={}
                for d in (-quant[0][0]+.05,0.,quant[1][0]-.05):
                    hits={}
                    for i,T in z.items():
                        if i.startswith(b) and T['group']=='sliding':
                            w=P.strict(S+s*d*Y,T['tri'])
                            if w:hits[i]=w
                    row[str(round(float(d),6))]=hits
                compat[str(q)]=row
            assert not any(h for q in compat.values()for h in q.values())
            out[key]=dict(axis_U_mm=u, keeper_V_to_V84_bearing_plane_patch=ab,
                          native_axle_head_flange_pos_stop_patch_at_minus3p20_mm=cap,
                          both_real_mouth_axes_V_given_U_mm=[tie,u],
                          rigid_axial_collision_samples=Xr, 
                          first_strict_inboard_displacement_then_witness=quant[0],
                          first_strict_outboard_displacement_then_witness=quant[1],
                          combined_local_q_vs_safe_side_of_each_axial_sample_no_binding=compat,
                          no_axial_retention_credit_from_original_32123a_bush_on_tie=True,
                          nominal_unshifted_guide_through_keeper_cross_flank_surface_result=sw,
                          nominal_unshifted_tie_through_keeper_cross_flank_surface_result=tw,
                          near_surface_compared_shared_interior_local_signed_grid={
                             'OEM_55013_stem':joint_volume_probe(S,H,sw),
                             'OEM_3706_tie':joint_volume_probe(tieA,H,tw)})
    return out

def touches(A,K):
    Q={}
    for i,(key,h) in enumerate(K.items()):
        for k,t in {**A,**dict(list(K.items())[i+1:])}.items():
            if key[:2]!=k[:2]:continue
            w=P.strict(h['tri'],t['tri'])
            if w:Q[key+'|'+k]=w
    return Q

def assembly(m):
    A,K=keys(m);out={}
    for s in (-1,1):
        b=f'{s:+d}:'
        for u,tie,g in [(56,48,52),(88,96,92)]:
            j=b+f'guide-V-55013-U{u}'
            T=A[j]['tri'];D=K[b+f'41677-aft-keeper-U{u}']['tri']
            guides={b+str(q):A[b+f'fixed-guide-beam-V{q}-U{g}']['tri']for q in (68,84)}
            guides.update({b+k:A[b+k]['tri']for k in ('root','back-liner','contact')})
            # Retaining plate is fed on rod while rear V100 shelf and its fittings are off.
            seq={}
            for p in (True,False):
                B=dict(guides)
                if p:B[b+'rear-V100']=A[b+f'fixed-guide-beam-V100-U{u}']['tri']
                findings=[]
                for a in reversed(np.linspace(0.,36.,73)):
                    for k,W in B.items():
                        w=P.strict(T+s*a*Y,W)
                        if w:findings.append([float(a),'shaft',k,w])
                        t=P.strict(D+s*a*Y,W)
                        if t:findings.append([float(a),'key-plate',k,t])
                seq[str(p)]=dict(poses=73,hard_pair_hits=len(findings),first_witness=findings[0]if findings else None)
            fitted=A[b+f'fixed-guide-beam-V100-U{u}']['tri']
            stop_r=[]
            # Rear 32523 alone goes on after the guide+plate and before upper collar/spring hardware.
            # Checked against actual shifted guide/axle walls; not the full upper assembly path.
            S={j:T,'keeper':D,'tie':A[b+f'fixed-wall-V-short-tie-U{tie}']['tri'],
               'tie-liner':K[b+f'32123a-aft-keeper-U{u}']['tri']}
            for d in reversed(np.linspace(0.,16.,33)):
                for k,W in S.items():
                    w=P.strict(fitted+s*d*Y,W)
                    if w:stop_r.append([float(d),k,w])
            out[j]=dict(shaft_and_plate_feeding_lattice_mechanical_order=seq,
               later_rear_beam_only_feed_toward_seat_excluding_uninstalled_outer_retainer_plate_and_spring_fittings={
                'poses':33,'hard_pair_hits':len(stop_r),'first_witness':stop_r[0]if stop_r else None})
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path)
    args=p.parse_args();m,H=P.load(args.base,args.stock)
    A,K=keys(m);J=local_axial(m); touched=touches(A,K)
    report=dict(status='HOLD: OEM aft bilateral shoulder end-stop candidate; localized staged assembly and true geometry, not machine release',
         frozen_native_input_commits=[G.BASE,P.T0], OEM_asset_archive_shas=H,
         replacement_per_two_v_sides={'3713_spacer_remove':4,'41677_dual_cross_eye_add':4,
                     '32123a_spacing_only_add':4}, no_front_end_gate_revision_was_reused=True,
         local_new_crosshole_fit_surface_crossings_at_nominal=touched, signed_axial_stop_and_true_pressure_independence=J,
         new_isolated_keeper_guided_order=assembly(m),
         cube_only_nominal_hold_shape_interval=F.box_true_bounds({**A,**K}),
         actuator_contract={'local_compensation_each_side':'independent q_V on separate pair of parallel V bores, not a software PWM surrogate; weak compliance only in V, two native U separation stations carry W reactions',
              'independent_V_sample_scope_mm':[-.75,0.,1.],
              'gross_stage_normal_only_nominal_mm':12.5,
              'gross_stage_normal_only_lower_required_with_minus_0p75_residual_q_mm':13.25,
              'alternative_new_carrier_nominal_normal_then_U_mm':[8.,10.],
              'alternative_normal_required_with_minus_0p75_residual_q_mm':8.75,
              'nominal_endpoints_are_not_operating_travel':'Apply gross action to stiff carrier together with local guide, pressure shock and all exposed structures; derive load/handoff independently. No new motor or actuator physically modeled. Only return to turn after separate carrier limit and separate pressure/pad layer motion validation.',
              'gates':'loaded contact direction, pressure balance, two-mode position/retention, full-machine retreat collision, torque/motion, material friction and surface protection'},
         no_operated_hardware_or_remote_changes=True)
    assert len(touched)==8 and all('41677' in q and ('55013' in q or 'fixed-wall-V-short-tie' in q)for q in touched)
    for q in report['new_isolated_keeper_guided_order'].values():
        f=q['shaft_and_plate_feeding_lattice_mechanical_order']; assert f['False']['hard_pair_hits']==0
        assert f['True']['first_witness'][:2]==[15.5,'key-plate']
        assert q['later_rear_beam_only_feed_toward_seat_excluding_uninstalled_outer_retainer_plate_and_spring_fittings']['hard_pair_hits']==0
    print(json.dumps(report,sort_keys=True,indent=2))
if __name__=='__main__':main()
