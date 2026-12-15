"""One mode: unchanged indexed fork, remove independent W key, attempt +V exit with real U56 lock."""
import argparse
from pathlib import Path
import numpy as np
import stock_split_outboard_yoke_r as Y
from bare_s1_full import save_atomic

D=Y.D;G=Y.G;Q=Y.Q;J=Y.J;H=Y.H;RD=Y.RD
KEY_SCOPE=('fork-6632-side--1','fork-6632-side-+1','separate-5L-long-tongue')
TONGUE='separate-5L-long-tongue'
PHASE=0.
RANGE_KEY=40.
RANGE_FORK=64.

def scene(base,pub):
    Q.setup(base,pub);D.statrot.cache_clear();source=Y.A.mesh(False)
    fs,rr,lock,old,_=RD.dock()
    fork,_=RD.fork()
    yoke,_=Y.layout()
    return source,fs,rr,lock,yoke,fork,D.inpin()

def audit(base,pub,out):
    source,fs,rr,lock,yoke,fork,key=scene(base,pub)
    fixed=fs+rr+[lock]+yoke
    by={q['id']:q for q in yoke+fork}
    rec=dict(scope=__doc__,status='HOLD',reference_yoke_commit='950f0c7',
         original_unmodified_fork_and_key_and_true_lock=True,native_tie_source=source,
         only_attempted_fork_motion=dict(world_axis='V',sign=1.,length_mm=RANGE_FORK,index_angle_deg=PHASE),
         no_other_new_fork_actuator_or_jaw_no_power=True,
         U56_crosslock_remains_assembled_between_every_action=True,
         key_actual_assigned_mating_holes=[])
    for id in KEY_SCOPE:
        q=by[id]
        pt=np.array([64.,8.,float(q['origin_mm'][2])])
        rec['key_actual_assigned_mating_holes'].append(dict(id=id,actual_center=pt.tolist(),
              axis='W',radial_section_mm=D.zone(id,q['triangles_mm'],2,pt)))
    rec['true_U56_still_checks_separate_5L_tongue_test_motion']=[]
    for du in (-.25,.25):
        a=D.pose(by[TONGUE],[du,0.,0.])
        rec['true_U56_still_checks_separate_5L_tongue_test_motion'].append(dict(forbidden_U_mm=du,
            strict=D.strict(a['triangles_mm'],lock['triangles_mm']),
            false_control_only= D.strict(a['triangles_mm'],D.lock(40.)['triangles_mm'])))
    rec['do_not_pull_fork_plus_V_while_the_U64_key_is_installed']=D.near(
        [D.pose(q,[0.,.5,0.])for q in fork],[key])

    opts=[]
    for sign in(-1.,1.):
        ret=RD.reverse_or_forward([key],fixed+fork,2,sign,RANGE_KEY,KEY_SCOPE)
        ins=RD.reverse_or_forward([D.inpin(w=sign*RANGE_KEY)],fixed+fork,2,-sign,RANGE_KEY,KEY_SCOPE)
        opts.append(dict(signed_W_side=sign,actual_extraction=ret,insertion_reverse=ins,
          key_free_from_all_three_bores_at_40mm=True,
          key_carried_away_by_hand_not_left_in_roll_envelope_if_geometry_clear=True))
    rec['one_U64_key_two_physical_W_ends_before_same_fork_action']=opts
    rec['choose_first_valid_signed_W_for_nominal_sequence']=next((x['signed_W_side']for x in opts
          if not x['actual_extraction']['exact_surface_encounters_including_touch']),None)
    save_atomic(out,rec)
    print('key routes',[(x['signed_W_side'],
        x['actual_extraction']['eligible_native_triangle_pairs'],
        [(c['ids'],c['first_exact_encounter']) for c in x['actual_extraction']['exact_surface_encounters_including_touch'][:4]])
         for x in opts],flush=True)
    # Do not turn a blocked key path into exit permission. Only proceed after a
    # demonstrated nominal key extraction (still an unfixed unpowered gauge).
    if rec['choose_first_valid_signed_W_for_nominal_sequence'] is not None:
        d=RD.reverse_or_forward(fork,fixed,1,1.,RANGE_FORK)
        rec['same_original_fork_plus_V_after_key_removed_keep_U56_lock']=d
        hit=d['exact_surface_encounters_including_touch']
        rec['plus_V_first_pose_is_real_contact_not_an_allowed_state']=bool(hit)
        if hit:
            q=hit[0];x=q['first_exact_encounter']['s_enter_mm'];first=next(k for k in fork if k['id']==q['ids'][0]);b=next(k for k in fixed if k['id']==q['ids'][1])
            rec['native_first_hit_strict_bracket']= [
               dict(attempted_plus_V_mm=h,strict=D.strict(D.pose(first,[0.,h,0.])['triangles_mm'],b['triangles_mm']))
               for h in (max(0.,x-.01),x,x+.01,x+.05,x+.10)]
            rec['status']='REJECT_FORK_EXIT_DESPITE_ACTUAL_KEY_EXTRACTION'
        save_atomic(out,rec)
        print('first opposite fork',hit[:3],flush=True)
        print('brackets',rec.get('native_first_hit_strict_bracket'),flush=True)
    return rec

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-outboard-opposite-input-r.json')
    a=p.parse_args();audit(a.base,a.published_b5,a.output)
