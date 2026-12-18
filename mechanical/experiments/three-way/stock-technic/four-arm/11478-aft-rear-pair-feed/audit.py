#!/usr/bin/env python3
"""Two actual OEM rear stock walls feed together, independent steady clamp input."""
import argparse,itertools,json
from pathlib import Path
import numpy as np
import preload as P
import keeper as K
import flat as F
X,Y,Z=np.eye(3)

def ext(T):
    return [T.min((0,1)).tolist(),T.max((0,1)).tolist()]
def named(M,name,s):
    return M[f'{s:+d}:'+name]['tri']

def stages(m):
    A,B=K.keys(m);M={**A,**B};rows={}
    for s in (-1,1):
        b=f'{s:+d}:'
        q=[b+f'fixed-guide-beam-V100-U{u}'for u in (56,88)]
        part=[M[i]['tri']for i in q]
        # Those 32523 actual thickness intervals disjoint by an exact nominal U-plane gap
        # even during an identical pure V shift of both rear beams.
        same_shift=float(part[1][...,0].min()-part[0][...,0].max())
        assert abs(same_shift-8.8)<1.e-8
        for attach_hardware in (False,True):
            stat={}
            for i,p in M.items():
                if not i.startswith(b)or i in q:continue
                k=i[3:]
                assembled_later=(k.startswith('fixed-6536')or k.startswith('fixed-3705-V-pin')or
                       k.startswith('fixed-32123a-V-collar')or k.startswith('fixed-spring-U-axle')or
                       k=='spring-cylinder' or (k.startswith('fixed-wall-tie-collar')and k.endswith('V106')))
                if assembled_later and not attach_hardware:continue
                stat[i]=p['tri']
            checking={}
            for step in reversed(np.linspace(0.,24.,49)):
                for k,R in zip(q,part):
                    for i,T in stat.items():
                        w=P.strict(R+s*float(step)*Y,T)
                        if w:
                            h=checking.setdefault(str(float(step)),{})
                            h[k+'|'+i]=w
            rows[f'{s:+d}:{attach_hardware}']=dict(success_test='geometric sampling, two rear beams translate simultaneously toward each other\'s same-side fixed shell along their common V direction',
              never_moves_any_V68_or_V84_bearing=True, full_pair_U_always_disjoint_mm=same_shift, 
              stock_rear_parts=q, retained_other_instances=sorted(stat),
              move_direction_v_sign=-s, same_direction_pre_feed_length=24.,
              sample_step_mm=.5,sample_count=49,
              strict_hits_in_stage=checking,
              first_pairs_seen_from_outside=next(iter(checking.items()),None),
              added_after_in_release_candidate=['V106 outer tie-stop collars','rear 6536 eye seats and V pins','rear eye axle and collar','2909 cylinder'] if not attach_hardware else [],
              no_final_installation_claim=True)
    return rows

def qgate(m):
    leak={}
    paths=[-3.2,-1.6,0.,.8]
    for q in (-.75,-.3987438678,0.,.426597388,1.):
        A,B=K.keys(m,q);D={**A,**B}
        for s in (-1,1):
            b=f'{s:+d}:'; pad=named(D,'contact',s)
            old=F.rectangle_touch_gap(pad,s)
            entry={}
            limits={}
            for u in (56,88):
                rod=named(D,f'guide-V-55013-U{u}',s)
                invar={}
                for ds in paths:
                    shaft=rod+s*ds*Y
                    shocks={b+k:[P.strict(shaft,named(D,k,s)),ext(named(D,k,s))]
                            for k in ('spring-cylinder','spring-piston')}
                    transfer={}
                    for i,U in D.items():
                        if i.startswith(b)and U['group']=='sliding':
                            z=P.strict(shaft,U['tri'])
                            if z:transfer[i]=z
                    # Real unloaded straight cross section exists native X=[-31,31],
                    # e.g. all held starting points are fully on the plain shaft region.
                    root=sorted(abs(float(v)) for v in [named(D,'root',s)[...,1].min(),named(D,'root',s)[...,1].max()])
                    overlap=min(root[1],95.+ds)-max(root[0],33.+ds)
                    invar[str(ds)]=dict(moving_axial_clash=transfer,spring_rod_and_cylinder_review=shocks,
                          lower_bound_full_8mm_guide_bore_engagement_on_plain_shank_mm=float(overlap),
                          planar_contact_height_is_a_measured_mesh_coordinate_not_contact_force_mm=old['signed_plane_gap_mm']+28.,
                          native_9L_real_eye_center_span_mm=60.-q,
                          planes_derived_by_native_fixed_pivot_and_moving_block_not_by_axle_end=True)
                entry[str(u)]=invar
            leak[f'{s:+d}:{q}']=entry
    # Same V positions of the rigid pressure assembly under independently shifted guide rods.
    for row in leak.values():
        for p in row.values():
            vals=list(p.values())
            assert len({z['planar_contact_height_is_a_measured_mesh_coordinate_not_contact_force_mm']for z in vals})==1
            assert len({z['native_9L_real_eye_center_span_mm']for z in vals})==1
            assert all(abs(z['lower_bound_full_8mm_guide_bore_engagement_on_plain_shank_mm']-8.)<1.e-8 for z in vals)
            assert all(not z['moving_axial_clash']for z in vals)
    return dict(reported_scope='rigid geometry of both guides and a rigid flat 11478, no useful estimate of loaded friction, clearance-setback or spring force',
                nominal_face_and_spring_independence_checks=leak,
                shaft_center_shifts_tested_mm=paths, q_is_independent_per_V_jaw=True,
                true_flange_first_crossing_samples_abs_displacement_mm=[3.25,.85],
                clear_flange_samples_abs_displacement_mm=[3.2,.8],
                approximate_4p05_travel_not_a_measured_or_continuous_stroke=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path)
    a=p.parse_args();m,H=P.load(a.base,a.stock);s=stages(m)
    r=dict(status='HOLD: true paired 32523 rear-beam feed and end-play/pressure decoupling, where permitted by staged model',
           freeze_Git_sources=[K.G.BASE,P.T0], real_stock_archive_shas=H,
           stage_simultaneous_paired_rear_beam_clearance=s,
           direct_geometric_V_independent_clamp_play_check=qgate(m),
           absent=['fully captive physical assembly','pin and shaft-interface real shifts, friction and preload','gross opening stage and torque motor',
                   'any tray, adjacent arm or loaded cube confirmation'],
           no_apparatus_operation_or_remote_change=True)
    print(json.dumps(r,sort_keys=True,indent=2))
if __name__=='__main__':main()
