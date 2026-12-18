#!/usr/bin/env python3
"""Single OEM nominal common moving foot for the paired original split support."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
SPLIT='6577b26b7119564a24c517d23bdfefce7869e01cd704a7c4c840ef6693f19a74'
SPLIT_R='e81f5b5c4e50af22a751cbd8293502246be8e3d30e88a20f005f0b3b58a16418'
X,Y,Z=np.eye(3)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load_s(d):
    assert sha(d/'SHA256SUMS')==SPLIT
    for line in (d/'SHA256SUMS').read_text().splitlines():
        s,n=line.split('  ',1)
        assert sha(d/n)==s
    assert sha(d/'report.json')==SPLIT_R
    s=importlib.util.spec_from_file_location('split_geometry',d/'audit.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m
def modules(s,m,d=0.):
    Q=s.native(m,(d,d))
    M={}
    for u in (-8.,8.):
        o=np.array([u,64.+d,0.])
        M[f'bridge-{u:+g}']=dict(stock='32316.dat',xyz=o,mat=np.eye(3),tri=m.mesh('32316.dat')*.4+o)
        for w in (-8.,8.):
            o=np.array([u,60.+d,w])
            M[f'pin-{u:+g}-{w:+g}']=dict(stock='2780.dat',xyz=o,mat=s.AX,tri=m.mesh('2780.dat')*.4@s.AX.T+o)
    return Q,s.box_parts(M)
def fit_set():
    mates={}
    for u in (-8.,8.):
        for si,w in ((-1,-8.),(1,8.)):
            mates[f'pin-{u:+g}-{w:+g}']=[f'{si:+}:bottom-foot',f'bridge-{u:+g}']
    return mates
def b_range(A):
    z=np.asarray([p['bb']for p in A.values()])
    return [z[:,0].min(0).tolist(),z[:,1].max(0).tolist()]
def close_rows(T,O,d):
    a,b=T['bb']+d
    ids=list(O)
    Y=np.array([v['bb']for v in O.values()])
    for i in np.flatnonzero(((np.minimum(b,Y[:,1])-np.maximum(a,Y[:,0]))>1e-7).all(1)):
        yield ids[i],O[ids[i]]
def validate_pairs(c,Q,M):
    R=Q|M; fits=fit_set()
    out={}
    for uk in fits:
        p=M[uk];d=p['xyz'];A=p['tri']
        p0=A.reshape(-1,3); rho=np.linalg.norm(p0[:,[0,2]]-d[[0,2]],axis=1)
        lip=[]
        for dy in (-8.,-7.2,7.2,8.):
            lip.append(float(rho[np.isclose(p0[:,1],d[1]+dy)].max()))
        r={}
        for i,B in zip(('above_foot','below_bridge'),fits[uk]):
            w=c.P.strict(A,R[B]['tri'])
            assert w
            r[i]=dict(instance=B,known_native_fit_crossing=w)
        out[uk]=dict(known_true_coaxial_pair=r,both_real_lip_radii_mm=lip,V_pin_span_mm=p['bb'][:,1].tolist(),
                    nominal_dimensional_compare_lip_over_2p4_round_throat_mm=min(lip)-2.4,
                    counts_as_factory_elastic_snap_reason_not_rigid_retention_or_force=True)
    surfaces={}
    for u in (-8.,8.):
        b=M[f'bridge-{u:+g}']['tri']
        for w in (-1,1):
            p=Q[f'{w:+}:bottom-foot']['tri']
            surfaces[f'U{u:+g}_W{w*8:+}']=c.face_area(c.face(b),c.face(p),60.)['triangle_patch_area_sum_mm2']
    assert all(14.69<z<14.70 for z in surfaces.values())
    def pair_scan(R,d=0.,moving=frozenset(M)):
        result=[];memo=set()
        for i in moving:
            p=R[i];T=p['tri']+d*Y
            for j,v in close_rows(p,R,d*Y):
                if j in moving or j in fits.get(i,[]):continue
                key=tuple(sorted((i,j)))
                if i==j or key in memo:continue
                memo.add(key)
                w=c.P.strict(T,v['tri'])
                if w:result.append(dict(moved=i,other=j,**w))
        return sorted(result,key=lambda w:(w['moved'],w['other']))
    frames={}
    for d in np.arange(0,16.01,.5):
        # Crossbars with the lower halves of their pins already placed, feed +V side toward
        # both stationary feet. Intended elastic fit of the upper pin halves is not treated
        # as a hard nonmating collision.
        k=pair_scan(R,float(d))
        if k:frames[str(float(d))]=k
    assert not frames
    neg={}
    # Test slight wrong height but do not claim rigid positive PINS. Hard contact is the
    # compression faces, not the press-fit overlap of the pin itself.
    for s in (-1,1):
        p=Q[f'{s:+}:bottom-foot']['tri'];B=M['bridge-+8']['tri']
        w={str(d):c.P.strict(B+d*Y,p) for d in (-.1,0.,.1)}
        assert w['-0.1'] and not w['0.1']
        neg[f'{s:+}']=w
    return dict(known_snap_pin_interfaces=out,paired_foot_to_moving_bridges_V60_compression_patch_areas_mm2=surfaces,
       one_signed_hard_stop_differential_demo_which_only_works_on_compression=neg,
       pin_and_bridge_assembly_approach_samples=33,hard_nonmating_assembly_feed=frames,
       note='Uses four intentional factory elastic joints. Does not prove zero play, force to seat or release, preload, fatigue, or hanging pull capacity.')
def rom(s,c,m,Q,M):
    R=Q|M; ends={}
    for h in (0.,13.25):
        external=s.build(c,m,h)
        z=[dict(instance=k,stock=p['stock'],**s.clearance(p,40.8,external))for k,p in R.items()]
        q=[dict(instance=k,stock=p['name'],**witness(c,p))for k,p in external.items()if witness(c,p)]
        a=[dict(instance=k,stock=p['stock'],**witness(c,p))for k,p in R.items()if witness(c,p)]
        assert not q and not a
        ends[str(h)]=dict(exact_unchanged_wing_instances=len(external),
            bounded_common_rigid_translation_v0_to40p8_no_case_motion=min(z,key=lambda a:a['mm']),
            only_new_bridge_and_pin_bound=min((v for v in z if v['instance'] in M),key=lambda a:a['mm']),
            static_ideal_cube_56_intersections_with_wings_at_this_frozen_h=q,
            static_ideal_cube_56_raised_cassette_intersections=a)
    assert all(t['exact_unchanged_wing_instances']==1152 and 0.39<t['bounded_common_rigid_translation_v0_to40p8_no_case_motion']['mm']<.41 for t in ends.values())
    assert all(t['only_new_bridge_and_pin_bound']['mm']>.79 for t in ends.values())
    return ends
def witness(c,p):
    w=c.G.recthit(p['tri'],np.full(3,-28.),np.full(3,28.))
    return dict(depth_mm=float(w[0]),tri_id=int(w[1]),point_mm=w[2])if w else {}
def mpd(s,c,m):
    lines=['0 FILE check-18-technics-three-views.ldr',
           '0 CAD viewpoints only, not an operation sequence. Ideal cube rendered with transparent geometry.',
           '1 16 0 0 0 1 0 0 0 1 0 0 0 1 raised-open-empty.ldr',
           '1 16 1050 0 0 1 0 0 0 1 0 0 0 1 raised-open-static-56.ldr',
           '1 16 2100 0 0 1 0 0 0 1 0 0 0 1 lowered-open-empty.ldr']
    def ref(k,P0=(0,0,0),A=np.eye(3),co=16):
        v=[*list(np.array(P0)/.4),*list(A.reshape(-1))]
        return '1 '+str(co)+' '+(' '.join(f'{n:.9g}'if abs(n)>1e-12 else '0'for n in v))+' '+k
    for k,depth,ideal in [('raised-open-empty',0,False),('raised-open-static-56',0,True),('lowered-open-empty',16,False)]:
        lines+=['0 FILE '+k+'.ldr',ref('common-wings-1152-open.ldr'),ref('new-support-at-zero.ldr',[0,depth,0])]
        if ideal:lines.append(ref('ideal-56-no-rounding.ldr'))
    lines+=['0 FILE common-wings-1152-open.ldr','0 Frozen original parts before any handoff, h13.25/q0, phi0.']
    A,N=c.model(m,13.25)
    for col,(a,D) in zip((4,1,14,2),c.R.ARMS.items()):
        for k,q in (A|N).items():
            lines+=['0 !QC_INSTANCE '+a+':'+k,ref(q['name'],D@q['origin'],D@q['rotation'],col)]
    lines+=['0 FILE new-support-at-zero.ldr','0 New 18 pieces only, no external frame or actuator.']
    Q,M=modules(s,m)
    for k,q in (Q|M).items():
        lines+=['0 !QC_INSTANCE '+k, ref(q['stock'],q['xyz'],q['mat'],0 if k.startswith('pin-') else 71 if k.startswith('bridge-') else 72)]
    lines+=['0 FILE ideal-56-no-rounding.ldr','0 !QC_ASSUMPTION sharp square cube centered, no real cube data.']
    for i in range(3):
        j,k=[a for a in range(3)if a!=i]
        for z in (-70,70):
            P=[]
            L=[(-70,-70),(-70,70),(70,70),(70,-70)]
            for x,y in L:
                p=[0,0,0];p[i]=z;p[j]=x;p[k]=y;P+=p
            lines.append('4 47 '+' '.join(map(str,P)))
    return '\n'.join(lines+['0 NOFILE',''])
def main():
    p=argparse.ArgumentParser()
    for k in ('base','stock','common','split'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--mpd',action='store_true')
    a=p.parse_args(); s=load_s(a.split.resolve()); c=s.load(a.common.resolve())
    m,H=c.P.load(a.base,a.stock); I,_=c.D.gear(m,a.stock)
    if a.mpd:print(mpd(s,c,m),end='');return
    Q,M=modules(s,m)
    Q1,M1=modules(s,m,16.)
    rigid={k:float(np.max(np.abs((Q1|M1)[k]['tri']-p['tri']-16*Y)))for k,p in (Q|M).items()}
    assert max(rigid.values())<1e-8 and len(rigid)==18
    S=dict(status='MODEL SAME MOVING FOOT; physical support and anti-lift engagement HOLD',
       baseline_same_sources={'common':s.PR,'split':SPLIT_R,'split_manifest':SPLIT},
       same_native_source_hashes={**H,**I},split_12_unchanged=True,
       added_bom={'32316.dat':2,'2780.dat':4},assembly_total={'32316.dat':6,'62462.dat':4,'3705.dat':4,'2780.dat':4},
       at_high_external_bounds_mm=b_range(Q|M),at_d16_external_bounds_mm=b_range(Q1|M1),
       nominal_same_d_for_all_native_parts_delta16mm_max_deviation=rigid,
       why_one_bridge_two_pins_is_not_equivalent='One V-pin per tray cannot by itself fix relative yaw around that single pin or create a second shear line. The chosen two bridges give two attachment lines U±8 per cassette.',
       side_to_side_kinematics='One common compression foot. Explicit rigid motion simulation is not proof that partially latched or deformed parts mechanically follow.',
       local_assembly_and_true_load_faces=validate_pairs(c,Q,M),full_same_wing_static_geometric_conditions=rom(s,c,m,Q,M),
       physical_correspondence={'proposed_new_high_coplanar_moving_foot_plane':68.,'proposed_new_low_candidate_d16_foot_plane':84.,
         'no_fixed_controls_or_base_frame_modelled_here':True,'no_stationary_crossbeam_through_retraction':True,'fixed_load_bearing_frame_not_certified':True,
         'no_supporting_cube_on_one_cassette_even_if_common_motion_is_requested':True,
         'no_cube_motion_or_measured_load':True,'do_not_read_plate_position_as_confirmed_grip':True},
       hardware_commands=0,physical_acceptance=False)
    print(json.dumps(S,sort_keys=True,indent=2))
if __name__=='__main__':main()
