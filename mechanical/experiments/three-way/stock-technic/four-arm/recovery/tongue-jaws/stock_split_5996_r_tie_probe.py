"""Native 5996 vs failed 40490 at the identical R negative branch and cube transform."""
import argparse,hashlib,math,subprocess
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import stock_split_tongue_jaws_geometry_gate_r as S
from bare_s1_full import save_atomic

D=S.D;G=S.G;Q=S.Q;J=S.J;H=S.H
SRC='https://library.ldraw.org/library/official/'
ROOT=('5996.dat','6628.dat')
AZ=260.;TILT=2.;OFFSET=np.array([1.,-1.,-1.])
W=np.array([0.,0.,1.])
SOURCE=H/'oem-5996-r-raw'

def assets(net=False):
    src={}
    def one(name,homes):
        name=name.lower().replace('\\','/')
        if name in src:return
        for root in homes:
            p=SOURCE/root/name
            if p.exists():
                raw=p.read_bytes()
                break
        else:
            if name not in ROOT:
                try:
                    G.C.files[G.C.resolve(name)]
                    return
                except KeyError:
                    pass
            if not net:raise FileNotFoundError(name)
            for root in homes:
                p=SOURCE/root/name
                try:raw=subprocess.check_output(['curl','-fsSL','--max-time','16',SRC+root+name],stderr=subprocess.DEVNULL)
                except subprocess.CalledProcessError:continue
                if raw.startswith(b'0 ') and b'!LDRAW_ORG' in raw:
                    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
                    break
            else:raise RuntimeError(name)
        src[name]=dict(source=SRC+root+name,sha256=hashlib.sha256(raw).hexdigest())
        G.C.files[name]=raw.decode('utf-8-sig').splitlines()
        for a in G.C.files[name]:
            a=a.split()
            if a and a[0]=='1':
                key=' '.join(a[14:]).replace('\\','/').lower()
                one(key,('parts/',)if '/'in key else ('p/','parts/'))
    for n in ROOT:one(n,('parts/',))
    G.C.mesh.cache_clear()
    if len(anchors())!=2 or not math.isclose(np.linalg.norm(np.diff(anchors(),axis=0)),56.):
        raise ValueError('5996 official 56 mm socket pitch was not verified')
    return src

def anchors():
    pts=[]
    for l in G.C.files['5996.dat']:
        a=l.split()
        if a and a[0]=='1' and a[-1].replace('\\','/').lower()=='s/2739as01.dat':
            pts.append(.4*np.array(a[2:5],float))
    return np.array(pts)

def rod(w,flip=False):
    A=S.INPUT_REF.copy();B=S.points(-1,S.solve(-1,0.))[2]
    A[2]=B[2]=w
    ax=(B-A)/56.;y=W if not flip else -W
    R=np.stack((np.cross(y,ax),y,ax),axis=1)
    return D.add('new-negative-native-towball-link-5996','5996',A,R,14),A,B,ax

def stud(id,q,sg):
    e=sg*W
    # Official 6628 sphere center local X=-10 LDU=-4 mm from its shoulder.
    M=np.stack((e,np.array([0.,1.,0.]),np.cross(e,np.array([0.,1.,0.]))),axis=1)
    return D.add(id,'6628',q+4.*e,M,8)

def witness(q,R,shift):
    a=dict(q,triangles_mm=(q['triangles_mm']-shift)@R)
    out=S.protected_union_or_witness([a],2,-1,0.)
    for z in out:
        p=np.asarray(z['point_UVW_mm'])
        z['actual_mesh_point_world_UVW_mm']=(p@R.T+shift).tolist()
        z['positive_quarter_angle']=S.E.angle_cert(p,2,1)
        z['negative_quarter_angle']=S.E.angle_cert(p,2,-1)
    return out

def margin_against_same_ideal_layer(q,R,shift):
    # A radial+axial epsilon dilation contains the exact Euclidean epsilon dilation.
    # No surface in the enlarged solid proves >= lower bound for this case only.
    a=dict(q,triangles_mm=(q['triangles_mm']-shift)@R)
    if S.protected_union_or_witness([a],2,-1,0.):return 0.
    low,high=0.,16.
    assert S.protected_union_or_witness([a],2,-1,high)
    for _ in range(18):
        mid=(low+high)*.5
        if S.protected_union_or_witness([a],2,-1,mid): high=mid
        else:low=mid
    return low

def strict_unmatched(p,other):
    return D.near(p,other)

def run(base,pub,out,net):
    Q.setup(base,pub);D.statrot.cache_clear();src=assets(net)
    a=math.radians(AZ)
    vector=np.radians(TILT)*np.array([np.cos(a),np.sin(a),0.])
    R=Rotation.from_rotvec(vector).as_matrix()
    oldrows=S.rows(-1,S.solve(-1,0.),0.)
    old=next(q for q in oldrows if '-true-bore-tie-' in q['id'])
    ref=witness(old,R,OFFSET)
    assert len(ref)==1 and ref[0]['native_triangle']==2768 and math.isclose(ref[0]['radial_inside_envelope_mm'],.43630922177706566)
    fixed,rot,lk,X,_=__import__('stock_split_radial_input_fork_r').dock()
    positive=S.rows(1,S.solve(1,0.),0.)
    # Include the proposed input pin in the collision diagnostic; it is not a stock interface to the balls.
    needle=D.add('original_positive_and_negative-common-W-key','3705',S.INPUT_REF,D.RW,14)
    unchanged=fixed+rot+[lk,X,needle]+positive
    # Also retain the rejected 6536 in a labeled separate readout to prevent the rod swap being reported as a jaw fix.
    rejected=[q for q in oldrows if q is not old]
    outd=dict(scope=__doc__,status='HOLD',native_sources=src,
         exact_original_right_side_axial_key_separate_rotate_stop_unchanged=True,
         measured_force_pullout_or_snap_elasticity=False,
         no_real_distal_or_proximal_anchor_for_balls=True,
         frozen_negative_each_ball_P_J_pitch_mm=56.,LDraw_anchors_in_native_mm=anchors().tolist(),
         cube_translation_world_UVW_mm=OFFSET.tolist(),
         cube_rotation_vector_world_rad=vector.tolist(),same_40490_negative_witness=ref,
         unchanged_positive_collar_round_shoulder_unchanged_rejected=True,comparisons=[])
    for w in (0.,-2.,-4.,-6.,-8.):
        q,A,B,e=rod(w)
        pb=stud('one-piece-6628-proximal',A,-1.)
        db=stud('one-piece-6628-distal',B,-1.)
        both=[pb,db]
        raw=q['triangles_mm']
        corners=raw.reshape((-1,3))
        enddist=(corners-A)@e
        near=raw[((raw-A)@e).min(1)>10.]
        near=near[((near-A)@e).max(1)<46.]
        c=dict(same_U_V_projected_pivot_locations_W_mm=w,
           near_ball_world=A.tolist(),distal_ball_world=B.tolist(),
           true_ball_socket_separation_mm=float(np.linalg.norm(B-A)),
           actual_rod_total_native_W_span_mm=[float(corners[:,2].min()),float(corners[:,2].max())],
           internal_shank_away_from_both_sockets_W_span_mm=[float(near[...,2].min()),float(near[...,2].max())],
           same_perturbation_5996=witness(q,R,OFFSET),
           conservative_positive_surface_margin_mm_same_case_only={u['id']:margin_against_same_ideal_layer(u,R,OFFSET)
             for u in [q,*both]},
           same_perturbation_provisional_6628_studs=sum([witness(u,R,OFFSET)for u in both],[]),
           seated_rod_stud_pairs_strict_diagnostic=strict_unmatched([q],both),
           old_mating_collar_and_jaw_still_rejected_strict=strict_unmatched([q]+both,rejected),
           unchanged_positive_and_lock_pieces_strict=strict_unmatched([q]+both,unchanged))
        outd['comparisons'].append(c)
    save_atomic(out,outd)
    # Isolated cup, point along axis/normal probes against stock stud only.
    q,A,B,e=rod(0.)
    b=stud('one-piece-6628-proximal',A,-1.)
    outd['isolated_ball_joint_signed_relative_probe_no_assembly_permission']=[]
    for d,label in ((e,'lengthwise nominal pull/push'),(W,'along the cup opening')):
        for p in (-2.,-1.,-.5,-.25,0.,.25,.5,1.,2.):
            g=D.pose(q,p*d)
            outd['isolated_ball_joint_signed_relative_probe_no_assembly_permission'].append(
               dict(direction=label,millimeters=p,mesh_strict=D.strict(g['triangles_mm'],b['triangles_mm'])))
    save_atomic(out,outd)
    print('native pitch, reference',outd['LDraw_anchors_in_native_mm'],ref)
    for x in outd['comparisons']:
       print('link W',x['same_U_V_projected_pivot_locations_W_mm'], 'same scenario',x['same_perturbation_5996'],x['same_perturbation_provisional_6628_studs'],
             'unmodified conflicts',[(k['ids'],k['witness_world_mm'])for k in x['unchanged_positive_and_lock_pieces_strict']])
    return outd
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('--get-official',action='store_true')
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-5996-r-tie-probe.json')
    a=p.parse_args()
    run(a.base,a.published_b5,a.output,a.get_official)
