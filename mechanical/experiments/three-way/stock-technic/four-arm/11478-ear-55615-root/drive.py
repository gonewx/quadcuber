#!/usr/bin/env python3
"""One paired 16/80 OEM crank group for isolated relocated fixture; not powered."""
import argparse,hashlib,io,json,math,subprocess,zipfile
from pathlib import Path
import numpy as np
import preload as P
import relocated as R
import flat as F
X,Y,Z=np.eye(3)
B=76.; C=16.; LINK=80.; U=112.
FACT='mechanical/experiments/three-way/stock-technic'
AXLE=FACT+'/four-arm/wing-r8/oem/50451.zip'
SERVO=FACT+'/turntable/correction/wide-full-fit/turntable-wide-reaction-candidate.mpd'
DATUM=FACT+'/turntable/correction/geekservo-male-datum-proof.json'

def gear(m,stock):
    def blob(n):return subprocess.check_output(['git','-C',str(stock),'show',f'{P.T0}:{n}'])
    H={}
    for n in (AXLE,SERVO,DATUM):
        b=blob(n);H[n]=hashlib.sha256(b).hexdigest()
        if n.endswith('zip'):
            with zipfile.ZipFile(io.BytesIO(b))as z:
                for k in z.namelist():
                    if k.endswith('.dat'):m.files.setdefault(k.split('/',1)[1],z.read(k).decode('utf-8-sig').splitlines())
        else:
            if n.endswith('.mpd'):
                name=None
                for l in b.decode().splitlines():
                    if l.startswith('0 FILE '):
                        name=l[7:].lower().replace('\\','/')
                        if name in m.files:name=None
                        elif name.endswith('.dat'):m.files[name]=[]
                    elif name in m.files:m.files[name].append(l)
            else: data=json.loads(b)
    assert data['shaft_Cross_nominal_male_length_mm']==5.6 and 'approximate' in m.files['geekservo.dat'][0]
    return H,data

def kin(h):
    d=B+h
    theta=math.asin((d*d+C*C-LINK*LINK)/(2.*d*C))
    t=C*math.sin(theta);r=C*math.cos(theta)
    b=math.sqrt(LINK**2-r**2)
    dh=C*math.cos(theta)+r*t/b
    assert abs((t+b)-d)<1.e-8
    return theta,t,r,dh

def made(m,h,joiner=True,site=96.):
    A=R.build(m,h);K={};theta,dy,dx,_=kin(h)
    # Reclocking old servo is hypothetical. The stock crank arms in two W levels
    # have diametrically opposed kinematic points on one keyed native shaft.
    def mk(id,n,o,F=np.eye(3)):
        assert np.linalg.det(F)>.9999
        o=np.asarray(o,float)
        K[id]=dict(name=n+'.dat',tri=m.mesh(n+'.dat')*.4@F.T+o,origin=o,rotation=F)
    Wpin=np.column_stack([Z,X,Y]);Vbeam=np.column_stack([Y,Z,X])
    drive=F.rz(math.degrees(theta))@Wpin
    join=F.rz(math.degrees(theta))
    mk('shared-OEM-16L-shaft','50451',[site,0,0],drive)
    if joiner:mk('actual-OEM-shaft-joiner','59443',[site,0,64.],join)
    for s in (-1,1):
        P0=np.array([site,0.,s*10.]);D=np.array([s*dx,s*dy,0.]);E=P0+D
        J=E+6.*s*Z;T=np.array([site,s*(B+h),s*16.]);lv=(T-J)/LINK
        cr=np.column_stack([np.cross(Z,D/C),Z,D/C])
        lk=np.column_stack([np.cross(Z,lv),Z,lv])
        mk(f'signed-{s}:32056-crank','32056',P0,cr)
        mk(f'signed-{s}:80mm-link','32525',(J+T)/2,lk)
        mk(f'signed-{s}:crank-link-key','3705',E+s*4.*Z,drive)
        for w in (6.,22.):
            mk(f'signed-{s}:crank-link-key-bush-{w:g}','32123a',E+(w-10.)*s*Z,join)
        mk(f'signed-{s}:receiver-2780','2780',[site,s*(B+h),s*20.],Wpin)
        mk(f'signed-{s}:input-bearing','32316'if site==96. else '43857',
           [112. if site==96. else 116.,0.,s*40.],Vbeam)
        mk(f'signed-{s}:fixed-43857-pin-to-root','2780',[120.,0.,s*36.],Wpin)
        for w in (6.,46.):
            mk(f'signed-{s}:shaft-location-washer-{w:g}','32123a',[site,0.,s*w],join)
    return A,K

def ignore_both(k,j):
    for a,b in ((k,j),(j,k)):
        if a=='shared-OEM-16L-shaft'and ('shaft-location-washer' in b or '32056-crank' in b or 'input-bearing'in b or b=='actual-OEM-shaft-joiner'):return True
        if 'crank-link-key' in a and any(r in b for r in ('32056-crank','80mm-link','crank-link-key')) and a.split(':')[0]==b.split(':')[0]:return True
        if 'receiver-2780'in a and ('80mm-link'in b or 'rigid-32278-U-bridge' in b):return True
        if 'fixed-43857-pin-to-root'in a and ('input-bearing'in b or 'full-height-moving-root' in b):return True
    return False

def verify(m,h,site=96.):
    A,K=made(m,h,site=site);V={**A,**K};out=[];done=set()
    keys=list(V);L=np.asarray([z['tri'].min((0,1))for z in V.values()]);H=np.asarray([z['tri'].max((0,1))for z in V.values()])
    for k,z in K.items():
        T=z['tri'];l,h=T.min((0,1)),T.max((0,1))
        js=np.flatnonzero(np.all(np.minimum(h,H)-np.maximum(l,L)>1.e-7,axis=1))
        for j in js:
            other=keys[j];v=V[other];pair=frozenset((k,other))
            if k==other or pair in done or ignore_both(k,other):continue
            done.add(pair)
            w=P.strict(T,v['tri'])
            if w:
                out.append(dict(new=k,other=other,new_oem=z['name'],other_oem=v['name'],**w))
                if len(out)>=20:return out
    return out

def fit_trials(m):
    A,V=made(m,0.);D={**A,**V}
    result={}
    for k,shifts,reservations in [
        ('shared-OEM-16L-shaft',np.linspace(0.,64.,129),['actual-OEM-shaft-joiner']),
        ('actual-OEM-shaft-joiner',np.linspace(0.,17.,35),[]),
        ('signed--1:receiver-2780',np.linspace(-16.,0.,33),[]),
        ('signed-1:receiver-2780',np.linspace(0.,16.,33),[])]:
        T=V[k]['tri'];hits=[];n=0
        for d in sorted(shifts, key=lambda x:-abs(x)):
            Q=T+float(d)*Z
            for q,v in D.items():
                if q==k or q in reservations or ignore_both(k,q):continue
                w=P.strict(Q,v['tri'])
                if w:
                    n+=1
                    if len(hits)<4:hits.append(dict(travel_away_from_seat_mm=float(d),other=q,**w))
        result[k]=dict(samples=len(shifts),range_shift_W_mm=[float(min(shifts)),float(max(shifts))],
            isolated_feed_hits=n,earliest_sample_hits=hits,named_intended_interference_pairs_outside_this_proof=True,
            predetermined_root_parts_not_removed=True,simultaneous_case_installation_not_claimed=True)
    return result

def real_case_ear_trial(m):
    # Same Technic ear-pin strategy as native original machine, rotated for W input.
    # 64179 case plate proposed, its actual connection to bearing root remains unproven.
    rim=m.mesh('64179.dat')*.4+[92.,12.,64.]
    mate={}
    for u in (76.,108.):
        p=m.mesh('6558.dat')*.4@m.m.LPIN_SHORT_Y.T+[u,4.,88.]
        # The positive-V case support layer spans 8...16, exact pair of true
        # pin centres at a 32mm interval. Intended real pin/ear interaction not measured.
        mate[str(u)]=dict(real_pin_envelope=[p.min((0,1)).tolist(),p.max((0,1)).tolist()],
                          actual_stock_platform_lip_crossing_nominal=P.strict(p,rim))
    trial={}
    close=[]
    for h in (0.,13.25,16.):
        A,B=made(m,h);rows={**A,**B}
        bad={}
        for k,z in rows.items():
            w=P.strict(rim,z['tri'])
            if w:bad[k]=w
            if h==0. and z.get('group')in ('root','stator','nonrotating'):
                T=z['tri']
                margin=float(np.maximum(rim.min((0,1))-T.max((0,1)),T.min((0,1))-rim.max((0,1))).max())
                close.append([margin,k])
        trial[str(h)]=bad
    A,B=made(m,0.);rows={**A,**B}
    approach={}
    for t in reversed(np.linspace(0.,20.,41)):
        bad={}
        for k,z in rows.items():
            w=P.strict(rim+t*Z,z['tri'])
            if w:bad[k]=w
        if bad:approach[str(float(t))]=bad
    servo_origin=np.array([92.,0.,88.]);T=np.column_stack([X,Z,-Y])
    body=m.mesh('geekservo.dat')*.4@T.T+servo_origin
    return dict(native_case_ear_plate_part='64179.dat',OEM_ears_use_existing_native_6558_stacking_direction=True,
                actual_oem_ear_plate_world_at_mm=[92.,12.,64.],ear_hole_centres_and_pins_mm={u:[float(u),4.,88.]for u in mate},
                verified_condition_pinned_least_case_bounds_model_not_accepted_housing=[body.min((0,1)).tolist(),body.max((0,1)).tolist()],
                servo_outer_contour_input_axis_only_mm=[96,0.,72.4],
                male_shaft_assumed_variant_only_nominal_overlap_mm=5.2, actual_user_servo_not_identified_or_measured=True,
                two_case_ear_pin_fit_interfaces=mate,
                closest_actual_fixed_body_AABB_to_case_plate=sorted(close)[:4],
                true_plate_unexpected_compound_collisions=trial,
                true_plate_plusW_approach_samples=41,true_plate_W_approach_envelope_witnesses=approach,
                no_authorization_to_hold_servo_by_the_drive_shaft=True,
                direct_bearing_boxing_not_achieved='Existing bearing hole W-direction rows U96/104/112/120/128,V0,W±40. The proposed frame front true V-direction ear-side row, U76/U108,V12,W40, does not share those axes. U offsets are 4 mod 8; with 12mm vertical offset and 48mm deep ear datum, a one-piece straight standard 8mm beam between those named seats cannot land. The independent anchored bracket remains unresolved; no motor installed.',
                expected_later_assessment=['exact factory variant and case shoulder position','OEM pin/ear seating and use gauge',
                                           'anchor both ear bolts independently to torque frame','power wire through whole arm range',
                                           'reverse unloaded motor with actual independent travel sense','strict positive lock or other verified custody before load'])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--base',required=True,type=Path);ap.add_argument('--stock',required=True,type=Path)
    a=ap.parse_args();m,H=P.load(a.base,a.stock);I,dat=gear(m,a.stock)
    angles={}
    bad={}
    for h in (0.,.25,1.,3.3125,6.625,9.9375,12.,13.25,14.,16.):
        t,y,x,J=kin(h);w=verify(m,h)
        angles[str(h)]=dict(output_each_side_V_abs_mm=B+h,ideal_crank_angle_deg=math.degrees(t),
           signed_intrinsic_crank_radius16mm_and_link_length80_native_true=True,real_pin_positions_UV_pos_arm=[96.+x,y],physical_gross_Bore_receiver_world_UVW=[96.,B+h,24.],
           mechanical_inverse_torque_jacobian_mm_per_rad_per_side=J,
           modelled_servo_angle_not_original_actual_pwm=True)
        if w:bad[str(h)]=w
    A,K=made(m,0.)
    bad0=verify(m,0.,site=112.)
    h_scan=np.arange(0.,16.01,.25)
    sweep={str(float(h)):verify(m,float(h))for h in h_scan}
    clear_cent=[h for h,result in sweep.items()if not result]
    axis=K['shared-OEM-16L-shaft']['tri'];S=K['actual-OEM-shaft-joiner']['tri']
    s0,s1=[float(z)for z in [S[...,2].min(),S[...,2].max()]]
    axle=float(axis[...,2].max())
    about=(math.degrees(kin(13.25)[0]-kin(0.)[0]))
    data=dict(status='HOLD: one geometric Geekservo-to-dual-32056 engine candidate, no PWM, powered or load release',
         sources=[P.G.BASE,P.T0],asset_zip_hashes=H,other_native_records_fingerprint=I,
         travel_model_by_state_mm=angles, native_unmated_hard_pair_witnesses=bad,
         earlier_occupied_U112_insert_and_original_frame_negative_kept=bad0,
         whose_real_U96_receiver_w_holes_mm='True unused U96 hole on 11L gross crossbar, separate from U112/U120 corner pins (same native W-axis).',
         input_bearing_to_actual_new_root_detail='Genuine full thickness 32316 along U, endpoints/slots U96 and U120 share W directed mounting; root through U120 32525 true center V0 and stock pin.',
         strict_finite_sample_mesh_sweep_gross_forward_or_reverse=sweep,
         largest_grid_sample_gross_with_clear_link_mesh_mm=float(max(map(float,clear_cent)))if clear_cent else None,
         exact_additional_positive_physical_stop_and_case_hold_untested=True,
         local_sampled_geometry_h16_minus_requested_h13p25_mm=2.75, derived_joint_angle_span_deg=about,
         exact_connector_stage_straight_paths_fixed_ring_local_only=fit_trials(m),
         honest_original_family_motor_box_ear_seating_trial=real_case_ear_trial(m),
         reverted_direction_has_same_cad_path_not_proven_holding_power_loss=True,
         power_loss={'separate_actual_static_closure_confirmation_required':True,'no_native_lock_in_layout':True,
               'virtual_work_by_each_n_of_equal_symmetric_opening_or_closing_load_Nm':
                    [2.*kin(t)[3]/1000. for t in (0.,13.25)],
               'reverse_load_changes_sign':True,'existing_internal_servo_motor_holding_or_unpowered_worm_friction_not_assumed':True,
               'a_known_empty_opening_is_not_a_cube_support_permission':True},
         stock_coupling_and_Geekservo_input_boundary={'existing_input_family_name_from_pinned_datasheet':dat['datasheet_name'],
            'not_claimed_user_exact_variant':True,'true_59443_coupling_W_bounds_mm':[s0,s1],
            'actual_50451_axle_tip_W_mm':axle,'geometric_axle_body_overlap_before_chamfer_mm':axle-s0,
            'male_variant_datum_only_length_mm':dat['shaft_Cross_nominal_male_length_mm'],
            'hypothetical_servo_contact_shoulder_W_mm':s1,
            'uses_actual_shaft_support_pins_but_case_restraint_wire_sweep_and_loaded_whole_rotor_no_approval':True},
         nominal_assembly_order=['Place each stock 32316 rigid bearing against the actual U120 root face; its W hole centered at U96 stays clear of the lower original ring.',
             'Place upper and lower 32056 cross holes on the same OEM shaft at the two signed W levels and 180 degrees opposite. Side 59443 coupling comes after axial shaft feeding; retaining collar fit/withdrawal need explicit confirmation.',
             'Add each 80 mm 32525 using a real cross axle on the crank and a real W receiver pin into the existing outer level. Fit unpowered input/case only after isolated stages do not geometrically bind.',
             'No powered unit on shift; stock hard-stop, actuator case retention, torsional base reaction and safe idle latch remain distinct.'],
         extra_real_component_transforms_at_h0={k:{'o':z['origin'].tolist(),'R':z['rotation'].tolist(),'part':z['name']}for k,z in K.items()},
         old_hardware_untouched_no_on_machine_operations=True)
    assert len(sweep)==65 and all(not r for r in sweep.values()) and bad0
    assert all(not p['isolated_feed_hits']for p in data['exact_connector_stage_straight_paths_fixed_ring_local_only'].values())
    assert not any(data['honest_original_family_motor_box_ear_seating_trial']['true_plate_unexpected_compound_collisions'].values())
    assert data['honest_original_family_motor_box_ear_seating_trial']['closest_actual_fixed_body_AABB_to_case_plate'][0][0]>4.39
    print(json.dumps(data,sort_keys=True,indent=2))
if __name__=='__main__':main()
