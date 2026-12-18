#!/usr/bin/env python3
"""True 22961 opposed half axles, centered original 42610 bore and independent axial stops."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
import geometry as G
import reference as R
from faces import face_area

S='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
Q='mechanical/experiments/three-way/stock-technic/four-arm/wing-r8/narrow-contact/near-u-key/R8-near-U-22961-s0-phi-90-released-reference.mpd'
U,V,W=np.eye(3)

def open_parts(base,stock):
    M=G.load(base)
    raw=subprocess.check_output(['git','-C',str(stock),'show',f'{S}:{Q}'])
    k=None
    F={}
    for line in raw.decode().splitlines():
        if line.startswith('0 FILE '):
            k=line[7:].replace(chr(92),'/').lower()
            F[k]=[]
        elif line.startswith('0 NOFILE'):
            k=None
        elif k is not None:F[k].append(line)
    for k,v in F.items():
        M.files.setdefault(k,v)
    refs={n:hashlib.sha256('\n'.join(M.files[n]).encode()).hexdigest()for n in ('22961.dat','42610.dat','axleend20.dat')}
    return M,dict(mpd_path=Q,pinned_git=S,mpd_sha256=hashlib.sha256(raw).hexdigest(),parsed_native_section_sha256=refs)

def ray(o,d,T):
    q=T[:,0];a=T[:,1]-q;b=T[:,2]-q
    c=np.cross(d,b); da=np.einsum('ij,ij->i',a,c)
    t=o-q; e=np.cross(t,a)
    den=np.where(abs(da)>1e-10,da,1.)
    x=np.einsum('ij,ij->i',t,c)/den;y=e@d/den
    r=np.einsum('ij,ij->i',e,b)/den
    use=(abs(da)>1e-10)&(x>=-1e-8)&(y>=-1e-8)&(x+y<=1+1e-8)&(r>=0.)
    return np.unique(np.round(r[use],8)).tolist()

def internal(X,p):
    ds=np.array([1.,.221,0.])
    hh=ray(np.array(p),ds,X)
    return dict(point_local_UVW_mm=p, positive_ray_hits_mm=hh, strictly_in_native_volume_at_this_probe=bool(len(hh)%2))

def place(T,s,b):
    # Native perpendicular eye Y becomes old-root longitudinal U. Male X points toward rim.
    (R,offset)=(np.column_stack([-s*W,U,-s*V]),s*b*W)
    assert np.linalg.det(R)>.999
    return T@R.T+offset

def raw_bounds(A):
    return [A.min((0,1)).tolist(),A.max((0,1)).tolist()]

def fit(A,B,b):
    out={}
    H={s:place(B,s,b) for s in (-1,1)}
    p=[.133,.207,0.]
    for s,X in H.items():
        ownward=-(s)*X[...,2]
        z=raw_bounds(X)
        stop=s*(b-4.)
        D=stop-s*4.
        face=face_area(A+D*W,X,stop)
        out[str(s)]=dict(native_part_bounds_local_mm=z,inward_male_tip_signed_W_mm=float(-s*np.max(ownward)),
            shoulder_face_signed_W_mm=stop,
            signed_available_axial_travel_until_that_hard_shoulder_mm=s*D,
            rim_shifted_to_own_stop_true_coplanar_face=face,
            opposite_narrow_bore_has_lost_support_before_shoulder_seating_mm=max(0.,s*D-(3.2+(11.8-b))),
            single_axis_housing_end_does_not_install_rear_pin_by_itself=True,
            centre_from_stem_out_of_material=None if b>=11.8 else internal(X,p))
    touch=(-b+11.8,b-11.8)
    return H,dict(each_post=out,pair_coaxial_native_tip_interval_overlap_mm=max(0.,touch[0]-touch[1]),
                 two_boss_centres_signed_mm=[-b,b],
                 paired_shell_crossing_sample=G.strict(H[-1],H[1]),
                 shared_volume_point_if_any=b<11.8 and all(x['centre_from_stem_out_of_material']['strictly_in_native_volume_at_this_probe']for x in out.values()))

def proj_clear_rad(T):
    # If no boundary projects onto the centreline, a single ray fixes the entire
    # connected axial centre segment's inside/outside status independent of phase.
    sq=lambda v:float(np.dot(v,v))
    best=float('inf')
    for face in T:
        P=G.clip(G.clip(list(face),0,4.001,1),0,11.799,-1)
        if not P:continue
        X=[t[1:]for t in P]
        for a,b in zip(X,X[1:]+X[:1]):
            v=b-a
            z=np.clip(-float(np.dot(a,v))/sq(v),0.,1.)if sq(v)>1e-20 else 0.
            best=min(best,sq(a+z*v))
        # Strict interior test for convex projected nondegenerate polygons.
        row=[float(a[0]*b[1]-a[1]*b[0])for a,b in zip(X,X[1:]+X[:1])]
        if len(row)>=3 and abs(sum(row))>1e-14 and (min(row)>=-1e-12 or max(row)<=1e-12):best=0.
    assert best>.04,best
    h=ray(np.array([8.,0.,0.]),np.array([0.,1.,.221]),T)
    assert len(h)%2==1
    return dict(native_male_solid_centerline_including_any_roll_phase_mm=[4.001,11.799],
       strict_lateral_boundary_radial_space_from_centerline_mm=best**.5,
       center_once_ray_odd_inside=h, disclaimer='Exact end faces excluded by 0.001 mm; no estimate of force or elastic squeeze.')

def head(M,B):
    P={i:p for i,p in enumerate(M.state_parts({'R':(0.,0.)}),1)if p.arm=='R'and p.head}
    assert [P[i].name for i in (137,138,139,142,143,144,145)]==['32449.dat','32449.dat','4519.dat','32054.dat','32062.dat','42610.dat','50945_nominal.dat']
    O=P[143].pos*.4; ux=-P[137].rot[:,2]; vx=np.cross(W,ux)
    J=np.column_stack([ux,vx,W])
    assert np.linalg.det(J)>.999
    A=(M.world(P[144])-O)@J
    tire=(M.world(P[145])-O)@J
    native_rim_narrow_R2p75_ray=ray(np.array([2.75*np.cos(.179),2.75*np.sin(.179),-20.]),W,A)
    assert np.allclose(native_rim_narrow_R2p75_ray,[16.8,23.2])
    # True old hard-axis centre rows and their extents, not a proposal to change base.
    roots={}
    for i in (139,142):
        x=(P[i].pos*.4-O)@J
        roots[str(i)]=dict(centre_local_mm=x.tolist(),native_original_rod=P[i].name,
             old_axis_direction_W_and_not_parallel_to_22961_load_attachment_U=True)
    vals={}
    for b in (8.,11.8,12.):
        H,F=fit(A,B,b)
        F['full_width_pair_W_mm']=float(H[1][...,2].max()-H[-1][...,2].min())
        F['new_shaft_vs_old_unmodified_true_tire_direct_crossings']= {str(s):G.strict(H[s],tire)for s in H}
        F['full_pair_at_retracted_cheeks_selected_static_neighbor_checks']={}
        for i in (-1,1):
            def perturb(T):return (T-np.array([104.,0.,0.]))@R.rz(-.21).T@G.rU(i*2.).T+[104.,.12,i*1.25]
            C={f'22961-side-{s}':('22961.dat',perturb(T@J.T+O),np.zeros(3))for s,T in H.items()}
            D=G.projCandidates(C,0.,0.,0.,0.,i)
            F['full_pair_at_retracted_cheeks_selected_static_neighbor_checks'][str(i)]=[
              m for a in (0.,-6.,6.,-10.,10.)if (m:=G.occ(D,i,a)) is not None]
        vals[str(b)]=F
    assert vals['8.0']['shared_volume_point_if_any']
    assert abs(vals['8.0']['pair_coaxial_native_tip_interval_overlap_mm']-7.6)<1.e-8
    assert vals['11.8']['each_post']['1']['opposite_narrow_bore_has_lost_support_before_shoulder_seating_mm']>.59
    return dict(original_wheel_pivot_origin_UVW_mm=O.tolist(),old_root_part_ids_to_native_axes=roots,
      tested_actual_22961_posts_and_independent_axial_interfaces=vals,
      bore_radius_2p75_native_solid_axis_crossing_times_mm=native_rim_narrow_R2p75_ray,
      tip_axis_interval_requires_centre_separation_at_least_23p6_mm_without_overlap=True,
      tip_non_overlap_forces_total_positive_and_negative_stop_travel_lower_bound_mm=7.6,
      attachment_U_perpendicular_holes_are_not_same_as_old_W_roots=True, old_roots_to_both_radial_reactions_not_physically_closed=True)

def main():
    q=argparse.ArgumentParser()
    q.add_argument('--base',type=Path,required=True);q.add_argument('--stock',type=Path,required=True)
    p=q.parse_args()
    M,s=open_parts(p.base,p.stock)
    B=M.mesh('22961.dat')*.4
    assert np.allclose([B[...,0].min(),B[...,0].max()],[-3.6,11.8])
    r=head(M,B)
    r.update(original=G.BASE,native_taper_solid_core_proof=proj_clear_rad(B),status='HOLD: opposed stock heads cannot simultaneously hold original rim with small axial travel',
      provenance=s, independent_digital_stock_checks_only=True, no_remote_changes=True)
    print(json.dumps(r,indent=2,sort_keys=True))
if __name__=='__main__':main()
