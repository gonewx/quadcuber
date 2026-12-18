#!/usr/bin/env python3
"""OEM guide counterexamples on the exact 18-part split support and known R5 frame."""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np
CROSS='1d2bb7864e879a0774d20f318d4919eecae86e3945f21f9cfba5895761fa11a6'
CROSS_R='653774a56852440f89d72da7d48ef1287562db4fc0cf76a35a85076465474445'
R5='9258497010a0e5e0cdb4535a9d08a05d789e4d2fed8303668de4d19f5e150f71'
X,Y,Z=np.eye(3)
ROOT={(-48,-48):58,(48,-48):52,(-48,48):54,(48,48):56}
GUIDE_SITES=[(-16,-8),(16,8)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cross(d):
    assert sha(d/'SHA256SUMS')==CROSS
    for line in (d/'SHA256SUMS').read_text().splitlines():
        s,n=line.split('  ',1)
        assert sha(d/n)==s
    assert sha(d/'report.json')==CROSS_R
    s=importlib.util.spec_from_file_location('cross_geometry',d/'audit.py')
    a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
    return a
def shape(m,n,o,R=np.eye(3)):
    o=np.asarray(o,float)
    T=m.mesh(n+'.dat')*.4@R.T+o
    return dict(stock=n+'.dat',xyz=o,rot=R,tri=T,bb=np.array([T.min((0,1)),T.max((0,1))]))
def r5(m,base):
    p=base/'mechanical/experiments/three-way/four-arm/r5-base.ldr';assert sha(p)==R5
    out={}
    for i,l in enumerate(p.read_text().splitlines(),1):
        if not l.startswith('1 '):continue
        a=l.split()
        out['R5-L'+str(i)]=shape(m,a[14][:-4],np.asarray(a[2:5],float)*.4,np.asarray(a[5:14],float).reshape(3,3))
    assert len(out)==120 and sum(v['stock']=='39790.dat'for v in out.values())==4
    return out
def ext(c,m,h):
    A,N=c.model(m,h)
    return {a+':'+k:shape(m,v['name'][:-4],R@v['origin'],R@v['rotation'])
            for a,R in c.R.ARMS.items()for k,v in (A|N).items()}
def bearing(s,m,mode):
    out={};intended={}
    vu,vg=(136.,128.)if mode=='under'else(120.,112.)
    for w in (-48,48):
        out[f'{mode}-root-W{w:+}']=shape(m,'32278',[0,vu,w],s.BM)
    for u in (-16,16):
        out[f'{mode}-eye-U{u:+}']=shape(m,'32278',[u,vg,0])
    if mode=='under':
        for (u,w),i in ROOT.items():
            p=f'under-base-2780-U{u:+}-W{w:+}'
            out[p]=shape(m,'2780',[u,132,w],s.AX)
            intended[p]={f'R5-L{i}',f'under-root-W{w:+}'}
        for u in (-16,16):
            for w in (-48,48):
                p=f'under-eye-2780-U{u:+}-W{w:+}'
                out[p]=shape(m,'2780',[u,132,w],s.AX)
                intended[p]={f'under-eye-U{u:+}',f'under-root-W{w:+}'}
    return out,intended
def observe(c,N,O,opts,limit=None):
    src=list(O);box=np.array([v['bb']for v in O.values()]);results=[]
    for i,p in N.items():
        a,b=p['bb']
        for j in np.flatnonzero(np.all(np.minimum(b,box[:,1])-np.maximum(a,box[:,0])>1e-7,axis=1)):
            k=src[j];v=O[k]
            if i==k or k in opts.get(i,set()) or i in opts.get(k,set()):continue
            if k in N and i>k:continue
            w=c.P.strict(p['tri'],v['tri'])
            if w:results.append(dict(a=i,b=k,parts=[p['stock'],v['stock']],**w))
            if limit and len(results)>=limit:return results
    return results
def local_face(c,T,R,h):
    def limited(t,u):
        ll,hh=u.min((0,1)),u.max((0,1))
        out=np.all((t.max(1)+1e-8>=ll)&(t.min(1)-1e-8<=hh),axis=1)
        return t[out]
    return c.face_area(c.face(limited(T,R)),c.face(limited(R,T)),h)['triangle_patch_area_sum_mm2']
def port(c,A,U,opts):
    # Exactly the original R5 lower corner bearing roots, no new 39790.
    o={}
    for k,v in opts.items():
        z=U[k];res={}
        for i in sorted(v):
            t=(A|U)[i]
            res[i]=c.P.strict(z['tri'],t['tri'])
            assert res[i] is not None
        o[k]=dict(known_native_lip_mates=res,axis_centre=z['xyz'].tolist())
    f={}
    for w in (-48,48):
        T=U[f'under-root-W{w:+}']['tri']
        for u in (-16,16):
            P=U[f'under-eye-U{u:+}']['tri']
            f[f'under-{u:+}-{w:+}']=local_face(c,T,P,132.)
        for (u,w0),i in ROOT.items():
            if w0!=w:continue
            r=A['R5-L'+str(i)]['tri']
            f[f'roof-{u:+}-{w:+}']=local_face(c,T,r,132.)
    assert all(v>0 for v in f.values())
    return dict(original_V128_4_socket_positions={k:dict(native_original_beam='R5-L'+str(i),XYZ_mm=[u,128,w])for (u,w),i in ROOT.items()for k in [f'{u},{w}']},
         does_not_replace_original_base_fasteners=True,native_connection_fit=o,
         four_under_eye_faces_and_four_original_shell_faces_mm2=f,
         separation_of_load_routes={'nominal_downward_V':'centered guide bridge tongue under each guide bears on added floor rail at V132, then V140 common table; it does not push DOWN into the old beam above it',
         'horizontal_UW':'eight independently registered pin interfaces are the real route across the ring/guide to the known R5 corners, nominal elastic fits only; no shear, retention or load measured',
         'negative_upward_V':'original R5 underside plane and axially locked pins are different claims; no verified ultimate anti-lift or preloaded anchored floor'})
def fixed_rods(c,m,s):
    R={}
    for u,w in GUIDE_SITES:
        Q=shape(m,'50451',[u,92,w],s.AX)
        A=Q['tri'];hits={}
        lo=np.array([-28.,-28.,-28.]);hi=-lo
        if u<0:hi[0]=-28./3
        else:lo[0]=28./3
        for sg in (-1,1):
            p=None;last=0.
            for j in range(0,81):
                a=sg*j*.05;w0=c.G.recthit(A@c.G.rU(a),lo,hi)
                if w0:
                    p=dict(angle_world_U_deg=a,world_ideal_layer_native_axis='U',
                        last_no_overlap_sample_deg=last,depth_of_native_witness_mm=float(w0[0]),
                        triangle=int(w0[1]),point_in_reversed_ideal_cube_coords_mm=w0[2])
                    break
                last=a
            hits[str(sg)]=p
        R[str(u)]=dict(travel_height_invariant_mm=Q['bb'][:,1].tolist(),first_set_of_sample_hits=hits,
            fixed_rod_cannot_be_credited_released_by_lowering_the_tray=True,layer_faces_can_turn_in_both_signs_in_required_machine=True)
    assert R['-16']['first_set_of_sample_hits']['1'] and R['16']['first_set_of_sample_hits']['-1']
    return R
def main():
    p=argparse.ArgumentParser()
    for k in ('base','stock','common','split','cross'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    x=cross(a.cross.resolve());s=x.load_s(a.split.resolve());c=s.load(a.common.resolve())
    m,H=c.P.load(a.base,a.stock);I,_=c.D.gear(m,a.stock)
    B=r5(m,a.base)
    T,TO=bearing(s,m,'top');A,AOpts=bearing(s,m,'under')
    high,high2=x.modules(s,m)
    # Explicitly remove only two diagonal original 3705 from each independently rendered local fixture.
    for u,w in GUIDE_SITES:
        del high[f'{int(np.sign(w)):+}:full-4L-axle-{u:+}']
    rods={f'rod-{u:+}-{w:+}':shape(m,'50451',[u,92,w],s.AX)for u,w in GUIDE_SITES}
    # Static old R5 base lies exactly on the plane at V140. Moving rails must not go into it.
    floor=max(z['bb'][1,1]for z in B.values())
    original_corner={k for v in AOpts.values() for k in v if k.startswith('R5')}
    assert floor==140 and original_corner=={'R5-L52','R5-L54','R5-L56','R5-L58'}
    cases={}
    for h in (0.,13.25):
        e=ext(c,m,h)
        top=observe(c,T,B|e|T,TO,limit=24)
        under=observe(c,A,B|e|A,AOpts)
        assert len(e)==1152 and top and not under
        trays=high|high2
        # Interval proof for only the cassette/underframe relationship; rails engage named moving bores.
        trayclear=[dict(kinematics=cass,**s.clearance(p,40.8,{k:dict(w,name=w['stock'])for k,w in A.items()}))for cass,p in trays.items()]
        m0=observe(c,rods,rods|e|B|A,{},limit=15)
        cases[str(h)]={ 'number_modelled_four_wing_native_instances':len(e),
          'top_bridge_shares_existing_structure_at_initial_pose':top,
          'under_B1_anchored_floor_site_nonmating_nominal_initial_hard_contacts':under,
          'under_B1_cassettes_only_min_continuous_bound_d0_to40p8_mm':min(trayclear,key=lambda z:z['mm']),
          'moving_axles_as_tested_nominal_zero_height_hard_mesh_pairs_without_table':m0}
    vmin,vmax=next(iter(rods.values()))['bb'][:,1]
    eye=[124.,132.]; d=40.8; first=16.
    # Independent floor conflict does not need exact physical dimensional tolerance.
    assert vmax>floor and eye[1]+d>floor
    result=dict(status='HOLD: two genuine guide topologies do not provide an installable, rotatable supported machine',
        pinned_original_r5_fixed_120_sha=R5,pinned_same_cross_frame_manifest=CROSS,pinned_same_cross_report=CROSS_R,
        native_project_hashes={**H,**I},unchanged_cassettes_except_two_original_axles_temporarily_substituted=True,
        A_stationary_through_axle_rejection=fixed_rods(c,m,s),
        B_lower_external_bridges=dict(r5_anchoring_and_directional_contact=port(c,B,A,AOpts),
              new_native_analysis_parts={'32278.dat':4,'2780.dat':8,'50451.dat':2},
              two_32278_guide_bores_U16_W8_true=True,
              native_base_plane_V_mm=floor,new_lower_bridge_ground_plane_V_mm=140.,
              selected_50451_moving_tip_span_raised_mm=[float(vmin),float(vmax)],
              same_axle_V_front_after_tray_d16_mm=float(vmin+first),
              same_axle_degree_independent_ideal_cube_rotation_clear_if_floor_were_absent_mm=float(vmin+first-28*math.sqrt(2)),
              selected_50451_distal_at_required_d40p8_mm=float(vmax+d),
              selected_50451_ground_plane_interference_at_d0_mm=float(vmax-floor),
              selected_50451_ground_plane_interference_at_d40p8_mm=float(vmax+d-floor),
              even_an_arbitrary_shortening_cannot_fit_this_guide_and_floor_with_full_bore_engagement={
                'required_fixed_bearing_depth_mm':eye,'sole_floor_ceiling_V_mm':floor,'max_travel_with_full_bore_before_table_mm':floor-eye[1],
                'required_travel_mm':d,'minimum_table_recess_or_lift_needed_mm':eye[1]+d-floor,
                'minimum_d_to_withdraw_same_guide_and_cassette_from_ideal_rotation_cylinder_mm':28.*math.sqrt(2)-28.},
              floor_must_be_verified_not_inferred_from_suspending_old_frame_above_mocktable=True),
        native_scene_cases=cases,
        purely_sensitivity_estimates_not_LEGO_or_user_tolerances={
           'existing_cassette_only_nearest_lower_bound_mm':.4,
           'example_transverse_shift_mm':.2,'example_pitch_deg':.1,'error_arm_mm':d,
           'illustrative_translation_plus_lateral_tilt_mm':.2+d*math.tan(math.radians(.1)),
           'remaining_if_only_these_errors_mm':.4-(.2+d*math.tan(math.radians(.1))),
           'no_validated_throat_clearance_or_elastic_binding_limits':True,
           'hypothetical_test_mass_g':100,'gravity_force_to_distribute_N':.981,
           'equal_column_reaction_N_if_symmetric_point_assumption':.981/4,
           'not_a_real_load_or_frame_strength_measurement':True},
        custody_and_rotation=dict(high_hard_stop_on_measured_mount=False,low_hard_stop_on_measured_mount=False,
          verified_hard_escape_release=False,mechanical_rotor_interlock=False,actual_grips_must_hold_before_any_support_motion=True,
          lowering_is_not_clearance_of_fixed_shafts_or_mechanical_rotation_permission=True,
          next_distinct_load_path_need='Retire near-axis fixed rods and the floor-penetrating moving shafts at this base height. Place paired actual below-cassette guides in an external side corridor or use a true positively caught folding/side-pull linkage, preserving direct V-compressive support to known base. Need separate high latch, low hard stop and native clearance linking rotor permission.'),
        no_hardware_io=0,physical_acceptance=False)
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=='__main__':main()
