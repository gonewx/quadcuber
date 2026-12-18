#!/usr/bin/env python3
"""One real 64179 central tray; exact source pin, signed zero-angle vertical counterexample."""
import argparse, hashlib, importlib.util, json, math, sys
from pathlib import Path
import numpy as np
CM='cba573710acd884025b8db4a76abece1e93ce5ebe37a9e7773d0beaa5b1ef6b0'
PR='e75836dab1882fd690e08aa5ca6ad78d6a5a281ba6d314ca731c90fc13c94a06'
X,Y,Z=np.eye(3)
def read(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def common(d):
    assert read(d/'SHA256SUMS')==CM
    for line in (d/'SHA256SUMS').read_text().splitlines():
        s,n=line.split('  ',1)
        assert read(d/n)==s
    assert read(d/'report.json')==PR
    sys.path.insert(0,str(d))
    s=importlib.util.spec_from_file_location('common_geometry',d/'audit.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m
def b(T):return np.array([T.min((0,1)),T.max((0,1))])
def inspect(p,c,r,d):
    z=p+d*Y
    L,H=b(z)
    close=np.flatnonzero(np.all(np.minimum(H,r['hi'])-np.maximum(L,r['lo'])>1e-7,axis=1))
    out={}
    for k in close:
        q=r['parts'][k];w=c.P.strict(z,q['tri'])
        if w:out[r['names'][k]]=dict(part=q['name'],**w)
    return out
def mesh_scene(c,m,h):
    A,N=c.model(m,h)
    rows={}
    for nm,D in c.R.ARMS.items():
        for k,s in (A|N).items():
            rows[nm+':'+k]=dict(s,tri=s['tri']@D.T)
    names=list(rows)
    parts=list(rows.values())
    bh=np.array([b(o['tri'])for o in parts])
    return dict(names=names,parts=parts,lo=bh[:,0],hi=bh[:,1])
def plate_area(T,v):
    Q=T[np.all(np.abs(T[...,1]-v)<1e-8,axis=1)]
    return float(np.linalg.norm(np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]),axis=1).sum()*.5)
def cube_trial(c,T):
    tar=(np.array([-28.,-28.,28./3]),np.array([28.,28.,28.]))
    out={}
    for a in (-2.,-1.,-.1,0.,.1,1.,2.):
        co,si=math.cos(math.radians(a)),math.sin(math.radians(a))
        R=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
        H=c.G.recthit(T@R,tar[0],tar[1])
        out[str(a)]=(dict(sufficient_positive_depth_in_ideal_single_F_lane_mm=float(H[0]),
                           source_tray_triangle=int(H[1]),point_in_rotated_cube_coordinates_mm=H[2])
                     if H else None)
    assert out['0.0'] is None and out['-0.1'] and out['0.1']
    return out
def main():
    p=argparse.ArgumentParser()
    for k in ('base','stock','common'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args(); c=common(a.common.resolve())
    m,src=c.P.load(a.base,a.stock); S,_=c.D.gear(m,a.stock)
    T=m.mesh('64179.dat')*.4+[0.,32.,0.]
    assert np.allclose(b(T),[[-20,28,-28],[20,36,28]])
    closed=mesh_scene(c,m,0.); op=mesh_scene(c,m,13.25)
    assert len(op['names'])==len(closed['names'])
    hot='F:+1:contact'; cold='B:+1:contact'
    dtype={}
    for nm in (hot,cold,'F:+1:back-liner','B:+1:back-liner'):
        Q0=closed['parts'][closed['names'].index(nm)]['tri']
        Q1=op['parts'][op['names'].index(nm)]['tri']
        e=float(np.max(np.abs(Q1-Q0-13.25*Y)))
        assert e<1e-9
        dtype[nm]=dict(triangle_count=len(Q0),exact_translation_verified_to_mm=e)
    zero=inspect(T,c,closed,0.)
    assert hot in zero and cold in zero
    open_start=inspect(T,c,op,0.)
    assert not open_start
    # Bound limb geometry continuously through a pre-interval, then retain strict samples
    # distinguished from exact first contact. Linear swept bound needs no sampling here.
    x,y=b(T); stops=[5.25,5.31,5.35,5.45,5.5,5.55,5.6,5.7,5.75,6.]
    queries=dict()
    for d in stops:queries[str(d)]=inspect(T,c,op,d)
    e=np.maximum(x-op['hi'],op['lo']-(y+5.25*Y)).max(1)
    nearest=float(e.min())
    assert nearest>=-1e-9,nearest
    lastnegative=max(d for d in stops if not queries[str(d)])
    firstpositive=min(d for d in stops if queries[str(d)])
    assert firstpositive>lastnegative and hot in queries[str(firstpositive)]
    rows={}
    for d in (13.25,20.,40.8):
        rows[str(d)]=inspect(T,c,op,d)
    assert hot in rows['13.25'] and not rows['40.8']
    B=m.files['s/64179s01.dat'] if 's/64179s01.dat'in m.files else m.files['64179s01.dat']
    loc=[np.asarray(l.split()[2:5],float)*.4 for l in B if l.startswith('1 ') and l.endswith(' connhole.dat')]
    assert any(np.allclose(x,[16.,0.,8.])for x in loc) and any(np.allclose(x,[16.,0.,24.])for x in loc)
    report=dict(status='REJECT one 64179 centered original Technic ring in the retained zero-angle pure-V workspace',
       geometry_sources_sha={**src,**S},same_parent_source_manifest=CM,same_parent_report=PR,
       OEM_candidate=dict(part_id='64179.dat',quantity=1,inventory_confirmed=False,pose_UVW=[0,32,0],
              native_bounding_mm=b(T).tolist(),V28_triangle_planar_area_mm2=plate_area(T,28.),
              V36_triangle_planar_area_mm2=plate_area(T,36.),
              generated_two_explicit_V_hole_positions_mm=[[-16.,32.,8.],[16.,32.,8.]],other_V_pair_mm=[[-16.,32.,24.],[16.,32.,24.]],
              manufacturer_native_local_symmetry_reused=True,fixed_datum='V28 ideal seat plane, V36 lower reaction interface only; no fixed high/low stop or guide claimed',
              native_patches_are_not_load_pressure_or_static_custody=True),
       whole_four_common_native_parts_each_pose=len(op['names']),
       support_and_exit_grade=dict(empty_open_h13p25_at_d0_strict=open_start,all_closed_h0_at_d0_strict=zero,
          first_interval_separation_derived_linear_bound_on_d0_to5p25_mm=nearest,
          both_open_jaw_0p_sample_mesh_screen_after_5p25_mm=queries,
          first_positive_reported_sample_mm=firstpositive,last_negative_reported_sample_before_it_mm=lastnegative,
          event_may_be_between_samples=True,no_report_of_positive_clearance_at_5p25_boundary=True,
          endpoint_down_clear_but_connected_only_through_rejected_sweep=rows,
          same_rule_applies_to_ideal_reverse_empty_path=True,qualifying_drawer_roll_or_horizontal_route_checked=False),
       no_continuous_coordination_bypass_at_zero_deg=dict(d_minus_h_start=-13.25,d_minus_h_final_range=[40.8-13.25,40.8],
           q_fixed_zero_only=True,conditional_on_same_tray_orientation_and_vertical_d_and_q_zero=True,
           proof='By continuity d-h=0 at some point, so OEM rim and each true lower jaw have the identical relative pose as the strict h0/d0 collision.',
           both_relevant_jaws_translation_identity=dtype,
           moved_drum_stop_sideways_or_new_geometry_not_excluded=True),
       ideal_F_layer_rotation_with_held_up_tray_q0_sharp_56_not_real_load=cube_trial(c,T),
       next_hard_geometric_requirement='Distinct profile/clear corridors for actual lower 11478 and pressure liner near R/L and F/B centre lines, or independently verified nonvertical motion. Retain measurement of support height and actual hard-stop faces; do not choose from a bounding-box pass alone.',
       physical_acceptance=False,hardware_commands=0,old_tray_or_existing_external_holder_reused=False)
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':main()
