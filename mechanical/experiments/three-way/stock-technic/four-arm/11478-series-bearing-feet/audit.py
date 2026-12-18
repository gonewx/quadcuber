#!/usr/bin/env python3
"""Native series-bearing shoes and geometric independent backup; no loaded-release claims."""
import argparse, hashlib, importlib.util, io, json, subprocess, zipfile
from pathlib import Path
import numpy as np
GATE='12daf1bd965741e4784a5631eecd7a895e521e1250cb69af36c3b5f1b11a2230'
ASSET='mechanical/experiments/three-way/stock-technic/in-hand/five-89953-soft-shock-source.zip'
X,Y,Z=np.eye(3)

def open_parent(root):
    p=root/'qc-four-arm-11478-independent-bed-gates'
    assert hashlib.sha256((p/'SHA256SUMS').read_bytes()).hexdigest()==GATE
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert h==hashlib.sha256((p/n).read_bytes()).hexdigest()
    spec=importlib.util.spec_from_file_location('parent_gates',p/'audit.py')
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);return g

def spring_native(m,stock,S):
    raw=subprocess.check_output(['git','-C',str(stock),'show',f'{S}:{ASSET}'])
    with zipfile.ZipFile(io.BytesIO(raw))as z:
        for n in z.namelist():
            m.files.setdefault(n.split('/',1)[1],z.read(n).decode('utf-8-sig').splitlines())
    # Upper cylinder at 0, lower piston eye at native 110 LDU in the OEM uncompressed pose.
    coords={v[-1]:float(v[3])*.4 for v in (l.split()for l in m.files['89953.dat'] if l.startswith('1 '))}
    assert coords['4254.dat']-coords['4255.dat']==44.
    return hashlib.sha256(raw).hexdigest(),coords

def inner_rot(s):
    # Standard global V down. Both moving / fixed eyes parallel U, original axis +V.
    return np.column_stack([-s*Z,Y,s*X])

def shoes(a,d,q,span=False):
    # Actual primary footprint: two distinct outer zones of the rear tray beam at W=-8.
    # Retain existing lower 32524 land pair; pressure shoes are separate, not tray-height probes.
    Z0={}
    for s in (-1,1):
        v=d+39.6+q[s]; l=d+80.
        key=f'{s:+}:'
        Z0[key+'shoe']=a.shape(a.M,'32316' if span else '43857',[s*16,v,0. if span else -12.],np.column_stack([-Y,X,Z]))
        Z0[key+'case']=a.shape(a.M,'4255',[s*24,v,-8.],inner_rot(s))
        Z0[key+'piston']=a.shape(a.M,'4254',[s*24,l,-8.],inner_rot(s))
        Z0[key+'upper-pin']=a.shape(a.M,'2780',[s*20,v,-8.])
    return Z0

def mounts(a,o,s,d):
    O={};fit={}
    h0=d==20.; l=d+80.
    # Crossbeam anchored in the same four-corner R5 underframe, but NOT into either backup landing rail.
    center=120.
    O['series-new-32525-W-8']=a.shape(a.M,'32525',[0,center,-8.],s.BM)
    for side in(-1,1):
        tag=f'{side:+}:'
        y=112.-(4. if h0 else 8.)
        O[tag+'base-V-pin']=a.shape(a.M,'2780',[16*side,124,-8.],s.AX)
        fit[tag+'base-V-pin']={'series-new-32525-W-8',f'under-eye-U{16*side:+}'}
        uc=32*side
        # Tower centres adjusted to the exact grid between its real bearings, no 4 mm translation of an axle hole.
        O[tag+'bottom-tower']=a.shape(a.M,'43857',[uc,104. if h0 else 108.,-8.],np.column_stack([Z,X,Y]))
        O[tag+'bottom-pin']=a.shape(a.M,'2780',[28*side,l,-8.])
        fit[tag+'bottom-pin']={tag+'bottom-tower',tag+'piston'}
        O[tag+'base-eye']=a.shape(a.M,'15100',[40*side,y,-8.],np.diag([-side,1.,-side]))
        fit[tag+'base-eye']={tag+'bottom-tower'}
        O[tag+'spacer']=a.shape(a.M,'32123a'if h0 else '3713',[40*side,114 if h0 else 112.,-8.],o.SP)
        if h0:
            O[tag+'backbone-V-pin']=a.shape(a.M,'6558',[40*side,114.,-8.],s.AX)
        else:
            O[tag+'backbone-V-pin']=a.shape(a.M,'3705',[40*side,112.,-8.],s.AX)
        fit[tag+'backbone-V-pin']={tag+'base-eye',tag+'spacer','series-new-32525-W-8'}
    return O,fit

def tilt(o,c,m,d,T,du,dv,dw,roll):
    R=c.F.rz(roll)
    # Tray centre only; no math rotation applied to stationary arm/frame.
    cp=np.array([0.,36.+d,0.])
    shift=np.array([du,dv,dw])
    out={}
    for k,p in T.items():
        t=(p['tri']-cp)@R.T+cp+shift
        out[k]=dict(p,tri=t,bb=np.array([t.min((0,1)),t.max((0,1))]))
    return out

def ang_keep(a,o,c,m,d,theta):
    return {f'keeper{z:+}':a.shape(m,'32316',[24*z,32.+d,0.],c.F.rz(z*theta)@o.TOV) for z in (-1,1)}

def allcase(A,o,S,a,s,c,m,R5,h,d):
    F,K,Q,T,f=A.scene(o,S,a,s,c,m,R5,h,d)
    M,g=mounts(a,o,s,d)
    jf=f|g
    for sg in(-1,1):
        jf[f'{sg:+}:upper-pin']={f'{sg:+}:case',f'{sg:+}:shoe'}
        jf[f'{sg:+}:piston']={f'{sg:+}:case'}
    park=o.moved(Q,16.4*Z)
    K60=ang_keep(a,o,c,m,d,60.)
    basehits=a.observe(c,M,M|F|K|park,jf,limit=20)
    assert not basehits
    # Original backup carries load whether the auxiliary primary is present or not.
    backup={f'land{u}':F[f'land{u}']for u in(-8,8)}
    shape0=shoes(a,d,{-1:0.,1:0.})
    true_load_paths={}
    for sg in(-1,1):
        z=f'{sg:+}:'
        area=lambda P,Q,V:a.local_face(c,P['tri'],Q['tri'],V)
        true_load_paths[z]=dict(
            rear_shoe_native_pressure_area_mm2=area(shape0[z+'shoe'],T['d-8'],36.+d),
            front_shoe_native_pressure_area_mm2=area(shape0[z+'shoe'],T['d8'],36.+d),
            fixed_eye_to_axial_spacer_mm2=area(M[z+'base-eye'],M[z+'spacer'],112. if h==0 else 108.),
            fixed_spacer_to_backbone_mm2=area(M[z+'spacer'],M['series-new-32525-W-8'],116.),
            backbone_to_R5_underlayer_mm2=area(M['series-new-32525-W-8'],F[f'under-eye-U{16*sg:+}'],124.),
            real_pin_throat_mating_witnesses={p:a.observe(c,{z+p:B[z+p]},B|M|F,{},limit=12)for p,B in
              (('upper-pin',shape0),('bottom-pin',M),('base-V-pin',M))})
        assert true_load_paths[z]['rear_shoe_native_pressure_area_mm2']>5
        assert true_load_paths[z]['front_shoe_native_pressure_area_mm2']==0.
        assert true_load_paths[z]['backbone_to_R5_underlayer_mm2']>1.
    lat=[]
    for typ in (False,True):
        for q in(-3.6,-3.2,-1.6,-.8,-.5,-.4,0.,.4,.8):
            P=shoes(a,d,{-1:q,1:q},typ)
            hits={}
            for guard in (0.,15.,30.,45.,60.):
                hb=ang_keep(a,o,c,m,d,guard)
                hits[str(guard)]=a.observe(c,P,P|M|F|hb|park,jf,limit=10)
            lat.append(dict(span='32316-both' if typ else '43857-rear',
                          hold_V_shift_mm=q,eye_spacing_mm=40.4-q,case_path=hits))
    short_all_clear=all(not r for p in lat if p['span']=='43857-rear' for r in p['case_path'].values())
    assert short_all_clear
    assert any(p['case_path']['0.0'] for p in lat if p['span']=='32316-both' and p['hold_V_shift_mm']==-3.6)
    at_contact=a.observe(c,shape0,shape0|M|F|K|T|park,jf,limit=20)
    assert not at_contact
    floats={}
    for lift in (0.,.05,.4,.8,1.2,3.6,3.7):
        wet=o.moved(T,-lift*Y)
        P=shoes(a,d,{-1:-min(lift,3.6),1:-min(lift,3.6)})
        faces={};fo={}
        for sg in(-1,1):
            k=f'{sg:+}:shoe'
            faces[k]=a.local_face(c,P[k]['tri'],wet['d-8']['tri'],36.+d-lift)
            fo[k]=a.observe(c,{k:P[k]},wet,{},limit=8)
        floats[str(lift)]=dict(both_old_stationary_feet_air_gap_mm=lift,
             compressed_eye_separation_mm=40.4+min(lift,3.6),
             nominal_shortening_from_true_free_pose_mm=3.6-min(lift,3.6),
             nominal_series_shoe_patch_areas_mm2=faces,
             no_measured_friction_jam_or_force_assumed=True,unintended_shoe_to_tray=fo)
    assert all(v>0 for v in floats['0.4']['nominal_series_shoe_patch_areas_mm2'].values())
    assert all(v==0 for v in floats['3.7']['nominal_series_shoe_patch_areas_mm2'].values())
    jam={}
    for sg in(-1,1):
        # Freeze one at its free pose. No extra seat or shared upper sensor can bypass physically.
        p=shoes(a,d,{-1:0.,1:0.}|{sg:-3.6})
        b={f'{sg:+}:shoe':p[f'{sg:+}:shoe']}
        vals={}
        for lift in(3.7,3.6,3.55,3.2,0.4,0.):
            vals[str(lift)]=a.observe(c,o.moved(T,-lift*Y),b,{},limit=10)
        assert not vals['3.7'] and vals['3.55']
        jam[str(sg)]=vals
    lower={}
    for name,retain in (('neither',()),('left_only',(-1,)),('right_only',(1,))):
        keep0={n:z for n,z in shape0.items()if int(n.split(':',1)[0])in retain}
        hits={}
        for drop in (0.,.02,.05,.4,1.):
            P=o.moved(T,drop*Y)
            hits[str(drop)]=a.observe(c,P,backup,{},limit=8)
        sever={n:pd for n,pd in keep0.items() if n.endswith(':shoe')}
        assert not a.observe(c,T,F|M|K60|sever|park,jf,limit=1)
        assert not hits['0.0'] and {r['b']for r in hits['0.02']}==set(backup)
        lower[name]={'released_primary_geometry':sorted(sever),
          'plane_hard_overtravel_test_same_backup_parts':hits,'assumed_test_load_applied_N':None}
    sample=[]
    for u,w in ((0.,0.),(-1.,-1.),(-1.,1.),(1.,-1.),(1.,1.)):
        for roll in(-.75,0.,.75):
            first=None;prev=None
            for dv in np.arange(-1.0,1.0001,.025):
                p=tilt(o,c,m,d,T,u,float(dv),w,roll)
                b=a.observe(c,p,backup,{},limit=6)
                if b:
                    first=dict(normal_shift_mm=round(float(dv),6),previous=prev,hard=b)
                    break
                prev=round(float(dv),6)
            assert first is not None
            sample.append(dict(hypothetical_U_W_mm=[u,w],hypothetical_roll_about_W_deg=roll,first=first))
    # Round pin connection around U is not an anti-pitch bearing; test altered bare shoe
    # as a permitted kinematic failure probe, never calibrate it as real loaded stiffness.
    pitch={}
    for sg in(-1,1):
        z=f'{sg:+}:'
        P=shape0[z+'shoe'];cp=np.array([16*sg,d+39.6,-8.])
        for deg in(-2.,-.5,0.,.5,2.):
            cc,ss=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
            r=np.array([[1.,0.,0.],[0.,cc,-ss],[0.,ss,cc]])
            t=(P['tri']-cp)@r.T+cp
            m0=dict(P,tri=t,bb=np.array([t.min((0,1)),t.max((0,1))]))
            pitch[f'{sg:+}:{deg}']=a.observe(c,{z+'shoe':m0},F|M|K|shape0|park,jf,limit=4)
    return dict(no_unexpected_stationary_hits=basehits,parked_nominal_native_pressure_shoe_scene=at_contact,
       compression_chain=true_load_paths,finite_89953_shift_and_keeper_pose_samples=lat,
       hypothetical_aligned_rigid_lift_vs_real_series_shortening=floats,
       one_independent_jammed_free_shoe_blocks_vertical_deposit_without_other_input=jam,
       backup_hard_drop_rejection_without_primary_force=lower,backup_test_signed_hypotheses_not_actual_tolerance=sample,
       native_single_pin_pitch_probes_without_tray=pitch,
       compression_chain_routes_to_known_R5_sole_V140=True,
       no_axial_positive_hold_is_physical_certification=True,
       h13_25_also_has_explicit_plain_3705_V_tie_without_positive_end_capture=h==13.25,
       motion_or_bolt_key_feedback_has_not_been_connected=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    z=p.parse_args();A=open_parent(z.root)
    o,S,a,s,c,m,H,R5=A.setup(z.root,z.base,z.stock);a.M=m
    asset,coords=spring_native(m,z.stock or z.root/'five-cad-next/baseline-c5835d',c.P.T0)
    H[ASSET]=asset
    stations={str(h):allcase(A,o,S,a,s,c,m,R5,h,d) for h,d in ((0.,20.),(13.25,32.))}
    out=dict(status='HOLD: statically rooted two rear first-contact shoes; unmeasured spring force, bearing pitch, front load distribution and lock linkage',
       source_parent_manifest=GATE,native_source_assets=H,spring_89953_subfile_native_axis_coords_mm=coords,
       real_floor_V_mm=140.,exact_4_previous_39790_unchanged=True,
       no_extra_sensors_or_added_drives=True,no_motor_commands=0,
       root_force_known_only_compression=True,
       alternate_hypothesis_one_side_jams_free_is_a_hard_failure_not_a_permission=True,
       station_held_zero_roll_q0=stations)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
