#!/usr/bin/env python3
"""One reduced native rotor side-root projection, retaining the old nonhead stator."""
import argparse,json,math
from pathlib import Path
import numpy as np
import geometry as G
import preload as P
import flat as F
import gross as D
X,Y,Z=np.eye(3)
def pose(m,phi=0.):
    N={i:p for i,p in enumerate(m.state_parts({'R':(0.,phi)}),1)if p.arm=='R'}
    B={i:(p,m.world(p))for i,p in N.items()if i in (115,116,117,118,119,120)or not p.head}
    assert len(B)>80
    A=G.rU(phi);assert np.linalg.det(A)>.9999
    origin=np.array([104.,0.,0.])
    V={}
    for s in (-1,1):
        for t in (-1,1):
            key=f'{s:+d}:{t:+d}'
            r=np.column_stack([Y,Z,X])
            v=np.column_stack([-X,s*Z,s*Y])
            p=np.column_stack([Z,X,Y])
            for k,n,o,T in [('rearward-ring-root-9L','40490',[128.,8*s,24*t],r),
                     ('upright-to-V40-5L','32316',[128.,24*s,32*t],v),
                     ('two-thick-beam-link-pin','2780',[128.,8*s,28*t],p)]:
                thing=(np.array(o)-origin)@A.T+origin
                rot=A@T
                V[key+':'+k]=dict(name=n+'.dat',tri=m.mesh(n+'.dat')*.4@rot.T+thing,origin=thing,rotation=rot)
    return N,B,V

def collisions(m,phase):
    N,B,V=pose(m,phase)
    H={}
    for k,n in V.items():
        for i,(p,T) in B.items():
            if i in (117,118,119,120):continue # fits are separately audited; not negative evidence
            hit=P.strict(n['tri'],T)
            if hit:
                H[f'{k}|R{i}']=dict(candidate_part=n['name'], retained_part=p.name, world_rotate_deg=phase,**hit)
    return H

def pinned_ring(m):
    N,B,V=pose(m)
    assert [N[x].name for x in (115,116,117,118,119,120)]==['18938.dat','39793.dat',*(['6558.dat']*4)]
    rings={}
    for i,s,t in ((117,-1,-1),(118,1,-1),(119,-1,1),(120,1,1)):
        p,T=B[i]
        k=f'{s:+d}:{t:+d}:rearward-ring-root-9L'
        q=V[k]
        point=p.pos*.4
        # W shaft directly through actual rotor-body pin aperture; actual new root hole matches.
        fixture=point[[0,1]];expected=np.array([96.,8.*s]);assert np.allclose(fixture,expected)
        a=np.flatnonzero((T[...,2].min(1)>-20.05)&(T[...,2].max(1)<20.05))
        ring_meets={}
        for d in (-.1,0.,.1):
            ring_meets[str(d)]=P.strict(T[a]+d*Y,B[115][1])
        # Candidate beam goes in from outer W with original already captured pin in place.
        # Exact rigid clashes with original nonhead pieces cannot be called a snap-fit feature.
        trace={}
        for d in (32.,24.,16.,12.,8.,6.,4.,2.,1.,.5,0.):
            hit={}
            for j,(p2,T2) in B.items():
                if j in (117,118,119,120):continue
                w=P.strict(q['tri']+t*d*Z,T2)
                if w:
                    hit[f'R{j}']=dict(part=p2.name,**w)
            if hit:trace[str(d)]=hit
        n=N[i].rot[:,0]; assert abs(n[2])==1 and n[0]==0 and n[1]==0
        rings[str(i)]=dict(true_pin_axis_world=n.tolist(),true_center_world_from_MPD=point.tolist(),
             translated_candidate_genuine_U96_W_hole_center=[96,8*s,24*t],true_pin_end_range_world_W_mm=[float(T[...,2].min()),float(T[...,2].max())],
             rotational_case_half_moment_arm_use_pin_midzone_mm=16.,true_sign_ideal_U_unit_along_plus_V_torque=-float(point[2]),
             actual_pin_and_new_round_hole_axis_shared_not_strength=bool(P.strict(q['tri'],T)),
             true_stock_pin_press_or_wall_samples_not_force=ring_meets,
             actual_W_approach_same_old_stator_first_possible_rejection_at_samples=trace)
    return rings

def two_positions(m):
    N,B,V=pose(m);out={}
    for h,q in [(0.,0.),(13.25,-.75)]:
        A,Gross=D.build(m,h,q)
        hit={}
        for a,t in V.items():
            for b,u in {**A,**Gross}.items():
                w=P.strict(t['tri'],u['tri'])
                if w:
                    hit[f'{a}|{b}']=w
        Fbox=F.box_true_bounds({**A,**Gross,**V})
        out[str(h)]=dict(full_native_coupler_proposed_vs_already_rejected_gross_demo_not_mechanical_assembly=hit,
                        independent_local_cube_adjacent_only_sufficient_lower_bounds=Fbox,
                        true_native_ring_axis_world=N[115].rot[:,1].tolist(),
                        hypothetical_co_rotating_transform_about_same_U_is_not_connection=True)
    original_side_areas={}
    for p,g in ((97,'-1:-1'),(98,'+1:-1'),(106,'-1:+1'),(107,'+1:+1')):
        T=m.world(N[p]);K=V[g+':rearward-ring-root-9L']['tri'];x=P.strict(T,K)
        original_side_areas[str(p)]=dict(proposed_40490_same_bore_already_occupied_32526_true_crossing=x,
                     known_old_32526_outer_W_plane_abs=float(np.abs(T[...,2]).max()),
                     original_pins_outer_reach_abs_W_mm=28.,
                     second_8mm_thick_lateral_stock_layer_has_no_pin_engagement_depth_mm=0.)
    return out,original_side_areas

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path);a=p.parse_args()
    m,H=P.load(a.base,a.stock)
    O,B,V=pose(m)
    phases={str(t):collisions(m,t)for t in (0.,-90.,90.,180.)}
    combined,old=two_positions(m)
    assert all(phases.values())
    assert any('|R115' in k for k in phases['0.0']) and any('|R34' in k for k in phases['0.0'])
    out=dict(status='HOLD: four true original rotor pin roots found; sole reduced OEM rear tie layout frozen as actual fixed-surround clearance test, never installed',
        pinned_sources=[G.BASE,P.T0],OEM_archive_shas=H,
        retain_39793_as_old_center_pushrod_guide_not_independent_torque_root=True,
        root_bores_four_real= pinned_ring(m),
        reduced_test_bridge_BOM={'40490':4,'32316':4,'2780':4}, not_recommended_new_final_machine_count=True,
        geometric_force_path=('Existing R115 18938 → R117…120 W pins → new U96 true W bores → rear attached bridge. '
                              'Ideal opposite V reactions on W±16 generate 0.032·F N·m per balanced pair, signs reverse; no force values, axial pin securement, or lower net torque proven.'),
        hard_world_fixed_stator_collision_at_zero_signed_parking_and_half_turn=phases,
        old_32526_existing_region_and_no_unused_outer_pin_length=old,
        role_closed_and_gross_open_local_overlap_diagnostics=combined,
        chosen_bridge_top_W_bore_and_fixed_primary_V_bore_meet_at_U128_V40_W32_but_are_orthogonal_and_strictly_cross=True,
        all_candidate_geometry_transforms={k:dict(part=v['name'],position_mm=v['origin'].tolist(),rot=v['rotation'].tolist())for k,v in V.items()},
        no_repository_hardware_or_other_machine_transition=True)
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
