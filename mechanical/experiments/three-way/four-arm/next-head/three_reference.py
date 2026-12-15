"""Read a few dimensional facts out of the generated CAD; not a mesh or loads test."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run():
    p=HERE/'head-assets/head-model.json'
    raw=p.read_bytes()
    data=json.loads(raw)
    f=data['fields']
    c=data['contact']
    m=data['mounts']
    c0=list(zip(*c['corners_ldraw_mm']))
    contact=f['precise_blank_bounds_mm']['nh-pad.dat']
    X=[min(c0[0]),max(c0[0])]
    Y=[min(c0[1]),max(c0[1])]
    Z=[min(c0[2]),max(c0[2])]
    l0,l1=contact[0][0]-m['root_u'],contact[1][0]-m['root_u']
    worst_contact_tangent_plus_holding_N=7.089642857
    alloc=.25
    return {
        'scope':'Source contact and blank geometry. Derived tip/lever numbers only; no strength, installation, load or release.',
        'model_sha256':hashlib.sha256(raw).hexdigest(),
        'source':'head-assets/head-model.json',
        'near_cube_width_nominal_mm':{'hard':f['hard_nose_width_mm'],'tread_uncompressed':f['toe_pad_width_mm']},
        'full_custom_finger_root_width_mm':round(f['precise_blank_bounds_mm']['nh-finger.dat'][1][2]-f['precise_blank_bounds_mm']['nh-finger.dat'][0][2],5),
        'contact_L_lower_source_world_xyz_mm':[X,Y,Z],
        'contact_patch_geometric_area_mm2':c['nominal_area_mm2'],
        'hard_nominal_to_pressure_plane_mm':c['hard_closed_margin_to_cube_pressure_faces_mm'],
        'nominal_tread_overlap_of_ideal_cube_mm':c['nominal_near_face_intrusion_mm'],
        'nominal_outer_edge_margin_contact_x_mm':c['outer_cube_edge_margin_mm'],
        'nominal_inner_side_margin_contact_x_mm':c['inner_layer_seam_margin_mm'],
        'root_spacing_u_mm':abs(m['root_u']-m['link_u']),
        'root_pivot_to_pad_local_u_range_mm':[round(l0,5),round(l1,5)],
        'pad_buttons_spacing_u_mm':max(m['pad_button_u'])-min(m['pad_button_u']),
        'bore_nominal_diameters_mm':{'root':m['axle_bore_diameter'],'pad_buttons':m['button_bore_diameter']},
        'illustrative_tip_stiffness_for_assumed_worst_slip_force_N_per_mm':round(worst_contact_tangent_plus_holding_N/alloc,4),
        'illustrative_force_N':worst_contact_tangent_plus_holding_N,
        'illustrative_deflection_budget_mm':alloc,
        'physical_acceptance':False,
    }


if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2))
