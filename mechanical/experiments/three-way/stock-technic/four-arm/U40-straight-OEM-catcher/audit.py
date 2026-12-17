#!/usr/bin/env python3
"""One OEM straight W-end cap, real 6536/43857 axes and conservative static gates."""
import argparse
import itertools
import json
import math
from pathlib import Path
import numpy as np
import native as N
import geometry as G
from face_helpers import face_area

X,Y,Z=np.eye(3)
# 6536 native X cross hole at origin; native Z round hole at y+8.
TO_V=np.column_stack([Z,X,Y])
# Independent 43857 axis native Y -> V, row of round holes native Z -> U.
COVER=np.column_stack([-Z,Y,X])
# 2780 true molded pin along native X; rotate that physical axis into local V. No intended penetration exemption on other solids.
PIN_V=np.column_stack([Y,-X,Z])

def place(M,s):
    a,d,H,_=N.build(M,s,40)
    H={i:r for i,r in H.items() if not(isinstance(i,str) and ('root-' in i or 'pad-side-rail' in i))}
    h={}
    for k,r in d.items():
        R=np.array(r['arm_local_XYZ_matrix_to_world_R']);O=np.array(r['pivot_MM'])
        L={}
        def add(tag,n,o,Q):
            L[k+'-'+tag]=N.mk(M,n,o,Q)
        for support in (16.,24.,32.):
            add(f'root-through-axle-{int(support)}','3706.dat' if support>=24. else '3705.dat',[support,0.,0.],N.AXW)
        for sg in (-1,1):
            add(f'V0-short-thick-rail-{sg}','32523.dat',[24.,0.,8.*sg],N.BEAM)
            for x in (24.,32.):
                add(f'6536-rear-bracket-{int(x)}-{sg}','6536.dat',[x,0.,16.*sg],TO_V)
                add(f'V-insert-bolting-pin-{int(x+8)}-{sg}','2780.dat',[x+8.,-4.,16.*sg],PIN_V)
            add(f'straight-short-cover-{sg}','43857.dat',[36.,-8.,16.*sg],COVER)
        for index in (0,1):
            i=k+'-pad-key-'+str(index)
            n,T=H[i]
            # Keep the closed pad exact. Opposed stock heads choose equal near-side nominal seats
            # near the corresponding mirrored covers; actual contact established by real mesh clipping.
            L[i]=(n,(T-O)@R+(-.4 if index==0 else .4)*Z)
        for i,(n,T) in L.items():
            H[i]=(n,T@R.T+O)
        h[k]=L
    return a,d,H,h

def trial(T,P,sg,w):
    A=T+sg*w*Z
    b=G.strict(A,P)
    if b:b['pad_local_mm']=b.pop('world_mm')
    return dict(
          absolute_travel_mm=w,strict_native_surface_crossing=b,
          exact_covered_end_plane_overlap=face_area(A,P,sg*12.4))

def cap_test(k,L):
    data={}
    for index in (0,1):
        T=L[f'{k}-pad-key-{index}'][1]
        data[str(index)]=dict(axis_local_U_mm=32. if index==0 else 40.,
               stock_mesh_whole_axle_local_W_interval_mm=[float(T[...,2].min()),float(T[...,2].max())],
               no_rigid_bearing_at_pad_crosshole_from_caps_alone=True)
        for sg in (-1,1):
            o=L[f'{k}-straight-short-cover-{sg}'][1]
            g=float(o[...,2].min()-T[...,2].max() if sg>0 else T[...,2].min()-o[...,2].max())
            q=[trial(T,o,sg,t) for t in np.unique(np.round([0.,g,g+.08,g+.25],9))]
            data[str(index)][str(sg)]=dict(raw_W_envelope_gap_mm=g,
                  geometric_abutment_not_captured_if_cover_not_installed=True, real_stop_face_trials=q)
    return data

def ray_box(P,lo,hi):
    return bool(np.all(np.minimum(P.max((0,1)),hi)-np.maximum(P.min((0,1)),lo)>G.EPS))

def scene_pairs(k,L):
    out={}
    for p,n in L.items():
        if not 'straight-short-cover' in p:continue
        for q,o in L.items():
            if p==q or not ('6536' in q or 'pad-key' in q or 'remote-thick-rail' in q):continue
            if not ray_box(o[1],n[1].min((0,1)),n[1].max((0,1))):continue
            z=G.strict(n[1],o[1])
            if z:
                z['pad_local_mm']=z.pop('world_mm')
                out[p+' | '+q]=z
    return out

def tube_geometry(M):
    a,d,H,L=place(M,0.)
    result=dict(closed_angle_deg=math.degrees(a),input_domain='original 12.923071 mm preserved',
       carried_B_root_interfaces_local_mm={'actual_W_root_centres_U_V_available':[[24,0],[32,0]],
        'post_6536_V_connector_centres_U_W':[[32,-16],[40,-16],[32,16],[40,16]],
        'actual_side_cover_round_hole_pitch_mm':8.,
        'cover_pins_enter_from_negative_local_V_then_towards_plus_V':[0,1,0],
        'rail_geometry_at_V0_unchanged_from_parent_positive_piece':True},side={})
    for sg,k in ((1,'bottom'),(-1,'top')):
        T=L[k]
        O=d[k]['pivot_MM']
        q=N.gap(H[k+'-two-eye-pad'][1],sg)
        # True connected cover mesh may stay out of nominal body-body intersections and still
        # trespass adjacent layers with zero commanded angle.
        data=dict(pivot_world_mm=O,
             chosen_45590_target_plane_geometry=q,
             keeper_per_real_solid_local_U_max_mm={i:float(GG[...,0].max()) for i,(n,GG)in T.items()},
             full_keeper_W_extent_mm=[min(float(GG[...,2].min()) for i,(n,GG)in T.items()),
                                       max(float(GG[...,2].max()) for i,(n,GG)in T.items())],
             exact_43857_caps_vs_unrelated_local_shaft_or_bodies=scene_pairs(k,T),
             separate_axial_ends_by_true_45590_key_index=cap_test(k,L[k]),
             actual_fastener_joint_OEM_2780_snap_retention_load_or_key_Wradial_support_not_measured=True)
        b=T[k+'-6536-rear-bracket-32-1'][1]
        c=T[k+'-straight-short-cover-1'][1]
        # Outboard-V moves do not shift pin axes (V-parallel), but can consume the actual
        # shared boundary. This is a readback of the same two solids, not an invented spacer.
        data['same_cover_plus_V_clearance_sensitivity_not_a_repositioned_assembly']={}
        for delta in (0.,.4,.8,1.6):
            xx=G.strict(c+delta*Y,b)
            if xx:xx['pad_local_mm']=xx.pop('world_mm')
            data['same_cover_plus_V_clearance_sensitivity_not_a_repositioned_assembly'][str(delta)]=xx
        result['side'][k]=data
    P={i:('50945_nominal.dat' if n=='45590.dat' else n,T,np.zeros(3)) for i,(n,T) in H.items() if isinstance(i,str) or i>=121}
    result['real_OEM_43857_normative_heading']={n:M.files[n][0] for n in ('6536.dat','43857.dat','2780.dat','24316.dat')}
    result['closed_exact_true_adjacent_no_dynamic_after_static_gate']={}
    dv,dw,phi,_=G.TOL
    for s in (-1,1):
        out={}
        # Force hard witness to derive from new solids, not an unrelated source or the pad skin.
        for idx,err in enumerate([(0.,0.,0.)]+list(itertools.product((-dv,dv),(-dw,dw),(-phi,phi)))):
            event=G.occ(G.projCandidates(P,0.,*err,s),s,0.)
            if idx==0:out['nominal']=event
            elif event:
                out['signed_box']=dict(VWroll=err,witness=event)
                break
        result['closed_exact_true_adjacent_no_dynamic_after_static_gate'][str(s)]=out
    result['closed_all_hardware_no_false_tolerance_acceptance']=G.full_box(P,0.)
    for z in result['closed_all_hardware_no_false_tolerance_acceptance'].values():
        if z['oem']=='50945_nominal.dat':z['oem']='45590.dat'
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True)
    x=p.parse_args()
    M,stock=N.load(x.base,x.stock)
    pins=M.mesh('2780.dat')*.4@PIN_V.T
    assert np.allclose([pins[...,1].min(),pins[...,1].max()],[-8.,8.])
    z=tube_geometry(M)
    z.update(original_source=G.BASE,stock_source=N.S,pinned_external_stock_blobs=stock,
        status='HOLD: OEM straight caps on independent V pins, no physically assembled candidate',
        no_repo_changes_no_hardware_operation=True, unchanged_39790=[4,4],
        proposed_stock_components_not_a_claim_of_customer_inventory=True)
    print(json.dumps(z,indent=2,sort_keys=True))
if __name__=='__main__':main()
