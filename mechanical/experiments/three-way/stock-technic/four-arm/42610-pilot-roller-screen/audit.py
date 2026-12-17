#!/usr/bin/env python3
"""One real OEM 42610 bare rolling follower against original wheel-end journals, before assembly."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import geometry as g

SOURCE = 'Mechanical native original, +U = X toward R,+V = Y down,+W = Z'
WELLS = dict(lower=(122,137,138,139,142,143,144,145,156,160),
             upper=(130,146,147,148,151,152,153,154,156,162))

def vec(p):
    return p.pos*.4

def rotz(a):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def state(M,s):
    P={i:p for i,p in enumerate(M.state_parts({'R':(s,0.)}),1) if p.arm=='R' and p.head}
    assert len(P)==73
    return P

def positive_band_radius(T,z):
    # Max radius of convex clipped triangles occurs at a clipped vertex.
    points=[q for F in T for q in g.clip(list(F),2,z,1)]
    return float(np.linalg.norm(np.asarray(points)[:,:2],axis=1).max())

def ray_mesh(o,d,T):
    p=T[:,0];e=T[:,1]-p;b=T[:,2]-p
    a=np.cross(d,b);det=np.einsum('ij,ij->i',e,a)
    t=o-p; f=np.cross(t,e); den=np.where(abs(det)>1e-10,det,1.)
    u=np.einsum('ij,ij->i',t,a)/den; v=f@d/den
    w=np.einsum('ij,ij->i',b,f)/den
    z=(abs(det)>1e-10)&(u>=-1e-8)&(u<=1+1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(w>=0.)
    return np.unique(np.round(w[z],8)).tolist()

def radial_trace(T,z,a=.11):
    d=np.array([math.cos(a),math.sin(a),0.])
    return [round(k-20,8) for k in ray_mesh(np.array([0.,0.,z])-20*d,d,T) if k>20.0000001]

def footprint(A):
    return [np.round(A.min((0,1)),9).tolist(),np.round(A.max((0,1)),9).tolist()]

def world(A,x,R):
    return A@R.T+x

def all_geometry(M,p,side):
    pivot,cplus,cminus,aroot,broot,axle,rim,tire,input_,out_link=WELLS[side]
    assert [p[i].name for i in (pivot,cplus,cminus,aroot,broot,axle,rim,tire,input_,out_link)]==[
        '3707.dat','32449.dat','32449.dat','4519.dat','32054.dat','32062.dat','42610.dat','50945_nominal.dat','3705.dat','3673.dat']
    W=vec(p[rim]); R=p[rim].rot
    A=M.mesh('42610.dat')*.4; T=M.mesh('50945_nominal.dat')*.4
    src_hash=hashlib.sha256('\n'.join(M.files['42610.dat']).encode()).hexdigest()
    # Negative local X of each real rim is the direction of both existing roots; ignore their W
    # because both native physical shafts are on W-parallel lines, not arbitrary new points.
    pilot_r=max(positive_band_radius(A,3.25),positive_band_radius(A*np.array([1.,1.,-1.]),3.25))
    flange_r=float(np.linalg.norm(A[...,:2],axis=2).max())
    assert 3.6000<=pilot_r<3.6001 and 5.6<=flange_r<5.6002
    targets=[]
    for i,e in [(broot,16.),(aroot,24.)]:
        q=(vec(p[i])-W)@R
        assert np.allclose(q[:2],[-e,0.],atol=1e-8)
        targets.append(dict(id=i,part=p[i].name, world_center_mm=vec(p[i]).tolist(),
          centre_relative_target_rim_local_mm=q.tolist(),radial_distance_to_axis_mm=e,
          minimum_gap_if_candidate_uses_outer_D11p2_flange_at_pilot_mm=e-pilot_r-flange_r,
          minimum_gap_if_candidate_and_target_both_use_D7p2_pilot_mm=e-2*pilot_r))
    cheek=p[cplus]
    true_local=cheek.pos+10.*cheek.rot[:,2]
    near=(true_local*.4-W)@R
    assert abs(near[0]+8)<1e-9 and abs(near[1])<1e-9
    diagnostics=[]
    for wsign in [-1.,1.]:
        # Actual W-positive cheek is +W; the source rim's local W is world –W.
        host=cplus if R[2,2]*wsign>0 else cminus
        Fw=M.world(p[host])
        for D,phase in [(8.,0.),(7.2,0.),(7.1,13.)]:
            centre=np.array([-D,0.,7.25*wsign])
            B=A@rotz(phase).T+centre
            Bw=world(B,W,R)
            hit=g.strict(B,A)
            ti=g.strict(B,T)
            hw=g.strict(Bw,Fw)
            if D==8.:
                assert hit is None and ti is None and hw is not None
            if D==7.2:
                assert hit is None and ti is None
                assert hw is not None
            if D==7.1:
                assert hit is not None and ti is None
            diagnostics.append(dict(rim_local_D_mm=D,bare_roller_phase_deg=phase,
                 pilot_wsign=wsign,inboard_roller_axial_tip_mm=3.25*wsign,
                 shared_pilot_axial_length_mm=.75,actual_roller_mesh_bounds_world_mm=footprint(Bw),
                 physical_roller_axis_candidate_world_mm=(centre@R.T+W).tolist(),
                 rim_local_positive_nominal_pilot_separation_lower_bound_mm=D-2.*pilot_r,
                 local_rim_strict_surface_crossing=None if hit is None else {**hit, 'rim_local_mm':hit['world_mm']}, nominal_tyre_strict_surface_crossing=ti,
                 unmodified_real_32449_cheek_id=host,old_real_cheek_strict_surface_crossing=hw,
                 this_station_is_an_original_round_hole=D==8.))
    for record in diagnostics:
        if record['local_rim_strict_surface_crossing'] is not None: record['local_rim_strict_surface_crossing'].pop('world_mm')
    return dict(source_42610_parsed_native_sha256=src_hash,held_original_rim_id=rim,tire_id=tire, held_axle_center_world_mm=W.tolist(),
      maximum_true_pilot_r_between_abs_W_3p25_and_4_mm=pilot_r, maximum_true_flange_r_any_W_mm=flange_r,
      stock_outboard_mount_start_abs_W_ge_8_to_clear_old_cheek_axially_leaves_gap_from_pilot_mm=4.,
      true_W_through_roller_bore_positive_radius_meridian_at_W0_mm=radial_trace(A,0.)[0],
      true_plus_W_end_annulus_cross_sections_mm={str(w):radial_trace(A,w) for w in (3.25,3.4,3.6,3.9)},
      true_minus_W_end_annulus_cross_sections_mm={str(w):radial_trace(A,w) for w in (-3.25,-3.4,-3.6,-3.9)},
      original_roots=targets,near_true_32449_round_hole_rim_local_mm=near.tolist(), stations=diagnostics,
      opposite_W_same_radial_orientation_do_not_produce_opposed_datum_normals=True)

def contact_data(M,P,side):
    pivot,_,_,_,_,_,r,t,A,B=WELLS[side]
    S=1. if side=='lower' else -1.
    O,X,Y=vec(P[pivot]),vec(P[A]),vec(P[B])
    I=Y-X; I/=np.linalg.norm(I)
    tyre=M.world(P[t])
    K=tyre.reshape(-1,3)[np.argmin(S*tyre[...,1])].copy()
    bore=vec(P[r])
    radius_data=dict(rocker_pivot_lateral_W_axis_world_mm=O.tolist(),
      output_jaw_link_axis_id=B, output_jaw_link_axis_world_mm=Y.tolist(),
      common_rod_to_jaw_pin_world_mm=X.tolist(),
      original_rod_jaw_link_force_line_moment_arm_about_W_mm=abs(float(np.cross(Y-O,I)[2])),
      centre_to_pivot_mm=float(np.linalg.norm((bore-O)[:2])),
      closest_visible_nominal_crown_world_mm=K.tolist(),
      crown_gap_against_ideal_56_plane_mm=float(S*K[1]-28.),
      signed_normal_plus_V_crown_load_moment_arm_mm=float(K[0]-O[0]),
      signed_normal_plus_V_lever_is_not_loaded_reaction_measurement=True)
    return radius_data

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,required=True)
    a=p.parse_args()
    M=g.load(a.base)
    P=state(M,0.)
    wheel={s:all_geometry(M,P,s) for s in WELLS}
    throws=[]
    for f in (0.,.5,1.):
        p=state(M,f*M.m.OPEN_S)
        throws.append(dict(calculated_fraction_of_original_digital_stroke=f,
           nominal_jaw_carrier_beta_deg=math.degrees(M.m.jaw_beta(M.m.OPEN_S*f)),
           original_central_push_rod_end_axis_R156_world_mm=vec(p[156]).tolist(),
           sides={s:contact_data(M,p,s) for s in WELLS}))
    assert all(t['sides']['lower']['original_rod_jaw_link_force_line_moment_arm_about_W_mm']>13. for t in throws)
    assert sum(p.name=='39790.dat' for p in M.retained_base())==4
    O=dict(status='HOLD BEFORE MOUNT: no true rolling replacement support or two-direction form closure in tested one-stock 42610 follower',
         frozen_original=g.BASE,semantic_axes=SOURCE,candidate_part_once='42610.dat bare, as separate freely spinning follower geometry, not installed',
         actual_wheel_two_OEM_pilot_walls_are_0p8_mm_each=True,closed_eq_no_wheel_pose_changed=True,
         fixed_stock_motor_and_original_rocker_remain_unchanged=True)
    O.update(source_geometry=wheel, separate_unbuilt_alternative_pressure_shoe_keep_original_actuation_linkage=throws,
         next_step_gain='Use the already bounded target-layer contact domain to design compression face with rear rigid supports, not hub bearings or a moved tire; no chosen OEM shoe, torque, load, or assembly assumed.',
         signed_input_spanning_force_requires_opposed_radial_directions_or_new_fixed_guide_and_positive_W_stops=True,
         no_neighbor_motion_run_after_original_hole_and_capture_failure=True,no_new_oem_39790=True)
    print(json.dumps(O,indent=2,sort_keys=True))

if __name__=='__main__':
    main()
