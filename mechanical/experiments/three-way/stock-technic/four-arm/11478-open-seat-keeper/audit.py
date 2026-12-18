#!/usr/bin/env python3
"""Flat open docking saddle on known unmodified R5 and real dual keeper trial."""
import argparse,hashlib,importlib.util,json,math,subprocess
from pathlib import Path
import numpy as np
RAIL='1931b366a94b74c65a116335a1556db1bb206c660efe6766718404c039d2e18f'
RAIL_R='286d6b886e4e484d737645c29ad14118f0a8e0b6f6bee1a95e9d92030be4b7fa'
X,Y,Z=np.eye(3)
SP=np.column_stack([X,-Z,Y])
TOWER=np.column_stack([-X,Z,Y])
TOV=np.column_stack([Y,Z,X])
PINW=np.column_stack([Z,X,Y])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rail(d):
    assert sha(d/'SHA256SUMS')==RAIL and sha(d/'report.json')==RAIL_R
    for line in (d/'SHA256SUMS').read_text().splitlines():
        h,f=line.split('  ',1);assert sha(d/f)==h
    s=importlib.util.spec_from_file_location('native_two_height_rail_input',d/'audit.py')
    a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
    return a
def moved(P,delta):
    return {k:dict(v,bb=v['bb']+delta,tri=v['tri']+delta,xyz=v['xyz']+delta)for k,v in P.items()}
def dock(a,s,m,d):
    h0=d==20.
    P={};opts={};V=48+d
    for u in (-8,8):
        P[f'land{u}']=a.shape(m,'32524',[u,V,0])
        for w in (-16,16):
            k=f'landpin{u},{w}'
            P[k]=a.shape(m,'2780',[u,V+4,w],s.AX)
            opts[k]={f'land{u}',f'cross{w}'}
    for w in (-16,16):
        P[f'cross{w}']=a.shape(m,'32316',[0,V+8,w],s.BM)
        for u in (-16,16):
            si=1 if w>0 else -1
            W=w+8*si
            k=f'tower{u},{W}'
            P[k]=a.shape(m,'32316',[u,100 if h0 else 104,W],TOWER)
            r=f'top-eye{u},{w}'
            P[r]=a.shape(m,'15100',[u,V+16,w],np.column_stack([si*Z,Y,-si*X]))
            opts[r]={k}
            j=f'top-pin{u},{w}'
            P[j]=a.shape(m,'2780',[u,V+12,w],s.AX)
            opts[j]={r,f'cross{w}'}
            rw=W+8*si;yr=116 if h0 else 112
            z=f'root{u},{rw}'
            P[z]=a.shape(m,'15100',[u,yr,rw],np.column_stack([-si*Z,Y,si*X]))
            opts[z]={k}
            j=f'rootpin{u},{rw}'
            q=f'spacer{u},{rw}'
            P[j]=a.shape(m,'6558',[u,122 if h0 else 120,rw],s.AX)
            P[q]=a.shape(m,'32123a'if h0 else '3713',[u,122 if h0 else 120,rw],SP)
            opts[j]={z,q,f'under-eye-U{u:+}'}
    return P,opts
def gate_base(a,s,m,d):
    out={};fit={}
    h0=d==20.;V=52. if h0 else 64.
    out['keeper-lower-W0-beam']=a.shape(m,'32524',[0,120,0],s.BM)
    for u in (-16,16):
        k=f'keeper-lower-pin{u:+}'
        out[k]=a.shape(m,'2780',[u,124,0],s.AX)
        fit[k]={'keeper-lower-W0-beam',f'under-eye-U{u:+}'}
    for sg in (-1,1):
        u=24*sg
        out[f'keeper-tower{sg:+}']=a.shape(m,'40490'if h0 else '32524',[u,84 if h0 else 88,8],TOWER)
        k=f'keeper-roote{sg:+}'
        out[k]=a.shape(m,'15100',[u,108 if h0 else 112,0],np.column_stack([Z,Y,-X]))
        fit[k]={f'keeper-tower{sg:+}'}
        r=f'keeper-rootp{sg:+}'
        out[r]=a.shape(m,'6558'if h0 else '2780',[u,114 if h0 else 116,0],s.AX)
        fit[r]={k,'keeper-lower-W0-beam'}
        if h0:
            b=f'keeper-spacer{sg:+}'
            out[b]=a.shape(m,'32123a',[u,114,0],SP)
            fit[r].add(b)
        p=f'keeper-hinge{sg:+}'
        out[p]=a.shape(m,'2780',[u,V,4.],PINW)
        fit[p]={f'keeper-tower{sg:+}',f'keeper{sg:+}'}
    return out,fit
def flaps(a,c,m,d,beta):
    o={}
    V=52. if d==20. else 64.
    for s in(-1,1):
        v=c.F.rz(s*beta)
        o[f'keeper{s:+}']=a.shape(m,'32523',np.array([24*s,V,0])+v@(-8*s*X),v@TOV)
    return o
def contact_chain(a,c,P,M,d):
    A={}
    for u in (-8,8):
        A[f'tray-to-land{u:+}']=a.local_face(c,P[f'land{u}']['tri'],M[f'b{u}']['tri'],44.+d)
        for w in(-16,16):
            A[f'land-to-cross{u:+},{w:+}']=a.local_face(c,P[f'land{u}']['tri'],P[f'cross{w}']['tri'],52.+d)
    for w in(-16,16):
        for u in(-16,16):
            A[f'cross-to-top-eye{u:+},{w:+}']=a.local_face(c,P[f'cross{w}']['tri'],P[f'top-eye{u},{w}']['tri'],60.+d)
    return A
def timed(a,c,m,s,shape,d,wing,R5,under,f0):
    P,f1=dock(a,s,m,d)
    H,f2=gate_base(a,s,m,d)
    M=shape.compact(a,s,m,d)
    opts=f0|f1|f2
    fmov={f'p{u}_{w}':{f'b{u}',f'd{w}'}for u in(-8,8)for w in(-8,8)}
    X0=under|wing|R5
    q=a.observe(c,P,P|X0,opts,limit=15)
    qh=a.observe(c,H,X0|P|H,opts,limit=15)
    seated=a.observe(c,M,X0|P,{},limit=12)
    chain=contact_chain(a,c,P,M,d)
    assert not q and not seated and all(v>0 for v in chain.values())
    lower_depth={}
    for t in (0.,.5,1.,2.,4.,8.,12.,16.,20.,24.,28.,32.):
        if t>d:continue
        q0=moved(M,(t-d)*Y)
        trial=a.observe(c,q0,X0|P,{},limit=12)
        lower_depth[str(t)]=trial
    assert not any(lower_depth.values())
    # Geometry guarantee on the fixed floor seating path uses conservative swept AABBs
    # (zero is closure at the compression interface, not negative or extra reserve).
    obstacles=X0|P
    e=list(obstacles)
    B=np.array([v['bb']for v in obstacles.values()])
    A=[]
    for k,v in M.items():
        L=v['bb'][0]-d*Y;U=v['bb'][1]
        margin=np.maximum(L-B[:,1],B[:,0]-U).max(1)
        j=int(np.argmin(margin))
        A.append(dict(body=k,other=e[j],separating_lower_bound_mm=float(margin[j])))
    travel_v=min(A,key=lambda r:r['separating_lower_bound_mm'])
    guard_states={}
    for beta in (90.,85.,75.,60.,45.,30.,20.,10.,5.,2.,0.):
        V=flaps(a,c,m,d,beta)
        hits=a.observe(c,V,V|H|X0|P|M,opts,limit=15)
        guard_states[str(beta)]=hits
    # Positive roof plate/shaft fit alone does not hold the hinge against rotation.
    # Give a geometric paired uplift/escape contrast for the parked guard.
    uplift={}
    V=flaps(a,c,m,d,0.)
    for dv in (0.,.1,.39,.41,.5,1.):
        U=moved(M,-dv*Y)
        for beta in (0.,2.,5.,10.):
            Bf=flaps(a,c,m,d,beta)
            z=a.observe(c,Bf,V|X0|P|H|U|Bf,opts,limit=12)
            uplift[f'{dv}:{beta}']=z
    seat_while_shifted={}
    for W in (0.,2.,4.,6.,8.):
        z=moved(M,W*Z)
        dct=contact_chain(a,c,P,z,d)
        seat_while_shifted[str(W)]=dict(two_sided_pressure_planes_mm2={k:v for k,v in dct.items()if k.startswith('tray-')},
            same_fixed_room_nominal_hits=a.observe(c,z,X0|P,{},limit=8))
    return dict(native_stationary_open_bed_matches_original_four_arms=q,
                body_can_drop_to_true_plane_without_a_premounted_axis=q==[]and not any(lower_depth.values()),
                fixed_bed_dock_V_plane=44.+d, actual_true_native_compression_chain_patch_area_mm2=chain,
                vertical_approach_samples=lower_depth,vertical_swept_bound=travel_v,
                known_fixed_perimeter_hold_vthrough_at_r5='Vertical compression only: seat→support rails→crossmembers→eye shoulders→towers→base→known floor; pin anti-pull not measured.',
                keeper_fixed_fittings_static_unexpected_contacts=qh,
                two_real_hinge_keeper_trial_shallow_tray_closed_beta_zero=guard_states,
                conditional_uplift_on_keeper_not_the_same_as_positive_angular_lock=uplift,
                side_approach_after_dock_sampled_compression_only=seat_while_shifted,
                highest_V_of_dock_keeper_parts=max(z['bb'][1,1]for z in (P|H|under).values()),
                guard_is_not_a_positive_latch_even_if_some_nominal_mesh_samples_clear=True)
def latch_alternate(a,c,m,s,shape,d,wing,R5,under,f0):
    h0=d==20.
    vv=52. if h0 else 64.
    ry=108. if h0 else 112.
    P,f=dock(a,s,m,d); F,g=gate_base(a,s,m,d)
    M=shape.compact(a,s,m,d)
    ff=f0|f|g
    F['keeper-lower-W0-beam']=a.shape(m,'32525',[0,120,0],s.BM)
    F['keeper-cap-base-W40']=a.shape(m,'32525',[0,120,40],s.BM)
    for u in (-16,16):
        n=f'new-base-pin{u:+}'
        F[n]=a.shape(m,'2780',[u,124,40],s.AX)
        ff[n]={'keeper-cap-base-W40',f'under-eye-U{u:+}'}
    Q={}
    for si in (-1,1):
        u=32*si
        for w,rw,k in ((8,0,1),(32,40,-1)):
            p=f'key-tower{u:+}-W{w}'
            o=f'key-eye{u:+}-W{rw}'
            n=f'key-anchor{u:+}-W{rw}'
            F[p]=a.shape(m,'40490'if h0 else '32524',[u,84 if h0 else 88,w],TOWER)
            F[o]=a.shape(m,'15100',[u,ry,rw],np.column_stack([k*Z,Y,-k*X]))
            ff[o]={p}
            F[n]=a.shape(m,'6558'if h0 else '2780',[u,114 if h0 else 116,rw],s.AX)
            ff[n]={o,'keeper-lower-W0-beam'if rw==0 else 'keeper-cap-base-W40'}
            if h0:
                b=f'key-shim{u:+}-W{rw}'
                F[b]=a.shape(m,'32123a',[u,114,rw],SP)
                ff[n].add(b)
        for typ,o in [('wide32054',8.),('short24316',0.)]:
            n=f'{typ}-{u:+}'
            if typ=='wide32054':
                Q[n]=a.shape(m,'32054',[u,vv,o],np.column_stack([-Z,X,-Y]))
            else:
                Q[n]=a.shape(m,'24316',[u,vv,o],PINW)
            ff[n]={f'keeper{si:+}',f'key-tower{u:+}-W8',f'key-tower{u:+}-W32'}
    def motion(beta):
        return {f'keeper{si:+}':a.shape(m,'32316',[24*si,vv,0],c.F.rz(si*beta)@TOV)for si in(-1,1)}
    native=under|R5|wing|P|F
    basehits=a.observe(c,F,native,ff,limit=20)
    capfrac={}
    ang={}
    for typ in ('wide32054','short24316'):
        absloop=(-.05,0.,7.9,8.,8.02,8.10)if typ=='wide32054'else(-.05,0.,15.8,16.,16.4,16.8,16.85)
        park=8. if typ=='wide32054'else 16.4
        bounds={}
        for si in (-1,1):
            u=32*si;n=f'{typ}-{u:+}';q=Q[n]
            T=q['tri']
            if typ=='wide32054':lo,hi=12.,20.
            else:lo,hi=11.2,12.
            head=T[np.all((T[...,2]>=lo-1e-8)&(T[...,2]<=hi+1e-8),axis=1)]
            signed={}
            for v in absloop:
                G=F[f'key-tower{u:+}-W{8 if v<0 else 32}']
                signed[str(v)]=c.P.strict(head+v*Z,G['tri'])
            bounds[str(si)]={'signed_hard_head_vs_real_fixed_tower':signed,'local_head_W':list(map(float,(head[...,2].min(),head[...,2].max()))),
                'shaft_span_W':q['bb'][:,2].tolist(),'correct_disengagement_moving_keeper_max_W':4.,
                'nominal_tip_beyond_keeper_clearance_at_test_park_mm':float(q['bb'][0,2]+park-4.)}
        capfrac[typ]=bounds
        tok={k:p for k,p in Q.items()if k.startswith(typ)}
        parked=moved(tok,park*Z)
        sweep={}
        for beta in (0.,.5,2.,5.,10.,20.,30.,45.,55.,60.):
            G=motion(beta)
            swe=a.observe(c,G,native|G|parked|M,ff,limit=10)
            fit_check={}
            if beta in(0.,.5,2.,5.):
                for si in(-1,1):
                    p=tok[f'{typ}-{32*si:+}']['tri']
                    # Intentional bearing interference at the fitted 32054 is noted;
                    # actual signed offset cannot stand in for installation elastic force.
                    blade=p[(p[...,2].min(1)<=3.6+1e-8)&(p[...,2].max(1)>=-3.6-1e-8)]
                    fit_check[str(si)]=c.P.strict(blade,G[f'keeper{si:+}']['tri'])
            sweep[str(beta)]=dict(hard_nonmating_when_native_bolt_retracted=swe,
                                    correctly_closed_radial_fit_known_bolt_vs_flap_when_bolt_is_engaged=fit_check)
        slide={}
        for v in np.arange(0.,park+1e-6,.2):
            D=moved(tok,float(v)*Z)
            z=a.observe(c,D,native|M|motion(0.),ff,limit=8)
            if z:slide[str(float(v))]=z
        ang[typ]=dict(retracted_offset_tested_W_mm=park,same_both_real_hinge_sweep_at_park=sweep,
                  parked_state_plus_W_exterior_cap_disengagement_is_not_commanded=True,
                  slide_from_closed_bolt_to_park_sample_increment_W_mm=.2,
                  slide_from_closed_bolt_to_park_contact_log=slide)
    pp=motion(60.)
    parked=moved({k:v for k,v in Q.items()if k.startswith('short24316')},16.4*Z)
    bnd=[]; full=[]
    obs=native|pp|parked
    all_names=list(obs); all_boxes=np.array([v['bb']for v in obs.values()]); A0=all_boxes[:,0]; A1=all_boxes[:,1]
    for k,z in M.items():
        A,B=z['bb'];A=A-d*Y
        for w,p in pp.items():
            b,c0=p['bb']
            gap=float(np.maximum(A-c0,b-B).max())
            bnd.append(dict(separating_axis_lower_bound_mm=gap,cassette=k,opened_guard=w))
        vals=np.maximum(A-A1,A0-B).max(1)
        j=int(np.argmin(vals))
        full.append(dict(separating_axis_lower_bound_mm=float(vals[j]),cassette=k,other=all_names[j]))
    lock_parts={k:t for k,t in Q.items()if k.startswith('short24316')}
    z=motion(0.)
    without_tray=a.observe(c,z|lock_parts,native|z|lock_parts,ff,limit=12)
    assert not without_tray
    lift={}
    lock_core=native|z|lock_parts
    for q in (0.,.39,.41,.6):
        u=moved(M,-q*Y)
        lift[str(q)]=a.observe(c,u,lock_core,ff,limit=12)
    feeds={}
    for k,P0 in lock_parts.items():
        # The far cap is installed after the stock axle during construction;
        # normal opening stays inside the captured section and removes nothing.
        heads={j:n for j,n in lock_core.items()if not j.endswith('-W32')}
        w={}
        for q in np.arange(0.,24.001,.5):
            v=a.observe(c,{k:moved({k:P0},q*Z)[k]},heads,ff,limit=4)
            if v:w[str(float(q))]=v
        feeds[k]={'positions':49,'far_cap_deliberately_uninstalled_at_initial_build':True,'nonmating_mesh_crossings':w}
    return dict(rooted_fixed_same_frame_nonmating_hits=basehits,new_foreground_tower_and_actual_try_hinge_coordinates={'hinge_U':[-24,24],'keeper_bolt_U':[-32,32],
        'hinge_and_bolt_V':vv,'hinge_W':4.,'bolt_initial_W_by_OEM':{'32054':8.,'24316':0.},'two_fixed_bolt_bores_W':[8.,32.]},
        existing_sole_keepers_replaced_by_true_32316_rockers=True,extra_root_foot_floor_V=max(p['bb'][1,1]for p in (F|under).values()),
        axial_head_capture_two_nominal_signs=capfrac,closed_latch_drive_paths_and_open_geometry=ang,
        whole_empty_vertical_cassette_docking_bounds_with_real_guard_beta60=min(bnd,key=lambda r:r['separating_axis_lower_bound_mm']),
        whole_empty_dock_swept_against_all_frame_and_parked_key_beta60=min(full,key=lambda r:r['separating_axis_lower_bound_mm']),
        two_24316_preinstalled_prior_to_positive_caps_short_initial_assembly_feed=feeds,
        geometric_counterexample_keeper_and_both_real_bolts_can_close_without_any_tray_present=without_tray,
        closed_with_stem_engaged_right_and_left_then_virtual_uplift_inward_hard_witness=lift,
        no_hard_60_degree_range_limit_present=True,no_bolt_position_feedback_or_physical_load_claim=True)

def main():
    p=argparse.ArgumentParser()
    for k in ('base','stock','common','split','cross','ground','swing','rail'):p.add_argument('--'+k,type=Path,required=True)
    args=p.parse_args()
    r=rail(args.rail.resolve());shape=r.sibling(args.swing.resolve());a=shape.ground(args.ground.resolve())
    x=a.cross(args.cross.resolve());s=x.load_s(args.split.resolve());c=s.load(args.common.resolve())
    m,assets=c.P.load(args.base,args.stock);bonus,_=c.D.gear(m,args.stock)
    pp='mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/p1/parts/24316.dat'
    gg=subprocess.check_output(['git','-C',str(args.stock),'show',f'{c.P.T0}:{pp}'])
    h=hashlib.sha256(gg).hexdigest()
    assert h=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
    m.files['24316.dat']=gg.decode('utf-8-sig').splitlines()
    bonus[pp]=h
    R5=a.r5(m,args.base);under,fit=a.bearing(s,m,'under')
    out={}
    for h,d in ((0.,20.),(13.25,32.)):
        wings=a.ext(c,m,h)
        assert len(wings)==1152
        out[str(h)]=timed(a,c,m,s,shape,d,wings,R5,under,fit)
        out[str(h)]['independent_longer_rocker_with_captive_latch_candidates']=latch_alternate(a,c,m,s,shape,d,wings,R5,under,fit)
    print(json.dumps(dict(status='Geometry-only open docking candidate; positive lock and loaded custody HOLD',
      native_input_hashes={**assets,**bonus},R5_source=a.R5,prior_two_height_short_rail_sha=RAIL_R,
      unchanged_8_shallow_cassette_bom={'32316.dat':2,'32523.dat':2,'2780.dat':4},
      no_rail_crosses_through_tray_at_vertical_deposit=True,scope='Same 1152 stock four-arm park, h endpoints, q0, no powered or actual load.',
      two_independent_fixed_station_constructions=out,positive_rotor_permission=False,
      instructions_are_a_mechanical_order_not_motor_playback=[
       'Stage the real lower support in place and independent cube/gripper custody. Move no load when support is uncertain.',
       'With any actual keepers proved open, verify both physical pressure lines before withdrawing the deposit holder, and do not free suspension on a single-side reading.',
       'Only after both seats are accepted can a real fixed captive keeper close before any permission change. Here the gate is checked as a candidate, not an accepted latch.',
       'For retreat, establish alternate verified load support first, then physically withdraw the keeper and confirm clear. No gravity drop is authorized.'],
      hardware_commands=0),indent=2,sort_keys=True))
if __name__=='__main__':main()
