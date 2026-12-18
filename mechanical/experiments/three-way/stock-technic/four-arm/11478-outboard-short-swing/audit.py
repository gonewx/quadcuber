#!/usr/bin/env python3
"""Same R5 / 18-piece cassette; independent short-link swing and compact cardinal exit rejection."""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np
GROUND='747287783f4c397c3a33e96320c10e47a78abcd8a5298d068bb05e02d2130734'
GROUND_R='9cb6394e2e173d0b1728860694d27466097835290b0de65ebba81864d4b528b6'
X,Y,Z=np.eye(3)
EYE=np.column_stack([-Y,X,Z])
TOWER=np.column_stack([Z,X,Y])
DROPS=(0.,.5,1.,2.,4.,6.,8.,10.,12.,14.,16.)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ground(d):
    assert sha(d/'SHA256SUMS')==GROUND
    for line in (d/'SHA256SUMS').read_text().splitlines():
        h,f=line.split('  ',1)
        assert sha(d/f)==h
    assert sha(d/'fixed-guide-report.json')==GROUND_R
    s=importlib.util.spec_from_file_location('rooted_original_guides',d/'audit.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m
def trans(v,t):
    return dict(v, xyz=v['xyz']+t,tri=v['tri']+t,bb=v['bb']+t)
def root(a,s,m):
    F,fits=a.bearing(s,m,'under')
    # This removed 2780 is newly added in the prior underframe trial, not an original R5 part.
    keep='under-eye-2780-U-16-W-48';del F[keep];del fits[keep]
    R={}
    for si,w in ((-1,-48),(1,-16)):
        R[f'tower{si}']=a.shape(m,'32316',[24*si,112,w],TOWER)
        R[f'root-eye{si}']=a.shape(m,'15100',[16*si,120,w],np.diag([si,1,si]))
        R[f'hinge{si}']=a.shape(m,'2780',[20*si,96,w])
        R[f'struct{si}']=a.shape(m,'6558'if si<0 else '2780',[16*si,128 if si<0 else 124,w],s.AX)
        fits[f'root-eye{si}']={f'tower{si}'}
        fits[f'hinge{si}']={f'tower{si}',f'lever{si}'}
        fits[f'struct{si}']={f'root-eye{si}',f'under-eye-U{16*si:+}'}
        if si<0:fits[f'struct{si}'].add('under-root-W-48')
    return F,R,fits
def short_swing(a,c,m,d,kind):
    L=48. if kind=='horizontal48' else 40.
    dy=d if kind=='horizontal48' else d-24.
    x=L if kind=='horizontal48' else 32.
    V=72. if kind=='horizontal48' else 96.
    D=math.sqrt(L**2-dy**2)
    ww=D-x
    theta=-math.degrees(math.asin(dy/L))
    found={}
    for si,w in ((-1,-16),(1,16)):
        found[f'eye{si}']=a.shape(m,'15100',[8*si,72+d,w+ww],EYE)
        Q=np.array([16*si,V,w-x])
        v=np.array([0.,dy,D])/L
        o=Q+(24 if kind=='horizontal48' else 16)*v
        found[f'lever{si}']=a.shape(m,'32524',o,c.G.rU(theta)@EYE)
        found[f'pin{si}']=a.shape(m,'2780',[12*si,72+d,w+ww])
    f={'pin-1':{'eye-1','lever-1'},'pin1':{'eye1','lever1'},'eye-1':{'bridge--8'},'eye1':{'bridge-+8'}}
    return found, f,d*Y+ww*Z,theta
def compact(a,s,m,d):
    out={}
    for w in (-8,8):
        out[f'd{w}']=a.shape(m,'32316',[0,32+d,w],s.BM)
    for u in (-8,8):
        out[f'b{u}']=a.shape(m,'32523',[u,40+d,0])
        for w in (-8,8):
            out[f'p{u}_{w}']=a.shape(m,'2780',[u,36+d,w],s.AX)
    return out
def rebuild(z,tk):
    return {k:trans(v,tk)for k,v in z.items()}
def swept_side(a,c,m,kind,pose_dict,h,ds):
    out={}
    axes={'+U':X,'-U':-X,'+W':Z,'-W':-Z}
    for d in ds:
        Q=rebuild(kind,d*Y)
        for n,axis in axes.items():
            stop=None;clear=0.
            for u in range(0,49,4):
                z=a.observe(c,rebuild(Q,u*axis),pose_dict,{},limit=1)
                if z:
                    stop=dict(sampled_mm=u,previous_sample_without_strict_hit_mm=clear,hit=z[0]);break
                clear=float(u)
            if stop is None:raise RuntimeError(('unexpected possible exit',h,d,n))
            out[f'{d}:{n}']=stop
    return out
def true_pin_feed(a,c,full,fits,n,axis,L,uninstalled=()):
    p=full[n];hits=[]
    for d in np.arange(L,-.01,-.5):
        z=a.observe(c,{n:trans(p,d*axis)},{k:v for k,v in full.items()if k not in uninstalled},fits,limit=4)
        if z:hits.append(dict(offset_mm=float(d),hits=z))
    return dict(samples=int(2*L+1),tested_direction_world=axis.tolist(),
       no_stationary_part_removed=True,deliberately_not_installed_yet=list(uninstalled),stage_assumes_early_native_mates_already_supported=True,
       blocked_count=len(hits),first_hit=hits[:1])
def compact_projection_exit_bounds(Q,external):
    out={}
    ids=list(external)
    BB=np.array([external[k]['bb']for k in ids])
    for d in (16.,20.,24.,32.):
        for s in (-1,1):
            diag=(39.6+.1)*s*Z
            v=[]
            for k,p in Q.items():
                L=p['bb'][0]+d*Y+np.minimum(0.,diag)
                U=p['bb'][1]+d*Y+np.maximum(0.,diag)
                g=np.maximum(L-BB[:,1],BB[:,0]-U).max(1)
                j=int(np.argmin(g))
                v.append(dict(separating_axis_lower_bound_mm=float(g[j]),part=k,other=ids[j]))
            out[f'{d}:{s:+}']=min(v,key=lambda q:q['separating_axis_lower_bound_mm'])
    return out
def main():
    p=argparse.ArgumentParser()
    for k in ('base','stock','common','split','cross','ground'):p.add_argument('--'+k,type=Path,required=True)
    pos=p.parse_args()
    a=ground(pos.ground.resolve());x=a.cross(pos.cross.resolve());s=x.load_s(pos.split.resolve());c=s.load(pos.common.resolve())
    m,H=c.P.load(pos.base,pos.stock);I,_=c.D.gear(m,pos.stock)
    B=a.r5(m,pos.base);U,T,F=root(a,s,m)
    Q0,N=x.modules(s,m)
    K=x.fit_set()
    allarms={str(h):a.ext(c,m,h)for h in (0.,13.25)}
    out={};exits={};U0=Q0|N; C0=compact(a,s,m,0.)
    for h,E in allarms.items():
        assert len(E)==1152
        movement=[]; r0=a.observe(c,T,T|U|E|B,F,limit=8)
        bare=[]
        for d in DROPS:
            L,lf,shift,the=short_swing(a,c,m,d,'slope40')
            Q=rebuild(U0,shift); opts=F|lf|K
            e=a.observe(c,L,L|Q|T|U|B|E,opts,limit=12)
            y=a.observe(c,Q,B|E|U|T,{},limit=5)
            movement.append(dict(V_drop=d,cassette_shift_UVW=shift.tolist(),bar_angle_about_U_deg=the,
               native_links_moving_intersections=e,transported_18_parts_intersections=y,
               greatest_moving_V_numerical_mm=max(z['bb'][1,1]for z in (L|Q).values())))
            LL,ff,sh,th=short_swing(a,c,m,d,'horizontal48')
            QQ=rebuild(U0,sh)
            rr=a.observe(c,LL,LL|QQ|E|B,ff|K,limit=8)
            tt=a.observe(c,QQ,E|B,{},limit=5)
            bare.append(dict(V_drop=d,shift_UVW=sh.tolist(),native_mesh_strict=rr+tt))
        exits[h]=dict(exact_18=swept_side(a,c,m,U0,E|B,h,(16.,24.,32.,40.8,48.,56.,64.,72.)),
             compact_8=swept_side(a,c,m,C0,E|B,h,(12.,16.,20.,24.,28.,32.,40.8,56.,64.)))
        out[h]=dict(grounded_40mm_motion=movement,static_underframe_tower_nonmating_contacts=r0,
                    horizontal_48mm_six_parts_without_fixture=bare)
    base_closed=out['0.0'];opened=out['13.25']
    assert not base_closed['static_underframe_tower_nonmating_contacts'] and all(
        not z['native_links_moving_intersections'] and not z['transported_18_parts_intersections']for z in base_closed['grounded_40mm_motion'])
    assert opened['static_underframe_tower_nonmating_contacts'] and opened['grounded_40mm_motion'][0]['native_links_moving_intersections']
    assert base_closed['horizontal_48mm_six_parts_without_fixture'][0]['native_mesh_strict']
    L0,lf,_,_=short_swing(a,c,m,0.,'slope40')
    full=B|U|T|allarms['0.0']|U0|L0; F0=F|lf|K
    toes={p:true_pin_feed(a,c,full,F0,p,np.sign(full[p]['xyz'][0]) * X,16.)
         for p in ('hinge-1','hinge1','pin-1','pin1')}
    toes.update({p:true_pin_feed(a,c,full,F0,p,-Y,16.)for p in ('struct-1','struct1')})
    toes_pre={p:true_pin_feed(a,c,full,F0,p,-Y,16.,uninstalled=tuple(L0)+('hinge-1','hinge1'))for p in ('struct-1','struct1')}
    assert all(toes[p]['blocked_count']>0 and toes_pre[p]['blocked_count']==0 for p in toes_pre)
    for h,E in allarms.items():
        exits[h]['compact_8_continuous_39p7_mm_W_exit_from_cube_projection_bound']=compact_projection_exit_bounds(C0,B|E)
        ds=20. if h=='0.0'else 32.
        C=[dict(instance=k,**s.clearance(p,ds,{n:dict(z,name=z['stock'])for n,z in (B|E).items()}))for k,p in C0.items()]
        exits[h]['compact_relevant_preceding_pure_V_drop_continuous_bound']=dict(drop_mm=ds,**min(C,key=lambda a:a['mm']))
        # A cube entering from directly above fills this entire ideal prism over
        # its continuous fall; closed/open labels only describe the parked heads.
        H={}
        for arm in 'RFLB':
            n=arm+':-1:contact';z=E[n]
            w=c.G.recthit(z['tri'],np.array([-28.,-128.,-28.]),np.array([28.,28.,28.]))
            assert w
            H[n]=dict(depth_at_native_witness_in_ideal_cube_entrance_union_mm=float(w[0]),native_triangle=int(w[1]),point_mm=w[2])
        exits[h]['not_a_vertical_loading_entrance_for_sharp_56_center_V_minus100_to_0']=H
    # The shelf in the compact trial is not a floating pocket: demonstrate four true
    # pressure intersections at the same coordinate, distinct from a retained guide.
    faces={}
    for u in (-8,8):
        for w in (-8,8):
            p=C0[f'b{u}']['tri'];q=C0[f'd{w}']['tri']
            faces[f'{u:+},{w:+}']=a.local_face(c,p,q,36.)
    assert all(v>0 for v in faces.values())
    h0floor=max(z['bb'][1,1]for z in (T|U).values())
    assert h0floor==140.
    result=dict(status='HOLD: one nominal closed-wing rooted swing, full opening and release gates fail',
      same_project_ground_manifest=GROUND, same_project_ground_report=GROUND_R,
      native_geometry_hashes={**H,**I}, original_R5_unmodified_120_part_sha=a.R5,
      floor_V=h0floor,new_stock_ties_scope={'unchanged_18':True,
      'common_underframe_prior':{'32278.dat':4,'2780.dat':8},
      'new_root_fittings':{'32316.dat':2,'15100.dat':2,'2780.dat':3,'6558.dat':1,'subtracted_already_new_underframe_2780':1},
      'new_moving_drives':{'32524.dat':2,'15100.dat':2,'2780.dat':2}},
      bore_axes_raised={'fixed_U_dir': [[-16,96,-48],[16,96,-16]], 'moving_U_dir':[[-16,72,-16],[16,72,16]],
                       'moving_eye_attaches_to_real_bridge_vertical_bores_Uplusminus8':True,
                        'does_not_replace_or_drill_R5_beam':True,'no_gross_rod_goes_below_floor':True},
      fixed_rod_length_kinematic_analysis={'horizontal_first_trial_mm':48,'sloped_root_trial_mm':40,
          'sloped_high_vertical_lateral_spans_mm':[24,32],'sloped_max_world_V_for_round_link_bounds_mm':104.4,
          'fixed_fixture_lowest_stock_V_mm':h0floor},
      angle_and_travel_results=out,closed_pose_individually_accessed_six_pin_feeds=toes,closed_pose_two_vertical_root_pins_fit_if_inserted_before_levers_and_hinge_pins=toes_pre,
      cardinal_withdrawal_from_center_only=exits,
      lateral_requirement={
          'original_18_U_or_W_shift_mm_needed_to_pass_complete_cube_projection_without_angle':{'U':48.,'W':47.6},
          'compact_8_U_or_W_shift_mm_needed_to_pass_complete_cube_projection_without_angle':{'U':47.6,'W':39.6},
          'compact_8_stock_bom':{'32316.dat':2,'32523.dat':2,'2780.dat':4},
          'compact_new_true_deck_to_bridge_areas_at_V36_mm2':faces,
          'the_entire_physical_machine_exit_may_require_more_travel_than_these_projected_thresholds':True,
          'does_not_exclude_other_height_curves_or_rotating_transfer_pose':True},
      supported_handoff_release=False,physical_pipe_motion=False,rotor_motion_permitted=False,
      caveats=['The 11 closed-arm angles are native mesh samples, not certified continuous contact/clearance.',
               'Both bridged V28 support faces stay horizontal in the nominal curve, but deadweight cannot be assigned to only one side and neither true hard stop is in this assembly.',
               'R5 unchanged. One new underframe 2780 temporarily replaced by the true 6558 in order to seat three coaxial bores; no shared bore is omitted.',
               'An outer shaft with two pins and possible factory elastic lips is not a positive end stop, brake, or proof of holding a real cube.',
               'The assembly is not a load path or physical motor fail safe without a measured fixed high and low support stop and coupled retaining feedback.'],
      hardware_commands=0)
    # A report may show a sampled hard hit beyond the projection threshold, which
    # cannot disprove the shorter required interval and is retained as such.
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
