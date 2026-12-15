"""Independent OEM single-R manual radial input fork with unchanged indexed lock."""
import argparse,csv
from collections import Counter
from pathlib import Path
import numpy as np
import stock_split_indexed_input_lock_r as D
import s1_g24_r2_export as L
from bare_s1_full import save_atomic

G=D.G;Q=D.Q;J=D.J;H=G.H
DATUM=np.array([64.,8.,0.])
ROT=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]]) # old +U -> outward -V, W invariant
DISTANCE=64.
KEY_DISTANCE=40.
KEY_MATES=('fork-6632-side--1','fork-6632-side-+1','slide-32523-shuttle')
HINGES=('rotor-side-64179--1','rotor-side-64179-+1','slide-32523-shuttle')
RREF='9d4d8a4'

def fork(v=0.):
    prior,pairs=D.mkfork()
    names={q['id']:q['id'].replace('tube-72','tube-V0').replace('tube-80','tube-Vneg8')
             .replace('bridge-72','bridge-V0').replace('bridge-80','bridge-Vneg8')
           for q in prior}
    offset=DATUM+np.array([0.,v,0.])
    group=[dict(q,id=names[q['id']],origin_mm=(q['origin_mm']-DATUM)@ROT.T+offset,
                triangles_mm=(q['triangles_mm']-DATUM)@ROT.T+offset,rotation=ROT@q['rotation'])
           for q in prior]
    return group,[(names[a],names[b],note)for a,b,note in pairs]

def dock():
    fixed,A=D.static();rotor,B=D.statrot();lock=D.lock();tongue=D.tongue()
    return fixed,rotor,lock,tongue,A+B

def swept_aabb_witness(moving,fixed,d,exclude=()):
    d=np.asarray(d);out=[]
    for a in moving:
        t=a['triangles_mm']
        low=t.min((0,1))+np.minimum(d,0.)
        high=t.max((0,1))+np.maximum(d,0.)
        for b in fixed:
            if a['id']==b['id'] or b['id'] in exclude: continue
            e=b['triangles_mm'];elo=e.min((0,1));ehi=e.max((0,1))
            sep=np.maximum(0.,np.maximum(elo-high,low-ehi))
            out.append(dict(moving=a['id'],stationary=b['id'],
                     minimum_distance_lower_bound_mm=float(np.linalg.norm(sep)),
                     coordinate_gap_U_V_W_mm=sep.tolist(),
                     swept_moving_bounds_mm=[low.tolist(),high.tolist()],
                     stationary_bounds_mm=[elo.tolist(),ehi.tolist()]))
    return sorted(out,key=lambda q:q['minimum_distance_lower_bound_mm'])

def reverse_or_forward(moving,fixed,axis,sign,length,exclude=()):
    d=np.zeros(3);d[axis]=sign*length
    exact=D.exact_along(moving,fixed,axis,sign,length,exclude)
    bounds=swept_aabb_witness(moving,fixed,d,exclude)
    return dict(axis='UVW'[axis],signed_travel_mm=float(sign*length),
              all_nondesignated_pairs=len(bounds),five_smallest_conservative_boxes=bounds[:5],**exact)

def audit(out,base,b5):
    Q.setup(base,b5);D.statrot.cache_clear()
    s,r,lock,x,pairs=dock();f,own=fork();k=D.inpin()
    closed=s+r+[lock,x]
    full=closed+f+[k]
    typed={frozenset([a,b]):note for a,b,note in pairs+own}
    typed[frozenset(['rotor-18938','stator-18939'])]='unchanged native two turntable halves'
    typed.update((frozenset((q,k['id'])),'actual coaxial input aperture, distinct from crossbolt')
                 for q in KEY_MATES)
    typed.update((frozenset((q,lock['id'])),'actual coaxial true lock aperture')
                 for q in HINGES)
    collisions=D.near(full,full)
    untyped=[q for q in collisions if frozenset(q['ids']) not in typed]
    mated=[dict(q,fit_type=typed[frozenset(q['ids'])]) for q in collisions
                if frozenset(q['ids']) in typed]
    rec=dict(scope=__doc__,unchanged_lock_fixture_revision=RREF,reference=G.REF,
      unpowered_single_R_fixture_no_cube_grip_or_actuator_integration=True,
      no_measured_stiffness_torque_preload_retention_or_backlash=True,
      nominal_only_no_added_fixture_guides_or_physical_park_detent=True,
      lock_44294_and_two_18654_anchors_unchanged=[a['id']for a in r+[lock]if any(n in a['id']for n in
        ('44294','32526','18654','removable-endstop','two-fixed-keeper'))],
      original_ring_and_guide_and_frame_retained=[a['id']for a in s+r if any(n in a['id']for n in ('18938','18939','39793','64179'))],
      fork_stock_count=len(f),
      fork_individual_genuine_parts={a['id']:dict(part=a['part_id'],position_U_V_W_mm=a['origin_mm'].tolist())
        for a in f},
      nominal_mesh_only_untyped_strict=untyped,nominal_typed_stock_fits=mated)
    save_atomic(out,rec)
    B={a['id']:a for a in f}
    rec['actual_holes_and_rows']=[]
    for side in (-1.,1.):
        ch=B[f'fork-6632-side-{side:+g}']
        y=10.*side
        for v,kind,n in [(8.,'keyed end; removable U64 cross input','3705.dat'),
                           (0.,'native round center; friction slotted stock pin','6558.dat'),
                           (-8.,'keyed end; rear cross axle and two half bushes','3705.dat')]:
            st=np.array([64.,v,y])
            rec['actual_holes_and_rows'].append(dict(cheek=ch['id'],axis='W',bore_centre_U_V_W_mm=st.tolist(),
                genuine_stock_mate=n,role=kind,
                radial_profile_range_mm=D.zone(ch['id'],ch['triangles_mm'],2,st)))
    rec['two_real_anti_skew_bridges']=[]
    for a in ('V0','Vneg8'):
        t=B['fork-spacing-tube-'+a]['triangles_mm'][...,[2,0,1]]
        row=dict(station=a,faces=[])
        for side in (-1.,1.):
            p=B[f'fork-6632-side-{side:+g}']['triangles_mm'][...,[2,0,1]]
            patch=D.face(t,p,8.*side)
            patch['coplanar_W_mm']=patch.pop('coplanar_U_mm')  # face() uses its first axis
            row['faces'].append(dict(side=side,nominal_flat_W_face=patch))
        rec['two_real_anti_skew_bridges'].append(row)
    rec['bridge_wrench_evidence_limit']=dict(leg_to_leg_center_pitch_W_mm=20.,
       two_tie_row_pitch_V_mm=8.,key_to_further_anti_skew_row_mm=16.,
       near_tube_uses_slotted_OEM_retention_far_axle_uses_normal_half_bush_fit=True,
       two_physical_side_load_paths_in_nominal_assembly_not_a_bending_capacity_result=True)
    rec['diagnostic_both_cheeks_are_actually_engaged_by_key_not_free']= [
         dict(forbidden_fork_radial_V_mm=v,
           strict=D.near([D.pose(q,[0.,v,0.])for q in f],[k])) for v in (-.5,.5)]
    probe=[]
    for dx in (-.25,.25):
        target=D.tongue(dx)
        probe.append(dict(forbidden_U_mm=dx,
             through_actual_middle_and_ear=D.strict(target['triangles_mm'],lock['triangles_mm']),
             false_lock_W40_outside_middle=D.strict(target['triangles_mm'],D.lock(40.)['triangles_mm'])))
    rec['lock_remains_true_versus_false']=probe
    rec['independent_axis_and_cap_removal_while_fork_docked']= []
    for sign in (-1.,1.):
        side=f'{sign:+g}'
        cap=[z for z in r if z['id'] in (f'formal-endstop-18654-{side}',f'removable-endstop-pin-{side}')]
        drop={z['id']for z in cap}
        outer=[z for z in s+r if z['id'] not in drop]
        # Keep the actual fork and its seated input key throughout; neither cap nor
        # fork key shares the crossbolt's W/U station.
        rec['independent_axis_and_cap_removal_while_fork_docked'].append(dict(side=sign,
            cap_U_withdraw_excluding_only_its_native_anchor=
              D.exact_along(cap,outer+[k,lock,x]+f,0,1.,24.,[f'rotor-keeper-L32526-{side}']),
            same_side_crossbolt_only_after_that_cap_removed=
              D.exact_along([lock],outer+[x,k]+f,2,sign,60.,HINGES)))
    rec['key_full_straight_withdrawal_and_installation_two_sides']=[]
    for sign in (-1.,1.):
        e=D.inpin(w=sign*KEY_DISTANCE)
        rec['key_full_straight_withdrawal_and_installation_two_sides'].append(dict(sign=sign,
              key_taken_away_before_rotating_not_parked_at_end_of_extract_trace=True,
              removal=reverse_or_forward([k],closed+f,2,sign,KEY_DISTANCE,KEY_MATES),
              insertion=reverse_or_forward([e],closed+f,2,-sign,KEY_DISTANCE,KEY_MATES)))
    save_atomic(out,rec)
    parked,_=fork(-DISTANCE)
    rec['fork_out_and_back_with_key_carried_away_and_crossbolt_still_closed']=dict(
       rigid_manual_pose_at_index_zero_phi_only=True,
       out=reverse_or_forward(f,closed,1,-1.,DISTANCE),
       back=reverse_or_forward(parked,closed,1,1.,DISTANCE),
       original_anchored_bearing_mesh_unchanged=True)
    rec['first_forbidden_travel_toward_fork_from_indexed_zero']=D.exact_along(f,closed,1,1.,1.,[])
    rec['past_dock_adverse_native_fit_scenarios_not_tolerances']=[
       dict(radial_V_mm=v,strict=D.near([D.pose(q,[0.,v,0.])for q in f],closed))
       for v in (.25,.4,.45,.5,.6,.8,1.)]
    rlo=min(-float(p['triangles_mm'][...,1].max())for p in parked)
    rhi=max(float(np.linalg.norm(p['triangles_mm'][...,[1,2]],axis=-1).max())
                  for p in r+[lock,x])
    rec['all_angle_park_reached_by_real_nominal_path']=dict(
       parked_fork_radius_lower_limit_mm=rlo,rotating_fixture_radius_upper_limit_mm=rhi,
       continuous_parked_fork_only_lower_gap_mm=rlo-rhi,
       valid_after_full_hands_off_key_removal_and_fork_secured_outside_only=True,
       original_fixed_stator_not_a_new_motion_certificate=True)
    rec['parked_against_native_fixed_stator_no_contact']=reverse_or_forward(parked,s,1,1.,0.)
    rec['unchanged_orthogonal_cube_guard']=dict(guard_U_mm=D.SP.AXIAL,
       unchanged_mount_and_lock_minimum_mesh_U_mm=min(float(q['triangles_mm'][...,0].min()) for q in closed),
       rotary_fork_minimum_mesh_U_through_path_mm=min(float(q['triangles_mm'][...,0].min())for q in f),
       radius_or_axial_sufficiency_for_previous_hypothetical_orthogonal_slice_only=True,
       cube_gauge_not_rendered_or_used_as_actual_gripper=True)
    save_atomic(out,rec)
    print('complete untyped, typed',len(untyped),len(mated),flush=True)
    print('tie patches',[(a['station'],[z['nominal_flat_W_face'] for z in a['faces']])for a in rec['two_real_anti_skew_bridges']])
    print('side cap and lock paths',[(z['side'],len(z['cap_U_withdraw_excluding_only_its_native_anchor']['exact_surface_encounters_including_touch']),
      len(z['same_side_crossbolt_only_after_that_cap_removed']['exact_surface_encounters_including_touch'])) for z in rec['independent_axis_and_cap_removal_while_fork_docked']])
    print('key path bounds and possible pairs', [(z['sign'],z['removal']['five_smallest_conservative_boxes'][0]['minimum_distance_lower_bound_mm'],
      z['removal']['eligible_native_triangle_pairs']) for z in rec['key_full_straight_withdrawal_and_installation_two_sides']])
    route=rec['fork_out_and_back_with_key_carried_away_and_crossbolt_still_closed']
    print('fork path bounds',[(n,route[n]['all_nondesignated_pairs'],route[n]['five_smallest_conservative_boxes'][0])
      for n in ('out','back')])
    print('travel toward fork first',rec['first_forbidden_travel_toward_fork_from_indexed_zero']['exact_surface_encounters_including_touch'][:2])
    print('park',rec['all_angle_park_reached_by_real_nominal_path'])
    return rec

def export(out,bom,base,b5):
    Q.setup(base,b5);D.statrot.cache_clear()
    s,r,k,x,_=dock();a,_=fork();m,_=fork(-32.);p,_=fork(-DISTANCE)
    native_base=s+r+[k,x]
    ncap=['formal-endstop-18654-+1','removable-endstop-pin-+1']
    no_extra_cap=[q for q in r if q['id']not in ncap]
    views=[
      ('01-indexed-docked',native_base+a+[D.inpin()],'Unpowered index. Red U56 locks tongue, separate yellow U64 input key couples two radial fork cheeks.'),
      ('02-key-withdrawn',native_base+a+[D.inpin(w=KEY_DISTANCE)],'Pull U64 key to W+40 or W-40 then take it away before fork withdrawal/rotation. Lock stays closed.'),
      ('03-midway-radial-out',native_base+m,'With U64 input key removed, fork travels along minus V to park. No axial move, no pieces hidden.'),
      ('04-park-rotor-at-90',s+[D.rotate(q,90.)for q in r+[k,x]]+p,'At reached parking position, fork exclusion is analytical at any angle. This single display angle is not a certificate for rotor vs fixed bearing.'),
      ('05-back-to-dock-key-out',native_base+a,'Reindex at nominal phi0 and return same straight path BEFORE replacing U64 key.'),
      ('06-false-lock-foil',s+no_extra_cap+[D.lock(40.),D.tongue(.25)]+a,'False crossbolt W+40 stays in one side and misses the middle. This is a control, not a locked or a use pose.'),
      ('07-cap-removed-while-fork-docked',s+no_extra_cap+[D.pose(q,[24.,0.,0.])for q in r if q['id']in ncap]+[D.lock(24.),x,D.inpin()]+a,
       'Removing independent original stop only from its own W side; indexed input key stays seated, original frames stay fixed.')]
    output=[];rows={};defs={};names=set()
    for name,parts,caption in views:
        output.extend(['0 FILE radial-fork-r-'+name+'.ldr','0 Quadcuber - single R manual isolated indexed OEM fixture.',f'0 {caption}'])
        assert len({q['id']for q in parts})==len(parts),name
        for q in parts:
            n=q['part_id'];m=q['rotation'];x=q['origin_mm']
            assert np.max(np.abs(G.C.mesh(n)*.4@m.T+x-q['triangles_mm']))<1.e-7,(name,q['id'])
            output.extend(['0 '+q['id'],L.emit(n,x,m,q['color'])]);names.add(n)
        rows[name]=Counter((q['part_id'],q['color'])for q in parts)
    def copy(n):
        n=G.C.resolve(n)
        if n in defs:return
        defs[n]=G.C.files[n]
        for line in defs[n]:
            words=line.split()
            if words and words[0]=='1':copy(' '.join(words[14:]))
    for n in sorted(names):copy(n)
    for n,data in defs.items():output+=['0 FILE '+n,*data]
    out.write_text('\n'.join(output)+'\n')
    with bom.open('w',newline='')as f:
        writer=csv.writer(f);writer.writerow(['view','native_LDraw_part','display_colour','qty'])
        for view,data in rows.items():
            for (n,c),num in sorted(data.items()):writer.writerow([view,n,c,num])
    print('MPD views native instance counts',[(n,sum(z.values()))for n,z in rows.items()],
           'embedded native definitions',len(defs))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('--output-dir',type=Path,default=H)
    p.add_argument('--only',choices=['audit','export','both'],default='both')
    a=p.parse_args()
    if a.only in ('audit','both'):
        audit(a.output_dir/'stock-split-radial-input-fork-r.json',a.base,a.published_b5)
    if a.only in ('export','both'):
        export(a.output_dir/'stock-split-radial-input-fork-r.mpd',a.output_dir/'stock-split-radial-input-fork-r-bom.csv',a.base,a.published_b5)
