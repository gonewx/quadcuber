#!/usr/bin/env python3
"""Known-depth A/B reading at nominal R/L clamp 0; not a real camera or a machine."""
import argparse, hashlib, importlib.util, itertools, json, math, sys
from pathlib import Path
import numpy as np

BASE="dd9887f89cb694b91a218a5c93368be3f4a5aa34"
DIR=Path(__file__).resolve().parent
MANIFEST=DIR/'SOURCE-SHA256SUMS'
EYE={-1:np.array([0.,-180.,-50.]),1:np.array([0.,-180.,50.])}
FOCAL=900.
LOOK=np.array([0.,-27.,0.])
CUBEV=-28.
CUBESEAM=56./6.
ORIG={'R':(154,147,146,1),'L':(321,313,314,-1)}
EPX=.25
EV=.10
EREG=.05

def load(repo):
    t=[l.split("  ",1)for l in MANIFEST.read_text().splitlines()]
    for d,n in t:
        assert hashlib.sha256((repo/n).read_bytes()).hexdigest()==d,(n,"not original frozen bytes")
    assert {p.name for p in (repo/'mechanical/parts').glob('*.dat')}=={Path(n).name for _,n in t if n.startswith('mechanical/parts/')}, "Unexpected native part overlay"
    sys.dont_write_bytecode=True
    p=repo/'mechanical/experiments/three-way/four-arm/build.py'
    s=importlib.util.spec_from_file_location('frozen_known_depth_reference',p)
    M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
    return M
def mk(i,n,g):
    return dict(id=i,part=n,g=g,lo=g.min((0,1)),hi=g.max((0,1)))
def original(M):
    s={i:mk(f'arm-{i}',p.name,M.C.world(p))for i,p in enumerate(M.C.state_parts({}),1)}
    fixed=M.frame_parts()+M.pivot_parts()+M.lever(40.8)+[p for p in M.C.core_parts(40.8)if M.ROLE[p.note]!='lever']
    f=[mk(f'fixed-{j}:{p.note}',p.name,M.C.world(p))for j,p in enumerate(fixed,1)]
    for q in M.index_parts():
        f.append(mk(q.note,q.name,M.C.world(q)+[0.,0.,24. if q.pos[0]>0 else -24.]))
    assert len(s)==668 and len(f)+len(s)==979
    # Only a mathematically sharp 56 mm cube. Real seams have no triangles here.
    cube=np.array(list(itertools.product((-28.,28.),repeat=3)))
    faces=np.array([(0,1,3),(0,3,2),(4,5,7),(4,7,6),(0,4,5),(0,5,1),(2,6,7),(2,7,3),
       (0,2,6),(0,6,4),(1,3,7),(1,7,5)])
    return s,f+list(s.values())+[mk("ideal56","mathematical sharp cube",cube[faces])]

def closest_hit(q,p,scene):
    l,h=np.minimum(q,p),np.maximum(q,p);D=p-q
    all=[]
    for r in scene:
        if np.any(r['lo']>h+1.e-8) or np.any(r['hi']<l-1.e-8):continue
        T=r['g']
        ix=np.flatnonzero(((T.min(1)<=h+1.e-8)&(T.max(1)>=l-1.e-8)).all(1))
        if not len(ix):continue
        v=T[ix];e=v[:,1]-v[:,0];f=v[:,2]-v[:,0];w=np.cross(D,f)
        det=np.einsum('ij,ij->i',e,w)
        inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1.e-10)
        b=q-v[:,0];alpha=np.einsum('ij,ij->i',b,w)*inv
        c=np.cross(b,e);beta=(c@D)*inv;t=np.einsum('ij,ij->i',c,f)*inv
        mask=np.flatnonzero((abs(det)>1.e-10)&(alpha>=-1e-8)&(beta>=-1e-8)&(alpha+beta<=1.+1e-8)&(t>1.e-8)&(t<1.-1e-8))
        if len(mask):
            j=mask[np.argmin(t[mask])]
            all.append((t[j],r['id'],int(ix[j]),r['part']))
    if not all:return dict(clear=True)
    t,i,j,n=min(all)
    return dict(clear=False, blocker=i,blocker_oem=n,native_triangle_zero_based=j,point_UVW_mm=(q+t*D).tolist())

def norm(x):
    return x/np.linalg.norm(x)
def camera(c):
    k=norm(LOOK-c);u=norm(np.cross(k,[0.,-1.,0.]));v=np.cross(u,k)
    return np.stack((u,v,k))
def project(p,c):
    q=camera(c)@(p-c)
    return FOCAL*q[:2]/q[2]
def recover(c,px,plane_V):
    v=camera(c).T@np.r_[px/FOCAL,1.]
    assert v[1]>.4
    return c+((plane_V-c[1])/v[1])*v
def infer(p,c,e_px=EPX,e_dep=EV):
    uv=project(p,c)
    ws=[float(recover(c,uv+[i,j],p[1]+v)[2]) for i,j,v in
        itertools.product((-e_px,e_px),(-e_px,e_px),(-e_dep,e_dep))]
    assert np.allclose(recover(c,uv,p[1]),p,rtol=0.,atol=1.e-10)
    return [min(ws),max(ws)]
def interval(m,s,c,k):
    a,b=infer(m,c),infer(s,c)
    v=[k*(w-u)for u,w in itertools.product(a,b)]
    return [min(v)-EREG,max(v)+EREG]
def hit_record(g,c,S):
    return dict(point_UVW_mm=g.tolist(),pixel_synthetic=project(g,c).tolist(),
      distance_eye_to_point_mm=float(np.linalg.norm(c-g)),point_W_assuming_wrong_cube_top_depth_mm=float(recover(c,project(g,c),CUBEV)[2]),
      W_interval_correct_independent_V_depth_budget_mm=infer(g,c),view=closest_hit(c,g,S))
def vert(m,side,z):
    a=m['g'].reshape(-1,3)
    ix=np.flatnonzero(np.isclose(a[:,2],side*z,atol=1.e-9))
    j=int(ix[np.argmin(a[ix,1])])
    return a[j],j
def critical(m,side):
    out={}
    for i,T in enumerate(m['g']):
        if T[:,1].min()>=CUBEV or T[:,1].max()<=CUBEV:continue
        for a,b in zip(T,np.roll(T,-1,axis=0)):
            if (a[1]-CUBEV)*(b[1]-CUBEV)<0:
                p=a+(b-a)*(CUBEV-a[1])/(b[1]-a[1])
                if abs(p[0])<=28. and abs(p[2]-3.*side)<1.e-9:
                    out[tuple(p.round(9))]=(i,p)
    assert len(out)==2
    return sorted(out.values(),key=lambda t:t[0])
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=DIR.parents[5]);a=p.parse_args()
    M=load(a.base.resolve()); stock,S=original(M)
    out=[]
    for arm,(ti,fi0,fi1,wing) in ORIG.items():
        for sign,fi in [(-1,fi0),(1,fi1)]:
            t=stock[ti];f=stock[fi]
            assert t['part']=='50945_nominal.dat'and f['part']=='32449.dat'
            F,ij=vert(f,sign,8.);T,ij2=vert(t,sign,3.)
            S0=np.array([F[0],CUBEV,sign*CUBESEAM])
            S1=np.array([wing*18.,CUBEV,sign*CUBESEAM])
            c,far=EYE[sign],EYE[-sign]
            local={k:hit_record(p,c,S)for k,p in [('hard_fork_side_boundary',F),('visible_tire_crown_outer_width_only',T),
                                                   ('virtual_seam_match_U_of_fork',S0),('virtual_seam_second_station',S1)]}
            assert all(h['view']['clear']for h in local.values())
            ffar=hit_record(F,far,S);sfar=hit_record(S0,far,S)
            assert ffar['view']['clear'] and not sfar['view']['clear']
            ap=[]
            for i,g in critical(t,sign):
                r={str(eyeSign):closest_hit(EYE[eyeSign],g,S)for eyeSign in [-1,1]}
                assert all(not u['clear']for u in r.values())
                ap.append(dict(native_tire_triangle0_based=i,point_UVW_mm=g.tolist(),both_view_results=r))
            gtrue=float(sign*(S0[2]-F[2]))
            u0=float(sign*(S0[2]-local['hard_fork_side_boundary']['point_W_assuming_wrong_cube_top_depth_mm']))
            u1=float(sign*(S0[2]-ffar['point_W_assuming_wrong_cube_top_depth_mm']))
            assert gtrue>1.33 and u0>4.37 and u1<-2.87
            A=interval(F,S0,c,sign)
            examples=[]
            for d in (.20,.45):
                # One synthetic inward hard-edge point shift only; the actual B design does not exist.
                q=F+[0.,0.,-sign*d]
                z=interval(q,S0,c,sign)
                examples.append(dict(pure_synthetic_point_change_mm=d,
                   delta_interval_mm=[z[0]-A[1],z[1]-A[0]],
                   pixel_displacement_at_same_view_only=float(np.linalg.norm(project(q,c)-project(F,c))),
                   distinguishable_in_this_numeric_budget=bool(z[0]-A[1]>0.)))
            assert examples[0]['distinguishable_in_this_numeric_budget'] is False
            assert examples[1]['distinguishable_in_this_numeric_budget'] is True
            out.append(dict(wing=arm,W_side=sign,near_eye_number=sign,original_tire_id=ti,original_fork_id=fi,
                true_fork_native_vertex=dict(triangle0_based=ij//3,vertex0_based=ij%3),
                true_tire_crown_native_vertex=dict(triangle0_based=ij2//3,vertex0_based=ij2%3),
                points_in_one_local_near_eye=local,
                far_eye_proof_of_projective_plane_error_with_seam_potentially_occluded=dict(fork=ffar,ideal_exact_matching_seam=sfar),
                native_extreme_tire_edges_in_cube_top_cross_section_visibility=ap,
                correct_geometry_hard_fork_vs_ideal_seam_signed_mm=gtrue,wrong_top_plane_hard_margins_mm=dict(near_eye=u0,far_eye=u1),
                hard_A_seam_margin_unknown_real_calibration_except_numeric_conditional_interval_mm=A,
                visible_crown_vs_seam_numeric_interval_not_pressure=interval(T,S0,c,sign),
                B_software_only_comparison_examples=examples))
    rec=dict(status="HOLD_SAME_VIEW_REFERENCE_IS_NOT_A_LOADED_TIRE_OR_ACTIVE_LAYER_VALIDATION",
             base=BASE,source_manifest_sha256=hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
             original_model_979_plus_mathematical_56_box=True,old_alt_real_B_not_created_or_proven=True,
             eyes_UVW_mm={k:v.tolist()for k,v in EYE.items()},look_UVW_mm=LOOK.tolist(),focal_px_synthetic=FOCAL,
             assumed_independent_each_image_coordinate_halfwidth_px=EPX,
             assumed_each_point_known_independent_V_depth_halfwidth_mm=EV,
             additional_differential_reading_error_bound_per_margin_mm=EREG,
             predictable_common_camera_datum_translation_cancels_only_if_same_reference_not_blanket_cancellation=True,
             finite_corners_not_RSS_for_projective_ratio_depth_model="Within positive ray denominators, each reconstructed W is linear-fractional in the bounded image coordinates and affine in its V plane; extrema over this rectangular interval at corners.",
             readout=out,no_camera_no_equipment_purchase_no_machine_or_remote_write=True)
    print(json.dumps(rec,indent=2,sort_keys=True))
if __name__=='__main__':main()
