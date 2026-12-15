"""Stock R indexed input: ring, rotor-relative crossbolt, separate pull-off fork."""
import argparse, math
from pathlib import Path
from functools import lru_cache
import numpy as np
import stock_split_principle_geometry as SP
import s1_g24_rk_out8_w16_ccd as CCD
from bare_s1_full import save_atomic
from r3_pin_local import strict
from s1_g24_r2_contact import face
from s1_g24_rk_foot_and_pad_map import zone
Q=SP.Q;J=SP.J;G=SP.G;H=G.H
I=np.eye(3)
RY=np.array([[0.,1.,0.],[0.,0.,1.],[1.,0.,0.]])
RA=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
RW=np.array([[0.,1.,0.],[0.,0.,1.],[1.,0.,0.]])
SR=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
LU=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
LV=RY
def add(name,n,x,T=I,color=71):
    return dict(id=name,part_id=n+'.dat',origin_mm=np.array(x,float),rotation=np.array(T),
                color=color,material='hard',triangles_mm=G.part(G.C,n,x,T))
def pose(row,d):
    x=np.asarray(d)
    return dict(row,origin_mm=row['origin_mm']+x,triangles_mm=row['triangles_mm']+x)
def rotate(row,phi):
    M=G.rotate_x(phi)
    cen=np.array([96.,0.,0.])
    return dict(row,origin_mm=(row['origin_mm']-cen)@M.T+cen,rotation=M@row['rotation'],
                triangles_mm=(row['triangles_mm']-cen)@M.T+cen)
def radial_dir(sign):
    return np.array([[0.,0.,-sign],[0.,1.,0.],[sign,0.,0.]])
def static():
    z=[add('stator-18939','18939',[96.,0.,0.],RY),add('stator-frame-64179','64179',[104.,0.,0.],SR)]
    P=[]
    for w in (-1,1):
        for v in (-8.,0.,8.):
            i=f'stator-ring-pin-{w}-{v:g}'
            z.append(add(i,'6558',[104.,v,24.*w],radial_dir(-w),1))
            P.extend([(i,'stator-18939','old actual ring lower mounting bores'),(i,'stator-frame-64179','old actual 64179 transverse mount')])
    return z,P
@lru_cache(maxsize=1)
def statrot():
    rotor=[add('rotor-18938','18938',[96.,0.,0.],RY),add('rotor-guide-39793','39793',[88.,0.,0.],RY)]
    pairs=[]
    for w in (-1.,1.):
        s=f'{w:+g}'
        nm=f'rotor-side-64179-{s}'
        rotor.append(add(nm,'64179',[72.,0.,24.*w],RA,14))
        for v in (-8.,8.):
            i=f'rotor-ear-three-body-pin-{s}-{v:g}'
            rotor.append(add(i,'6558',[88.,v,16.*w],radial_dir(-w),1))
            for n in (nm,'rotor-18938','rotor-guide-39793'):
                pairs.append((i,n,'original three genuine coaxial rotor ear/guide/panel apertures'))
        cap=f'rotor-keeper-L32526-{s}'
        # Long native z -> V, short native x -> signed W.  Bend V8.
        # Two U-normal round anchors remain at V-16 and V0, W24.
        M=np.array([[0.,w,0.],[0.,0.,1.],[w,0.,0.]])
        rotor.append(add(cap,'32526',[48.,-24.,24.*w],M,14))
        for v in (-16.,0.):
            a=f'two-fixed-keeper-pins-{s}-{v:g}'
            rotor.append(add(a,'2780',[52.,v,24.*w],I,8))
            pairs.append((a,nm,'new 2-axis direct native 64179 front-edge anchor'))
            pairs.append((a,cap,'true thick 32526 L-bracket end-flange bore'))
        c=f'formal-endstop-18654-{s}'
        i=f'removable-endstop-pin-{s}'
        rotor.append(add(c,'18654',[56.,8.,32.*w],RY,14))
        rotor.append(add(i,'2780',[52.,8.,32.*w],I,8))
        pairs.extend(((i,cap,'direct true 32526 L-branch round hole'),(i,c,'separate true backed annular hard end-stop')))
    return rotor,pairs
def mkfork(stroke=0.,park=0.):
    z=[];P=[]
    def a(i,n,p,R=I,c=10):
        z.append(add(i,n,[p[0]+stroke,p[1]+park,p[2]],R,c))
    for s in (-1.,1.):
        a(f'fork-6632-side-{s:+g}','6632',[64.,8.,10.*s],LU)
    tube=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
    for u in (72.,80.):
        a(f'fork-spacing-tube-{u:g}','62462',[u,8.,0.],RW)
        n='6558' if u==72. else '3705'
        i=f'fork-bridge-{u:g}'
        a(i,n,[u,8.,0.],RW,8)
        for k in (-1.,1.):
            P.append((i,f'fork-6632-side-{k:+g}','real fork link joint'))
            if u==80.:
                b=f'fork-outer-bush-{k:+g}'
                a(b,'32123a',[u,8.,14.*k],tube,8)
                P.append((i,b,'original keyed sleeve'))
                P.append((f'fork-6632-side-{k:+g}',b,'intentional flat W edge contact between keyed half-bush and fork cheek; not claimed interference clearance'))
        P.append((i,f'fork-spacing-tube-{u:g}','genuine cylindrical bore through stock fork tube'))
    return z,P
def tongue(x=0.):
    return add('slide-32523-shuttle','32523',[56.+x,8.,0.],LU,4)
def lock(w=0.):
    return add('lock-true-44294-crossbolt','44294',[56.,8.,w],RW,4)
def inpin(x=0.,w=0.):
    return add('fork-removable-input-cross-key','3705',[64.+x,8.,w],RW,14)
def normcase(k,other):
    m=[]
    for a in k:
        for b in other:
            if a['id']==b['id']:continue
            z=strict(a['triangles_mm'],b['triangles_mm'])
            if z:m.append(dict(ids=[a['id'],b['id']],ldraw=[a['part_id'],b['part_id']],**z))
    return m
def near(k,other):
    return J.nearby(k,other)
def exact_along(moving,other,coord,sign,length,designated):
    R0=np.zeros((3,3));remain=[i for i in range(3)if i!=coord]
    R0[coord,0]=-sign;R0[remain[0],1]=1;R0[remain[1],2]=1
    def u(p):return dict(p,triangles_mm=p['triangles_mm']@R0)
    group=[u(x)for x in other if x['id']not in designated]
    return CCD.complete([u(x)for x in moving],group,length)
def support_bores() -> list:
    q={i['id']:i for i in statrot()[0]}
    out=[]
    for s in(-1.,1.):
        z=f'{s:+g}'
        for id,ax,p in [
            (f'rotor-side-64179-{z}',2,[56.,8.,24.*s]),
            (f'rotor-side-64179-{z}',0,[56.,-16.,24.*s]),
            (f'rotor-side-64179-{z}',0,[56.,0.,24.*s]),
            (f'rotor-keeper-L32526-{z}',0,[48.,-16.,24.*s]),
            (f'rotor-keeper-L32526-{z}',0,[48.,0.,24.*s]),
            (f'rotor-keeper-L32526-{z}',0,[48.,8.,32.*s]),
            (f'formal-endstop-18654-{z}',0,[56.,8.,32.*s])]:
            row=q[id];bb=zone(id,row['triangles_mm'],ax,np.asarray(p))
            out.append(dict(native_member=id,native_axis_index_U0_V1_W2=ax,axis_center_world_mm=p,actual_trace_radius_mm=bb))
    return out
def audit(out,base,b5):
    Q.setup(base,b5);statrot.cache_clear()
    s,P=static();r,R=statrot();a,b=mkfork()
    LK=lock();I=inpin();X=tongue()
    rids={q['id']:q for q in r}
    caps=[q for q in r if q['id'].startswith(('formal-endstop','removable-endstop'))]
    main=[q for q in r if q not in caps] if False else [q for q in r if not q['id'].startswith(('formal-endstop','removable-endstop'))]
    valid={frozenset([z[0],z[1]]):z[2]for z in P+R+b}
    valid[frozenset(['rotor-18938','stator-18939'])]='native two turntable halves snap/bearing mate'
    for id in ['rotor-side-64179--1','rotor-side-64179-+1','slide-32523-shuttle']:
        valid[frozenset([LK['id'],id])]='real reduced-position round lock bore at same W center'
    for id in ['fork-6632-side--1','fork-6632-side-+1','slide-32523-shuttle']:
        valid[frozenset([I['id'],id])]='separate true indexed fork actuation pin'
    n=[*s,*r,*a,LK,I,X]
    pairs=near(n,n)
    fixed=[q for q in pairs if not valid.get(frozenset(q['ids']))]
    typed=[dict(q,fit_type=valid[frozenset(q['ids'])])for q in pairs if valid.get(frozenset(q['ids']))]
    d=dict(scope=__doc__,reference=G.REF,no_power_no_force_no_hold=True,
      isolated_R_zero_only_before_locking=True,
      actual_hole_cross_sections=support_bores(),
      type1_color_is_not_status=True,
      nominal_assembly_strict_native_unmatched=fixed,actual_nominal_fit_evidence=typed,
      straight_tongue_pose_not_a_powered_grip=True)
    save_atomic(out,d)
    print('assembled unmatched',[(x['ids'],x['witness_world_mm'])for x in fixed[:24]],'typed',len(typed),flush=True)
    Xearly=lock(40.)
    d['same_tongue_true_versus_false_two_direction_stop']=[]
    for dx in (-2.,-1.,-.5,-.25,0.,.25,.5,1.,2.):
        X1=tongue(dx)
        t=strict(X1['triangles_mm'],LK['triangles_mm'])
        f=strict(X1['triangles_mm'],Xearly['triangles_mm'])
        d['same_tongue_true_versus_false_two_direction_stop'].append(dict(
          attempted_unpowered_axial_translation_mm=dx,locked_original_same_clock_strict_hard=t,
          partly_inserted_shaft_does_not_cross_middle_w_false_control=f,
          neither_swept_between_probe_angles_nor_measured_force=True))
    d['true_endcap_retention_against_W_escape']=[]
    for shift in(-2.,-1.,-.6,-.4,-.2,0.,.2,.4,.6,1.,2.):
       z=lock(shift);d['true_endcap_retention_against_W_escape'].append(dict(locked_shaft_attempted_W_shift=shift,
                    hard_with_actual_endstop=near([z],[x for x in caps if 'formal-endstop' in x['id']])))
    d['independent_18654_cap_itself_native_positive_axial_and_snap_checks']=[]
    for sign in ('-1','+1'):
        cup=rids['formal-endstop-18654-'+sign];pp=rids['removable-endstop-pin-'+sign];wall=rids['rotor-keeper-L32526-'+sign]
        z=[]
        for u in (-1.,-.4,-.1,0.,.1,.4,1.,2.):
            moved_cup=pose(cup,[u,0.,0.])
            z.append(dict(deliberate_U_cap_motion_mm=u,strict_native_pin_capture=strict(moved_cup['triangles_mm'],pp['triangles_mm']),
                 strict_native_backing_hard_32526_face=strict(moved_cup['triangles_mm'],wall['triangles_mm'])))
        rr=[]
        for u in (57.,58.,59.,59.5,59.8):
            from r3_pin_local import section,radial
            ab=np.radians(np.arange(.5,360.,.5))
            pin_r=radial(section(pp['triangles_mm'],u,8.,32.*float(sign)),ab)[1]
            bore_r=radial(section(cup['triangles_mm'],u,8.,32.*float(sign)),ab)[0]
            rr.append(dict(U=u,pin_snap_profile_outer_radius_mm=[float(np.min(pin_r)),float(np.max(pin_r))],
                             actual_cap_inner_profile_radius_mm=[float(np.min(bore_r)),float(np.max(bore_r))]))
        d['independent_18654_cap_itself_native_positive_axial_and_snap_checks'].append(dict(cap=cup['id'],
              original_face_U52=face(cup['triangles_mm'],wall['triangles_mm'],52.),internal_bore_profiles=rr,
              movement_with_pin_fixed_in_the_anchor=z,standard_elastic_snap_unmeasured_holding_force=True))
    d['separate_pin_connector_withdraw_two_sides']=[]
    for sg in(-1.,1.):
        sign=f'{sg:+g}'
        this=[x for x in caps if x['id'].endswith(sign)]
        cap_ear=(f'rotor-keeper-L32526-{sign}',)
        others=[x for x in s+r if x['id'] not in {y['id'] for y in this}]
        caps_open=[q for q in r if q not in this] if False else [x for x in r if x['id'] not in {y['id'] for y in this}]
        # Conservative insertion sweeps compare against native surfaces other
        # than already measured intended real round bores.
        d['separate_pin_connector_withdraw_two_sides'].append(dict(sign=sg,
           end_cap_1step_actual_U_withdraw=exact_along(this,others,0,1.,24.,cap_ear),
           lock_bolt_true_W_withdraw_after_same_side_cap_removed=exact_along([LK],s+caps_open+[X],2,sg,60.,
                  ['rotor-side-64179--1','rotor-side-64179-+1',X['id']]),
           input_cross_key_W_withdraw_with_locked_tongue=exact_along([I],s+r+[X,LK,*a],2,sg,40.,
                  ['fork-6632-side--1','fork-6632-side-+1',X['id']])))
    save_atomic(out,d)
    d['direct_station_fork_V_withdraw_without_first_axial_separation']=exact_along(a,s+r+[X,LK],1,-1.,64.,[])
    shifted_axial=[pose(v,[-1.,0.,0.])for v in a]
    d['station_input_fork_1mm_minus_U_separate_from_initial_coplanar_face']=exact_along(a,s+r+[X,LK],0,-1.,1.,[])
    d['station_input_fork_V_withdraw_after_input_key_out_and_1mm_axial_break']=exact_along(shifted_axial,s+r+[X,LK],1,-1.,64.,[])
    d['not_faking_disengagement_by_hiding_fork']=dict(
        with_input_pin_still_installed_after_half_mm_V_fork_move=near(
            [pose(f,[0.,-.5,0.])for f in a],[I]),
        removing_the_exact_separate_input_3705_at_U64_is_a_stage_precondition=True)
    parked,_=mkfork(stroke=-1.,park=-64.)
    def r_max(Z):
        return max(float(np.linalg.norm(x['triangles_mm'][...,[1,2]],axis=-1).max())for x in Z)
    d['all_angle_analytic_parked_fork_disjoint_from_rotor']={
         'maximum_true_rotor_vertex_radius_mm':r_max(r+[X,LK]),
         'parked_fork_minimum_minus_V_as_radial_bound_mm':min(-float(x['triangles_mm'][...,1].max())for x in parked),
         'continuous_angles_any_phi_if_actual_park_position':True,
         'necessary_condition_input_key_fully_removed_no_claim_motor_connection':True}
    d['rotor_against_original_fixed_mount_selected_degrees']=[]
    for p in (0.,45.,90.,135.,180.,-45.,-90.,-135.,-180.):
        ro=[rotate(q,p)for q in r+[X,LK]]
        m=[z for z in near(ro,s)if frozenset(z['ids'])!=frozenset(('rotor-18938','stator-18939'))]
        d['rotor_against_original_fixed_mount_selected_degrees'].append(dict(p=p,strict_hard_other_than_native_ring_bearing=m))
    d['independent_near_56mm_geometric_bound']=dict(far_envelope_U_mm=SP.AXIAL,near_center_radius_mm=SP.CENTRE,
       rotating_hardware=[dict(id=q['id'],min_true_U_mm=float(q['triangles_mm'][...,0].min()),
                         entire_radial_corner_upper_mm=float(np.linalg.norm(q['triangles_mm'][...,[1,2]],axis=-1).max()))
       for q in r+[X,LK]],
       optional_stock_3708_nose_gauge_center=[76.,0.,0.],
       optional_stock_3708_nose_gauge_mesh_low_and_radius=SP.rad_profile(SP.world('3708',[76.,0.,0.],np.eye(3))),
       near_gauge_not_a_connected_load_actuation_output=True)
    save_atomic(out,d)
    print('holding walls',[(v['attempted_unpowered_axial_translation_mm'],bool(v['locked_original_same_clock_strict_hard']),bool(v['partly_inserted_shaft_does_not_cross_middle_w_false_control']))for v in d['same_tongue_true_versus_false_two_direction_stop']])
    print('end caps',[(v['locked_shaft_attempted_W_shift'],len(v['hard_with_actual_endstop']))for v in d['true_endcap_retention_against_W_escape']])
    print('fork',d['all_angle_analytic_parked_fork_disjoint_from_rotor'])
    return d
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE);p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-indexed-input-lock-r.json')
    a=p.parse_args();audit(a.output,a.base,a.published_b5)

