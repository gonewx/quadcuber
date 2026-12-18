#!/usr/bin/env python3
"""OEM split central tray coupon. Nominal rigid offsets only; no motor or handoff claims."""
import argparse,hashlib,importlib.util,json,math,sys,itertools
from pathlib import Path
import numpy as np
CM='cba573710acd884025b8db4a76abece1e93ce5ebe37a9e7773d0beaa5b1ef6b0'
PR='e75836dab1882fd690e08aa5ca6ad78d6a5a281ba6d314ca731c90fc13c94a06'
X,Y,Z=np.eye(3)
BM=np.column_stack([-Z,Y,X])
AX=np.column_stack([Y,-X,Z])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(d):
    assert sha(d/'SHA256SUMS')==CM
    for line in (d/'SHA256SUMS').read_text().splitlines():
        s,n=line.split('  ',1)
        assert sha(d/n)==s
    assert sha(d/'report.json')==PR
    sys.path.insert(0,str(d))
    s=importlib.util.spec_from_file_location('common_geometry',d/'audit.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m
def bounds(T):return np.array([T.min((0,1)),T.max((0,1))])
def box_parts(rows):
    return {k:dict(q,bb=bounds(q['tri']))for k,q in rows.items()}
def native(m,d=(0.,0.)):
    S={}
    def part(k,p,pt,R,sign):
        o=np.asarray(pt,float)+d[(sign+1)//2]*Y
        S[k]=dict(stock=p+'.dat',tri=m.mesh(p+'.dat')*.4@R.T+o,xyz=o,mat=R,side=sign)
    for s in (-1,1):
        w=s*8.
        part(f'{s:+}:top-deck','32316',[0,32,w],BM,s)
        part(f'{s:+}:bottom-foot','32316',[0,56,w],BM,s)
        for u in (-16,16):
            part(f'{s:+}:compression-column-{u:+}','62462',[u,44,w],AX,s)
            part(f'{s:+}:full-4L-axle-{u:+}','3705',[u,44,w],AX,s)
    return box_parts(S)
def build(c,m,h):
    A,N=c.model(m,h)
    return box_parts({a+':'+k:dict(q,tri=q['tri']@R.T)
                      for a,R in c.R.ARMS.items()for k,q in (A|N).items()})
def clearance(T,Tspan,A):
    ids=list(A)
    a,b=T['bb']
    bb=np.array([A[k]['bb']for k in ids])
    sep=np.maximum(a-bb[:,1],bb[:,0]-(b+Tspan*Y)).max(1)
    j=int(np.argmin(sep))
    return dict(mm=float(sep[j]),other=ids[j],other_stock=A[ids[j]]['name'])
def planar(C,T,W):
    z=T[np.all(np.abs(T[...,1]-W)<1e-8,axis=1)]
    return float(np.linalg.norm(np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0]),axis=1).sum()*.5)
def compress(c,A):
    out={}
    for s in (-1,1):
        for u in (-16,16):
            k=f'{s:+}:compression-column-{u:+}'
            j=A[k]['tri']
            f=A[f'{s:+}:full-4L-axle-{u:+}']['tri']
            d=A[f'{s:+}:top-deck']['tri']
            e=A[f'{s:+}:bottom-foot']['tri']
            out[k]={'native_two_true_holes_axis_V_closed_span_mm':[28.,60.],
              'nominal_bearing_end_areas_mm2':{str(V):c.face_area(c.face(j),c.face(T),V)['triangle_patch_area_sum_mm2']for V,T in [(36,d),(52,e)]},
              'fitted_V_axle_strict_obstacles_in_three_actual_bores_nominal':[c.P.strict(f,q)for q in (d,j,e)],
              'positive_axial_capture_not_inferred_from_plain_axle':True}
    return out
def phase_diffs(c,A):
    phases={}
    for s in (-1,1):
        for u in (-16,16):
            k=f'{s:+}:full-4L-axle-{u:+}'
            Q=A[k]['tri']
            ids=[f'{s:+}:top-deck',f'{s:+}:compression-column-{u:+}',f'{s:+}:bottom-foot']
            w={}
            for n in range(0,65):
                d=.5*n
                for j in ids:
                    z=c.P.strict(Q+d*Y,A[j]['tri'])
                    if z:w.setdefault(str(d),[]).append(dict(fitted=j,**z))
            phases[k]=dict(nominal_32mm_below_insert_stations=65,unforced_rigid_mesh_only=True,crossings=w)
    return phases
def ideal_cube(c,A):
    out={}
    for ss in (-1,1):
        for a,K in c.R.ARMS.items():
            ac=[]
            # The top deck is a direct V-normal patch when d=0. With raised deck,
            # demonstrate a signed F-layer contact as a contrast, not a retained path.
            T=A[f'{ss:+}:top-deck']['tri']
            if a!='F':continue
            world=T@K
            for ang in (-2.,-.1,0,.1,2.):
                ca,si=math.cos(math.radians(ang)),math.sin(math.radians(ang))
                R=np.array([[1,0,0],[0,ca,-si],[0,si,ca]])
                w=c.G.recthit(world@R,np.array([28/3,-28,-28]),np.array([28,28,28]))
                if w:ac.append(dict(local_F_signed_deg=ang,depth_mm=float(w[0]),native_triangle=int(w[1]),ideal_cube_local_coordinate_mm=w[2]))
            out[f'{ss:+}:raised-F-lane']=ac
    return out
def old_ref(m):
    roles={r['id']:r['role']for r in m.rows}
    result={}
    for d in (0.,40.8):
        group={p.note:dict(stock=p.name,tri=m.world(p))for p in m.core_parts(d,locks=False) if roles[p.note]=='moving'}
        Q=np.array([bounds(p['tri'])for p in group.values()])
        result[str(d)]={'original_moving_instances':len(group),'old_full_moving_bounds_mm':[Q[:,0].min(0).tolist(),Q[:,1].max(0).tolist()],
          'old_three_dedicated_seat_deck_32524_native_bounds_mm':{k:bounds(p['tri']).tolist()for k,p in group.items()if k.startswith('seat_deck_')}}
    return result
def mpd_text(m):
    stages=[('00-both-raised',(0.,0.)),('01-minus-W-cassette-lower',(16.,0.)),('02-plus-W-cassette-lower',(0.,16.)),
            ('03-both-cassettes-lower',(16.,16.)),('04-both-old-depth-diagnostic',(40.8,40.8))]
    S=['0 FILE split-support-stages.ldr','0 Original Technic split support coupons (independent display; detached from all drive and frame)',
       '0 Upper-space geometry only, no loaded motion or assembly release.']
    for i,(k,d) in enumerate(stages):
        S.append('1 16 '+str(150*i)+' 0 0 1 0 0 0 1 0 0 0 1 '+k+'.ldr')
    for k,d in stages:
        S+=['0 FILE '+k+'.ldr','0 Independent pose (not operational motion): ' + k]
        for n,q in native(m,d).items():
            v=[*list(q['xyz']/.4),*list(q['mat'].reshape(-1))]
            line=' '.join(f'{x:g}' if x else '0'for x in v)
            S+=['0 !QC_INSTANCE '+n,'1 '+('72' if q['side']>0 else '71')+' '+line+' '+q['stock']]
    return '\n'.join(S+['0 NOFILE',''])
def main():
    p=argparse.ArgumentParser()
    for k in ('base','stock','common'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--mpd',action='store_true')
    a=p.parse_args();c=load(a.common.resolve())
    m,H=c.P.load(a.base,a.stock); I,_=c.D.gear(m,a.stock)
    if a.mpd:print(mpd_text(m),end='');return
    A=native(m); stages={}; per=c.P.load
    for h in (0.,13.25):
        O=build(c,m,h)
        z=[dict(instance=k,stock=q['stock'],**clearance(q,40.8,O))for k,q in A.items()]
        stages[str(h)]=dict(count=len(O),min_separating_coordinate_over_each_independent_d0_to40p8=min(z,key=lambda q:q['mm']),swept_aabb_lower_bounds=z)
    V=np.array([p['bb']for p in A.values()])
    aA=A['-1:top-deck']['tri']; bB=A['+1:top-deck']['tri']
    pairs=compress(c,A)
    assert all(10.4<v['nominal_bearing_end_areas_mm2']['36']<10.5 and
        10.4<v['nominal_bearing_end_areas_mm2']['52']<10.5 and not any(v['fitted_V_axle_strict_obstacles_in_three_actual_bores_nominal']) for v in pairs.values())
    assert all(o['count']==1152 and o['min_separating_coordinate_over_each_independent_d0_to40p8']['mm']>.39 for o in stages.values())
    patches={z:planar(c,A[z]['tri'],28.)for z in ('-1:top-deck','+1:top-deck')}
    assert all(v>80. for v in patches.values())
    route=phase_diffs(c,A)
    assert all(not z['crossings']for z in route.values())
    result=dict(status='GEOMETRY ONLY: split support clears a straight drop; HOLD unloaded/retained structural integration and live transfer',
        immutable_parent_common_manifest=CM,immutable_parent_common_report=PR,geometry_oem_input_hashes={**H,**I},
        unchanged_stage_conditions='Zero-degree nominal four wings, q0, either all h0 or all h13.25; no claimed continuous arbitrary h during drop.',
        current_external_low_tray_reference_only=old_ref(m),
        new_independent_stock_bom={'32316.dat':4,'62462.dat':4,'3705.dat':4},
        moving_pairs_cassette_native_bounds_in_raised_pose_mm=[V[:,0].min(0).tolist(),V[:,1].max(0).tolist()],
        two_separate_V_translations_mm=[0.,40.8],holding_target_candidate_first_clear_drop_mm=16.,
        h_arches_free_of_cassette_any_d=stages,minimum_cassette_to_cassette_W_separation_all_independent_d_mm=8.,
        individual_cassette_true_cube_bottom_V28_triangle_area_mm2=patches,
        nominal_bilateral_cube_normal_support_consistency={
           'assumes_two_foot_bases_physically_fixed_and_coplanar_and_actual_cube_centre_nominal':True,
           'high_foot_local_plane_V_mm':60.,'candidate_low_foot_local_plane_V_mm':76.,
           'these_planes_have_no_fixed_reference_on_same_machine_yet':True,
           'one_remaining_cassette_cannot_balance_centred_deadweight_without_an_independent_custodian':True,
           'single_W_patch_bound_mm':[[float(aA[...,2].min()),float(aA[...,2].max())],[float(bB[...,2].min()),float(bB[...,2].max())]],
           'upper_support_jaw_or_moving_rod_cannot_be_replaced_by_software_permission':True},
        compression_chain_cube_to_two_32316_decks_to_four_62462_annuli_to_two_32316_footplates=pairs,
        four_full_oem_3705_axle_assembly_samples_same_bores=route,
        raised_out_of_turn_scope_ideal_F_side_examples=ideal_cube(c,A),
        separation_to_full_ideal_cube_bounding_cylinder_reached_by_d16_mm=28.+16.-28.*math.sqrt(2),
        no_allowance_for_real_cube_error_deformation_or_wire=True,
        stop_design_absent='No fixed high/low stop, guide, handoff interlock, cassette gravity anti-lift stop, synchronous trigger or common subframe has been proved; released ownership stays with last physically proven support.',
        physical_acceptance=False,hardware_command_count=0)
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
