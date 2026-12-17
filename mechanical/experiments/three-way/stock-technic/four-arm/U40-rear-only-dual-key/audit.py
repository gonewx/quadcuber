#!/usr/bin/env python3
"""Rear-fixed longitudinal dual key: test real 45590 + two OEM 32062, no front armour."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import geometry as G
import native as N

X,Y,W=np.eye(3)
LONG=np.column_stack([Y,W,X])
LPOST=np.column_stack([-X,-W,-Y])
VROW=np.diag([1.,-1.,-1.])

def take(M,s=0.):
    angle,detail,H,_=N.build(M,s,40)
    H={i:p for i,p in H.items() if not (isinstance(i,str) and ('root-' in i or 'pad-side-rail' in i or 'pad-key-' in i or 'two-eye-pad' in i))}
    scenes={}
    for k,d in detail.items():
        J=np.array(d['arm_local_XYZ_matrix_to_world_R']);O=np.array(d['pivot_MM'])
        Z={}
        def add(id,n,t,rot):
            Z[k+'-'+id]=N.mk(M,n,t,rot)
        for sg in (-1.,1.):
            j=int(sg)
            # Exact local V=0 short rails preserved; 32526 is real OEM corner/side, no W36 support.
            add(f'V0-rear-thick-rail-{j}','32523.dat',[24.,0.,8.*sg],N.BEAM)
            add(f'outside-root-L-{j}','32526.dat',[24.,32.,16.*sg],LPOST)
        for i,u,v in ((16,16.,0.),(24,24.,0.),(25,24.,24.)):
            add(f'W-plant-axis-{i}','3706.dat',[u,v,0.],N.AXW)
        add('lower-root-6536','6536.dat',[24.,8.,0.],VROW)
        add('upper-root-6536','6536.dat',[24.,16.,0.],np.eye(3))
        # Full measured OEM length 16. Nominal rear socket and rubber engagements are both exactly 4 mm.
        add('rear-only-key-low','32062.dat',[32.,8.,0.],np.eye(3))
        add('rear-only-key-high','32062.dat',[32.,16.,0.],np.eye(3))
        add('direct-face-45590','45590.dat',[40.,8.,0.],LONG)
        for i,(n,T) in Z.items():H[i]=(n,T@J.T+O)
        scenes[k]=Z
    return angle,detail,H,scenes

def world_part(d,T):
    R=np.array(d['arm_local_XYZ_matrix_to_world_R']); O=np.array(d['pivot_MM'])
    return T@R.T+O

def static(d,H,k,local,sg):
    pad=local[k+'-direct-face-45590'][1]
    klow=local[k+'-rear-only-key-low'][1];khigh=local[k+'-rear-only-key-high'][1]
    keys=[klow,khigh]
    Ulo,Uhi=float(pad[...,0].min()),float(pad[...,0].max())
    end=[(float(T[...,0].min()),float(T[...,0].max())) for T in keys]
    assert np.allclose(end,[(24,40),(24,40)]) and np.allclose([Ulo,Uhi],[36,44])
    mates={i:T for (i,(n,T))in local.items() if n not in ('45590.dat','32062.dat')}
    other={i:p for i,p in H.items() if i not in local}
    R=np.array(d['arm_local_XYZ_matrix_to_world_R']);O=np.array(d['pivot_MM'])
    corridor={}
    # Pad escapes +U away from fixed sockets along both physical key axes. This is an
    # empty-assembly geometry capture test, not a force or loaded robot release.
    lo=pad.min((0,1)); hi=pad.max((0,1))+[8,0,0]
    def enters(T): return np.all(np.minimum(T.max((0,1)),hi)-np.maximum(T.min((0,1)),lo)>G.EPS)
    corridor['potential_overlaps_with_non_key_stock_hardware_by_continuous_swept_AABB']=[
        str(i) for i,T in list(mates.items())+[(i,(p[1]-O)@R) for i,p in other.items()] if enters(T)]
    # Even when these stems are held immovable, the original 45590 itself slides over them.
    # Native meshes have small numerical fit interpenetration at intended cross holes; compare
    # only axial shoulder evidence. No surface on either key projects into a new lip.
    stages=[]
    for t in (0.,.5,1.,2.,3.,4.,4.05,6.,8.):
        P=pad+[t,0,0]
        h=[max(0.,min(T[...,0].max(),Uhi+t)-max(T[...,0].min(),Ulo+t)) for T in keys]
        stages.append(dict(soft_mesh_U_shift_mm=t,axial_engagement_of_each_actual_key_mm=h,
            socket_mesh_crossings_each_side=[None if (z:=G.strict(P,T)) is None else {**z,'classification':'nominal mating cross profile, not evidence of an axial stop'} for T in keys]))
    assert stages[0]['axial_engagement_of_each_actual_key_mm']==[4.,4.] and stages[-1]['axial_engagement_of_each_actual_key_mm']==[0.,0.]
    q=N.gap(H[k+'-direct-face-45590'][1],sg)
    only_solid={}
    for i,(n,T) in local.items():
        if n!='45590.dat':
            q0=N.gap(H[i][1],sg)
            if q0:only_solid[i]=q0
    stop_sites={
      'lower':{'socket_U_axis_station_local_MM':[24,8,0],'root_aux_W_hole_station_local_MM':[24,0,0],
         'actual_material_end_U_range_mm':[20,28],'own_key_pitch_mm':16},
      'upper':{'socket_U_axis_station_local_MM':[24,16,0],'root_aux_W_hole_station_local_MM':[24,24,0],
         'actual_material_end_U_range_mm':[20,28],'own_key_pitch_mm':16}}
    return dict(pressure_patch_ideal_target_depth=q,rail_only_choice_preserved=True,hard_target_native_face_clips=only_solid,
        capture_one_stock_pad_two_independent_seats=stop_sites,exact_soft_axis_bounds_mm=[Ulo,Uhi],
        each_stock_key_U_extent_MM=end,
        optional_hypothetical_rear_shaft_clamp_cannot_resist_pad_escape_along_positive_U=True,
        no_actual_front_lip_on_stock_32062=True,
        plus_U_release_pad_AXIAL_SAMPLES_not_physical_force=stages,
        continuous_unrelated_hardware_assembly_corridor=corridor,
        real_part_quantity_is_not_owned_inventory=True)

def payload(M):
    angle,d,H,z=take(M)
    q={}
    for sg,k in [(1.,'bottom'),(-1.,'top')]:
        q[k]=static(d[k],H,k,z[k],sg)
    # No turning if mounting or retention fails. A concrete rigid static coincidence deserves
    # its own witness and isn't a full sweep. Focus on new hard support outside qualified rails.
    P={i:(n,T,np.zeros(3)) for i,(n,T) in H.items() if isinstance(i,str) and n!='45590.dat'}
    holds={}
    for side in (-1,1):
        S=G.projCandidates(P,0.,0.,0.,0.,side)
        witness=G.occ(S,side,0.)
        holds[str(side)]=dict(nominal_angle_0_strict_mesh=witness)
        if not witness:
            a,b,c,_=G.TOL
            for err in [(-a,-b,-c),(-a,b,c),(a,-b,c),(a,b,-c)]:
                hit=G.occ(G.projCandidates(P,0.,*err,side),side,0.)
                if hit:
                    holds[str(side)]['example_in_input_box']={'u_axis_vWroll':err,'point':hit}
                    break
    T=M.mesh('45590.dat')*.4
    old_x=71.75071600531359
    old_angle=np.arctan2(-32.,old_x-64.)+np.arccos((np.hypot(old_x-64.,32.)**2+24.**2-32.**2)/(48.*np.hypot(old_x-64.,32.)))
    J=N.Z(old_angle)@np.diag([-1.,1.,-1.])
    old_faces=dict(short_prior_W_key_face_nominal_same_input=N.gap((T+[32.,-8.,0.])@J.T+[64.,32.,0.],1.),
        rotated_pad_in_grid_reference_only_not_new_supported_variant=[N.gap((T@LONG.T+[36.,v,0.])@J.T+[64.,32.,0.],1.) for v in (-8.,0.)],
        reference_local_rear_u32=True, no_software_clamp_adjustment=True)
    _,d1,H1,L1=take(M,.5); _,d2,H2,L2=take(M,1.)
    semi={f:{k:N.gap(TH[k+'-direct-face-45590'][1],s)for k,s in (('bottom',1.),('top',-1.))}for f,TH in [('.5',H1),('1',H2)]}
    return dict(original_short_ratio_direct_reference=old_faces, pressure_trajectory_stations_without_auth_of_motion=semi,closed_degrees=float(np.degrees(angle)),
                R_input_stroke_original_digital_mm=12.923070602083327, stock_real_closed_rotation_lever_mm=[24,40],
                W_frame_root_holes_rows_are_true={'thick_L_corner_and_U_roots_at_V0':[16,24],'thick_L_vertical_24W_socket_V':[0,8,16,24,32]},
                no_front_face_hold_could_be_described_as_a_mechanical_lock=True,closed_assembly_local_ends=q,
                nominal_static_R_adjacent_layer_witnesses_not_full_turn_validation=holds)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True)
    x=p.parse_args()
    M,files=N.load(x.base,x.stock)
    assert sum(p.name=='39790.dat'for p in M.retained_base())==4
    g=payload(M)
    g['native_local_form_identifiers_and_parsed_sha256']={n:hashlib.sha256('\n'.join(M.files[n]).encode()).hexdigest() for n in ('32062.dat','45590.dat','32526.dat','6536.dat','32523.dat')}
    g.update(status='HOLD: actual double cross key face pad reaches target but is not positively captive',
      base=G.BASE,stock=N.S,pinned_assets=files,
      only_one_45590_two_key_layout_tested=True,no_new_39790=True, original_only_same_input_no_firmware_or_fixture_operation=True)
    print(json.dumps(g,indent=2,sort_keys=True))
if __name__=='__main__':main()
