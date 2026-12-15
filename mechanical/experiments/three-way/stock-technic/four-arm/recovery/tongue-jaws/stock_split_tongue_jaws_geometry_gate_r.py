"""OEM single-R tongue-to-two-jaw geometric spike. Not a realized clamp."""
import argparse, math
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation
import stock_split_indexed_input_lock_r as D
import s1_g24_rk_p2_manual_jaw as M
import s1_g24_r2_b5_envelope as E
from bare_s1_full import save_atomic

G=D.G;Q=D.Q;J=D.J;H=G.H
U_LOCK=56.
INPUT_REF=np.array([48.,8.,0.])
# s: (positive fore stem station of the independent collar, side of collar's W aperture,
#      center pitch, actual beam, arm plane W, native liftarm extra hole end)
OPT={-1:(12.,-1.,56.,'40490',-8.),1:(6.,1.,24.,'32316',8.)}
P_U=44.;P_V=36.
NEAR=56./6.;FAR=28.;SQRAD=FAR*math.sqrt(2)
DELTA=math.sqrt(3.)+2*FAR*math.sqrt(3.)*math.sin(math.radians(1.))
# Outboard, physical limit of the stem in LDraw; not rubber deformation model.
pad_along_stem=19.8

def basis(s,th):
    a=math.radians(th)
    e=np.array([-math.cos(a),-s*math.sin(a),0.])
    ni=np.array([math.sin(a),-s*math.cos(a),0.])
    return e,ni,np.array([P_U,s*P_V,0.])

def points(s,th):
    e,n,p=basis(s,th);t,ds,*_=OPT[s]
    q=p+t*e
    return p,q,q+ds*8*n

def solve(s,stroke):
    t=INPUT_REF+[stroke,0.,0.]
    F=lambda a:float(np.linalg.norm(points(s,a)[2]-t)-OPT[s][2])
    return brentq(F,-30.,0.,xtol=1.e-12)

def rows(s,th,stroke,unused='both-distal'):
    tag='negative' if s==-1 else 'positive'
    t,ds,L,b,w=OPT[s]
    p,q,j=points(s,th)
    e,n,_=basis(s,th); z=np.array([0.,0.,1.])
    add=lambda fn,id,q,V=D.I,color=71:D.add(tag+'-'+fn,id,q,V,color)
    arm=[add('jaw-native-stem-5713','5713',p,np.stack([e,z,np.cross(e,z)],1),14),
         add('true-drive-collar-6536','6536',q,np.stack([e,ds*n,np.cross(e,ds*n)],1),71)]
    padrot=np.stack([n,np.cross(e,n),e],1)
    arm+=[dict(add('pad-45590','45590',p+pad_along_stem*e,padrot,0),material='rubber')]
    for dist,key in [(13.8,'near'),(25.8,'far')]:
        arm+=[add(key+'-half-bush-not-positive-capture','32123a',p+dist*e,padrot,71)]
    I=INPUT_REF+[stroke,0.,0.]
    d=(j-I)/L
    # Known thick beam has one more round hole than needed. Show alternate orientation
    # as a separate snapshot: moving that overhang is not an unmodeled cut.
    extra=-4. if unused==f'{tag}-proximal' else 4.
    arm.append(add('true-bore-tie-'+b,b,(j+I)*.5+extra*d+[0.,0.,w],
        np.stack([np.cross(z,d),z,d],1),1))
    arm.append(add('drive-pin-2780','2780',j+[0.,0.,w*.5],D.RW,8))
    return arm

def protected_union_or_witness(data,axis,sign,grow):
    """Triangle clip to the signed expanded layer slab, then find exact projected radius."""
    out=[]
    lo=NEAR-grow;hi=FAR+grow;radius=SQRAD+grow
    for p in data:
        a=p['triangles_mm'];s=sign*a[...,axis]
        ids=np.flatnonzero((s.max(1)>=lo-1.e-8)&(s.min(1)<=hi+1.e-8))
        v=(float('inf'),None,None)
        for i in ids:
            poly=E.clipped(list(a[i]),axis,sign*lo,sign)
            poly=E.clipped(poly,axis,sign*hi,-sign)
            if len(poly)<2:continue
            r,w=E.best_radius(poly,axis)
            if r<v[0]:v=(r,w,int(i))
        # No clipped triangles means the entire tested surface lies outside this layer slab.
        if v[1] is None:continue
        if v[0]<=radius+1.e-8:
            out.append(dict(id=p['id'],part=p['part_id'],material=p['material'],
               assumption_only=(grow!=0.),radial_inside_envelope_mm=radius-v[0],
               native_triangle=v[2],point_UVW_mm=v[1].tolist()))
    return out

def build(base,pub):
    Q.setup(base,pub);D.statrot.cache_clear()
    s,_=D.static();r,_=D.statrot();lk=D.lock(); X=D.tongue()
    old=s+r+[lk,X]
    cols=[]
    for stroke in (-2.,-1.,-.25,0.,.25,.5):
        cur=[];k=[]
        for si in (-1,1):
            th=solve(si,stroke)
            a=rows(si,th,stroke)
            cur+=a
            k.append(dict(side=si,A=th,J=points(si,th)[2].tolist(),
                        actual_soft_skin_only=M.cube_overlap([q for q in a if q['material']=='rubber']),
                        actual_56_face_section=E.contact_zone(a,'R')))
        cols.append(dict(attempted_U_diagnostic_mm=stroke,moving_tongue_unlocked_for_motion=(stroke!=0.),
             pinned_circle_branches=k,native_hard_cube=M.cube_overlap([x for x in cur if x['material']=='hard'])))
    a=sum([rows(si,solve(si,0.),0.)for si in(-1,1)],[])
    F=D.add('new-common-output-pin-3705','3705',INPUT_REF,D.RW,14)
    valid=set()
    for side in ('negative','positive'):
        for x,y in [('jaw-native-stem-5713','true-drive-collar-6536'),
                    ('jaw-native-stem-5713','pad-45590'),
                    ('jaw-native-stem-5713','near-half-bush-not-positive-capture'),
                    ('jaw-native-stem-5713','far-half-bush-not-positive-capture'),
                    ('true-drive-collar-6536','drive-pin-2780')]:
            valid.add(frozenset([side+'-'+x,side+'-'+y]))
        beam='true-bore-tie-'+('40490'if side=='negative'else '32316')
        valid.add(frozenset([side+'-'+beam,side+'-drive-pin-2780']))
        valid.add(frozenset([side+'-'+beam,F['id']]))
    valid.add(frozenset([X['id'],F['id']]))
    def collision(moving):
        return [z for z in D.near(moving+[F],old+moving+[F]) if frozenset(z['ids'])not in valid]
    offs=[]
    for variant in ('both-distal','negative-proximal','positive-proximal'):
        q=sum([rows(si,solve(si,0.),0.,variant) for si in(-1,1)],[])
        offs.append(dict(under_test=variant,untyped_strict=collision(q)))
    m=[]
    for si in (-1,1):
        th=solve(si,0.)
        p,_,j=points(si,th)
        h=INPUT_REF-j;h=h/np.linalg.norm(h)
        mcoef=float(np.cross(j-p,h)[2])
        dperu=(solve(si,1.e-4)-solve(si,-1.e-4))/(2.e-4)
        z=next(q for q in a if q['id'].startswith('negative' if si<0 else 'positive') and q['material']=='rubber')
        skin=E.contact_zone([z],'R')[0]
        arm=[P_U-u for u in skin['world_X_range_mm']]
        sign1=si # outsized normal from cube to pad, along signed V
        tr=[-sign1*(u-P_U)/mcoef for u in skin['world_X_range_mm']]
        m.append(dict(side=si,theta_deg_at_same_shared_lock=th,d_theta_deg_per_dU_mm=dperu,
            per_1N_cube_normal_clamp_moment_Nmm_range=sorted(arm),
            tie_signed_tension_N_per_1N_pad_normal=sorted(tr),tie_tension_positive_compression_negative=True,
            calculated_at_assumed_pivots_not_actual_strength=True))
    exact=[]
    for side in (-1,1):
        p=next(q for q in a if ('negative' if side<0 else 'positive') in q['id'] and '-true-bore-tie-'in q['id'])
        hits=[]
        for az in range(0,360,10):
            psi=math.radians(az)
            vector=math.radians(2.)*np.array([math.cos(psi),math.sin(psi),0.])
            R=Rotation.from_rotvec(vector).as_matrix()
            for v in (-1.,0.,1.):
                c=np.array([1.,v,float(side)])
                t=dict(p,triangles_mm=(p['triangles_mm']-c)@R)
                for q in protected_union_or_witness([t],2,side,0.):
                    w=np.asarray(q['point_UVW_mm'])
                    hits.append(dict(q,perturbation_not_nominal=True,
                         cube_translation_world_UVW_mm=c.tolist(),
                         cube_rotation_vector_world_radians=vector.tolist(),
                         cube_tilt_azimuth_deg=az,cube_tilt_total_deg=2.,
                         actual_mesh_point_world_UVW_mm=(w@R.T+c).tolist(),
                         signed_quarter_turn_positive=E.angle_cert(w,2,1),
                         signed_quarter_turn_negative=E.angle_cert(w,2,-1)))
        exact.append(dict(side=side,pose_samples=108,actual_signed_hit_samples=len(hits),
             worst_native=sorted(hits,key=lambda h:h['radial_inside_envelope_mm'],reverse=True)[:3],
             zero_samples_never_proves_full_error_box=True))
    shoulder=[];eq=[]
    for side,rec in zip((-1,1),m):
        th=solve(side,0.);E0,n,_=basis(side,th)
        a0=rows(side,th,0.)
        src,dest=a0[0],a0[1]
        probe=D.strict(src['triangles_mm'],dest['triangles_mm'])
        w=None if probe is None else float((np.array(probe['witness_UVW_mm'])-src['origin_mm'])@E0)
        shoulder.append(dict(side=side,checked_axle_to_nominal_collar_designed_pair=probe,
            strict_witness_stem_local_X_mm=w,
            stem_native_circular_pivot_extends_to_3p6mm_not_key=bool(w is not None and w<3.6),
            not_treating_key_round_shoulder_as_normal_fit=True))
        axis=INPUT_REF-points(side,th)[2];axis/=np.linalg.norm(axis)
        force=-axis*np.mean(rec['tie_signed_tension_N_per_1N_pad_normal'])
        eq.append(dict(side=side,tie_force_on_input_per_one_N_cube_normal=force.tolist(),
                        moment_about_input_center_from_W_plane_Nmm=np.cross([0.,0.,OPT[side][4]],force).tolist()))
    return dict(scope=__doc__,status='HOLD',frozen_input_lock_unchanged_44294_at_U56_V8=True,
        true_32523_output_round_hole_radial_section_mm=D.zone(X['id'],X['triangles_mm'],2,INPUT_REF),
        paired_assumed_pivot_coordinates_and_1N_pad_reactions_not_a_force_test=eq,
        axial_collar_fits_and_round_shoulder_witnesses=shoulder,
        exact_moved_cube_W_scenarios_not_full_tolerance_grid=exact,
        nominal_branches_assume_two_pivots_not_built=[[P_U,-P_V,0.],[P_U,P_V,0.]],
        existing_real_32523_free_hole_U48_V8_W_not_the_lock_aperture=True,
        output_axle_3705_W_halflength_16_not_positive_axial_retained=True,
        no_independent_real_jaw_pivot_support_to_rotor=True,
        collar_must_be_independently_captured_against_axial_migration_no_friction_exception=True,
        this_does_not_claim_an_original_fork_that_drives_under_load=True,
        branch_reaction_model=m,native_nominal_overhang_variants=offs,
        native_geometry_orthogonal_W_axis=[
          dict(sign=i,ideal=protected_union_or_witness(a+[F],2,i,0.),
               conservative_assumed_box_and_roll=protected_union_or_witness(a+[F],2,i,DELTA))
          for i in(-1,1)],
        impossibility_at_same_phase_for_V_axis_without_retracting_or_handoff=[
          dict(sign=i,nominal=protected_union_or_witness(a+[F],1,i,0.))for i in(-1,1)],
        error_scenario_is_not_manufacturing=DELTA,diagnostic_circle_solve=cols)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-tongue-jaws-geometry-gate-r.json')
    a=p.parse_args()
    x=build(a.base,a.published_b5);save_atomic(a.output,x)
    print('reactions',x['branch_reaction_model'])
    for v in x['native_nominal_overhang_variants']:
       print(v['under_test'],[q['ids'] for q in v['untyped_strict']])
    for v in x['native_geometry_orthogonal_W_axis']:
       print('W',v['sign'],v['ideal'],v['conservative_assumed_box_and_roll'])
    for v in x['diagnostic_circle_solve']:
       print('stroke',v['attempted_U_diagnostic_mm'],'hard',v['native_hard_cube'],
             'rubber',[(k['A'],k['actual_soft_skin_only'],k['actual_56_face_section'])for k in v['pinned_circle_branches']])
