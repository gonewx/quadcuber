#!/usr/bin/env python3
"""Two height short W guide parts and fixed R5 roots: nominal captures vs true assembly gates."""
import argparse,hashlib,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
OLD='0e64a2a5dbd3cbf496fcb9314550824f535309c70edee7b56cbb416ee478aad9'
OLD_R='3d9a19ad1d621d83376ef77e3b0e88944e548d68e90da1f0e4c4f8eaa73d0452'
STOCK='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
X,Y,Z=np.eye(3)
RAIL_LONG=np.column_stack([Z,X,Y])
RAIL_SHORT=np.column_stack([-Z,X,-Y])
EYE=np.column_stack([-Y,Z,-X])
FR=np.column_stack([Y,Z,X])
TOWER=np.column_stack([-X,Z,Y])
SP=np.column_stack([X,-Z,Y])
USE_STOCK={
  '32209.dat':'aa776db17a7dd6c0bc154cd6329c8662a1b3c3519905258d5eb6c32e079b90de',
  'axleho10.dat':'57347651b39b4b4bd3059167a38c84876ee32a0abaae31e6936ae4aaf9a2eccd',
  'axleho12.dat':'f6f21441d872a114c06992b59d3f95974265220041db16ed418ce75643e46106'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sibling(d):
    assert sha(d/'SHA256SUMS')==OLD
    for line in (d/'SHA256SUMS').read_text().splitlines():
        h,f=line.split('  ',1)
        assert sha(d/f)==h
    assert sha(d/'report.json')==OLD_R
    s=importlib.util.spec_from_file_location('swing_and_shallow_geometry',d/'audit.py')
    a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
    return a
def add_oem(m,stock,parts):
    for n,v in USE_STOCK.items():
        p=parts/n; assert sha(p)==v
        m.files[n]=p.read_text(encoding='utf-8-sig').splitlines()
    p='mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/p1/p/axlehol3.dat'
    r=subprocess.check_output(['git','-C',str(stock),'show',f'{STOCK}:{p}'])
    m.files['axlehol3.dat']=r.decode('utf-8-sig').splitlines()
    return hashlib.sha256(r).hexdigest()
def move(q,t):
    return dict(q,tri=q['tri']+t,bb=q['bb']+t,xyz=q['xyz']+t)
def make_open(a,m,d):
    return {f'eye{u:+}':a.shape(m,'15100',[u,48+d,0],EYE)for u in (-8,8)}
def local(a,m,d,typ):
    V=48+d
    if typ=='long':
        nodes={f'beam-{w:+}':a.shape(m,'32523',[0,V,w],FR)for w in (-28,28,36)}
        for u in (-8,8):
            nodes[f'rail{u:+}']=a.shape(m,'55013',[u,V,0],RAIL_LONG)
        fit={f'rail{u:+}':set(i for i in nodes if i.startswith('beam-'))|{f'eye{u:+}'}for u in (-8,8)}
    else:
        nodes={f'beam-{w:+}':a.shape(m,'32523',[0,V,w],FR)for w in (-8,16,24)}
        for u in (-8,8):
            nodes[f'rail{u:+}']=a.shape(m,'32209',[u,V,5.2],RAIL_SHORT)
        fit={f'rail{u:+}':set(i for i in nodes if i.startswith('beam-'))|{f'eye{u:+}'}for u in (-8,8)}
    return nodes,fit
def under(a,s,m):
    R,opts=a.bearing(s,m,'under')
    # Replace only previous NEW central guide beams U±16 and their four pins; retain untouched R5 and the underbrace.
    for k in list(R):
        if k.startswith(('under-eye-U','under-eye-2780-')):
            del R[k]
            opts.pop(k,None)
    for u in (-8,8):
        q=f'under-inner-U{u:+}'
        R[q]=a.shape(m,'32278',[u,128,0])
        for w in (-48,48):
            n=f'inner-pin{u:+}-{w:+}'
            R[n]=a.shape(m,'2780',[u,132,w],s.AX)
            opts[n]={q,f'under-root-W{w:+}'}
    return R,opts
def vertical_mount(a,s,m,d):
    V=48+d
    raised=d==20.
    vp=116 if raised else 120
    mid=92 if raised else 104
    mounts={};fit={}
    for u in (-8,8):
        for w,rw in ((-8,-16),(16,8),(24,32)):
            t=f'tower{u:+}-{w:+}'; r=f'root-eye{u:+}-{w:+}'; q=f'root-pin{u:+}-{w:+}'; qsp=f'stack{u:+}-{w:+}'
            mounts[t]=a.shape(m,'32524',[u,mid,w],TOWER)
            mounts[r]=a.shape(m,'15100',[u,vp,rw],np.column_stack([Z,Y,-X]))
            if w==24:
                # W32 ring points towards W24 (negative W).
                mounts[r]=a.shape(m,'15100',[u,vp,rw],np.column_stack([-Z,Y,X]))
            mounts[q]=a.shape(m,'6558'if raised else '2780',[u,122 if raised else 124,rw],s.AX)
            fit[r]={t}
            fit[q]={r,f'under-inner-U{u:+}'}
            if raised:
                mounts[qsp]=a.shape(m,'32123a',[u,122,rw],SP)
                fit[q].add(qsp)
    return mounts,fit
def capture(c,F,typ):
    out={}
    lo,hi=(31.2,32.)if typ=='long'else(19.2,20.)
    close1='beam-+28'if typ=='long'else'beam-+16'
    close2='beam-+36'if typ=='long'else'beam-+24'
    for u in (-8,8):
        T=F[f'rail{u:+}']['tri']
        b=T[np.all((T[...,2]>=lo-1e-7)&(T[...,2]<=hi+1e-7),axis=1)]
        assert len(b)
        out[str(u)]={}
        for d in (-.1,-.05,0.,.05,.4,.8,.85,1.):
            V=F[close1 if d<0 else close2]
            out[str(u)][str(d)]=c.P.strict(b+d*Z,V['tri'])
        assert out[str(u)]['-0.05'] and not out[str(u)]['0.8'] and out[str(u)]['0.85']
    return out
def known_rail(c,a,m,F,E,d,typ,fit):
    table={}
    cap='beam-+36'if typ=='long'else'beam-+24'
    for u in (-8,8):
        key=f'rail{u:+}'
        t=F[key]
        vals={}
        for v in np.arange(0,72.0001,.5):
            z=a.observe(c,{key:move(t,v*Z)},{i:o for i,o in (F|E).items()if i!=cap},fit,limit=4)
            if z:vals[str(v)]=z
        threshold=float(E[f'eye{u:+}']['bb'][1,2]-t['bb'][0,2])
        local=[float(i)for i in np.arange(0,72.001,.5)if i>threshold+1e-7 and str(i)not in vals]
        first=min(map(float,vals))if vals else None
        mt=None if first is None else vals[str(first)]
        reach=[v for v in local if first is None or v<first]
        table[str(u)]=dict(complete_W_eye_release_needs_beyond_mm=threshold,first_local_released_sample_mm=reach[0]if reach else None,last_local_released_sample_before_first_hit_mm=reach[-1]if reach else None,first_hit_from_seated_side=mt,first_hit_offset_mm=first,cap_is_not_installed_in_this_access_test=True,positive_capture_in_parked_rail_not_provided=True)
    return table
def close_prefilter(T,R,axis=2,pad=0.):
    I=[i for i in range(3)if i!=axis];a,b=T['bb']
    return {k:q for k,q in R.items()if np.all(np.minimum(b[I]+pad,q['bb'][1,I])-np.maximum(a[I]-pad,q['bb'][0,I])>-1e-7)}
def each_stage(a,c,m,s,shape,arms,base,d):
    V=48+d; Fp,ff=under(a,s,m); N,nn=vertical_mount(a,s,m,d)
    anchor=a.observe(c,Fp|N,Fp|N|arms|base,ff|nn,limit=24)
    deck=shape.compact(a,s,m,d)
    eye=make_open(a,m,d)
    expected_deck={f'eye{u:+}':{f'b{u}'}for u in (-8,8)}
    eye_faces={f'eye{u:+}': a.local_face(c,eye[f'eye{u:+}']['tri'],deck[f'b{u}']['tri'],44+d) for u in (-8,8)}
    out={}
    vertical_tray_to_eye={}
    root_faces={}
    mount_bases={}
    for u in (-8,8):
        e=eye[f'eye{u:+}']['tri']
        V0=44.+d
        top=deck[f'b{u}']['tri']
        solid=e[np.all(e[...,1]>=V0-1e-7,axis=1)]
        vertical_tray_to_eye[str(u)]={'nonpin_body_intersection_by_downward_Y_mm':{str(j):c.P.strict(top+j*Y,solid)for j in (-.4,-.1,0.,.1,.4,.8)},
                'natural_flat_face_area_at_V44_plus_drop':eye_faces[f'eye{u:+}'],
                'small_mathematical_surface_crossing_does_not_establish_service_compression':True}
        for w,rw in ((-8,-16),(16,8),(24,32)):
            tag=f'{u:+}-{w:+}'
            J=N['root-eye'+tag]['tri']
            Q=Fp[f'under-inner-U{u:+}']['tri']
            if d==20.:
                B=N['stack'+tag]['tri']
                areas=[a.local_face(c,J,B,120.),a.local_face(c,B,Q,124.)]
            else:
                areas=[a.local_face(c,J,Q,124.)]
            root_faces[tag]=areas
            mount_bases[tag]=[float(rw),*[float(v)for v in N['tower'+tag]['bb'][:,1]]]
    for typ in ('long','short'):
        rail,rf=local(a,m,d,typ); f=rf|expected_deck
        q=a.observe(c,rail|eye,rail|eye|arms|deck|base,f,limit=12)
        local_extra={**arms,**base,**deck}
        F=close_prefilter(rail['rail-8'],local_extra,pad=9.)
        P=known_rail(c,a,m,rail,F|eye,d,typ,f)
        setup={}
        for dt in (12.,10.,8.,7.,6.,5.,4.,3.,2.,1.,.5,.1,0.):
            moved={k:move(e,-dt*Y)for k,e in eye.items()}
            xx=a.observe(c,moved,rail,{},limit=4)
            # Do not waive rod/eye overlaps during a vertical entry: they are the obstruction at poor alignment.
            setup[str(dt)]=xx
        assert setup['5.0'] or setup['4.0']
        move_inside={}
        for t in (-.10,0.,2.,4.,6.,8.,8.10,12.):
            moved={k:move(e,t*Z)for k,e in (eye|deck).items()}
            warning=a.observe(c,moved,rail|arms|base,{},limit=12)
            move_inside[str(t)]=[z for z in warning if not (z['b'].startswith('rail') and z['a'].startswith('eye'))]
        cap=capture(c,rail,typ)
        out[typ]=dict(unknown_root_in_this_local_comparison=True,station=V,
           nominal_parked_rail_vs_original_wings_and_shallow_tray_hard_pairs=q,
           bilateral_hard_shoulders_true_native_head_vs_ring_counterbores=cap,
           rails_from_local_aligned_docking_feeds_or_far_exterior=P,
           captured_rail_blocks_vertical_entry_into_closed_eye_at_offset_from_seat_mm=setup,
           moving_eye_and_shallow_plate_WTravel_no_rigid_axial_snap_for_clamped_rails=move_inside)
    true_short,_=local(a,m,d,'short')
    tr={k:o for k,o in true_short.items()if k.startswith('rail')}
    qfit={f'rail{u:+}':{f'tower{u:+}-{w:+}' for w in (-8,16,24)}|{f'eye{u:+}'}for u in (-8,8)}
    line=a.observe(c,tr,tr|Fp|N|arms|base|deck|eye,qfit,limit=12)
    head={}
    for u in (-8,8):
        t=tr[f'rail{u:+}']['tri']
        R=t[np.all((t[...,2]>19.19999)&(t[...,2]<20.00001),axis=1)]
        head[str(u)]={str(z):c.P.strict(R+z*Z,N[f'tower{u:+}-{24 if z>0 else 16:+}']['tri'])
                      for z in (-.05,0.,.8,.85)}
    staged={}
    if d==20.:
        scene=Fp|N|arms|base|deck|eye|tr
        withheld={f'tower{u:+}-+24'for u in (-8,8)}
        for u in (-8,8):
            k=f'rail{u:+}';T=tr[k]
            park=[]
            for j in np.arange(0.,24.0001,.5):
                z=a.observe(c,{k:move(T,j*Z)},{n:q for n,q in scene.items()if n not in withheld},qfit,limit=4)
                if z:park.append(dict(offset_mm=float(j),hits=z))
            staged[k]=dict(withheld_outer_two_towers=sorted(withheld),not_certified_removable_while_loaded=True,
                tested_local_offset_range_mm=[0.,24.],stations=49,hard_contacts=park,
                moving_15100_eye_fully_off_from_after_W19p8=True,
                removal_of_loaded_endcap_or_capture_of_parked_rail_unproved=True)
    return dict(short_rail_anchored_structure_initial_nonmating_against_R5_and_held_four_arms=anchor,
        short_rail_in_installed_plate_context_hits=line,short_rail_anchored_cap_head_two_signs=head,
        short_rail_link_is_configured_for_only_one_fixed_height_not_dual_level_operation=True,
        positive_foot_deck_contact_is_not_rotor_permission=True,local_true_shapes=out,
        real_clip_eye_if_mounting_to_shallow_crossbar_pads_mm2=eye_faces,vertical_load_entry_shape_checks=vertical_tray_to_eye,station_15100_to_lower_base_plane_patch_areas_by_true_4mm_stack=root_faces,tower_support_vertices_V_root_W=mount_bases,only_h0_anchored_rail_access_from_local_partially_withheld_structure=staged,
        nearest_static_new_floor_point_V=max(p['bb'][1,1]for p in (Fp|N).values()))
def alternate_flat_eye(a,c,m,s,shape,arms,base,d):
    v0=48+d
    is_high=(d==20.)
    G0,fit=a.bearing(s,m,'under')
    tower_names=('32524','32316')
    K={}; R={}; A={}; keys={}
    for si in (-1,1):
        u=16*si
        S=8*si
        mid=92 if is_high else 96
        root_y=116 if is_high else 112
        cyl=122 if is_high else 120
        spacer_name='32123a'if is_high else '3713'
        K[f'eye{u:+}']=a.shape(m,'6536',[S,v0,0],np.column_stack([Y,si*X,-si*Z]))
        K[f'coupling{u:+}']=a.shape(m,'32062',[S,44+d,0],s.AX)
        fit[f'coupling{u:+}']={f'b{S}',f'eye{u:+}'}
        # Use a real geometrically offset ring (6536): the V bore stays at U=±8;
        # the horizontal W bearing line is at U=±16. No same-bore double pin.
        R[f'rail{u:+}']=a.shape(m,'32209',[u,v0,5.2],RAIL_SHORT)
        fit[f'rail{u:+}']={f'eye{u:+}',*[f'tower{u:+}-W{w:+}'for w in (-8,16,24)]}
        for w,rw in ((-8,-16),(16,8),(24,32)):
            tag=f'{u:+}-W{w:+}'
            k=f'tower{tag}'; r=f'root-eye{tag}'; i=f'root-pin{tag}'; j=f'compression-spacer{tag}'
            A[k]=a.shape(m,tower_names[0 if is_high else 1],[u,mid,w],TOWER)
            A[r]=a.shape(m,'15100',[u,root_y,rw],np.column_stack([Z,Y,-X])if w!=24 else np.column_stack([-Z,Y,X]))
            A[i]=a.shape(m,'6558',[u,cyl,rw],s.AX)
            A[j]=a.shape(m,spacer_name,[u,cyl,rw],SP)
            fit[r]={k}
            fit[i]={r,j,f'under-eye-U{u:+}'}
            Q=G0[f'under-eye-U{u:+}']['tri']
            key_h=120. if is_high else 116.
            keys[tag]=[a.local_face(c,A[r]['tri'],A[j]['tri'],key_h),a.local_face(c,A[j]['tri'],Q,124.)]
    assert all(len(v)==2 and v[0]>0 and v[1]>0 for v in keys.values())
    deck=shape.compact(a,s,m,d); P=deck|K
    moving_shape_faces={str(si):a.local_face(c,deck[f'b{8*si}']['tri'],K[f'eye{16*si:+}']['tri'],44.+d) for si in(-1,1)}
    assert all(8.32<v<8.34 for v in moving_shape_faces.values())
    fit.update({f'p{u}_{w}':{f'b{u}',f'd{w}'}for u in (-8,8)for w in(-8,8)})
    stationary=G0|A|R|arms|base
    static=a.observe(c,A|R|P,stationary|P,fit,limit=20)
    capsule={}
    for u in(-16,16):
        t=R[f'rail{u:+}']['tri']
        r=t[np.all((t[...,2]>=19.2-1e-8)&(t[...,2]<=20.+1e-8),axis=1)]
        capsule[str(u)]={str(q):c.P.strict(r+q*Z,A[f'tower{u:+}-W{24 if q>=0 else 16:+}']['tri'])
                          for q in(-.05,0.,.8,.85)}
    actual={}
    for j in (-.10,0.,.5,1.,2.,3.,4.,5.,6.,7.,7.5,8.,8.1):
        q={k:move(t,j*Z)for k,t in P.items()}
        actual[str(j)]=a.observe(c,q,stationary|q,fit,limit=10)
    doc={}
    cap={f'tower{u:+}-W+24'for u in(-16,16)}
    for u in(-16,16):
        k=f'rail{u:+}'; T=R[k]; z=[]
        scope=close_prefilter(T,{n:w for n,w in (stationary|P).items()if n not in cap})
        for q in np.arange(0.,24.001,.5):
            vv=a.observe(c,{k:move(T,q*Z)},scope,fit,limit=4)
            if vv:z.append(dict(offset_mm=float(q),hits=vv))
        doc[k]=dict(samples=49,travel_range=[0.,24.],withheld_two_fixed_outer_caps=sorted(cap),hard_crossings=z)
    downshaft={}
    for y in (0.,.1,.5,1.,2.,3.,4.,5.,6.,7.):
        q={k:move(t,-y*Y)for k,t in K.items() if k.startswith('eye')}
        downshaft[str(y)]=a.observe(c,q,R,{},limit=6)
    return dict(model_has_true_different_parts_between_modes=True,shaft_lines_U=[-16,16],shaft_line_V=v0,
        stage_entry='This uses two different fixed root configurations; it is not valid to change height with stock pieces loaded.',
        edge_fixing_parts={'towers':tower_names[0 if is_high else 1],'compressive_spacers':'32123a'if is_high else '3713',
                           'root_6558_span_V':[cyl-12,cyl+12],'two_mobile_6536':'local 32062 are not positively captive in axial pull'},
        native_flat_eye_compression_mm2=moving_shape_faces,native_positive_fixed_spacer_patches_mm2=keys,
        combined_same_fixture_static_nonmating_hits=static,true_32209_head_capture_at_both_hard_end_bores=capsule,
        nominal_horizontal_supported_pose_in_both_playback_directions=actual,short_rail_feed_being_prehooked_before_outside_capture_cap=doc,
        cannot_approach_fixed_rails_in_pureV_with_closed_tray_eye=downshaft,
        no_hold_power_or_real_guide_loading_inferred=True,
        static_floor_V=max(w['bb'][1,1]for w in (G0|A).values()))

def main():
    p=argparse.ArgumentParser()
    for k in ('base','stock','common','split','cross','ground','swing','asset'):p.add_argument('--'+k,type=Path,required=True)
    args=p.parse_args()
    shape=sibling(args.swing.resolve());a=shape.ground(args.ground.resolve());x=a.cross(args.cross.resolve());s=x.load_s(args.split.resolve());c=s.load(args.common.resolve())
    m,H=c.P.load(args.base,args.stock);I,_=c.D.gear(m,args.stock);native=add_oem(m,args.stock,args.asset)
    base=a.r5(m,args.base)
    cases={}
    for h,d in ((0.,20.),(13.25,32.)):
        arms=a.ext(c,m,h);assert len(arms)==1152
        cases[str(h)]=each_stage(a,c,m,s,shape,arms,base,d)
        cases[str(h)]['parallel_separate_configuration_flat_6536_contact']=alternate_flat_eye(a,c,m,s,shape,arms,base,d)
    out=dict(label='HOLD: two signed stock capture shoulders exist; moving seat arrival and two-height mounted guides not qualified',
       input_swing_manifest=OLD,verified_swing_report=OLD_R,same_project_immutable_native_mesh_dependencies={**H,**I},
       additional_stock_original_assets=USE_STOCK,stock_primitive_axlehol3_pinned_sha=native,original_R5_hash=a.R5,
       paths=cases,minimum_clearance_to_ideal_horizontal_rotation_envelope_with_h20_or_h32_after_drop_while_all_shallow_parts_and_fixture_remain_below=
         [48.-28.*np.sqrt(2),60.-28.*np.sqrt(2)],
       no_loaded_turn_no_independent_capture_interlock=True,
       high_and_low_are_distinct_station_coefficients_not_an_executable_switch=True,
       bottom_cad_plane_V=140.,additional_geometry_reactions='Native held setup reaction requires two physically fixed guides and hard x/W capture; force, bend or ground flatness never inferred.',actual_hardware_commands=0)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
