#!/usr/bin/env python3
"""Original R first five degrees, exact CAD witnesses and conservative correlated geometry."""
import argparse,hashlib,importlib.util,json,math,sys
from pathlib import Path
import numpy as np

BASE="dd9887f89cb694b91a218a5c93368be3f4a5aa34"
HERE=Path(__file__).resolve().parent
DEFAULT_REPO=HERE.parents[5]
MANIFEST=HERE/'SOURCE-SHA256SUMS'
EPS=1e-7

def load(repo):
    rows=[line.split("  ",1) for line in MANIFEST.read_text().splitlines()]
    for digest,name in rows:
        assert hashlib.sha256((repo/name).read_bytes()).hexdigest()==digest,(name,"frozen input changed")
    parts={p.name for p in (repo/'mechanical/parts').glob('*.dat')}
    assert parts=={Path(n).name for _,n in rows if n.startswith("mechanical/parts/")}, "Unexpected native part overlay"
    sys.dont_write_bytecode=True
    s=importlib.util.spec_from_file_location("r_first_bite_original_candidate",repo/'mechanical/candidate.py')
    M=importlib.util.module_from_spec(s)
    s.loader.exec_module(M)
    return M

def clip(poly,axis,p,sg):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        u,v=sg*(a[axis]-p),sg*(b[axis]-p)
        if u>=0.:out.append(a)
        if u*v<0.:out.append(a+(b-a)*u/(u-v))
    return out

def exact_hits(t,lo,hi):
    cand=np.flatnonzero(np.all(t.max(1)>lo+EPS,axis=1)&np.all(t.min(1)<hi-EPS,axis=1))
    best=None
    for ix in cand:
        pg=list(t[ix])
        for a in range(3):
            pg=clip(pg,a,lo[a]+EPS,1)
            pg=clip(pg,a,hi[a]-EPS,-1)
            if not pg:break
        if pg:
            v=np.mean(pg,axis=0)
            m=float(np.minimum(v-lo,hi-v).min())
            if m>=EPS*.99 and (best is None or m>best[0]):
                best=m,int(ix),v.tolist()
    return best
TARGET_LO=np.array([56./6.,-28.,-28.]); TARGET_HI=np.array([28.,28.,28.])
PIV=np.array([104.,0.,0.])
SOFT=(145,154)
D0=(0.,0.,0.)
STRESS=dict(w_pitch_max_deg=.08,relative_frameV_bound_mm=.21,relative_frameW_bound_mm=.8,individual_tire_axis_walk_bound_mm=.8,head_minus_layer_roll_bound_deg=1.)
TIGHT=dict(w_pitch_max_deg=.04,relative_frameV_bound_mm=.06,relative_frameW_bound_mm=.2,individual_tire_axis_walk_bound_mm=.4,head_minus_layer_roll_bound_deg=.5)

def rot(ang,k):
    t=math.radians(ang);c=math.cos(t);s=math.sin(t)
    return np.array([[1.,0,0],[0,c,-s],[0,s,c]])if k=='U'else np.array([[c,-s,0],[s,c,0],[0,0,1.]])

def relative_mesh(T,theta,delta,pitch,roll,walk):
    # Row vectors: active theta is removed to enter target layer's true frame.
    return ((T-PIV)@rot(pitch,'W').T+PIV+[0.,0.,walk])@rot(roll,'U').T+np.asarray(delta)@rot(theta,'U')

def case(D,theta,d=D0,p=0.,r=0.,w0=0.,w1=0.):
    tires=[]; hard=[]
    for i,q in D.items():
        n,T=q
        G=relative_mesh(T,theta,d,p,r,(w0 if i==145 else w1 if i==154 else 0.))
        e=exact_hits(G,TARGET_LO,TARGET_HI)
        if i in SOFT:
            t=float(G[...,1].min()-28 if i==145 else -28-G[...,1].max())
            tires.append(dict(id=i,nearest_signed_V_plane_separation_mm=t,
                 V_plane_sign=1 if i==145 else -1,strict_actual_triangle_point_currently_inside_ideal_target=e,
                 world_axis_aligned_to_layer_W_span_mm=[float(G[...,2].min()),float(G[...,2].max())]))
        elif e:hard.append(dict(id=i,oem=n,native_point_inside=e))
    return dict(theta_true_layer_world_U_deg=theta,head_minus_cube_translation_world_UVW_mm=d,
            original_head_W_pitch_deg=p,relative_roll_R_minus_actual_target_layer_deg=r,walk_per_tire_R_local_W_mm=[w0,w1],
            tires=tires,hard_aux_strict_points_inside_target=hard)

def envelope(Q,p,dv,dw,walk,phi):
    u,v,w=Q
    cosb=1.-math.cos(math.radians(p));sinb=math.sin(math.radians(p))
    cosd=1.-math.cos(math.radians(phi));sind=math.sin(math.radians(phi))
    ti=math.sin(math.radians(5.))
    du=cosb*u+sinb*v; dV=sinb*u+cosb*v
    return np.array([du,dV+cosd*(v+dV)+sind*(w+walk)+dv+ti*dw,
             walk+sind*(v+dV)+cosd*(w+walk)+dw+ti*dv])

def closedhit(T,l,h):
    inds=np.flatnonzero((T.max(1)>=l).all(1)&(T.min(1)<=h).all(1))
    for i in inds:
        s=list(T[i])
        for ax in range(3):
            s=clip(clip(s,ax,l[ax],1),ax,h[ax],-1)
            if not s:break
        if s:return dict(actual_native_triangle=int(i),expanded_box_point=np.asarray(s[0]).tolist())
    return None

def proof(D,p):
    b=p['w_pitch_max_deg'];dv=p['relative_frameV_bound_mm'];dw=p['relative_frameW_bound_mm']
    ax=p['individual_tire_axis_walk_bound_mm']; ph=p['head_minus_layer_roll_bound_deg']
    out=[];g=[]
    for i,(n,T) in D.items():
        if i in SOFT:
            idx=np.unravel_index(np.argmin(T[...,1])if i==145 else np.argmax(T[...,1]),T.shape[:2])
            z=T[idx];q=envelope(abs(z-PIV),b,dv,dw,ax,ph)
            v=np.minimum(z-TARGET_LO,TARGET_HI-z)
            out.append(dict(id=i,native_triangle=int(idx[0]),native_triangle_vertex=int(idx[1]),original_UVW_mm=z.tolist(),
                            certified_upper_bound_absolute_motion_UVW_mm=q.tolist(),
                            each_initial_face_pair_minimum_margin_UVW_mm=v.tolist(),continuous_lower_remaining_margin_UVW_mm=(v-q).tolist(),
                            guaranteed_strict_nominal_ideal_geometry_if_positive_all_axes=bool(np.all(v-q>0.))))
        else:
            q=envelope(np.max(abs(T-PIV),axis=(0,1)),b,dv,dw,0.,ph)
            # Extra isotropic expansion smaller than any feature does not excuse equality.
            h=closedhit(T,TARGET_LO-q-.10,TARGET_HI+q+.10)
            if h:g.append(dict(id=i,oem=n,expanded_native_hit=h))
    return dict(box_parameters_halfwidth=p,finite_true_tire_fixed_vertex_test=out,
                all71_hard_checked_by_closed_native_triangle_clipping_against_motion_plus_extra_each_axis_mm=.10,
                hard_hits_after_expansion=g, all_hard_target_clear_with_conservative_model_margin_0p10_mm=not bool(g),
                explanation="This bound is continuous on |theta|<=5 and the entire independent parameter box. It claims no proof when the fixed material witness lower bound is negative.")

def main():
    a=argparse.ArgumentParser();a.add_argument('--base',default=DEFAULT_REPO,type=Path);v=a.parse_args()
    M=load(v.base.resolve())
    old=dict(enumerate(M.state_parts({}),1))
    D={i:(p.name,M.world(p))for i,p in old.items()if p.arm=='R'and p.head}
    assert len(D)==73 and all(D[i][0]=='50945_nominal.dat' for i in SOFT)
    assert np.array_equal(old[115].pos*.4,PIV)and old[115].name=='18938.dat'
    assert all(old[i].name=='32062.dat'and np.array_equal(abs(old[i].rot[:,0]),[0.,0.,1.])for i in (143,152))
    isolated={'nominal':(), 'relative_base_only':([0.,.15,0.],), 'donor_local_center_only':([0.,.06,.8],),
        'head_pitch_only':(D0,-.08), 'roll_difference_only':(D0,0.,1.),'tire_walk_only':(D0,0.,0.,-.8,.8)}
    one={k:case(D,5.,*x)for k,x in isolated.items()}
    assert all(a['strict_actual_triangle_point_currently_inside_ideal_target']for z in one.values()for a in z['tires'])
    assert all(not z['hard_aux_strict_points_inside_target']for z in one.values())
    args=([0.,.21,.8],-.08,1.,-.8,.8)
    q0=case(D,0.,*args);q5=case(D,5.,*args);n5=case(D,-5.,*args)
    shared=case(D,5.,[0.,.06,.8],-.08,1.,-.8,.8)
    assert q0['tires'][0]['nearest_signed_V_plane_separation_mm']<0
    assert q5['tires'][0]['nearest_signed_V_plane_separation_mm']>.050
    assert q5['tires'][0]['strict_actual_triangle_point_currently_inside_ideal_target'] is None
    assert shared['tires'][0]['strict_actual_triangle_point_currently_inside_ideal_target']
    assert n5['tires'][0]['strict_actual_triangle_point_currently_inside_ideal_target']
    assert q5['tires'][1]['strict_actual_triangle_point_currently_inside_ideal_target']
    assert not any(z['hard_aux_strict_points_inside_target'] for z in (q0,q5,n5,shared))
    f0=q0['tires'][0]['nearest_signed_V_plane_separation_mm']-.21
    sep=lambda th:f0+.21*math.cos(math.radians(th))+.8*math.sin(math.radians(th))
    aa,bb=0.,5.
    for k in range(60):
        m=(aa+bb)*.5
        if sep(m)>0.:bb=m
        else:aa=m
    assert abs(sep(5.)-q5['tires'][0]['nearest_signed_V_plane_separation_mm'])<1.e-10 and 1.3<aa<1.4
    assert .8*math.cos(math.radians(5.))-.21*math.sin(math.radians(5.))>0.
    xy=relative_mesh(D[145][1],(aa+bb)*.5,*args[:3],args[3])
    p=xy.reshape(-1,3)[int(np.argmin(xy[...,1]))]
    assert TARGET_LO[0]<p[0]<TARGET_HI[0] and TARGET_LO[2]<p[2]<TARGET_HI[2]
    outer=proof(D,STRESS);tight=proof(D,TIGHT)
    assert all(not e['guaranteed_strict_nominal_ideal_geometry_if_positive_all_axes'] for e in outer['finite_true_tire_fixed_vertex_test'])
    assert all(e['guaranteed_strict_nominal_ideal_geometry_if_positive_all_axes'] for e in tight['finite_true_tire_fixed_vertex_test'])
    assert all(not f['hard_hits_after_expansion']for f in (outer,tight))
    h0=np.asarray([.7,-.4,.2])
    p_=D[145][1][222,2];R=rot(.25,'W')
    assert np.max(abs((p_@R.T+h0-h0)@R-p_))<1e-12
    print(json.dumps(dict(status='HOLD_CORRELATED_FIRST_BITE_SENSITIVITY_ONLY_NO_PHYSICAL_ACCEPTANCE',
       base=BASE,axis='U=right R, V=down, W=front F; exact acute positive share belongs to actual world U target angle',
       pure_common_world_SE3_gauge_exactly_cancels_in_relative_transform=True,
       analysis_scope='R outer ideal solid 56mm layer plus original R 73 rotating parts, after hypothetical independent F/B support and no tray; no frame, neighbor motion, tire pressure, force or physical clearance assumed.',
       source_manifest_sha256=hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
       body_count_71_hard_2_tires=73, true_tire_axle_ids_axis_W_at_zero=[143,152],
       nominal_one_knob_at_a_time_selected_controls_at_plus5=one, full_stacked_positive_example_before_move=q0,
       full_stacked_positive_example_plus5=q5, reverse_phase_same_absolute_fixture_minus5=n5,
       same_raw_0p15_frame_sag_passed_to_cube_also_common_cancels_when_same_reference=shared,
       exact_plane_limit_for_selected_stress_path=dict(theta_limit_deg=(aa+bb)*.5,
            actual_plane_touch_extreme_native_point_in_layer_coordinates_at_limit_mm=p.tolist(),
            formula_g_mm='g(theta)=g_base + 0.21*cos(theta)+0.80*sin(theta)',g_base=f0,
            strict_first_separation_after_limit_when_ideal_box_model_holds=True),
       independent_adversarial_box_proof=outer,tighter_example_box_proof=tight,
       no_probability_no_RSS_no_assumed_tolerance_or_hardware_operation=True),indent=2,sort_keys=True))
if __name__=='__main__':main()
