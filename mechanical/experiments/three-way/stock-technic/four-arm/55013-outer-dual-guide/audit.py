#!/usr/bin/env python3
"""Outer same-side support and true 55013 cross: reject long shaft on neighbor sweep."""
import argparse
import collections
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import zipfile
import numpy as np
import geometry as G
from faces import face_area

BASE=G.BASE
S='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
ZIP='mechanical/experiments/three-way/stock-technic/four-arm/axial/ldraw/55013.zip'
ZS='b159c91089abaaee23b603f8593d5dbc7e1ee56f4a656a739352b5f87d36a13f'
W=np.array([0.,0.,1.])
def sha(x):return hashlib.sha256(x).hexdigest()

def load(b,s):
    M=G.load(b)
    Z=subprocess.check_output(['git','-C',str(s),'show',f'{S}:{ZIP}'])
    assert sha(Z)==ZS
    with zipfile.ZipFile(io.BytesIO(Z))as ar:
        for p in ar.namelist():
            if p.endswith('.dat'):M.files.setdefault(p.split('/',1)[1],ar.read(p).decode().splitlines())
    return M

def section(T,x):
    links=collections.defaultdict(set)
    edges=set()
    for t in T:
        P=[]
        for a,b in zip(t,np.roll(t,-1,axis=0)):
            u=a[0]-x;v=b[0]-x
            if abs(u)<1e-12:P.append(tuple(np.round(a[1:],8)))
            if u*v<0:P.append(tuple(np.round((a+(b-a)*(-u)/(v-u))[1:],8)))
        if len(P)==2 and P[0]!=P[1]:edges.add(tuple(sorted(P)))
    for a,b in edges:links[a].add(b);links[b].add(a)
    assert len(links)==32 and {len(N)for N in links.values()}=={2}
    start=min(links);p=[start];prev=start
    while True:
        q=min(links[p[-1]]-{prev})
        if q==start:break
        prev=p[-1];p.append(q)
        assert len(p)<=len(links)
    assert len(p)==len(links)
    Q=np.array(p)
    a,b=Q.T;c,d=np.roll(Q,-1,axis=0).T
    k=a*d-b*c
    Iy=abs(((b*b+b*d+d*d)*k).sum()/12.)
    Iz=abs(((a*a+a*c+c*c)*k).sum()/12.)
    Iyz=((2*a*b+a*d+c*b+2*c*d)*k).sum()/24.
    return dict(original_shaft_native_X_cut_mm=x, actual_closed_polygon_YZ_mesh_mm=Q.tolist(),
          polygon_area_mm2=float(abs(k.sum()/2.)), area_second_moment_YZ_mm4=[float(Iy),float(Iz)],
          section_modulus_about_YZ_2p4_mm3=[float(Iy/2.4),float(Iz/2.4)],
          signed_area_product_mm4=float(Iyz))

def pz(a):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def apparent_load(a,b,I):
    return dict(distances_radial_force_plane_to_first_and_span_mm=[a,b],
       front_reaction_in_units_of_generic_radial_F=1.+a/b, back_reaction_in_units_of_generic_radial_F=-a/b,
       max_bending_moment_Nmm_per_N_of_radial_F=a,
       ideal_pin_support_load_point_deflection_mu_mm_per_F_over_E_mm2=(a*a*(a+b)/(3.*I)),
       peak_normal_bending_stress_MPa_per_N_of_radial_F=a*2.4/I)

def proof(M):
    P=dict(enumerate(M.state_parts({'R':(0.,0.)}),1))
    assert P[143].name=='32062.dat'and P[144].name=='42610.dat'
    O=P[143].pos*.4
    e=-P[137].rot[:,2]; y=np.cross(W,e)
    shaft=M.mesh('55013.dat')*.4
    sty=section(shaft,-6.13);second=section(shaft,-10.13)
    Is=sty['area_second_moment_YZ_mm4'][0]
    parts={'shaft':('55013.dat',shaft@np.column_stack([-W,e,-y]).T+O+28.*W)}
    for z in (34.,38.):
        parts['guide-'+str(int(z))]=('41677.dat',M.mesh('41677.dat')*.4@np.column_stack([y,W,e]).T+O+z*W)
    wx={k:[float(T[...,2].min()),float(T[...,2].max())]for k,(n,T)in parts.items()}
    assert wx['guide-34']==[32,36] and wx['guide-38']==[36,40]
    shoulder=face_area(parts['shaft'][1],M.world(P[144]),-3.2)
    assert shoulder['triangle_patch_area_sum_mm2']>13.7
    p=np.array([104.,0.,0.])
    stress={}
    for sign in (-1,1):
        H={k:(n,(T-p)@pz(-.21).T@G.rU(sign*2).T+p+[0.,.12,sign*1.25],np.zeros(3)) for k,(n,T)in parts.items()}
        out={}
        for side in (-1,1):
            C=G.projCandidates(H,0.,0.,0.,0.,side)
            out[str(side)]={str(s):G.first(C,side,s) for s in (-1,1)}
        stress[str(sign)]=dict(given_CAD_V_W_rollU_pitchW=[.12,sign*1.25,sign*2.,-.21],
            true_guide_nearest_outer_W_after_transform_mm=min(z[1][...,2].min()for i,z in H.items()if i.startswith('guide')),
            exact_both_neighbor_sides_plus_minus_rotation=out)
    hit=stress['1']['exact_both_neighbor_sides_plus_minus_rotation']['1']['1']
    assert hit['first_strict_sample_deg']==9. and hit['native_witness']['part']=='55013.dat'
    # Analytic outboard axial certificate for the guides on this fixed pitch and dW/roll box.
    a=math.radians(2.)
    certificate={}
    for k,(n,T)in parts.items():
        if not k.startswith('guide'):continue
        A=(T-p)@pz(-.21).T+p
        lb=float(np.min(A[...,2]*math.cos(a)-abs(A[...,1])*math.sin(a)))-1.25
        certificate[k]=dict(sufficient_min_abs_W_over_dW_and_roll_box_fixed_pitch_mm=lb,
              distance_beyond_ideal_neighbor_far_face_mm=lb-28.)
        assert lb>28.
    r1=apparent_load(6.,4.,Is);r2=apparent_load(34.,4.,Is)
    return dict(status='HOLD: genuine outboard guides clear cube thickness, genuine shaft itself enters neighbor',
        original_anchor=BASE,stock_asset_zip_sha256=ZS,stock_commit=S,stock_asset_relative=ZIP,
        true_sections=[sty,second],
        near_and_far_ideal_load_models_not_real_structural_acceptance=[r1,r2],
        far_over_near_bending_moment_factor=34./6.,
        far_over_near_deflection_same_F_E_I_factor=r2['ideal_pin_support_load_point_deflection_mu_mm_per_F_over_E_mm2']/r1['ideal_pin_support_load_point_deflection_mu_mm_per_F_over_E_mm2'],
        no_measured_F_E_strength_allowable_or_lifetime=True,
        actual_component_local_W_extent_mm=wx,native_old_rim_shoulder_face_minus_W=shoulder,
        far_bearings_not_connected_to_real_old_roots_or_axial_load_path_locked=True,
        old_rim_no_new_near_positive_W_thrust_in_this_far_guide_subassembly=True,
        true_outboard_axial_positive_boxes=certificate,both_given_misalignment_cases=stress,
        selected_model_56_no_tolerance_release_or_equipment_remote_changes=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path)
    x=p.parse_args();M=load(x.base,x.stock)
    print(json.dumps(proof(M),indent=2,sort_keys=True))
if __name__=='__main__':main()
