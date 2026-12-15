"""Engineering-only two side corridors: native 2739a and actual extended-tongue interference."""
import argparse,hashlib,math,subprocess
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
import stock_split_5996_r_tie_probe as F
import stock_split_radial_input_fork_r as RD
from bare_s1_full import save_atomic
S=F.S;D=S.D;Q=D.Q;G=D.G;J=D.J;H=D.H
SOURCE=H/'oem-2739a-r-raw'
URL=F.SRC+'parts/2739a.dat'
DEBIAN_SOURCE='https://sources.debian.org/data/main/l/ldraw-parts-free/2502%2Bdfsg-2/parts/2739a.dat'
GATE=S.SQRAD+S.DELTA
W=np.array([0.,0.,1.])

def mesh(net):
    F.assets()
    p=SOURCE/'2739a.dat'
    if not p.exists():
        if not net:raise FileNotFoundError(p)
        for from_url in (URL,DEBIAN_SOURCE):
            try:
                raw=subprocess.check_output(['curl','-fsSL','--max-time','12',from_url],stderr=subprocess.DEVNULL)
            except subprocess.CalledProcessError:
                continue
            if raw.startswith(b'0 ')and b'!LDRAW_ORG Part' in raw: break
        else:raise RuntimeError('No verifiable 2739a asset at its official or Debian preserved source')
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    raw=p.read_bytes();L=G.C.files['2739a.dat']=raw.decode('utf-8-sig').splitlines()
    official=[]
    for l in L:
        a=l.split()
        if a and a[0]=='1' and a[-1].replace('\\','/').lower()=='s/2739as01.dat':
            official.append(.4*np.array(a[2:5],float))
    G.C.mesh.cache_clear()
    assert np.allclose(official, [[0.,0.,0.],[0.,0.,40.]])
    return dict(url=(DEBIAN_SOURCE if b'Part UPDATE 2009-01' in raw else URL),
       current_reference='https://library.ldraw.org/parts/3063',
       sha256=hashlib.sha256(raw).hexdigest(),official_socket_centers_mm=np.array(official).tolist())

def geometry(delta,si):
    A=np.array([64.+delta,si*16.,0.]);P=np.array([48.,si*40.,0.])
    def J(a):return P+[-16.*math.cos(a),-si*16.*math.sin(a),0.]
    theta=brentq(lambda a:np.linalg.norm(A-J(a))-40.,math.radians(-15),math.radians(15))
    C=P+[-24*math.cos(theta)+12*math.sin(theta),si*(-24*math.sin(theta)-12*math.cos(theta)),0.]
    return A,J(theta),P,C,theta

def native_rows(delta,si):
    A,B,p,c,th=geometry(delta,si)
    e=(B-A)/40.;m=np.stack((np.cross(W,e),W,e),axis=1)
    q=D.add(f'new-stock-2739a-corridor-{si:+g}','2739a',A,m,14)
    return [q,F.stud(f'proposed-rear-ball-6628-{si:+g}',A,1.),
            F.stud(f'proposed-jaw-ball-6628-{si:+g}',B,1.)]

def radical(m,axis=2):
    """Exact min projected radius through each native triangle in this orientation."""
    return min(S.E.best_radius(list(t),axis)[0] for t in m)

def audit(base,pub,out,net):
    Q.setup(base,pub);D.statrot.cache_clear()
    assets=mesh(net)
    anchor_delta=np.array([32.,40.])
    n=anchor_delta/np.linalg.norm(anchor_delta)
    theta=[geometry(x,1)[4] for x in (-2.,2.)]
    angular_endpoint_envelope=32.*math.sin(.5*max(abs(a)for a in theta))
    A_lower=min(float(np.asarray([64.+x,16.])@n)for x in(-2.,2.))
    B_lower=np.linalg.norm(anchor_delta)-angular_endpoint_envelope
    centerline_lb=min(A_lower,B_lower)
    bones=G.C.mesh('2739a.dat')*.4
    rad=np.linalg.norm(bones[...,:2],axis=-1)
    sdist=np.linalg.norm(np.stack([rad,np.maximum(0.,np.maximum(-bones[...,2],bones[...,2]-40.))],axis=-1),axis=-1)
    link_bound=float(sdist.max())
    keys=G.C.mesh('6628.dat')*.4
    stud_bound=float(np.linalg.norm(keys[...,1:],axis=-1).max())
    scope=dict(scope=__doc__,state='ARCHITECTURE_HOLD',source=assets,
        reference_sweep=dict(axis='W',outer_layer_axis_mm=[56./6.,28.],nominal_disk_radius_mm=S.SQRAD,
          uncertainty_padding_mm=S.DELTA,sufficient_role_specific_separation_radius_mm=GATE),
        centered_signed_stem_does_not_claim_a_root_or_shoe=True,
        corridor_stroke_geometric_probe_not_permitted_overtravel_mm=[-2.,2.],
        theta_endpoint_deg_in_each_mirrored_local_side=[math.degrees(a)for a in theta],
        continuous_endpoint_local_motion_bound_mm=angular_endpoint_envelope,
        continuous_straight_segment_min_projected_radius_bound_mm=centerline_lb,
        native_stock_2739a_maximum_distance_from_40mm_ball_segment=link_bound,
        native_6628_transverse_outer_radius_mm=stud_bound,
        continuous_native_link_to_assumed_adjacent_sweep_lower_gap_mm=float(centerline_lb-link_bound-GATE),
        continuous_proposed_endpoint_studs_to_assumed_adjacent_sweep_lower_gap_mm=float(centerline_lb-stud_bound-GATE),
        stationary_crank_alpha_monotonic_by_interval=True,
        per_branch_diag_per_1mm_incoming_U_stroke_rad=1./12.,
        per_branch_hypothetical_shoe_normal_inward_mm_per_1mm_incoming_U=2.,
        not_force_or_rubber_claim=True)
    sample=[]
    for v in(-2.,0.,2.):
        for s in(-1,1):
            A,B,P,C,a=geometry(v,s)
            qq=native_rows(v,s)
            sample.append(dict(incoming_U_diagnostic_mm=v,side=s,joint_A=A.tolist(),joint_B=B.tolist(),
                 abstract_ground_pivot=P.tolist(),hypothetical_shoe_point_C=C.tolist(),
                 true_native_mesh_projected_min_radius_mm={q['id']:radical(q['triangles_mm'])for q in qq}))
    scope['diagnostic_true_rod_stud_static_positions']=sample
    fixed,rot,k,old,_=RD.dock()
    act=D.inpin()
    # Replacement tongue is examined in isolation, never changes the frozen old fixture.
    # 32316 native five actual round bores center -16,-8,0,8,16 map to U48..80.
    anew=D.add('trial-extra-two-rod-input-bores-32316','32316',[64.,8.,0.],D.LU,14)
    tri=anew['triangles_mm']
    scene=fixed+rot+[k,act]
    excluded=[q['id']for q in (k,act)]
    scope['32316_extended_tongue_native_real_W_bores']=[
       dict(coordinate=[float(u),8.,0.],actual_round_radius_mm=D.zone(anew['id'],tri,2,np.array([u,8.,0.])))
       for u in(48.,56.,64.,72.,80.)]
    scope['extended_tongue_vs_unchanged_original_fixture']=dict(
        hard_zero=[x for x in D.near([anew],scene)if not (set(x['ids'])&set(excluded))],
        ideal_plus_U_two_mm=D.exact_along([anew],scene,0,1.,2.,excluded),
        ideal_minus_U_two_mm=D.exact_along([anew],scene,0,-1.,2.,excluded),
        conceptual_U_travel_inputs_k_and_act_ignored_only_for_this_non_mating_body_check=True)
    # The hypothesis deliberately keeps the original lock and its independent input.
    # Check stock narrow rods and W-ball studs side-by-side against preserved surroundings at checked poses,
    # not against an invented load-bearing fork. The required rear yoke and shoes are absent.
    scope['corridor_actual_pieces_vs_frozen_fixture_nominal']=D.near(
       native_rows(0.,1)+native_rows(0.,-1),scene+[anew])
    save_atomic(out,scope)
    print('continuous corridor margin, link, studs',scope['continuous_native_link_to_assumed_adjacent_sweep_lower_gap_mm'],
         scope['continuous_proposed_endpoint_studs_to_assumed_adjacent_sweep_lower_gap_mm'])
    print('tongue separately',scope['extended_tongue_vs_unchanged_original_fixture'])
    print('two new stock rods/studs vs preserved fixture',scope['corridor_actual_pieces_vs_frozen_fixture_nominal'])
    return scope

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('--get-official',action='store_true')
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-outboard-corridor-r.json')
    a=p.parse_args();audit(a.base,a.published_b5,a.output,a.get_official)
