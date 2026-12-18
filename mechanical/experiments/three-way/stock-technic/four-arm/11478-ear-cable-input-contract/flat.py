#!/usr/bin/env python3
"""True OEM no-wheel planar finger coupon, and isolated 56 mm capture/retreat gates."""
import argparse, hashlib, itertools, json, math
from pathlib import Path
import numpy as np
import geometry as G

X,Y,Z=np.eye(3)
ROOT=104.*X
H=28.
SEAM=H/3.
RHO=math.sqrt(2)*H
OPEN=8.
AXIAL=10.
BIG_OPEN=12.5
DV,DW,ROLL,PITCH=.12,1.25,2.,.21
NAMES=('11478.dat','32523.dat','32054.dat')

def rz(degrees):
    c,s=np.cos(np.deg2rad(degrees)),np.sin(np.deg2rad(degrees))
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def build(M,open_mm=0.,axial_mm=0.,phi=0.):
    P={}
    for s in (-1,1):
        # Local +z is U for every beam; +y is outward V. All rotations have det +1.
        orient=np.column_stack([-s*Z,s*Y,X])
        # Pin local +x points away from contact. No W-axis near the cube.
        pin=np.column_stack([s*Y,-s*X,Z])
        for id,name,u,v,F in (
            ('contact','11478.dat',40.,30.,orient),
            ('back-liner','11478.dat',48.,34.,orient),
            ('root','32523.dat',48.,40.,orient),
            ('pin40','32054.dat',40.,32.,pin),
            ('pin48','32054.dat',48.,32.,pin)):
            assert np.linalg.det(F)==1.
            R=G.rU(phi)
            o=(u+axial_mm)*X+s*(v+open_mm)*Y
            T=(M.mesh(name)*.4@F.T+o)@R.T
            P[f'{s:+d}:{id}']=dict(name=name,tri=T,rotation=R@F,origin=R@o)
    return P

def tri_range(T):
    return [T.min((0,1)).tolist(),T.max((0,1)).tolist()]

def projection_area(T,side,max_x=H):
    area=weighted=0.
    n=0
    for t in T[np.all(np.abs(side*T[...,1]-H)<1.e-8,axis=1)]:
        p=list(t)
        for k,a,b in ((0,SEAM,max_x),(2,-SEAM,SEAM)):
            p=G.clip(G.clip(p,k,a,1),k,b,-1)
            if not p:break
        for i in range(1,len(p)-1):
            a,b,c=p[0],p[i],p[i+1]
            v=np.cross(b-a,c-a)
            A=np.linalg.norm(v)/2.
            if A<1.e-12:continue
            area+=A;weighted+=A*(a+b+c)/3.;n+=1
    return {'summed_native_flat_triangle_patch_mm2':area,
            'patch_area_centroid_mm':(weighted/area).tolist() if area else None,
            'disjoint_coplanar_triangle_clips':n}

def rectangle_touch_gap(T,s):
    best=None
    for i,t in enumerate(T):
        p=list(t)
        for k,a,b in ((0,SEAM,H),(2,-SEAM,SEAM)):
            p=G.clip(G.clip(p,k,a,1),k,b,-1)
            if not p:break
        if p:
            v=min(p,key=lambda a:s*a[1]);g=float(s*v[1]-H)
            if not best or g<best[0]:best=(g,i,v.tolist())
    return dict(signed_plane_gap_mm=best[0],true_triangle_ix=best[1],world_xyz_mm=best[2])

def errors(T,case):
    dv,dw,a,b=case
    return (T-ROOT)@rz(b).T@G.rU(a).T+ROOT+dv*Y+dw*Z

def box_true_bounds(P):
    # Interval proof for pitch about ROOT followed by U-roll, then world translation;
    # exact evaluated certified square disk may be overly generous, never optimistic.
    cB,sB=1.-math.cos(math.radians(PITCH)),math.sin(math.radians(PITCH))
    cA,sA=1.-math.cos(math.radians(ROLL)),math.sin(math.radians(ROLL))
    out={}
    for j,v in P.items():
        T=v['tri'];x,y,z=T.transpose(2,0,1)
        by0=abs(x-104.)*sB+abs(y)*cB
        bx=abs(x-104.)*cB+abs(y)*sB
        by=by0+(abs(y)+by0)*cA+abs(z)*sA+DV
        bz=(abs(y)+by0)*sA+abs(z)*cA+DW
        def keep(k,array):
            i=int(np.argmin(array));d=float(array[i])
            if k not in out or d<out[k]['sufficient_lower_mm']:
                out[k]=dict(sufficient_lower_mm=d,instance=j,triangle_index=i)
        r_adj=np.hypot(np.maximum(0.,np.maximum((x-bx).min(1),(-x-bx).min(1))),
                       np.maximum(0.,np.maximum((y-by).min(1),(-y-by).min(1))))
        r_own=np.hypot(np.maximum(0.,np.maximum((y-by).min(1),(-y-by).min(1))),
                       np.maximum(0.,np.maximum((z-bz).min(1),(-z-bz).min(1))))
        for s in (-1,1):
            keep(f'adjacent_W{s:+d}',np.maximum(SEAM-(s*z+bz).max(1),r_adj-RHO))
        keep('own_empty_return_clear_for_arbitrary_signed_phi',np.maximum((x-bx).min(1)-H,r_own-RHO))
    return out

def touch_witness(P,roll):
    for id,p in P.items():
        T=p['tri']@G.rU(roll).T
        b=G.recthit(T,np.array([SEAM,-H,-H]),np.array([H,H,H]))
        if b:return dict(part=p['name'],instance=id,interior_depth_lower_mm=b[0],tri=b[1],point=b[2])
    return None

def joint_audit(P):
    # Straight paths end flush at same thick-beam back wall; profile over named shoulders
    # separates elastic snap-features from ideal rigid assembly. No material compliance inferred.
    out={}
    for s in (-1,1):
        for u in (40,48):
            pin=P[f'{s:+d}:pin{u}']['tri']
            row=dict(axis='V',hole_u_w_mm=[u,0],part_grip_intervals_absV_mm=[[28,32],[32,36],[36,44]],
                     true_pin_full_extent_absV_mm=[float((s*pin[...,1]).min()),float((s*pin[...,1]).max())],
                     two_transverse_reaction_stations_on_each_end_yield_nominal_force_pair_only=True,
                     stock_snap_lip_alignment_and_extraction_not_released=True,
                     overlap_witnesses_not_nominal_force={},strict_mesh_at_final_seat={},
                     initial_axial_feed_is_from_cube_side_only_with_cube_absent=True,
                     pullout_deforms_elastic_lips_not_rigid_capture=True)
            for k in ('contact','back-liner','root'):
                p=P[f'{s:+d}:{k}']['tri']
                r=G.strict(pin,p)
                row['strict_mesh_at_final_seat'][k]=r
                if r:
                    pt=np.array(r['world_mm'])
                    row['overlap_witnesses_not_nominal_force'][k]=dict(
                      near_wall_absV=float(s*pt[1]),
                      radial_distance_mm=float(np.linalg.norm(pt[[0,2]]-[u,0.])),
                      paired_triangle_surface_crossing_not_elastic_prediction=True)
            out[f'{s:+d}:{u}']=row
    return out

def reach(P):
    # Map the ideal isolated local jaw and turn direction. Proper rotations only.
    TOP='U'; BOTTOM='D'; Fname='F'; Bname='B'
    rows=[
       ('R', X,Y,True,None),('L',-X,Y,True,None),
       (Fname,Z,Y,True,None),(Bname,-Z,Y,True,None),
       (TOP,-Y,-X,False,'Whole cube +90 deg about fixed W maps its former top outward normal -V to +U (R motor).'),
       (BOTTOM,Y,X,False,'Whole cube +90 deg about fixed W maps its former bottom outward normal +V to -U (L motor).')
    ]
    out={}
    for face,n,b,has,path in rows:
        c=np.cross(n,b); A=np.column_stack([n,b,c]);assert np.linalg.det(A)==1
        r={}
        for side in (-1,1):
            q=projection_area(P[f'{side:+d}:contact']['tri'],side)
            pt=A@q['patch_area_centroid_mm']
            d=side*c
            r[str(side)]=dict(world_patch_centroid_mm=pt.tolist(),positive_axis_tangential_friction_world_direction=d.tolist(),
                  negative_axis_tangential_friction_world_direction=(-d).tolist(),
                  inward_normal_world_direction=(-side*b).tolist(),
                  positive_axis_torque_per_newton_at_ideal_plane_mm=float(n@np.cross(pt,d)),
                  ideal_tangent_force_mount_reaction_ratio_u40_then_u48=[
                    -(48.-q['patch_area_centroid_mm'][0])/8.,
                    (40.-q['patch_area_centroid_mm'][0])/8.],
                  force_ratio_scope='static two-pin transverse load, not stiffness, fit or load test')
        out[face]=dict(outward_ideal_layer_axis_world=n.tolist(),opposed_jaw_coordinate_normal_b_world=b.tolist(),
                       tangent_axis_c_world=c.tolist(),four_arm_direct_motor_port=has,
                       direct_port_mechanics_unproven=True,top_bottom_whole_turn_route_is_not_handoff_proof=path,
                       supports=r,abstract_park_along_outward_mm=(10.*n).tolist(),abstract_open_each_jaw_along_b_mm=8.)
    return out

def mpd(M,case):
    poses={'close':(0.,0.,0.),'open8':(8.,0.,0.),'open8-roll45-REJECT':(8.,0.,45.),
           'open8-axial10-park':(8.,10.,0.),'open12p5-park':(12.5,0.,0.)}
    result=[]
    for title,value in poses.items():
        if case!='all' and title!=case:continue
        result += [f'0 FILE OEM-11478-{title}.ldr',
          '0 OEM jaw geometry only, 56mm closed ideal cube, no links/motors/frame',
          '0 LDraw Y down, one LDraw unit 0.4mm',
          '0 Without frame: displacement is a geometric parameter, not physical travel.',
          '0 !COLOUR Ideal_Cube_Visual CODE 10000 VALUE #A7C5DC EDGE #526977 ALPHA 72',
          '0 // Translucent ideal sharp-edged cube is a schematic, not an OEM BOM item.']
        for axis in range(3):
            k,l=[q for q in range(3)if q!=axis]
            for d in (-1,1):
                p=np.eye(3)[axis]*d*70.
                A=[p+i*70*np.eye(3)[k]+j*70*np.eye(3)[l]for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
                result+=['4 10000 '+' '.join(f'{x:.9g}'for x in np.ravel(A))]
                for g,h in ((k,l),(l,k)):
                    for e in (-70./3.,70./3.):
                        a=p+e*np.eye(3)[g]-70*np.eye(3)[h];b=p+e*np.eye(3)[g]+70*np.eye(3)[h]
                        result+=['2 24 '+' '.join(f'{x:.9g}'for x in [*a,*b])]
        for i,p in build(M,*value).items():
            o=p['origin']/.4; a=p['rotation'].ravel()
            result += [f'0 // {i}',f"1 {25 if i.endswith(':contact') else 8 if i.endswith(':back-liner') else 1 if ':pin' in i else 7} "+' '.join(f'{x:.9g}' for x in [*o,*a])+' '+p['name']]
        result += ['0 NOFILE']
    return '\n'.join(result)+'\n'

def old_side_by_side(M,new):
    # Same R parked, same physical W-facing layer, signed W/roll, same q=0, and same +10 deg.
    # Not a comparison of complete proposed vs old machines: new coupon has no root/actuator.
    old={}
    for i,p in enumerate(M.state_parts({'R':(0.,0.)}),1):
        if p.arm=='R' and p.head and p.name!='50945_nominal.dat':
            old[i]=dict(name=p.name,tri=M.world(p))
    assert len(old)==71
    def pos(case,parts):
        return {i:(x['name'],errors(x['tri'],case),np.zeros(3))for i,x in parts.items()}
    out={}
    for s in (-1,1):
        c=(DV,s*DW,s*ROLL,-PITCH)
        w=G.occ(G.projCandidates(pos(c,old),0.,0.,0.,0.,s),s,10.)
        z=G.occ(G.projCandidates(pos(c,new),0.,0.,0.,0.,s),s,10.)
        assert w and w['part']=='32449.dat' and not z
        out[str(s)]=dict(world_dV_dW_rollU_pitchW=c,adjacent_turn_about_W_deg=10.,
                        original_R_head_hard_witness=w,new_isolated_hard_jaw_witness=z)
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',required=True,type=Path)
    p.add_argument('--mpd',choices=['all','close','open8','open8-roll45-REJECT','open8-axial10-park','open12p5-park'])
    a=p.parse_args();M=G.load(a.base)
    if a.mpd:
        print(mpd(M,a.mpd),end='');return
    assert len(build(M))==10
    P=build(M)
    p8=build(M,OPEN)
    p10=build(M,OPEN,AXIAL)
    p12=build(M,BIG_OPEN)
    R={i:dict(part=v['name'],origin=v['origin'].tolist(),orientation=v['rotation'].tolist(),
                    xyz_mm_extents=tri_range(v['tri']))for i,v in P.items()}
    CONTACT={str(s):{'nominal':projection_area(P[f'{s:+d}:contact']['tri'],s),
             'ignore_last_1mm_near_outer_cube_edge':projection_area(P[f'{s:+d}:contact']['tri'],s,27.),
             'ignore_last_2mm_near_outer_cube_edge':projection_area(P[f'{s:+d}:contact']['tri'],s,26.)}
             for s in (-1,1)}
    assert all(row['nominal']['summed_native_flat_triangle_patch_mm2']>30. for row in CONTACT.values())
    gates={}
    for title,geo in (('closed_nominal_meshes',P),('opened8',p8),('opened8_then_axial10',p10),('open_only12p5',p12)):
        g=box_true_bounds(geo);gates[title]=g
        assert min(g['adjacent_W-1']['sufficient_lower_mm'],g['adjacent_W+1']['sufficient_lower_mm'])>0.
    for t in ('opened8_then_axial10','open_only12p5'):
        assert gates[t]['own_empty_return_clear_for_arbitrary_signed_phi']['sufficient_lower_mm']>0.
    q8={str(theta):touch_witness(p8,theta)for theta in (-45.,45.)}
    assert all(q8.values())
    static={}
    for s in (-1,1):
        raw=P[f'{s:+d}:contact']['tri']
        static[str(s)]={','.join(map(str,case)):rectangle_touch_gap(errors(raw,case),s)
            for case in [(0.,0.,0.,0.),(DV,0.,0.,-PITCH),(-DV,0.,0.,PITCH),
                         *itertools.product((-DV,DV),(-DW,DW),(-ROLL,ROLL),(-PITCH,PITCH))]}
    assert all(abs(x['0.0,0.0,0.0,0.0']['signed_plane_gap_mm'])<1e-8 for x in static.values())
    report=dict(status='HOLD: local OEM slot/clearance and transfer direction only; no force, actuation, frame, custody or surface acceptance',
              frozen_native_sha=G.BASE, units='mm and degrees, RH U=R,V=down,W=F',
              no_added_39790_or_reserved_parts_no_motors_no_repository_write_in_experiment=True,
              id_content_fingerprint={n:hashlib.sha256('\n'.join(M.files[n]).encode()).hexdigest()for n in NAMES},
              local_model_BOM={'11478':4,'32523':2,'32054':4},
              exact_closed_transforms=R, candidate_part_mounts=joint_audit(P),
              shape_contact=dict(ideal_zero_penetration_not_clamping_load=True, flat_contact_by_side=CONTACT,
                 reported_edge_bands_are_hypotheses_not_rounding_dimensions=True,
                 rigid_closed_touch_gap_under_fixed_signed_perturbations=static,
                 negative_gap_means_ideal_hard_overlap_not_permissible_compression=True),
              nominal_open_only8_empty_roll45_has_strict_target_layer_intersection=q8,
              same_pose_same_signed_input_original_R_vs_new_true_coupon=old_side_by_side(M,P),
              parked_and_adjacent_true_interval_with_uncertainties_mm_deg={
                 'box_plusminus_world_V_W_rollU_pitchW':[DV,DW,ROLL,PITCH],
                 'gates':gates,
                 'applies_only_to_new_OEM_coupon_and_ideal_solid_sharp_cube_hoop_envelope_no_other_arms_or_tray':True,
                 'uncertainties_are_only_historical_model_inputs_not_measured':True,
                 'nominal_opens_are_directions_not_existing_degrees_of_freedom':True},
              six_face_torque_direction_comparison=reach(P),
              force_limits={'ideal_contact_lever_then_tangent_not_a_mechanical_grasp':True,
               'tangential_component_upper_bound_Nm':'abs(tau_friction) <= 0.028*(mu_minus*N_minus + mu_plus*N_plus) if both independent loads maintained.',
               'balanced_two_pad_couple_upper_bound_Nm':'abs(tau_friction) <= 0.056*min(mu_minus*N_minus,mu_plus*N_plus) if no other tangential reactions may be used; no claim for unknown pressure distribution or friction.',
               'axial_normal_not_equivalent_to_driving_torque':True,
               'need_measured_layer torque, each jaw normal, friction in two load directions and surface durability':'Friction coefficient unknown; hard ABS cannot be approved from CAD; marked finishing and sticker damage separate from slip.',
               'new_linkage_and_root_anchorage_not_proposed':True})
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':
    main()
