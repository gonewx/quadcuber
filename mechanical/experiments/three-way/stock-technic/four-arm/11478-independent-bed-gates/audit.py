#!/usr/bin/env python3
"""OEM pressure-line interlock alternatives on the exact open-bed assembly."""
import argparse
import hashlib
import importlib.util
import io
import zipfile
import json
import subprocess
from pathlib import Path
import numpy as np

X,Y,Z=np.eye(3)
OPEN='f11e39b89aa4b6037dfa20d8cb7f1f58b588a323c620b29509a93f08cf2d8f91'
ASSET='mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/p1/parts/24316.dat'
ASHA='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def loadmod(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    x=importlib.util.module_from_spec(spec);spec.loader.exec_module(x);return x
def setup(root,base=None,stock=None):
    def p(s):return root/('qc-four-arm-11478-'+s)
    ref=p('open-seat-keeper')
    assert sha(ref/'SHA256SUMS')==OPEN
    for line in (ref/'SHA256SUMS').read_text().splitlines():
        v,k=line.split('  ',1);assert v==sha(ref/k)
    o=loadmod(ref/'audit.py','open_seat_original')
    r=o.rail(p('compact-two-height-rail'))
    shape=r.sibling(p('outboard-short-swing'))
    a=shape.ground(p('grounded-guide-duty'))
    x=a.cross(p('crosslinked-centre-support'));s=x.load_s(p('split-centre-support'));c=s.load(p('common-case-datum'))
    base=base or root/'root-quadcuber-qa/frozen-dd9887';stock=stock or root/'five-cad-next/baseline-c5835d'
    m,H=c.P.load(base,stock);G,_=c.D.gear(m,stock);H.update(G)
    b=subprocess.check_output(['git','-C',str(stock),'show',f'{c.P.T0}:{ASSET}'])
    assert hashlib.sha256(b).hexdigest()==ASHA
    m.files['24316.dat']=b.decode('utf-8-sig').splitlines();H[ASSET]=ASHA
    return o,shape,a,s,c,m,H,a.r5(m,base)
def scene(o,shape,a,s,c,m,R5,h,d):
    P,f=o.dock(a,s,m,d);F,g=o.gate_base(a,s,m,d)
    under,f0=a.bearing(s,m,'under');ff=f0|f|g
    v=32.+d;h0=d==20.
    F['keeper-lower-W0-beam']=a.shape(m,'32525',[0,120,0],s.BM)
    F['keeper-cap-base-W40']=a.shape(m,'32525',[0,120,40],s.BM)
    for u in (-16,16):
        n=f'new-base-pin{u:+}'
        F[n]=a.shape(m,'2780',[u,124,40],s.AX);ff[n]={'keeper-cap-base-W40',f'under-eye-U{u:+}'}
    Q={};K={}
    for sg in (-1,1):
        u=32*sg
        for w,rw,k in ((8,0,1),(32,40,-1)):
            p=f'key-tower{u:+}-W{w}';q=f'key-eye{u:+}-W{rw}';n=f'key-anchor{u:+}-W{rw}'
            F[p]=a.shape(m,'40490'if h0 else '32524',[u,84 if h0 else 88,w],o.TOWER)
            F[q]=a.shape(m,'15100',[u,108 if h0 else 112,rw],np.column_stack([k*Z,Y,-k*X]));ff[q]={p}
            F[n]=a.shape(m,'6558'if h0 else '2780',[u,114 if h0 else 116,rw],s.AX)
            ff[n]={q,'keeper-lower-W0-beam'if rw==0 else 'keeper-cap-base-W40'}
            if h0:
                sp=f'key-shim{u:+}-W{rw}'
                F[sp]=a.shape(m,'32123a',[u,114,rw],o.SP);ff[n].add(sp)
        n=f'key{sg:+}'
        Q[n]=a.shape(m,'24316',[u,v,0],o.PINW);ff[n]={f'keeper{sg:+}',f'key-tower{u:+}-W8',f'key-tower{u:+}-W32'}
        K[f'keeper{sg:+}']=a.shape(m,'32316',[24*sg,v,0],o.TOV)
    moving=shape.compact(a,s,m,d)
    wing=a.ext(c,m,h);assert len(wing)==1152
    return P|F|under|R5|wing,K,Q,moving,ff
def filter_axis(mover,obstacles,v,low,high):
    a,b=mover['bb']
    ll=a+min(0,low)*v;hh=b+max(0,high)*v
    return {k:p for k,p in obstacles.items() if np.all(np.minimum(hh,p['bb'][1])-np.maximum(ll,p['bb'][0])>-1e-8)}
def sliding(o,a,s,c,m,h,d,typ,off=0.):
    result={}
    for sg in (-1,1):
        n=f'shutter{sg:+}'
        part,U,W=('32316',24,20)if typ=='thick' else ('11478',24,20)
        # Loaded axis specified by actual horizontal probe-vs-tray geometry, not by 8 mm grid.
        v=32.+d+7.2+off
        result[n]=a.shape(m,part,[sg*U,v,W],o.TOV)
        result[f'probe{sg:+}']=a.shape(m,'6558',[sg*16,v,16],o.PINW)
    return result
def rail(a,o,m,d,addpins=True):
    G={};fit={}
    vv=32.+d
    # Native axle-ended thin beams, not banned all-round-hole thin beams.
    for sg in (-1,1):
        u=32*sg
        for side,w,q,baseW in (('inner',14.,12.,8),('outer',26.,28.,32)):
            part=f'{side}-rail{sg:+}'
            G[part]=a.shape(m,'11478',[u,vv+24,w],o.TOWER)
            for y in (vv+16,vv+24,vv+32):
                k=f'{side}-pin{sg:+}-V{y:g}'
                rot=o.PINW if side=='inner' else np.column_stack([-Z,X,-Y])
                if addpins:
                    G[k]=a.shape(m,'32002',[u,y,q],rot)
                    fit[k]={part,f'key-tower{u:+}-W{baseW}'}
    return G,fit
def Oonly(P,sg):
    return {n:z for n,z in P.items() if n.endswith(f'{sg:+}')}

def spring_assets(m,stock,sha_commit):
    H={}
    for f in ('74741-f1.zip','74741-f2.zip'):
        p='mechanical/experiments/three-way/stock-technic/four-arm/preload/ldraw/'+f
        raw=subprocess.check_output(['git','-C',str(stock),'show',f'{sha_commit}:{p}'])
        H[p]=hashlib.sha256(raw).hexdigest()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for n in z.namelist():
                if n.endswith('.dat'):
                    m.files.setdefault(n.split('/',1)[1],z.read(n).decode('utf-8-sig').splitlines())
    return H
def spring_trial(a,c,m,d,h,obst):
    # Use native 2909/2910 with their published 48…64 mm spacing, no synthetic spring shape.
    # Rot is necessary to put real moving/fixed eye axes W, normal to V.
    rot=np.column_stack([Z,-Y,X])
    v=32.+d+7.2
    rear=112. if h==0 else 124.
    assert 48.<=rear-v<rear-(v-1.1)<=64.
    out={}
    for sg in (-1,1):
        for u,w in ((40.,20.),(24.,20.)):
            n=f'U{sg*u:+g}-W{w:g}'
            P={'spring-cylinder-2909':a.shape(m,'2909',[sg*u,rear-16.,w],rot),
               'spring-piston-2910':a.shape(m,'2910',[sg*u,v,w],rot)}
            out[n]={'physical_nominal_eye_spacing_mm':[rear-v,rear-v+1.1],
                    'loaded_oem_half_body_boxes_mm':{i:q['bb'].tolist()for i,q in P.items()},
                    'first_loaded_native_conflict_not_own_piston_or_final_eye_mount':a.observe(c,P,obst,{},limit=5)}
    return out

def B(a,o,c,S,F,K,Q):
    length=[]
    for wstep in np.linspace(16.4,0,165):
        shift=round(float(wstep),8)
        p=o.moved(Q,shift*Z)
        bad=a.observe(c,p,S|F|K,{},limit=4)
        if bad:length.append(dict(bolt_W_offset_mm=shift,contacts=bad))
    return length

def keep(o,a,c,m,d,theta):
    return {f'keeper{sg:+}':a.shape(m,'32316',[24*sg,32.+d,0],c.F.rz(sg*theta)@o.TOV)for sg in (-1,1)}

def one(o,S,a,s,c,m,R5,h,d):
    F,K,Q,T,fit=scene(o,S,a,s,c,m,R5,h,d)
    G,g=rail(a,o,m,d);fit.update(g)
    J=sliding(o,a,s,c,m,h,d,'thick')
    allowed=fit|{f'probe{sg:+}':{f'shutter{sg:+}'}for sg in(-1,1)}
    local={k:v for k,v in F.items() if not k.startswith(('R:','L:','F:','B:'))}
    assert len(F)-len(local)==1152
    root=a.observe(c,G,F|G|T|K|o.moved(Q,16.4*Z),fit,limit=20);assert not root
    qpark=o.moved(Q,16.4*Z)
    withall=F|G
    slots={}
    for sg in (-1,1):
        L=Oonly(J,sg)
        for name,v in (('+W',Z),('-W',-Z),('+U',X),('-U',-X)):
            slots[f'{sg}:{name}']=a.observe(c,o.moved(L,.05*v),G,{},limit=3)
    assert all(slots[f'{sg}:{v}'] for sg in (-1,1) for v in ('+W','-W'))
    # Four truth table rows test imposed positions only, never declare measured force.
    answers={}
    for status in ('00','10','01','11'):
        J0={}
        for i,sg in enumerate((-1,1)):
            J0.update(o.moved(Oonly(J,sg),(0. if status[i]=='1' else -1.1)*Y))
        assert not a.observe(c,J0,withall|K|J0|qpark,allowed,limit=10)
        events=B(a,o,c,J0,{}, {},Q)
        got=sorted({w['a'] for e in events for w in e['contacts']})
        assert got==sorted(f'key{sg:+}'for i,sg in enumerate((-1,1)) if status[i]=='0'),(status,got)
        answers[status]=dict(blocked_native_bolt_ids=got,first=events[:1],last=events[-1:],
            sampled_events=len(events),physics_inputs_not_provided=True)
    faces={}
    def workface(A,B,w):
        return a.local_face(c,A[:,:,[0,2,1]],B[:,:,[0,2,1]],w)
    for sg in (-1,1):
        j=J[f'shutter{sg:+}'];q=Q[f'key{sg:+}'];t=j['tri']-1.1*Y
        faces[str(sg)]=dict(
            proper_planar_signed_cap_W24_against_raised_shutter_mm2=workface(q['tri']+12.8*Z,t,24.),
            shutter_to_inner_W16_fixed_rail_mm2=workface(t,G[f'inner-rail{sg:+}']['tri'],16.),
            shutter_to_outer_W24_fixed_rail_mm2=workface(t,G[f'outer-rail{sg:+}']['tri'],24.),
            continuous_V_separating_bound_at_proxy_low_shutter_only_mm=float(j['bb'][0,1]-q['bb'][1,1]))
        assert faces[str(sg)]['proper_planar_signed_cap_W24_against_raised_shutter_mm2']>1.5
    # Frame, source locks and shutter only; known guide/hinge fitting pairs are explicitly waived.
    total_loaded={}
    for step in np.linspace(16.4,0,165):
        z=round(float(step),8)
        p=o.moved(Q,z*Z)
        v=a.observe(c,p,withall|K|T|J|p,allowed,limit=10)
        if v:total_loaded[str(z)]=v
    assert not total_loaded
    cutoff={}
    for lift in (0.,.1,.4,.5,.6,.8,.9,1.,1.1,1.2,1.25):
        L=o.moved(J,-lift*Y)
        # Full tray (held) follows the probe geometry in this artificial height challenge.
        M=o.moved(T,-lift*Y)
        b=B(a,o,c,L,{}, {},Q)
        live=a.observe(c,L,withall|K|L|qpark,allowed,limit=4)
        deck_geometry=S.compact(a,s,m,d)
        # Native rails' fixed upper plane is V44+d and native moving feet translate by lift.
        assert abs(float(deck_geometry['b8']['bb'][1,1])-(44+d))<1e-10
        cutoff[str(lift)]=dict(feet_air_gap_to_stationary_bed_mm=lift,
            actual_hard_witness_between_probe_and_tray_if_held_together=a.observe(c,L,M,allowed,limit=4),
            all_key_steps_clear_of_both_shutters=not b,
            first_lost_bolt_path=b[:1],park_if_no_tray=live)
    assert cutoff['0.4']['all_key_steps_clear_of_both_shutters']
    offseat_all={}
    for step in np.linspace(16.4,0,165):
        z=round(float(step),8)
        p=o.moved(Q,z*Z)
        v=a.observe(c,p,withall|K|o.moved(T,-.4*Y)|o.moved(J,-.4*Y)|p,allowed,limit=10)
        if v:offseat_all[str(z)]=v
    offseat_world_hard=a.observe(c,o.moved(T,-.4*Y)|o.moved(J,-.4*Y),withall|K|qpark,allowed,limit=10)
    assert not offseat_all and not offseat_world_hard
    assert not cutoff['1.1']['all_key_steps_clear_of_both_shutters']
    # If the proxy shutter is able to rebound after closing, extraction is obstructed too.
    n=Oonly(J,1)
    raised=o.moved(n,-1.1*Y)
    rebound=a.observe(c,raised,Q|K|withall,allowed,limit=5)
    blocked_on_reopening=answers['10']['last']
    fo={}
    for gname,j0 in G.items():
        if '-pin' not in gname:continue
        side=-1 if gname.startswith('outer') else 1
        o0=filter_axis(j0,withall|J,side*Z,0.,8.)
        witness={}
        for dx in np.linspace(8.,0.,17):
            P=o.moved({gname:j0},float(dx)*side*Z)
            bad=a.observe(c,P,o0,allowed,limit=2)
            if bad:witness[str(dx)]=bad
        fo[gname]=dict(every_other_guide_in_place=True,axial_test_W_mm=[8.,0.],
                       hard_interference_nonmating=witness)
    path={}
    for sg in (-1,1):
        part=Oonly(J,sg)
        for nm,axis in (('outside-U',sg*X),('positive-W',Z),('negative-W',-Z),('above-V',-Y),('below-V',Y)):
            W={}
            for dv in np.arange(.5,24.01,.5):
                I=o.moved(part,float(dv)*axis)
                b=a.observe(c,I,withall|K|qpark|Oonly(J,-sg),allowed,limit=2)
                if b:W=dict(distance_from_seated_mm=float(dv),hits=b);break
            path[f'{sg}:{nm}']=W or dict(no_hit_only_to_mm=24.)
    subassembly={}
    for sg in (-1,1):
        n=f'probe{sg:+}';p={n:J[n]};j={f'shutter{sg:+}':J[f'shutter{sg:+}']}
        for tag,unit in (('probe+W',Z),('probe-W',-Z),('bare-slider-outside-U',sg*X)):
            A0=p if tag.startswith('probe') else j
            rest={k:q for k,q in J.items()if k not in A0 and (tag.startswith('probe') or k!=n)}
            Obs=withall|K|qpark|rest
            first={}
            for step in np.arange(.5,40.01,.5):
                b=a.observe(c,o.moved(A0,float(step)*unit),Obs,allowed,limit=3)
                if b:first=dict(distance_from_seated_mm=float(step),hits=b);break
            subassembly[f'{sg}:{tag}']=first or dict(no_nonmating_hit_only_to_mm=40.)
    rotations={}
    L=o.moved(J,-1.1*Y)
    for angle in np.linspace(0.,60.,25):
        H=keep(o,a,c,m,d,float(angle))
        b=a.observe(c,L,H|withall|qpark|L,allowed,limit=10)
        if b:rotations[str(angle)]=b
    assert not rotations
    return dict(native_four_arm_fixed_fixture_parts=len(F),cassette_pinned_8parts=len(T),
        source_guide_and_32002_mating_map={k:sorted(v)for k,v in sorted(g.items())},
        real_mesh_fixed_guide_hits=root,fixed_W_faces_mm=[16.,24.],source_rail_to_latch_tower_anchors=[[32,8],[32,32],[-32,8],[-32,32]],
        new_W_only_inner_outer_constraints_at_005mm_and_remaining_U_motion=slots,
        geometric_four_column_status_table=answers,real_block_cap_and_return_plane_areas_mm2=faces,
        loaded_key_and_rails_full_path_hard_contacts=total_loaded,
        shutter_to_fixed_above_rail_tray_cases=cutoff,unloaded_rebound_when_already_closed=rebound,
        true_offseat_04_original_tray_and_added_sliders_against_full_stationary_background=offseat_world_hard,
        true_offseat_04_both_keys_closing_against_full_scene=offseat_all,
        loads_can_be_zero_on_both_seat_planes_despite_165_clear_closed_key_samples=True,
        reverse_cutoff_from_closed_W0_plus_W_at_raised_shutter=blocked_on_reopening,
        one_pin_at_a_time_8mm_guide_service_from_center_corridor=fo,
        shutter_removal_without_uninstalling_any_obstacles_straight_probe_only=path,
        both_empty_shutters_vs_open_keep_sampled_hits=rotations,
        local_probe_disassembly_and_bare_shutter_after_probe_removal=subassembly,
        direct_9L_empirical_mesh_not_a_mounted_spring=spring_trial(a,c,m,d,h,withall),
        spring_install_and_full_U_capture_not_completed=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    arg=p.parse_args()
    o,S,a,s,c,m,H,R5=setup(arg.root,arg.base,arg.stock)
    H.update(spring_assets(m,arg.stock or arg.root/'five-cad-next/baseline-c5835d',c.P.T0))
    stations={str(h):one(o,S,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    out=dict(status='HOLD; imposed two physical shutter states can distinguish latch passages but do not establish two loaded beds',
       parent_open_bed_manifest=OPEN,native_assets=H,known_native_R5_sha256=a.R5,
       output_keys_are_not_machine_commands=True,hardware_commands=0,
       native_added_candidate_BOM={'32316':2,'6558':2,'11478':4,'32002':12},
       tested_only_independent_fixed_setup_at_zero_roll_q0=stations,
       required='Physical and independently biased in-series sensing of two lower support reactions, not cassette height or keeper position; unloaded return must not surrender independent custody.')
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
