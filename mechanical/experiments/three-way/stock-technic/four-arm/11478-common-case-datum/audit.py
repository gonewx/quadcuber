#!/usr/bin/env python3
"""OEM common case datum on the two true outer V32 mounting holes; local fixture."""
import argparse,json,math,itertools
from pathlib import Path
import numpy as np
import drive as D
import relocated as R
import preload as P
import geometry as G
import flat as F
from faces import face_area
X,Y,Z=np.eye(3)

def model(m,h,q=0.):
    A,K=D.made(m,h)
    # Only reconfigure the surplus positive-V, positive-W fixed spacer stack.
    del A['+1:fixed-stator-tie-W+1']
    del A['+1:fixed-stator-tie-W+1-washer-V34']
    new={}
    def part(id,n,P0,T=np.eye(3)):
        p=np.asarray(P0,float);assert np.linalg.det(T)>.9999
        new[id]=dict(name=n+'.dat',tri=m.mesh(n+'.dat')*.4@T.T+p,origin=p,rotation=T,group='stationary')
    vx=np.column_stack([Y,-X,Z])
    vz=np.column_stack([X,-Z,Y])
    uy=np.column_stack([Y,Z,X])
    lt=np.column_stack([Z,-Y,X])
    part('C-case-platform','64179',[92,12,64])
    for u in (76,108):
        part(f'C-case-ear-long-pin-{u}','6558',[u,4,88],m.m.LPIN_SHORT_Y)
    part('C-case-carried-axle-U','3708',[100,12,64])
    for u in (70,134):
        part(f'C-case-U-end-collar-{u}','32123a',[u,12,64],uy)
    part('C-U-bearing-crossblock','6536',[128,12,56],uy)
    for v in (4,20):
        part(f'C-32140-positive-plane-V{v}','32140',[104,v,48],lt)
    for w in (48,56):
        part(f'C-static-tie-V-W{w}','50451',[128,59,w],vx)
        for y in (-2,26):
            part(f'C-tie-32123a-W{w}-V{y}','32123a',[128,y,w],vz)
    part('C-tie-W48-middle-full-spacer','3713',[128,12,48],vz)
    for v in (44,60,76,92):
        part(f'C-tie-W56-62462-V{v}','62462',[128,v,56],vx)
    part('C-tie-W56-32123a-V110','32123a',[128,110,56],vz)
    return {**A,**K},new

def fit(a,b):
    for x,y in ((a,b),(b,a)):
        if x.startswith('C-case-ear-')and y=='C-case-platform':return True
        if x=='C-case-carried-axle-U' and (y.startswith('C-case-U-end-')or y=='C-case-platform'or y=='C-U-bearing-crossblock'):return True
        if x.startswith('C-static-tie-V-') and y.startswith(('C-U-bearing-crossblock','C-32140','C-tie-','+1:fixed-role-V','+1:fixed-stator-tie-W+1-')):return True
    return False

def hits(A,B,c=24,fit_pairs=False):
    M={**A,**B};K=list(M);lo=np.array([p['tri'].min((0,1))for p in M.values()]);hi=np.array([p['tri'].max((0,1))for p in M.values()])
    out=[];memo=set()
    for i,p in B.items():
        T=p['tri'];ids=np.flatnonzero(np.all(np.minimum(T.max((0,1)),hi)-np.maximum(T.min((0,1)),lo)>1.e-7,axis=1))
        for j in ids:
            w=K[j];q=M[w]
            if w==i or frozenset((i,w))in memo:continue
            memo.add(frozenset((i,w)))
            if fit(i,w)!=fit_pairs:continue
            hit=P.strict(T,q['tri'])
            if hit:
                out.append(dict(a=i,b=w,native=[p['name'],q['name']],**hit))
                if len(out)>=c:return out
    return out

def face(T):
    return T[...,[0,2,1]]

def pair(A,B,d):
    l,h=A.min((0,1)),A.max((0,1))
    v,w=B.min((0,1)),B.max((0,1))
    return float(np.maximum(l+d-w,v-h-d).max())

def assembly(M,N):
    out={}
    # Ear plate is a known unpowered ear platform and true case drawing is a datum
    # only. First axles/brackets on stand, then U frame, then press ears by true pins.
    trials=[('C-case-platform',X,(-1.,1.),16.,['C-case-ear-long-pin-76','C-case-ear-long-pin-108','C-case-carried-axle-U','C-case-U-end-collar-70','C-case-U-end-collar-134']),
            ('C-case-carried-axle-U',X,(-1.,1.),48.,['C-case-U-end-collar-70','C-case-U-end-collar-134','C-case-ear-long-pin-76','C-case-ear-long-pin-108']),
            ('C-static-tie-V-W56',Y,(1.,),48.,[])]
    for u in (76,108):
        trials.append((f'C-case-ear-long-pin-{u}',Y,(-1.,),16.,[]))
    trials.extend([
        ('C-case-U-end-collar-70',X,(-1.,),10.,['C-case-ear-long-pin-76','C-case-ear-long-pin-108']),
        ('C-case-U-end-collar-134',X,(1.,),10.,['C-case-ear-long-pin-76','C-case-ear-long-pin-108'])])
    for name,axis,signs,length,excluded in trials:
        if name not in N:continue
        nodes={**M,**N}
        for s in signs:
            row={}
            d0=np.linspace(0,length,int(2*length)+1)
            for d in reversed(d0):
                shift=d*s*axis
                for k,p in nodes.items():
                    if k in [name,*excluded] or fit(name,k):continue
                    if pair(N[name]['tri'],p['tri'],shift)>1.e-7:continue
                    w=P.strict(N[name]['tri']+shift,p['tri'])
                    if w:
                        row.setdefault(str(float(d)),{})[k]=w
            out[name+f':{s:+g}']=dict(sample_count=len(d0),first_from_outside=next(iter(row.items()),None),
                  blocked_sample_count=len(row),excluded_uninstalled_or_fitted_objects=excluded,
                  nominal_native_geometry_only=True)
    return out

def stages_of_ground_replacement(m):
    current,tracking=D.made(m,0.)
    M={**current,**tracking}
    A,B=model(m,0.)
    variant={**A,**B}
    axis='+1:fixed-stator-tie-W+1'
    old=M[axis]['tri']
    new=B['C-static-tie-V-W48']['tri']
    out={}
    stops=[f'+1:fixed-role-V{y}-beam'for y in (32,104)]
    old_stack=[k for k in M if k.startswith('+1:fixed-stator-tie-W+1-spacer')]
    expected={*stops,*old_stack,'+1:fixed-stator-tie-W+1-washer-V34','+1:fixed-stator-tie-W+1-washer-V110',axis}
    for stage,T,L in [('remove_3708_along_plusV',old,88.),('insert_50451_along_minusV',new,120.)]:
        blockers={}
        # Both original retaining rings are the only removed retainers; spacer/stock frames
        # stay at their model coordinates, need a real temporary support in fabrication.
        A0={k:z for k,z in M.items()if k not in expected}
        for y in np.arange(0.,L+.001,.5):
            d=float(y)*Y
            for k,z in A0.items():
                if pair(T,z['tri'],d)>1.e-7:continue
                r=P.strict(T+d,z['tri'])
                if r:blockers.setdefault(str(float(y)),{})[k]=r
        out[stage]=dict(axial_mm=L,sampled_increment_mm=.5,total_hard_pairs=len(blockers),first_interval_sample_if_any=next(iter(blockers.items()),None),
                       known_seat_fit_and_two_removed_bushes=list(sorted(expected)),actual_axial_support_between_removal_and_installation_not_assumed=True)
    for v in (20,4):
        k=f'C-32140-positive-plane-V{v}';T=B[k]['tri']
        deferred={'C-case-platform','C-case-carried-axle-U','C-case-U-end-collar-70','C-case-U-end-collar-134',
                  'C-case-ear-long-pin-76','C-case-ear-long-pin-108','C-tie-32123a-W48-V-2','C-tie-32123a-W56-V-2'}
        if v==20:deferred|={'C-32140-positive-plane-V4','C-tie-W48-middle-full-spacer','C-U-bearing-crossblock'}
        proxies={j:z for j,z in variant.items()if j not in deferred|{k} and not fit(k,j)}
        hits={}
        for d0 in reversed(np.linspace(0,16,33)):
            d=-d0*Y
            for j,z in proxies.items():
                if pair(T,z['tri'],d)>1.e-7:continue
                w=P.strict(T+d,z['tri'])
                if w:hits.setdefault(str(float(d0)),{})[j]=w
        out[f'fit_V{v}_32140_first_then_ear_platform']=dict(total_hard_samples=len(hits),first=next(iter(hits.items()),None),
                sample_step_mm=.5,true_existing_fitted_axle_exclusions=True,uninstalled_later=sorted(deferred))
    controls={}
    for k in stops+old_stack+['+1:fixed-stator-tie-W+1-washer-V110']:
        controls[k]=bool(np.array_equal(M[k]['tri'],variant[k]['tri']))
    for k,b in controls.items():assert b,k
    return dict(staged_paths=out,actual_original_guide_and_spacer_geometry_unchanged=controls,
        old_front_washer_same_absolute_plane_additive_below_it=True,
        old_front_washer_same_coordinates_and_shape_at_1e_n9_mm=bool(np.allclose(M['+1:fixed-stator-tie-W+1-washer-V34']['tri'],variant['C-tie-32123a-W48-V26']['tri'],atol=1.e-9,rtol=0.)),
        old_front_washer_max_abs_coordinate_difference_mm=float(np.max(np.abs(M['+1:fixed-stator-tie-W+1-washer-V34']['tri']-variant['C-tie-32123a-W48-V26']['tri']))),
        old_3708_nominal_span_mm=float(np.ptp(old[...,1])),actual_old_3708_V_range=[float(old[...,1].min()),float(old[...,1].max())],
        new_50451_V_range=[float(new[...,1].min()),float(new[...,1].max())],
        this_is_a_replacement_not_two_overlaid_axles=True,not_an_actuation_stroke_or_power_off_lock_confirmation=True)

def neighbor_cases(m):
    z={h:model(m,h)for h in (0.,13.25)}
    out={}
    for h0 in (0.,13.25):
        A,B=z[h0]
        for h1 in (0.,13.25):
            AA,BB=z[h1]
            for other in ('F','B','L'):
                # Existing independently verified motion not re-proven here. This is the new
                # mount addition plus unchanged parts, at four shoulders; no motor cable hull.
                F={k:dict(v,tri=v['tri']@R.ARMS[other].T)for k,v in {**AA,**BB}.items()}
                details={}
                for where,C,N in [('R_new_mount_vs_peer',B,F),('peer_new_mount_vs_R',BB,{**A,**B})]:
                    possible=[]; ids=list(N)
                    lo=np.array([p['tri'].min((0,1))for p in N.values()])
                    hi=np.array([p['tri'].max((0,1))for p in N.values()])
                    for k,b in C.items():
                        T=b['tri'] if where.startswith('R')else b['tri']@R.ARMS[other].T
                        maybe=np.flatnonzero(np.all(np.minimum(T.max((0,1)),hi)-np.maximum(T.min((0,1)),lo)>1.e-7,axis=1))
                        for i in maybe:
                            p=N[ids[i]]
                            w=P.strict(T,p['tri'])
                            if w:possible.append([k,ids[i],w])
                            if len(possible)>=8:break
                        if len(possible)>=8:break
                    details[where]=possible
                out[f'R{h0:g}_{other}{h1:g}']=details
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path);a=p.parse_args()
    m,H=P.load(a.base,a.stock);D0,dat=D.gear(m,a.stock)
    S,K=model(m,0.)
    support={}
    casesurf=K['C-case-platform']['tri']
    for y,v in [(4,8),(20,16)]:
        T=K[f'C-32140-positive-plane-V{y}']['tri']
        f=face_area(face(casesurf),face(T),v)
        q={str(d):P.strict(casesurf+[0,d,0],T)for d in (-.25,0.,.25)}
        support[str(v)]=dict(stock_case_flank_pressure_area=f['triangle_patch_area_sum_mm2'],
                  signed_case_W_axis_tilt_about_nominal_servo_line={
                     str(d):P.strict((casesurf-[96.,0.,0.])@F.rz(d).T+[96.,0.,0.],T)for d in (-.25,.25)},
                  straight_V_probe_real_mesh=q, plane_abs_V_mm=v, local_support_W_arm_from_U_axle=16.)
    # Only the newly created case joint and support are under test. Static linkage rotation is an ideal model.
    local={str(h):hits(*model(m,h))for h in (0.,.25,3.3125,6.625,9.9375,13.25,16.)}
    saved={n:dict(part=z['name'],o=z['origin'].tolist(),rot=z['rotation'].tolist())for n,z in K.items()}
    out=dict(status='HOLD: common OEM ear-platform datum and two-sided structural contacts; not installed, no powering or cube custody',
             inputs=[G.BASE,P.T0], OEM_hashes={**H,**D0},
             unchanged_R_L_axes_receiver_h_limit='original independent four-arm U160 ring positions; U96 opposed gross pickup at unchanged 13.25 mm target; no loaded state',
             appropriate_existing_primary_fixed_beam='V32 U128 true circular V row at W48, W56. W48 stock 3708 removed and longer 50451 used at same line; no overlap/double axle.',
             real_case_support_opposite_flanks=support,case_to_new_common_datum_q0_assembly_paths=assembly(S,K),
             unloaded_h_sampling_with_new_ear_support_vs_original_pinned_mates=local,
             live_h0_expected_stock_bore_intersections_are_reported_separately=hits(S,K,fit_pairs=True),
             preexisting_W48_axle_replacement_and_old_ground_stop_preservation=stages_of_ground_replacement(m),
             isolated_same_pitch_four_arm_zero_angle_two_neighbor_open_closed_cases=neighbor_cases(m),
             geometry_use_maintenance_reverse_order_with_fixture_support=[
                 'Support no-load isolated unit; disconnect motor and pull only its two ear pins, without treating rough native motor envelope as service evidence.',
                 'Remove the two nominal U shaft bushes outward, then U shaft with case plate independently supported; move 64179 back out along -U (same clear mesh path reversed).',
                 'Remove V-minus washers at stack: before lower V20 is released first clear V4 upper plate, middle 3713/6536 and maintain V32 and V104 fixed. Only modeled subassembly motions are revisited.',
                 'Remove the nominal V-end bush retention and independently support all original coaxial spacers, then withdraw 50451 +V along surveyed path; return 3708 along same original path and replace old collars. Static holding force, exact positive locking and complete powered service sequence are not certified.'],
             CAD_floor_and_power_is_not_included=True,
             two_static_signs_are_different_requirements={
                'case_roll_about_its_U_pivot':'case has ±V normal stops at W48, 16 mm aft lever line from W64; nominal plain axle in genuine factory side bores does not supply friction holding',
                'case_torque_about_output_W':'U-spaced case plate bores on a U pin accept geometric radial reactions. Positive case-to-V32 support still requires captured axial V ties in both senses, round axle with 32123a not hard positive retention.',
                'fault_and_power_loss':'No load support or gearbox holding claim. A real separately proven lock or other custody must be present before any power loss/transfer. No case shaft or actual wires model accepted.'},
             candidate_transforms_h0=saved)
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
