#!/usr/bin/env python3
"""One whole true-stock U40 rear-triangle captive-end layout. No simulator/device control."""
import argparse
import itertools
import json
import math
from pathlib import Path
import numpy as np
import geometry as G
import native as N
from face_helpers import face_area

C=np.array([32.+4.*math.sqrt(3),-4.,0.])
A=np.array([32.,-8.,0.])
B=np.array([32.,0.,0.])
W=np.array([0.,0.,1.])

def stock(M,n,p,r):
    assert abs(np.linalg.det(r)-1.)<1e-9
    return n,M.mesh(n)*.4@r.T+p

def thin_matrix(q,p):
    v=(p-q)/8.
    assert abs(np.linalg.norm(v)-1.)<1e-9
    return np.column_stack([np.cross(W,v),W,v])

def place(M,f):
    beta,d,H,D=N.build(M,f,40)
    H={i:v for i,v in H.items()
       if not (isinstance(i,str) and ('root-' in i or 'pad-side-rail' in i or i.endswith('-pad-key-0'))) }
    insertions={}
    for name,h in d.items():
        J=np.array(h['arm_local_XYZ_matrix_to_world_R'])
        O=np.array(h['pivot_MM'])
        S={}
        def add(tag,n,p,r):
            S[name+'-'+tag]=stock(M,n,p,r)
        for u in (16.,24.):
            # Actual U16/24 bore centers of the original jaw remain; old V-8 standoff no longer placed.
            add(f'root-u{int(u)}','3705.dat',[u,0,0],N.AXW)
        for sign in (-1,1):
            add(f'remote-thick-rail-{sign}','32523.dat',[24,0,8*sign],N.BEAM)
            # Thin two-cross-hole root strut in its own W12..16 stack.
            add(f'descending-A-B-{sign}','41677.dat',B+14*sign*W,thin_matrix(B,A))
            # Distinct W16..24 and W24..32 round-hole layers. Same immutable OEM two-hole part.
            add(f'B-C-one-wedge-{sign}','43857.dat',(B+C)/2.+20*sign*W,thin_matrix(B,C))
            add(f'A-C-one-wedge-{sign}','43857.dat',(A+C)/2.+28*sign*W,thin_matrix(A,C))
            add(f'C-catcher-rigid-face-{sign}','32123a.dat',C+14*sign*W,np.eye(3))
            add(f'C-stock-post-{sign}','4519.dat',C+24*sign*W,N.AXW)
        # Existing U32 rear style pin is no longer long enough to engage the W24..32 A-C beam.
        # This study intentionally carries a real original-stock long W axle, which still has no
        # hard end restraint. The center front shaft is undriven; keep its true locating shape.
        add('A-rear-rubber-key-long','3707.dat',A,N.AXW)
        add('B-remote-rail-axis','3706.dat',B,N.AXW)
        p=H[name+'-pad-key-1']
        original=(p[1]-O)@J
        P=original+[0,0,.8]
        S[name+'-pad-key-1']=(p[0],P)
        for k,(n,T) in S.items():
            H[k]=(n,T@J.T+O)
        insertions[name]=S
    return beta,d,H,insertions

def end_data(own,name):
    Z=own[name+'-pad-key-1'][1]
    out={}
    for s in (-1,1):
        T=own[f'{name}-C-catcher-rigid-face-{s}'][1]
        # Signed perpendicular-W swept support surfaces are physically staggered. Test
        # a full-boundary tangent, then a small rigid penetration, no compliant strength claims.
        g=float(T[...,2].min()-Z[...,2].max() if s>0 else Z[...,2].min()-T[...,2].max())
        plane=12.*s
        stops={}
        for walk in (0.,g,g+.08,g+.4):
            Q=Z+[0,0,s*walk]
            hit=G.strict(Q,T)
            if hit:hit['pad_local_mm']=hit.pop('world_mm')
            stops[str(round(walk,8))]=dict(true_face_overlap=face_area(Q,T,plane),
                  native_shell_strict_witness=hit)
        out[str(s)]=dict(signed_distance_to_stock_half_bush_plane_mm=g,
                catcher_requires_fixed_C_post_not_just_cross_bush_magnet_or_friction=True,
                face_tests=stops,
                seat_axle_is_standard_4519_without_molded_retention=True)
    return out

def pairs(H):
    out={}
    for i,j in itertools.combinations(H,2):
        n,P=H[i];m,Q=H[j]
        lo=np.maximum(P.min((0,1)),Q.min((0,1)));hi=np.minimum(P.max((0,1)),Q.max((0,1)))
        if np.any(hi-lo<=G.EPS):continue
        z=G.strict(P,Q)
        if z:
            z['pad_local_MM']=z.pop('world_mm')
            out[str(i)+' | '+str(j)]=dict(parts=[n,m],**z)
    return out

def note_box(H):
    foot={i:('50945_nominal.dat' if n=='45590.dat' else n,T,np.zeros(3)) for i,(n,T) in H.items() if isinstance(i,str) or i>=121}
    out=G.full_box(foot,0.)
    for v in out.values():
        if v['oem']=='50945_nominal.dat':v['oem']='45590.dat'
    return out,foot

def one(M):
    be,ds,H,private=place(M,0.)
    out=dict(closed_beta_deg=math.degrees(be),pivots_and_input=ds,
        original_fixed_input_does_not_move_digital_sample_beyond_its_native_closed_stroke=True,
        design_axes_mm=dict(A=A.tolist(),B=B.tolist(),C=C.tolist()),
        true_local_triangular_hole_center_distances_mm=[float(np.linalg.norm(x-y)) for x,y in [(A,B),(B,C),(A,C)]],
        preserved_U40_pad_and_front_shaft_w_shape=True,
        geometry_by_side={})
    for s,side in [(1,'bottom'),(-1,'top')]:
        L=private[side]
        F=H[side+'-two-eye-pad'][1]
        hard={i:T for i,(n,T) in H.items() if i in L and n!='45590.dat'}
        joint_pairs=pairs(L)
        nonmates={i:z for i,z in joint_pairs.items() if 'descending-A-B' in i and 'C-catcher-rigid-face' in i}
        assert len(nonmates)==2
        out['geometry_by_side'][side]=dict(
            declared_nonmate_41677_wall_vs_32123a_catcher_strict_crossings=nonmates,
            close_pressure_only_geometry=N.gap(F,s),
            min_hard_target_face_clips={i:q for i,T in hard.items() if (q:=N.gap(T,s))},
            forward_local_U_max_each_part_mm={i:float(T[...,0].max()) for i,(n,T) in L.items()},
            raw_nominal_mesh_crossings_including_intended_bore_pairs=joint_pairs,
            front_key_bounds_local_W_mm=[float(L[side+'-pad-key-1'][1][...,2].min()),float(L[side+'-pad-key-1'][1][...,2].max())],
            front_capture_end_stops_are_independent_plane_tests_not_mounted_lock=end_data(L,side),
            rear_rubber_key_long_axle_ends_have_no_opposing_OEM_fixed_pocket=True)
    bound,P=note_box(H)
    out['continuous_conservative_full_box_only_screen_closed_no_tolerance_pass']=bound
    rails_only={i:n for i,n in P.items() if isinstance(i,str) and 'remote-thick-rail' in i}
    out['moving_the_rear_thick_rails_only_preserves_positive_neighbor_geometry']=G.full_box(rails_only,0.)
    out['limiting_stagger_axial_outside_bound_if_UV_is_preserved']={}
    _,dW,th,_=G.TOL
    a=math.radians(th)
    for i,(n,T,x) in P.items():
        if isinstance(i,str) and ('one-wedge' in i or 'descending' in i):
            Y=np.abs(T[...,1]).max()
            minimum=(G.H+dW+Y*math.sin(a))/math.cos(a)
            W0=np.abs(T[...,2]).min()
            out['limiting_stagger_axial_outside_bound_if_UV_is_preserved'][i]=dict(
              current_nearest_absolute_W=float(W0),
              sufficient_nearest_absolute_W_to_clear_entire_cube_along_W_mm=float(minimum),
              extra_W_distance_for_that_sufficient_screen_mm=float(minimum-W0),
              effective_outward_shift_does_not_supply_bearings_or_captured_end_proof=True)
    examples={}
    v,w,phi,_=G.TOL
    for s in (-1,1):
        L={}
        for j,(dv,dw,a) in enumerate([(0.,0.,0.)]+list(itertools.product((-v,v),(-w,w),(-phi,phi)))):
            z=G.occ(G.projCandidates(P,0.,dv,dw,a,s),s,0.)
            if j==0:L['zero_error_zero_angle']=z
            elif z:
                L['signed_tolerance_box_hard_zero_angle']=dict(dV_dW_roll=[dv,dw,a],native=z)
                break
        examples[str(s)]=L
    out['exact_native_neighbor_start_failures']=examples
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--base',type=Path,required=True);ap.add_argument('--stock',type=Path,required=True)
    p=ap.parse_args()
    M,h=N.load(p.base,p.stock)
    assert len(M.mesh('43857.dat'))>0 and len(M.mesh('32123a.dat'))>0
    q=one(M)
    q.update(base=G.BASE,stock=N.S,asset_checksums=h,
          status='HOLD: one true stock guard comparison, fail before loaded motion',
          no_gear_motor_software_device_git_changes=True, no_new_39790=True,
          real_antipull_strength_or_surface_compression_not_measured=True,
          actual_forward_endpoint_no_recut_axles=True)
    print(json.dumps(q,indent=2,sort_keys=True))
if __name__=='__main__':main()
