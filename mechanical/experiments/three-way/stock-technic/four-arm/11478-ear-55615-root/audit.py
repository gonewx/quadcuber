#!/usr/bin/env python3
"""One genuine 55615 patient for the U96 case anchor; preserve all existing stock."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import drive as D
import preload as P
X,Y,Z=np.eye(3)
ORI=np.column_stack([Y,-X,Z])
O=np.array([112.,0.,48.])

def bound(T):
    return [T.min((0,1)).tolist(),T.max((0,1)).tolist()]
def agap(A,B):
    loh,hih=A.min((0,1)),A.max((0,1))
    lob,hib=B.min((0,1)),B.max((0,1))
    return np.maximum(loh-hib,lob-hih).tolist()

def split(m):
    part=m.mesh('55615.dat')*.4@ORI.T+O
    n=0; pins={}
    for line in m.files['55615.dat']:
        a=line.split()
        if not a:continue
        if a[0]=='1':
            p=np.asarray(a[2:14],float)
            T=m.mesh(' '.join(a[14:]))
            k=len(T)
            if a[-1].lower()=='connect7.dat':
                raw=(T@p[3:].reshape(3,3).T+p[:3])*.4
                pins[len(pins)+1]=dict(sliced=part[n:n+k],p=ORI@(p[:3]*.4)+O,
                       axis=ORI@p[3:].reshape(3,3)@np.array([0.,-1.,0.]),loc_raw=p[:3].tolist(),
                       line=line,ix=[n,n+k],recheck=np.max(np.abs(part[n:n+k]-(raw@ORI.T+O))))
                assert pins[len(pins)]['recheck']<1e-9
            n+=k
        elif a[0]=='3':n+=1
        elif a[0]=='4':n+=2
    assert len(part)==n and len(pins)==4
    use=np.ones(len(part),bool)
    for i,p in pins.items():use[slice(*p['ix'])]=False
    return part,part[use],pins

def stock_ear_frame(m):
    return m.mesh('64179.dat')*.4+[92.,12.,64.]

def named_hit(A,other):
    return P.strict(A,other)

def checks(m):
    pinspec={}
    raw,bare,pins=split(m)
    case=stock_ear_frame(m)
    A,K=D.made(m,0.)
    seat=K['signed-1:input-bearing']['tri']
    assert K['signed-1:input-bearing']['name']=='32316.dat'
    keep=[k for k in K if k in ('shared-OEM-16L-shaft','signed-1:fixed-43857-pin-to-root','actual-OEM-shaft-joiner')]
    assert len(keep)==3
    for i,p in pins.items():
        is_frame=int(i)>2
        b=bound(p['sliced'])
        req=np.array([112.,12.,64.])
        d=p['axis']
        align=float(np.linalg.norm(np.cross(p['p']-req,X))) if is_frame else float(np.linalg.norm(np.cross(p['p']-np.array([p['p'][0],0.,40.]),Z)))
        # Opposite V shear at original W-directed genuine bores. Nominal press geometry,
        # and imposed displacements, do not imply actual friction forces or retention.
        signs=[(str(x),P.strict(p['sliced']+x*Y,seat))for x in (-.1,0.,.1)] if not is_frame else []
        pinspec[str(i)]=dict(epidermal_native_source=p['line'],actual_pin_base_world_mm=p['p'].tolist(),
              actual_pin_toward_axis=d.tolist(),stock_pin_bounds_mm=b,
              role='proposed U-directed ear-frame-side male pin'if is_frame else 'primary W-directed mount in 32316 empty holes',
              centerline_miss_mm_to_examined_hole_axis=align,
              expected_stock_fit_contact_samples_if_mount=np.array([x[0]for x in signs]).tolist(),
              signed_mount_lateral_V_strict_surface_sample=dict(signs),
              case_plate_solid_bounds_strict_axiswise_separation_mm=agap(p['sliced'],case) if is_frame else None)
    assert sorted(pins[i]['p'][0]for i in (1,2))==[112.,128.]
    assert sorted(pins[i]['p'][2]for i in (3,4))==[48.,64.]
    assert pinspec['4']['centerline_miss_mm_to_examined_hole_axis']==12.
    assert pinspec['4']['case_plate_solid_bounds_strict_axiswise_separation_mm'][1]>4.7
    out={}
    for h in (0.,13.25,16.):
        C,D0=D.made(m,h); B={**C,**D0}
        w=[]
        for k,q in B.items():
            if k=='signed-1:input-bearing':
                z=P.strict(bare,q['tri'])
                if z:w.append([k,'body-only (both integral seating pins identified separately)',z])
                continue
            z=P.strict(raw,q['tri'])
            if z:w.append([k,q['name'],z])
        out[str(h)]=w
    f={}
    for d in reversed(np.linspace(0.,16.,33)):
        row={}
        for k,v in {**A,**K}.items():
            T=bare+float(d)*Z if k=='signed-1:input-bearing' else raw+float(d)*Z
            w=P.strict(T,v['tri'])
            if w:row[k]=w
        if row:f[str(float(d))]=row
    kin={x:D.kin(x)[3] for x in (0.,13.25)}
    return dict(style='single intact native four-stud 55615, no trimming, no stack of unmounted plate parts',
                all_4_integral_native_pin_axes_and_ends=pinspec,
                native_body_bounding_mm=bound(raw), bare_for_classifying_named_mates_not_an_edit_bounding_mm=bound(bare),
                case_frame_new_rotor_basis_V_near_surface_mm=float(case[...,1].min()),
                genuine_case_frame_U_axis_from_64179_native_peghole_data={'hole_line_direction':[1,0,0],
                      'side_port_front_opening_UVW':[112,12,64],'housing_yaw_unchanged':True},
                overall_candidate_case_plate_not_touching_axiswise_AABB_mm=agap(raw,case),
                overall_candidate_case_frame_native_strict_hit=named_hit(raw,case),
                two_expected_mount_holes_transverse_center_distance_mm=16.,
                local_force_couple_positive_in_R_model='equal opposite +/-V forces at U112/U128 give +/- W reaction; if both seats physically secured, m_W=0.016*F, not measured retention or actual motor torque',
                fixed_body_and_new_linkage_and_shaft_geometric_overlap_at_h0_13p25_16=out,
                unchanged_primary_link_drive_jacobian_mm_per_rad_not_a_loaded_power_loss_test=kin,
                approach_single_brace_before_servo_allowing_named_stem_fits={'from_plus_W_mm':16.,'sample_step_mm':.5,'nonfit_intersection_witnesses':f},
                geometric_result='No case anchorage: probable W-to-U native adapter settles at its input root, but its output pin remains at V0 and the real case-frame aperture V12. Parallel hole lines do not constitute a joint. Unproven manufacturing fit remains distinct from exact failure to join the gearbox to its reaction frame.')

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path);a=p.parse_args()
    m,H=P.load(a.base,a.stock);S,data=D.gear(m,a.stock)
    res=checks(m)
    out=dict(status='HOLD: tested one OEM 55615 candidate, no ears-to-root torque loop, do not add unfounded adapters',
             source_original_pair=[P.G.BASE,P.T0],OEM_zip_hashes=H,gear_asset_sha=S,
             in_repo_published_U96_reference='c5eca464',
             outline_of_rejected_OEM_bridge=res,
             user_spare_parts_quantity_not_assumed=True,
             full_derivative_and_power_independent_lock_per_original_U96_package=True,
             no_remote_or_hardware_operations=True)
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
