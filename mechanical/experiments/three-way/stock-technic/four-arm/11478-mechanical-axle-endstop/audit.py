#!/usr/bin/env python3
"""Single OEM end-gate candidate on the split V guide heads, relative to the fixed bearings."""
import argparse,json,math
from pathlib import Path
import numpy as np
import preload as P
import geometry as G
import flat as F
X,Y,Z=np.eye(3)

def capped(m,q=0.):
    M=P.parts(m,q); new={}
    for s in (-1,1):
        base=f'{s:+d}:'
        def put(k,n,o,R):
            assert np.linalg.det(R)==1.
            new[base+k]=dict(name=n+'.dat',tri=m.mesh(n+'.dat')*.4@R.T+np.array(o),origin=np.array(o),
                               rotation=R,group='stop')
        bar=np.column_stack([s*Y,s*Z,X])
        upr=np.column_stack([-s*X,Z,s*Y])
        pin=np.column_stack([Z,X,Y])
        for k,u,side in [(48.,40.,-1),(96.,104.,1)]:
            R=np.column_stack([s*Y,side*X,np.cross(s*Y,side*X)])
            for v in (76.,92.):
                del M[base+f'fixed-wall-tie-spacing-U{k:g}-V{v:g}']
                put(f'anchor-U{u:g}-V{v:g}','6536',[k,s*v,0.],R)
            put(f'upright-U{u:g}','32525',[u,s*60.,8.],upr)
            for v in (20.,76.,92.):
                put(f'pin-U{u:g}-V{v:g}','2780',[u,s*v,4.],pin)
        put('front-end-stop','32525',[72.,s*20.,0.],bar)
    return M,new

def expected(a,b):
    # Plain pins use only the designated aligned hole interfaces at the two original lock spacers
    # and three fitted stack interfaces. No other old jaw or guide surface masked.
    x,y=a[3:],b[3:]
    if y.startswith('pin-U') and not x.startswith('pin-U'):x,y=y,x
    if x.startswith('fixed-wall-') and y.startswith('anchor-U'):x,y=y,x
    if x.startswith('anchor-U') and y.startswith('fixed-wall-V-short-tie-U'):
        if ('U40-' in x and y.endswith('48'))or('U104-' in x and y.endswith('96')):return True
    if x.startswith('pin-U'):
        u,v=x[5:].split('-V')
        if y in (f'upright-U{u}',f'anchor-U{u}-V{v}')or(v=='20'and y=='front-end-stop'):
            return True
    return False

def stop_contacts(old,new):
    out={}
    for i,(a,p) in enumerate(new.items()):
        for b,q in {**old,**dict(list(new.items())[i+1:])}.items():
            if a[:2]!=b[:2] or expected(a,b):continue
            w=P.strict(p['tri'],q['tri'])
            if w:out[f'{a}|{b}']=w
    return out

def fl(T,s,v):
    return float(np.sum([np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2.
                 for t in T if np.all(abs(s*t[:,1]-v)<1.e-8)]))

def axially(m):
    M,N=capped(m)
    out={}
    for s in (-1,1):
        b=f'{s:+d}:'
        for k,u0 in ((56,52),(88,92)):
            j=b+f'guide-V-55013-U{k}'
            S=M[j]['tri']; vtip=float(np.min(s*S[...,1]))
            CAP=N[b+'front-end-stop']['tri']; vmax=float((s*CAP[...,1]).max())
            q=float(vmax-vtip)
            rec={}
            for x in sorted(set([-.25,.0,.8,1.,*np.arange(-8.75,-7.99,.05),q,q-.1,q-.4,q-.6])):
                a={}
                for l in (68,84):
                    t=P.strict(S+s*x*Y,M[b+f'fixed-guide-beam-V{l}-U{u0}']['tri'])
                    if t:a[f'guide_V{l}']=t
                t=P.strict(S+s*x*Y,CAP)
                if t:a['proposed_front_stop']=t
                if a:rec[round(float(x),6)]=a
            e=min((abs(l),l)for l,y in rec.items()if l<0 and 'guide_V84'in y)
            assert rec[e[1]]['guide_V84']
            assert not P.strict(S+(q+.005)*s*Y,CAP)
            assert P.strict(S+(q-.6)*s*Y,CAP)
            state={}
            for d in (-.75,0.,1.):
                A,_=capped(m,d);qcase={}
                for x in (e[1]+.05,0.,.8):
                    a={}
                    for i,p in A.items():
                        if i.startswith(b) and p['group']=='sliding':
                            w=P.strict(S+s*x*Y,p['tri'])
                            if w:a[i]=w
                    qcase[str(round(x,6))]=a
                state[str(d)]=qcase
            out[j]=dict(nominal_front_plain_tip_abs_V_mm=vtip,final_cap_plane_abs_V_mm=vmax,
                rear_same_side_upper_guide_head_hard_hit_earliest_sample_from_center_abs_V_mm=e[0],
                unimpeded_cap_thrust_plane_first_kiss_at_abs_displacement_mm=-q,
                latter_cap_is_not_first_actual_stop=e[0]<-q, genuine_native_axle_end_face_area_mm2=fl(S,s,vtip),
                static_guided_compensation_samples_no_new_shaft_binding=state,
                signed_displacement_from_nominal_to_obstructions_mm=rec,
                max_travel_before_finite_hits_is_not_measured_friction_or_backlash=True)
    return out

def feed(old,new):
    # Preassembled front beam + wings and only the bottom two pins, offered from +W.
    # Test against old and the fitted stationary two-row 6536 anchors. Endpoints do not
    # license a body assembly; pins/lips retaining the fixed stack are still elastic.
    out={}
    for s in (-1,1):
        b=f'{s:+d}:'
        B={i:p for i,p in new.items()if i.startswith(b)and
            (i.endswith('front-end-stop') or ':upright-'in i or(':pin-'in i and i.endswith('-V20')))}
        A={i:p for i,p in {**old,**new}.items()if i.startswith(b) and
           ((p['group']!='stop')or(':anchor-'in i))}
        q={}
        for f in (24.,18.,12.,8.,4.,2.,1.,.5,0.):
            hits={}
            for i,T in B.items():
                for j,U in A.items():
                    r=P.strict(T['tri']+f*Z,U['tri'])
                    if r:hits[f'{i}|{j}']=r
            q[str(f)]=hits
        out[str(s)]=q
    return out

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--base',required=True,type=Path);ap.add_argument('--stock',required=True,type=Path)
    args=ap.parse_args();m,H=P.load(args.base,args.stock)
    M,N=capped(m)
    A=axially(m)
    assert all(x['latter_cap_is_not_first_actual_stop'] for x in A.values())
    for x in A.values():
        assert not any(v for p in x['static_guided_compensation_samples_no_new_shaft_binding'].values()for v in p.values())
    R=dict(status='HOLD: front hard gate not primary guide stop, axle end clearance does not directly locate working jaw, no safe release',
           fixed_pin_shas=H,copied_frozen_refs=[G.BASE,P.T0], OEM_thick_stock_only=True,
           kept_two_original_proposal_guide_bores_and_rear_shelf_sequence=True,
           sole_proposed_end_stop_parts={n:sum(p['name']==n for p in N.values())for n in {p['name']for p in N.values()}},
           at_normal_closed_new_gate_nominal_strict_pairs_excluding_intended_pin_seat_surfaces=stop_contacts(M,N),
           proposed_gate_preassembled_plus_W_side_insertion_9_samples_per_side=feed(M,N),
           fixed_pose_solid_coupons_at_both_ends=A,
           cube_adjacent_box_bounds_at_nominal_new_cap_only_scope=F.box_true_bounds({**M,**N}),
           source_0_to_8p6_axle_travel_does_not_kinematically_command_V_pressure='Two sliding bores permit axial shaft glide rather than a forced one-for-one displacement. Static combined travel/q samples found no axial shoulder binding into the moving root. Guide friction/tilt, compliance, assembly and actual end-stop reaction unmeasured, so it cannot pass clamp or mechanical release.',
           full_primary_open_and_whole_module_axial_stages_do_not_exist_in_this_source=True,
           no_hardware_operations_or_vcs_changes=True)
    print(json.dumps(R,sort_keys=True,indent=2))
if __name__=='__main__':main()
