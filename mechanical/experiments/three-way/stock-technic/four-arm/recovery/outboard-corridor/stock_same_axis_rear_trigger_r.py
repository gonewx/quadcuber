"""One off-center but purely axial rear input probe, plus real old-layer sweep replay."""
import argparse,hashlib,math
from pathlib import Path
import numpy as np
import stock_split_outboard_yoke_r as Y
from bare_s1_full import save_atomic

S=Y.A.S;D=Y.D;G=Y.G;Q=Y.Q;J=Y.J;H=Y.H
P0=130.
GATE=S.SQRAD+S.DELTA

def axial(shoulder_forward):
    M=np.diag([-1.,1.,-1.]) if shoulder_forward else np.eye(3)
    x=D.add('original24316-axial-trigger-gauge','24316',[0.,8.,0.],M,1)
    return D.pose(x,[P0-x['triangles_mm'][...,0].min(),0.,0.])

def legacy():
    """Frozen genuinely original head, at phase0, when NB active axis W."""
    old=[dict(id=f'original-R-{i:03d}',source_part_note=p.note,part_id=p.name,
      material=('rubber' if p.name=='50945_nominal.dat' else 'hard'),
      triangles_mm=G.C.world(p),rotor_body=bool(p.head))for i,p in enumerate(G.C.state_parts({}),1)if p.arm=='R']
    prepared=[]
    for e,theta in ((0.,0.),(.8,1.)):
        m=G.rotate_x(theta)
        data=[dict(x,triangles_mm=(x['triangles_mm']@m.T if x['rotor_body'] else x['triangles_mm'])-[0.,0.,e])for x in old]
        by={q['id']:q for q in data}
        cases=[]
        for sign in(-1,1):
            hit=S.protected_union_or_witness(data,2,sign,0.)
            for h in hit:
                a=by[h['id']]
                wp=np.array(h['point_UVW_mm'])
                h['world_with_matched_legacy_placement_UVW']=(np.asarray(wp)+[0.,0.,e]).tolist()
                h['source_part_note']=a['source_part_note']
                h['part_turns_when_own_R_axis_active_not_during_these_neighbor_cases']=a['rotor_body']
                h['positive_turn_angle_and_inside_true_square_mm']=S.E.angle_cert(wp,2,1)
                h['negative_turn_angle_and_inside_true_square_mm']=S.E.angle_cert(wp,2,-1)
            cases.append(dict(neighbor_W_side=sign,native_actual_hits=hit))
        prepared.append(dict(assumed_cube_W_offset_mm=e,assumed_holding_R_roll_error_deg=theta,hits=cases))
    return dict(frozen_R_source_model_part_count=len(old),
       rotates_if_R_axis_active_but_locked_during_this_neighbor_test=sum(q['rotor_body']for q in old),
       fixed_to_old_world_fixture_count=sum(not q['rotor_body']for q in old),
       literal_measured_original_fork_width_claim=False,
       hypothesis_wide_original_contact_risk_not_changed_by_new_axial_trigger=True,scenarios=prepared)

def build(base,pub,out):
    Q.setup(base,pub);D.statrot.cache_clear()
    assets=Y.A.mesh(False)
    s,r,lock,short,_=Y.RD.dock();yoke,_=Y.layout()
    fixed=s+r+[lock]+yoke
    tongue=yoke[0]
    guide=next(a for a in r if a['id']=='rotor-guide-39793')
    outd=dict(title=__doc__,status='HOLD',source_baseline=G.REF,
         preserves_U56_crosslock_and_native_outboard_rods=True,
         nominal_axial_V8_W0_no_new_sideways_contact_no_side_fork_reversal=True,
         lower_guard_sufficient_for_precontact_true_neighbor_model_U_mm=GATE,
         no_clamp_actuator_gear_brake_or_stator_guide_in_fixture=True,
         known_asset_2739a=assets,shapes=[])
    for f in (True,False):
        a=axial(f)
        ans=D.exact_along([a],fixed,0,-1.,48.,[])
        d=dict(shoulder_points_forward_negative_U=f,nominal_true_shaft_home_center_UVW_mm=a['origin_mm'].tolist(),
               native_travel_limit_diagnostic_mm=48.,canonical_plunger_cross_section_unrotated_about_U=True,
               parked_rod_to_current_rotor_frame_AABB_U_gap_mm=float(a['triangles_mm'][...,0].min()-
                 max(x['triangles_mm'][...,0].max()for x in r+[lock]+yoke)),
               with_hard_U56_lock_remaining=True,
               shaft_all_hit_pairs=ans,
               probe_samples_are_not_authorized_overtravel=[
                  dict(stroke_mm=x,rod_in_preserved_39793_strict=D.strict(D.pose(a,[-x,0.,0.])['triangles_mm'],guide['triangles_mm']),
                    rod_in_long_tongue_strict=D.strict(D.pose(a,[-x,0.,0.])['triangles_mm'],tongue['triangles_mm']))
                    for x in (37.99,38.,38.01,38.1,39.,40.,46.39,46.40,46.41)])
        outd['shapes'].append(d)
    p=H/'oem-30374-r-raw/30374.dat'
    raw=p.read_bytes()
    assert b'0 Name: 30374.dat' in raw and b'!LICENSE' in raw
    G.C.files['30374.dat']=raw.decode('utf-8-sig').splitlines()
    G.C.mesh.cache_clear()
    bar=D.add('30374-thin-pressure-axis-alignment-only','30374',[0.,8.,0.],np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]]),71)
    bar=D.pose(bar,[P0-bar['triangles_mm'][...,0].min(),0.,0.])
    def min_radius_before_nominal_target(x):
        a=x['triangles_mm']-[0.,8.,0.]
        ids=np.flatnonzero((a.max(1)[:,0]>=83.6001)&(a.min(1)[:,0]<=130.))
        r=[]
        for i in ids:
            poly=S.E.clipped(list(a[i]),0,83.6001,1)
            poly=S.E.clipped(poly,0,130.,-1)
            if not poly:continue
            d,w=S.E.best_radius(poly,0)
            r.append((float(d),int(i),(w+[0.,8.,0.]).tolist()))
        if not r:return None
        d,k,w=min(r)
        return dict(id=x['id'],minimum_radius_mm=d,triangle=k,world_UVW_mm=w)
    limits=[q for p in fixed if (q:=min_radius_before_nominal_target(p)) is not None]
    outd['same_axis_true_30374_is_alignment_gauge_only']=dict(
        note='No retained pusher length support, back-driving latch, or compression/torque rating.',
        source=dict(reference='https://library.ldraw.org/parts/4430',
          current_version_raw_source=('https://library.ldraw.org/library/official/parts/30374.dat' if b'2025-09' in raw else
              'https://sources.debian.org/data/main/l/ldraw-parts-free/2502%2Bdfsg-2/parts/30374.dat'),
          sha256=hashlib.sha256(raw).hexdigest()),
        actual_home_axis_U_range_mm=[float(bar['triangles_mm'][...,0].min()),float(bar['triangles_mm'][...,0].max())],
        actual_gauge_radial_outer_mm=float(np.linalg.norm(bar['triangles_mm'][...,[1,2]]-[8.,0.],axis=-1).max()),
        nearest_actual_mesh_clear_radius_before_target=sorted(limits,key=lambda p:p['minimum_radius_mm'])[:5],
        continuous_full_probe_goal_only=D.exact_along([bar],fixed,0,-1.,46.5,[]))
    outd['hard_unchanged_U56_shuttle_remains_gated']=[
         dict(tongue_shift_mm=q,native_strict_against_real_U56_lock=D.strict(D.pose(tongue,[q,0.,0.])['triangles_mm'],lock['triangles_mm']))
         for q in(-.25,.25)]
    save_atomic(out,outd)
    print('axial',[(z['shoulder_points_forward_negative_U'],z['shaft_all_hit_pairs']['exact_surface_encounters_including_touch'][:3])for z in outd['shapes']],flush=True)
    outd['old_original_16mm_whole_hard_fork_geometry_not_measured']=legacy()
    save_atomic(out,outd)
    print('legacy',outd['old_original_16mm_whole_hard_fork_geometry_not_measured'],flush=True)
    return outd

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-same-axis-rear-trigger-r.json')
    args=p.parse_args();build(args.base,args.published_b5,args.output)
