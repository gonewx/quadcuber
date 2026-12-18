#!/usr/bin/env python3
"""OEM paired gross V guide rigid-carrier coupon, separate from drive and local compliance."""
import argparse,itertools,json
from pathlib import Path
import numpy as np
import keeper as K
import preload as P
import flat as F
import geometry as G
X,Y,Z=np.eye(3)
EXT=13.25

def build(m,h=0.,q=0.,collars=(26.,46.)):
    a,b=K.keys(m,q);Q={**a,**b};add={}
    for k,p in Q.items():
        p['tri']+=float(k[:2])*h*Y;p['origin']+=float(k[:2])*h*Y;p['group']='carriage'
    for s in (-1,1):
        tag=f'{s:+d}:'
        beam=np.column_stack([s*Y,s*Z,X])
        angle=np.column_stack([-X,s*Z,s*Y])
        wpin=np.column_stack([Z,X,Y])
        vax=np.column_stack([s*Y,-s*X,Z])
        st=np.column_stack([X,s*Y,s*Z])
        vcollar=np.column_stack([X,-s*Z,s*Y])
        def put(id,n,o,A,which='carriage'):
            assert np.linalg.det(A)==1.
            pos=np.asarray(o,float)+(s*h*Y if which=='carriage' else 0.)
            add[tag+id]=dict(name=n+'.dat',tri=m.mesh(n+'.dat')*.4@A.T+pos,origin=pos,rotation=A,group=which)
        for u0,u1,g in [(48,40,-1),(96,104,1)]:
            del Q[tag+f'fixed-wall-tie-spacing-U{u0}-V76']
            elbow=np.column_stack([s*Y,g*X,np.cross(s*Y,g*X)])
            put(f'main-inboard-anchor-U{u1}','6536',(u0,s*76.,0.),elbow)
            put(f'main-inboard-anchor-W-axle-U{u1}','3707',(u1,s*76.,0.),wpin)
            for w in (-16,-8,8,16):
                put(f'main-inboard-tie-U{u1}-W{w}','3713',(u1,s*76.,w),np.eye(3))
            for w in (-30,30):
                put(f'main-inboard-half-U{u1}-W{w}','32123a',(u1,s*76.,w),np.eye(3))
        for t in (-1,1):
            put(f'rigid-32278-U-bridge-W{t:+d}','32278',(72.,s*76.,t*24.),beam)
            put(f'rigid-32140-two-key-points-W{t:+d}','32140',(120.,s*52.,t*32.),angle)
            for u in (112,120):
                put(f'rigid-corner-2780-U{u}-W{t:+d}','2780',(u,s*76.,t*28.),wpin)
            for y in (52,68):
                D=np.column_stack([t*Z,X,t*Y])
                put(f'carriage-V-bearing-V{y}-W{t:+d}','6536',(120.,s*y,t*40.),D)
                put(f'carriage-V-bearing-tie-V{y}-W{t:+d}','3705',(120.,s*y,t*36.),wpin)
                for ww in collars:
                    put(f'carriage-V-bearing-bush-V{y}-W{t:+d}-{ww:g}','32123a',(120.,s*y,t*ww),np.eye(3))
            put(f'fixed-V-guide-W{t:+d}','3708',(128.,s*72.,t*40.),vax,'stator')
            put(f'fixed-stator-tie-W{t:+d}','3708',(128.,s*72.,t*48.),vax,'stator')
            for y,n in [(52.,'62462'),(68.,'62462'),(84.,'62462'),(96.,'3713')]:
                # 62462 native long axis is X, native 3713 long axis Z.
                put(f'fixed-stator-tie-W{t:+d}-spacer-V{y:g}',n,(128.,s*y,t*48.),
                    vax if n=='62462' else vcollar,'stator')
            for y in (34.,110.):
                put(f'fixed-stator-tie-W{t:+d}-washer-V{y:g}','32123a',(128.,s*y,t*48.),vcollar,'stator')
        for y in (40,104):
            put(f'fixed-role-V{y}-beam','32278',(128.,s*y,0.),st,'stator')
    return Q,add

def intended(a,b):
    a,b=a[3:],b[3:]
    for u0,u1 in [(48,40),(96,104)]:
        if a==f'main-inboard-anchor-U{u1}' and b==f'fixed-wall-V-short-tie-U{u0}':return True
        if b==f'main-inboard-anchor-U{u1}' and a==f'fixed-wall-V-short-tie-U{u0}':return True
    for x,y in ((a,b),(b,a)):
        if x.startswith('main-inboard-anchor-W-axle')and y.startswith(('main-inboard-','rigid-32278')):return True
        if x.startswith('rigid-corner-2780-')and y.startswith(('rigid-32278','rigid-32140')):return True
        if x.startswith('carriage-V-bearing-tie-')and (y.startswith('carriage-V-bearing-')or y.startswith('rigid-32140')):return True
        if x.startswith('fixed-V-guide-')and y.startswith(('carriage-V-bearing-','fixed-role')):return True
        if x.startswith('fixed-stator-tie-')and y.startswith(('fixed-stator-tie-','fixed-role')):return True
    return False

def first(Q,A,dynamic_only=False):
    hits=[];W={**Q,**A}
    for i,(k,p)in enumerate(W.items()):
        for l,r in list(W.items())[i+1:]:
            if k[0]!=l[0] or (k not in A and l not in A) or intended(k,l):continue
            if dynamic_only and p['group']==r['group']:continue
            w=P.strict(p['tri'],r['tri'])
            if w:
                hits.append(dict(first_id=k,second_id=l,first_p=p['name'],second_p=r['name'],**w))
                if len(hits)==16:return hits
    return hits

def guide_proof(A):
    out={};b='+1:'
    for t in (-1,1):
        for y in (52,68):
            i=f'carriage-V-bearing-V{y}-W{t:+d}';r=A[b+i]['tri']
            g=A[b+f'fixed-V-guide-W{t:+d}']['tri']
            out[i]=dict(named_contacts_J_U_W_V=[128.,t*40.,float(r[...,1].mean())],hard_w={
               str(d):P.strict(r+d*Z,g)for d in (-.1,0.,.1)},
               hard_u={str(d):P.strict(r+d*X,g)for d in (-.1,0.,.1)})
    return out

def antirotation(A,h):
    b='+1:'; results={}
    center=np.array([128.,60.+h,0.])
    for j,axis in enumerate(np.eye(3)):
        d=axis
        for ang in (-.25,.25):
            t=np.deg2rad(ang)
            Xc=np.array([[0.,-d[2],d[1]],[d[2],0.,-d[0]],[-d[1],d[0],0.]])
            rot=np.cos(t)*np.eye(3)+np.sin(t)*Xc+(1.-np.cos(t))*np.outer(d,d)
            row={}
            for sign in (-1,1):
                g=A[b+f'fixed-V-guide-W{sign:+d}']['tri']
                for y in (52,68):
                    name=f'carriage-V-bearing-V{y}-W{sign:+d}'
                    r=(A[b+name]['tri']-center)@rot.T+center
                    w=P.strict(r,g)
                    if w:row[name]=w
            results[f'{j}:{ang}']=row
    assert all(results.values())
    C=[]
    for v,w in itertools.product((-8.,8.),(-40.,40.)):
        r=np.array([0.,v,w])
        for n in (X,Z):C.append([*n,*np.cross(r,n)])
    J=np.asarray(C);assert np.linalg.matrix_rank(J)==5
    assert np.array_equal(J@np.array([0.,1.,0.,0.,0.,0.]),np.zeros(8))
    return dict(signed_pure_angle_fixed_stator_odds_finite_mesh_results=results,
                ideal_linear_contact_rank=5, sole_null_motion='rigid translation along V', numerical_gaps_not_actual_angular_freeplay=True)
def return_case(M,params,step=.05):
    section=[]
    for k,v in M.items():
        T=F.errors(v['tri'],params)
        lo,hi=T.min(1),T.max(1)
        ids=np.flatnonzero((lo[:,0]<28.)&(hi[:,0]>-28.)&(
            np.hypot(np.maximum(0.,np.maximum(lo[:,1],-hi[:,1])),
                     np.maximum(0.,np.maximum(lo[:,2],-hi[:,2])))<F.RHO))
        for j in ids:
            section.append((k,v['name'],j,T[j]))
    if not section:
        return dict(geometric_clearance_proof='all true triangles excluded by ideal disk and X slab',
                    perturbed_mesh_within_model=params, num_triangle_candidates=0, true_signed_roll_hits={})
    T=np.array([z[3]for z in section]); hits={}
    nl,nh=np.full(3,-28.),np.full(3,28.)
    for s in (-1,1):
        for g in np.arange(0.,90.+step/2.,step):
            theta=s*float(g)
            w=G.recthit(T@G.rU(theta).T,nl,nh)
            if w:
                j=int(w[1]);k,n,r,_=section[j]
                hits[str(s)]=dict(first_sampled_actual_roll_deg=theta,world_triangle_ix=int(r),true_instance=k,part=n,
                    strict_interior_depth_lower_mm=w[0],world_xyz_mm=w[2])
                break
    return dict(perturbed_mesh_within_model=params,num_triangle_candidates=len(T), angular_sample_deg=step,
                true_signed_roll_hits=hits, no_continuous_no_hit_claim=not hits,
                mathematical_90deg_period_for_sharp_squared_ends_only=True)

def one_member_loss():
    def jac(W):
        A=[]
        for y,w in itertools.product((-8.,8.),W):
            r=np.array([0.,y,w])
            for n in (X,Z):A.append([*n,*np.cross(r,n)])
        return np.asarray(A)
    q=jac([40.])
    a=np.linalg.matrix_rank(q);b=np.linalg.matrix_rank(jac([-40.,40.]))
    # Translation along V plus rotation about the remaining offset V rail.
    assert a==4 and b==5
    return dict(rigid_pin_idealized_intact_constraint_rank=int(b),one_gross_guide_lost_constraint_rank=int(a),
                free_motion=['normal translation V','rotation about the surviving fixed V-rail line'],
                keeping_preload_or_each_wing_actuator_position_does_not_restore_failed_structural_custody=True,
                single_V_contact_floor_necessary_case={
                  'lower_contact_only':'upward normal can in principle balance weight at a prepared pose but cannot guarantee torque, centering or dynamic hold; real normal load unverified',
                  'upper_contact_only':'downward normal alone cannot balance gravity in the zero-friction geometric case',
                  'third_custody':'once any guide, reaction member or measured holding jaw fails, require other individually proven support before any retreat/turn; no motion inferred for blade, cube or old tray.'})
def mpd(m):
    doc=[]
    for name,h,q,err,roll in [('closed',0.,0.,None,0.),('gross-13p25-net-12p50',EXT,-.75,None,0.),
                              ('2x-stress-contact-39p30-REJECT',EXT,-.75,(-.24,-2.5,4.,.42),39.30)]:
        Q,A=build(m,h,q)
        doc.extend([f'0 FILE gross-V-{name}.ldr',
          '0 Original-part geometric subassembly, not machine or stock availability',
          '0 !COLOUR Ideal_Cube_Visual CODE 10000 VALUE #A7C5DC EDGE #526977 ALPHA 72'])
        for k,z in {**Q,**A}.items():
            o=z['origin'];T=z['rotation']
            if err:
                # Roll the entire frozen relative coupon after rotating/translating its perturbations.
                o=F.errors(o,err)@G.rU(roll).T
                T=G.rU(roll)@G.rU(err[2])@F.rz(err[3])@T
            c=4 if name.endswith('REJECT')and k=='+1:contact' else 71 if z['group']=='stator' else 1 if 'shaft' in k else 25 if ':contact' in k else 72
            doc.extend([f'0 // {k}',f'1 {c} '+' '.join(f'{v:.9g}'for v in [*(o/.4),*T.ravel()])+' '+z['name']])
        for i in range(3):
            ax=np.eye(3);n,j=[k for k in range(3)if k!=i]
            for d in (-1,1):
                o=d*ax[i]*70.
                P=[o+a*70*ax[n]+b*70*ax[j]for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
                doc+=['4 10000 '+' '.join(f'{v:.9g}'for v in np.ravel(P))]
        doc+=['0 NOFILE']
    return '\n'.join(doc)+'\n'

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path);p.add_argument('--mpd',action='store_true');a=p.parse_args()
    m,H=P.load(a.base,a.stock)
    if a.mpd:
        print(mpd(m),end='');return
    data={}
    for h in (0.,.25*EXT,.5*EXT,.75*EXT,EXT):
        Q,A=build(m,h)
        data[str(h)]=dict(named_final_screen=first(Q,A,h!=0.),two_parallel_V_bounds_and_true_opposed_tilt_contacts=guide_proof(A),
                            true_mesh_tilt_translation_separation=antirotation(A,h) if h in (0.,EXT)else {})
    hold={}
    for q in (-.75,0.,1.):
        Q,A=build(m,EXT,q)
        for i in [1.,1.5,2.]:
            old=F.DV,F.DW,F.ROLL,F.PITCH
            F.DV,F.DW,F.ROLL,F.PITCH=[v*i for v in old]
            try:hold[f'open_with_q{q:g}:box_scale{i:g}']=F.box_true_bounds({**Q,**A})
            finally:F.DV,F.DW,F.ROLL,F.PITCH=old
    for q in (-.75,0.,1.):
        Q,A=build(m,0.,q)
        for i in [1.,1.5,2.]:
            old=F.DV,F.DW,F.ROLL,F.PITCH
            F.DV,F.DW,F.ROLL,F.PITCH=[v*i for v in old]
            try:hold[f'close_with_q{q:g}:box_scale{i:g}']=F.box_true_bounds({**Q,**A})
            finally:F.DV,F.DW,F.ROLL,F.PITCH=old
    Q,A=build(m)
    Q2,A2=build(m,EXT,-.75)
    direct_2x={','.join(map(str,e)):return_case({**Q2,**A2},e)
       for e in itertools.product((-.24,.24),(-2.5,2.5),(-4.,4.),(-.42,.42))}
    assert sum(bool(n['true_signed_roll_hits'])for n in direct_2x.values())==4
    assert all(not v['named_final_screen']for v in data.values())
    R=dict(two_x_stress_actual_signed_return_corner_sample_check=direct_2x,
           single_member_failure_keep_support_gate=one_member_loss(),
           first_rejected_wrongly_occupied_washer_stations_true_contacts=first(*build(m,collars=(30.,42.))),status='HOLD: new OEM gross V carrier geometry, no servo, root-to-rotor or power validation',
           mathematical_axes_in_own_local_R_pose={'two_V_axis_candidate_shaft_positions_U_W':[128.,[-40.,40.]],'same_side_two_separated_bearing_V_nominal':[52.,68.],
            'two_real_W_pins_between_moving_crossbeam_and_angle_bracket_U':[112.,120.],
            'two_tied_stationary_32278_Vs':[40.,104.],
            'separate_low_V_spring_compensation_still_uses_same_retained_OEM_geometry':True},
           source_native=[G.BASE,P.T0],sha_archives=H,
           candidate_rod_input_true_ports_only='W-directed 32278 holes, no connecting linkage geometry or gearing installed',
           candidate_13p25_gross_sample_checks=data,
           signed_adjacent_geometry_and_empty_roll_sufficient_bounds=hold,
           parts_extra_for_guide_count_incl_collars={n:sum(x['name']==n for x in A.values())for n in {z['name']for z in A.values()}},
           assumed_stator_anchorage_and_axial_stops_not_built=True,
           individual_XYZ_parts_transforms={i:{'part':z['name'],'position_mm':z['origin'].tolist(),'rotation':z['rotation'].tolist(),'group':z['group']}for i,z in A.items()},
           no_others_or_real_hardware_access=True)
    print(json.dumps(R,sort_keys=True,indent=2))
if __name__=='__main__':main()
