#!/usr/bin/env python3
"""Independent signed U-axle / V-ground locks and original high-tray overlay. No IO to hardware."""
import argparse, hashlib, importlib.util, json, sys
import numpy as np
from pathlib import Path

MANIFEST='cba573710acd884025b8db4a76abece1e93ce5ebe37a9e7773d0beaa5b1ef6b0'
COMMON='e75836dab1882fd690e08aa5ca6ad78d6a5a281ba6d314ca731c90fc13c94a06'
SIX='859fb19fa8c60c48e35c1aa415dc3f902f58bb893bb4f0130af153c5ce1d957d'
DRIVE='abeca83a16dc3750cb3403868cc478c90959db158f2621f409c12d2f8dd9edc5'
X,Y,Z=np.eye(3)
C=None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def loadcommon(d):
    assert sha(d/'SHA256SUMS')==MANIFEST
    for line in (d/'SHA256SUMS').read_text().splitlines():
        s,n=line.split('  ',1)
        assert sha(d/n)==s,(n,sha(d/n),s)
    assert sha(d/'report.json')==COMMON
    sys.path.insert(0,str(d))
    s=importlib.util.spec_from_file_location('common_geometry',d/'audit.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m

def bounds(T):
    return np.array([T.min((0,1)),T.max((0,1))])
def pack(T):
    return [T.min((0,1)),T.max((0,1))]
def tparts(rows):
    return {k:{**v,'bbox':bounds(v['tri'])}for k,v in rows.items()}
def candidates(T, rows, d=np.zeros(3), positive=True):
    a,b=pack(T+d)
    for k,p in rows.items():
        L,H=p['bbox']
        q=(np.minimum(b,H)-np.maximum(a,L)).min()
        if q>(1e-7 if positive else -1e-7):
            yield k,p
def witness(k,q,w):
    return None if w is None else dict(part_id=q['name'],instance=k,**w)
def probe(T,rows,d=np.zeros(3),max_hits=5):
    out=[]
    for k,q in candidates(T,rows,d):
        w=C.P.strict(T+d,q['tri'])
        if w:out.append(witness(k,q,w))
        if len(out)>=max_hits:break
    return out
def vpin_and_drawing(Q):
    p=Q['C-case-ear-long-pin-76']['tri'].reshape(-1,3)
    levels={}
    for y in (-8.,-7.2,-5.2,-4.6,-2.8,0.,4.,8.):
        a=p[np.isclose(p[:,1],y)]
        if len(a):levels[str(y)]=float(np.linalg.norm(a[:,[0,2]]-[76,88],axis=1).max())
    exposure=5.6
    shoulder=72.4
    sep=np.array([13.5,14.25]) # photographed drawing proportions; not a manufacturer dimension or tolerance
    aligned_world_W=88.-sep[::-1]
    male=aligned_world_W-exposure
    assert 2.6<levels['-7.2']<2.601
    assert abs((72.-(shoulder-exposure))-5.2)<1e-9
    return dict(source='https://nettigo.eu/attachments/589#page=5',literature_model='JiBei DP3009-01 JM9G Rev A GKRD-03-JY-0905',
          user_installed_variant=None,manufacturer_specs_mm={'max_U_V_outline':[40,16],'main_body_U_extent':24,'ear_U_column_pitch':32,
          'front_axial_hole_pattern_UV':[32,8],'front_ear_V_midline_slot':1.6,
          'side_ear_on_V_axis_circular_diameter':4.8,'side_profile_W_three_dimensional_bands':[9.6]*3,
          'male_output_projection':5.6,'output_center_distance_U_to_right_ear_column':12},
          printed_manufacturer_tolerance_or_coordinate_for_W_centroid_of_V_bore=None,
          local_revision_usages={'model_has_two_V_side_pins_not_four_W_front_pins':True,'actual_OEM_6558_centres_U':[76,108],
                                 'actual_OEM_6558_centres_W':88,'actual_OEM_6558_V_span':list(p[:,1][[p[:,1].argmin(),p[:,1].argmax()]]),
                                 'current_unmeasured_proxy_front_shoulder_W':shoulder},
          drawn_6558_outer_radii_at_native_vertex_stations_mm=levels,
          hard_radial_comparison_with_nominal_drawing_circle={'ear_drawing_circle_radius':2.4,'pin_lip_radius_at_Vminus7p2':levels['-7.2'],
              'positive_lip_compare_only_not_fit_or_pull_strength':True,
              'factory_entry_rebate_lip_wall_thickness_min_max_and_elasticity_unpublished':True},
          illustrative_only_manual_pdf_proportion_not_a_dimension={'side_circular_center_W_after_front_shoulder_lo_hi_mm':sep.tolist(),
               'if_unchanged_proxy_then_side_center_world_W':(shoulder+sep).tolist(),
               'hypothetical_case_shoulder_W_if_pin_centres_W88_match':aligned_world_W.tolist(),
               'nominal_59443_front_end_W':72.,'hypothetical_male_W_geometric_overlap_lo_hi_mm':(72.-male[::-1]).tolist(),
               'existing_proxy_reference_overlap':72.-(shoulder-exposure),
               'does_not_disprove_owner_unit_or_supplier_variant':True},installed_ear_fit=False)

def solid_locks(m,A,Q):
    # Only experiment with one eligible original stopped axle. Left old bush is not credited as a fixed shoulder.
    n='C-case-carried-axle-U'
    T=m.mesh('55013.dat')*.4+np.array([100.,12.,64.])
    assert np.allclose(bounds(T)[:,0],[68.2,132.])
    band=T[T[...,0].min(1)>=131.199999]
    assert len(band) and abs(band[...,0].min()-131.2)<1e-8
    lock=tparts({k:(A|Q)[k]for k in ('C-U-bearing-crossblock','C-case-platform')})
    omit={n,'C-case-U-end-collar-70','C-case-U-end-collar-134'}
    external=tparts({k:v for k,v in (A|Q).items() if k not in omit|lock.keys()})
    stage=[]
    for d in np.arange(80.,-.01,-.5):
        w=probe(T,external,d*X)
        if w:stage.append(dict(feed_into_seated_position_from_positive_U_mm=float(d),hits=w))
    shaft_side={str(d):probe(T,lock,d*X)for d in (-.10,-.05,0.,.05,.10,4.,16.,32.,64.,80.)}
    # Below excludes body-to-axle running fit when intersecting only the real cylindrical input fillets.
    # Record intended hole interactions separately, never use them for a hard stop.
    face_C=Q['C-U-bearing-crossblock']['tri']
    head_sigs={str(d):witness('C-U-bearing-crossblock',Q['C-U-bearing-crossblock'],C.P.strict(band+d*X,face_C))
               for d in (-.1,-.05,0.,.05,.1)}
    assert head_sigs['-0.05'] is not None and all(head_sigs[e] is None for e in ('0.0','0.05','0.1'))
    assert not stage and 68.2+80>132.
    primary_V=[float(bounds(A[kk]['tri'])[:,1].mean())for kk in ('+1:fixed-role-V32-beam','+1:fixed-role-V104-beam')]
    return dict(Uaxis_stock_counterexample=dict(old_part='3708.dat',single_candidate='55013.dat',
       at_U_V_W=[100.,12,64],whole_stock_full_span_mm=bounds(T)[:,0].tolist(),keeper_head_U_mm=bounds(band)[:,0].tolist(),
       outside_U_positive_feed_nominal={'samples':161,'blocked_samples':len(stage),'first':stage[:1],
            'existing_axle_removed':True,'removed_only_separate_floating_U_end_bushes':['C-case-U-end-collar-70','C-case-U-end-collar-134'],
            'intended_64179_6536_running_bores_logged_separately':True}, 
       real_flange_vs_6536_microtranslation=head_sigs,all_intended_mesh_joints_in_signed_samples=shaft_side,
       positive_U_pull_is_opposite_to_true_fixed_shoulder_sign=True,independent_opposite_stop_not_earned_by_existing_32123a=True),
      Vaxes_native_structure=dict(two_stock_parts='50451.dat',fixed_support_V_center_locations_mm=primary_V,
        center_span_mm=primary_V[1]-primary_V[0],best_possible_total_55013_length_mm=np.ptp(bounds(T)[:,0]),
        too_short_even_to_connect_existing_two_centers=bool(primary_V[1]-primary_V[0]>np.ptp(bounds(T)[:,0])),
        true_fixed_tie_Ws=[48.,56.],separate_verified_axial_positive_stops_on_these_two_axes=False),
      coupler_drive_and_custody=dict(shared_rotating_axis='W at U96/V0',new_case_U_and_V_positive_shapes_would_not_lock_h=True,
         h_dof_unpowered_independent_hard_lock_proved=False, command_or_stall_is_not_independent_hard_lock=True))

def tray_context(m,A,B):
    # Treat original native D as an *overlay test* only. This preference does not add
    # an unevaluated old frame, old motor or old B stops to the new CAD or BOM.
    roles={r['id']:r['role']for r in m.rows}
    op={p.note:dict(name=p.name,tri=m.world(p),role=roles[p.note])for p in m.core_parts(0,locks=False)
        if roles[p.note]=='moving'}
    vplane=28.
    areas={}
    for k,s in op.items():
        T=s['tri']
        ans=0.
        for tr in T[np.all(np.abs(T[...,1]-vplane)<1e-8,axis=1)]:
            poly=list(tr)
            for a in (0,2):
                poly=C.G.clip(poly,a,-28.,1)
                poly=C.G.clip(poly,a,28.,-1)
            if len(poly)>=3:
                v=np.asarray(poly)[:,[0,2]];u=np.roll(v,-1,axis=0)
                ans+=abs(float((v[:,0]*u[:,1]-v[:,1]*u[:,0]).sum()))*.5
        if ans>1e-6:areas[k]={'part_id':s['name'],'sum_model_triangle_patches_mm2':ans}
    box=np.array([[-28.,-28.,-28.],[28.,28.,28.]])
    moving={}
    four={}
    for arm,R in C.R.ARMS.items():
        for k,p in (A|B).items():
            i=arm+':'+k
            q=p['tri']@R.T
            four[i]=dict(p,tri=q,bbox=bounds(q))
            moving[i]=.25*np.sign(float(k[:2]))*Y if p.get('group')=='carriage'else np.zeros(3)
    B0=tparts(op)
    rejects=[]
    for k,s in four.items():
        t=s['tri']
        for kk,q in candidates(t,B0):
            w=C.P.strict(t,q['tri'])
            if w:
                rejects.append(dict(new_instance=k,new_stock=s['name'],old_original_moving_D=kk,old_stock=q['name'],**w))
                if len(rejects)>=8:break
        if len(rejects)>=8:break
    first_cube_clear=[];zero_cube=[]
    for k,s in four.items():
        T=s['tri'];D=moving[k]
        at=C.G.recthit(T,box[0],box[1])
        if at:zero_cube.append(dict(id=k,stock=s['name'],depth=float(at[0]),tri=int(at[1]),point=at[2]))
        if s.get('group')=='carriage':
            L,H=s['bbox']
            g=float(np.maximum(box[0]-np.maximum(H,H-D),np.minimum(L,L-D)-box[1]).max())
            first_cube_clear.append(dict(gap_mm=g,instance=k,stock=s['name']))
    assert len(op)==100 and rejects and not zero_cube
    assert (rejects[0]['new_stock'],rejects[0]['old_stock'])==('32054.dat','32140.dat')
    assert np.allclose(rejects[0]['world_mm'],[42.2172,52.4,.9184])
    assert abs(min(r['gap_mm']for r in first_cube_clear)-8.4)<1e-9
    return dict(scope='High D moving grid only, original coordinates, no original guides/keys/base or new integration credited.',
       same_assumed_nominal_ideal_56mm_cube=True,only_geometric_candidate_no_live_hardware=True,
       source_original_high_tray_moving_instance_count=len(op),native_planes_V28_nominal_ideal_cube_bottom_cross_section=areas,
       first_real_native_intersections_already_in_parked_zero_deg_all_h13p25_without_power=rejects,
       strict_cube_intersections_at_all_h13p25=zero_cube,
       four_gross_carriages_min_aabb_separating_coordinate_on_h13p25_to13_mm=min(first_cube_clear,key=lambda r:r['gap_mm']),
       excludes_curved_drive_link_from_above_continuous_aabb_test=True,
       verified_assembled_high_tray_on_present_relocated_frame=False,
       passive_first_step=dict(this_file_releases_no_loaded_step=True,old_tray_static_overlay_blocked=bool(rejects),
               permitted_geometry_only='zero-degree no-cube park; for actual cube keep last mechanically established support and no handoff',
               earliest_possible_future='Independent supported high tray at rest and held by an actual external load path; all zero no changes; only then examine unloaded-of-load grip approach while guide stays fixed.',
               a_clear_air_interval_without_the_tray_does_not_establish_approach_under_support=True))

def main():
    global C
    p=argparse.ArgumentParser()
    for s in ('base','stock','common','six-proof','drive-proof'):p.add_argument('--'+s,required=True,type=Path)
    a=p.parse_args();C=loadcommon(a.common.resolve())
    assert sha(a.six_proof)==SIX;assert sha(a.drive_proof)==DRIVE
    m, assets=C.P.load(a.base,a.stock);pinned,_=C.D.gear(m,a.stock)
    A,B=C.model(m,13.25)
    out=dict(label='HOLD: signed case retention and simultaneous supported starting position remain unproved',
       source_manifest=MANIFEST,same_version=COMMON,previous_six_check=SIX,previous_drive65_check=DRIVE,
       used_original_parts_sha={**assets,**pinned},ear=vpin_and_drawing(B),locks=solid_locks(m,A,B),old_tray_overlay=tray_context(m,A,B),
       incremental_candidate_bom=[dict(stock_id='55013',quantity_one_wing=1,intended_replaces='3708 carried on U only',qualification='one-ended geometric stop trial only, not BOM release or spare acquisition; no owner inventory assertion')],
       actual_hardware_command_count=0,physical_acceptance=False)
    print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
if __name__=='__main__':main()
