#!/usr/bin/env python3
"""One distinct native 85543 belt material as pad, originally formed profile and two 3713."""
import argparse
import collections
import io
import json
import math
from pathlib import Path
import re
import zipfile

import numpy as np
import geometry as G
import native as N

BLOB=N.PFX+'wing-r8/narrow-contact/r8-stock-head-source-and-native-evidence.zip'
SUB='R8-compact-elastic-frozen/oem/'
SOFT_RE=re.compile(r'\b(?:rubber|elastic|flexible|shock absorber|tyre|tire|tread|soft)\b',re.I)
X,Y,W=np.eye(3)
BUSH_U=np.column_stack([Y,W,X])
BACK=np.diag([1.,-1.,-1.])

def scan(M,stock):
    B=N.git(stock,'show',f'{N.S}:{BLOB}')
    S=zipfile.ZipFile(io.BytesIO(B))
    digest={}
    for j in ('85543.zip','85543-f4.zip'):
        V=S.read(SUB+j)
        Q=zipfile.ZipFile(io.BytesIO(V))
        digest[SUB+j]=dict(native_zip_sha256=N.sha(V),dat_sha256={})
        for p in sorted(Q.namelist()):
            if p.endswith('.dat'):
                D=Q.read(p)
                # Use frozen original primitive when already in the same native baseline.
                M.files.setdefault(p.split('/',1)[1].lower(),D.decode().splitlines())
                digest[SUB+j]['dat_sha256'][p]=N.sha(D)
    paths=N.git(stock,'ls-tree','-rz','--name-only',N.S,'--','mechanical','generated/mechanical').decode().split('\0')
    data={}; c=collections.Counter(); namespaces=('.dat','.mpd','.ldr','.zip')
    def match(k,bb):
        su=Path(k).suffix.lower()
        c[su]+=1
        if su=='.zip':
            Q=zipfile.ZipFile(io.BytesIO(bb))
            for p in sorted(Q.namelist()):
                if p.lower().endswith(namespaces):match(k+'!'+p,Q.read(p))
            return
        K=Path(k.split('!')[-1]).name if su=='.dat' else None
        first=True
        for l in bb.decode(errors='replace').splitlines():
            if l.startswith('0 FILE '):K=l[7:].strip();first=True
            elif l.strip() and K and first:
                first=False
                if l.startswith('0 ') and SOFT_RE.search(l[2:]):data.setdefault((K,l[2:]),k)
    for p in paths:
        if p.lower().endswith(namespaces):
            match(p,N.git(stock,'show',f'{N.S}:{p}'))
    return dict(parent_blob_path=BLOB,parent_sha256=N.sha(B),
        extracted_stock_alias_parts=digest,mechanical_tree_material_header_scan_file_counts=dict(sorted(c.items())),
        finite_raw_mesh_named_checkpoint_not_stock_ownership=[dict(part=i,header=j,first_seen_path=k)for (i,j),k in sorted(data.items())])

def place(M,w):
    a,D,H,_=N.build(M,0.,40)
    H={i:v for i,v in H.items() if not (isinstance(i,str) and ('root-' in i or 'pad-side-rail' in i or 'pad-key-' in i or 'two-eye-pad' in i))}
    L={}
    for k,d in D.items():
        O=np.array(d['pivot_MM']);J=np.array(d['arm_local_XYZ_matrix_to_world_R'])
        Q={}
        def add(tag,n,p,R=np.eye(3)):
            Q[k+'-'+tag]=N.mk(M,n,p,R)
        for sg in (-1,1):
            add(f'prior-retained-rail-{sg}','32523.dat',[24,0,8.*sg],N.BEAM)
        add('only-new-soft-formed-85543','85543-f4.dat',[32.,8.,w])
        for u in (22.,42.):
            r=np.diag([1.,-1.,-1.]) if w<0 else np.eye(3)
            offset=1.2 if w>=0 else -1.2
            add(f'bare-belt-shouldered-bush-{int(u)}','3713.dat',[u,8.,w+offset],r)
            add(f'back-6536-W-pole-carrier-{int(u)}','6536.dat',[u,16.,0.],BACK)
            add(f'stock-short-W-key-{int(u)}','32062.dat',[u,8.,0. if w==0 else (4. if w>0 else -4.)],N.AXW)
        # This is a true 12 mm hard spacer stack between two 8 mm connector bodies.
        # It sets 20 mm center distance only on the straight U shaft; no restraint
        # against sliding the stack is assumed or obtained by friction.
        add('true-8mm-3713-U-spacer','3713.dat',[30.,16.,0.],BUSH_U)
        add('true-4mm-32123a-U-spacer','32123a.dat',[36.,16.,0.],BUSH_U)
        add('U-back-spine-plain-stock-axle','3705.dat',[30.,16.,0.])
        for i,(n,T)in Q.items():H[i]=(n,T@J.T+O)
        L[k]=Q
    return a,D,H,L

def points(A):return [np.round(A.min((0,1)),8).tolist(),np.round(A.max((0,1)),8).tolist()]

def facing_case(M,w):
    a,D,H,L=place(M,w)
    data=dict(formed_band_local_W_mm=w,same_real_input_trial_jaw_angle_deg=math.degrees(a),target={})
    for k,sg in [('bottom',1.),('top',-1.)]:
        Q=L[k]
        A=Q[k+'-only-new-soft-formed-85543'][1]
        data['target'][k]=dict(band_true_mesh_gap_to_ideal_target=N.gap(H[k+'-only-new-soft-formed-85543'][1],sg),
             hard_target_true_mesh_gaps={i:N.gap(H[i][1],sg) for i,(n,T) in Q.items() if n!='85543-f4.dat'},
             truth_local_BOM_placement_bounds={i:{'OEM':n,'box_MM':points(T)}for i,(n,T) in Q.items()},
             radial_profile_designed_elastic_band_stock_mate_crossing={},
             unrelated_hard_6536_vs_bushing_strict_crossing={})
        for u in (22,42):
            B=Q[k+f'-bare-belt-shouldered-bush-{u}'][1]
            C=Q[k+f'-back-6536-W-pole-carrier-{u}'][1]
            p=G.strict(A,B)
            r=G.strict(B,C)
            if p:p['band_local_mm']=p.pop('world_mm')
            if r:r['band_local_mm']=r.pop('world_mm')
            data['target'][k]['radial_profile_designed_elastic_band_stock_mate_crossing'][str(u)]=p
            data['target'][k]['unrelated_hard_6536_vs_bushing_strict_crossing'][str(u)]=r
        if w:
            travel=np.array([0.,0.,math.copysign(12.,w)])
            d0=D[k]
            R=np.asarray(d0['arm_local_XYZ_matrix_to_world_R']); O=np.asarray(d0['pivot_MM'])
            exit_path={}
            pieces={i:T for i,(n,T) in Q.items() if n=='85543-f4.dat' or 'bare-belt-shouldered-bush' in i}
            for label,T in pieces.items():
                lo=np.minimum(T.min((0,1)),T.min((0,1))+travel)
                hi=np.maximum(T.max((0,1)),T.max((0,1))+travel)
                keep=[]
                for i,(n,J) in H.items():
                    if i in pieces or (isinstance(i,str) and i.startswith(k) and 'stock-short-W-key' in i):continue
                    C=(J-O)@R
                    if np.all(np.minimum(hi,C.max((0,1)))-np.maximum(lo,C.min((0,1)))>G.EPS):keep.append(str(i))
                exit_path[label]=dict(outward_local_W_swept_aabb_through_12_mm_candidate_noncoaxial_parts=sorted(keep),
                  no_claim_about_elastic_belt_force_or_stock_axle_and_bush_friction=True)
            data['target'][k]['band_plus_bush_pair_noncoaxial_escape_envelope']=exit_path
            # At the separated mounting face, the small nominal decrement is checked directly
            # against both actual hard parts. Does not establish a universal alpha shape bound.
            x2=Q[k+'-bare-belt-shouldered-bush-42'][1]-W*math.copysign(.01,w)
            xx=G.strict(x2,Q[k+'-back-6536-W-pole-carrier-42'][1])
            if xx:xx['band_local_mm']=xx.pop('world_mm')
            data['target'][k]['move_0p01_mm_inboard_from_first_clean_full_spans_true_parts']=xx
    # Signed static counterexamples only: no angle sweep of an unresolved mounting.
    K={i:(('50945_nominal.dat' if n=='85543-f4.dat' else n),T,np.zeros(3)) for i,(n,T) in H.items() if isinstance(i,str)}
    tests={}
    dv,dw,phi,_=G.TOL
    for side in (-1,1):
        L2={}
        errlist=[(0.,0.,0.)]+[(-dv,side*dw,t*phi)for t in (-1,1)]+[(dv,side*dw,t*phi)for t in (-1,1)]
        for idx,err in enumerate(errlist):
            r=G.occ(G.projCandidates(K,0.,*err,side),side,0.)
            if r and r['part']=='50945_nominal.dat':r['part']='85543-f4.dat'
            if idx==0:L2['zero_error_zero_turn']=r
            elif r and 'signed_error_corner_about_U' not in L2:L2['signed_error_corner_about_U']=dict(VWroll=err,witness=r)
        tests[str(side)]=L2
    data['static_target_adjacent_only_no_trajectory']=tests
    return data

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,required=True);p.add_argument('--stock',type=Path,required=True)
    z=p.parse_args()
    M,src=N.load(z.base,z.stock)
    stock=scan(M,z.stock)
    shapes={}
    for part in ('85543.dat','85543-f4.dat','3713.dat','32123a.dat','6536.dat','32062.dat'):
        shapes[part]=dict(actual_LDraw_section_sha256=N.sha('\n'.join(M.files[part]).encode()),native_bounds_mm=points(M.mesh(part)*.4))
    y=32.
    need=G.SEAM-G.TOL[1]-G.TOL[3]-y*math.sin(math.radians(G.TOL[2]))
    record=dict(status='HOLD: one alternative OEM loop has geometry, no rooted hard hold and local seat interference',
       base=G.BASE,stock=N.S,stock_native_assets=src,library_OEM_geometry_not_user_inventory=stock,
       pressure_material_unchanged_stock_85543_free_and_LDraw_formed_reference_not_two_different_parts=shapes,
       native_85543_f4_implies_bushes_at_U22_42_mm_and_relative_W_plus_1p2=True,
       nominal_geometric_stack_mm=dict(socket_full_axial_each=8,occupied_gap_between_faces=12,
        actual_adjacent_spacer_widths=[8,4],hence_centre_pitch=20),
       no_owned_stock_claim=True,no_assembly_or_compressive_force_or_slip_or_wear_test=True,
       no_wiring_or_old_git_changes=True,no_new_39790=True,
       native_bushing_asymmetric_nominal_reference_if_band_is_centered_at_W0_conflicts_with_carrier_W_inside_plusminus4=True,
       minimum_outer_post_translation_band_W_mm=6.8,
       precautionary_axial_only_halfwidth_at_Y32mm_and_example_box_not_a_necessary_clearance_mm=need,
       axial_stack_locates_two_posts_but_actual_two_original_roots_are_not_connected=True,
       three_local_stock_cases=[facing_case(M,w)for w in (0.,6.8,-6.8)])
    print(json.dumps(record,indent=2,sort_keys=True))
if __name__=='__main__':main()
