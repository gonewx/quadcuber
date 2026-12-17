"""Offline, fail-closed dossier reviewer; this module cannot accept a machine or move it."""
from hashlib import sha256
import json,math,re
from pathlib import Path

PHASES=('manual','F','transfer')
GUARDS={'actual_B_zero':'independent_signed_B_index',
        'B_mechanical_capture':'reviewed_two_direction_end_stops_and_axial_capture',
        'high_tray_station':'actual_high_station_observation',
        'tray_key_left':'independent_actual_32054_left_capture',
        'tray_key_right':'independent_actual_32054_right_capture',
        'space_and_external_contacts_clear':'independent_full_hazard_volume_and_no_external_load'}
REVIEW_ONLY=dict(state='HOLD',physical_acceptance=False,may_run_F=False,may_lower_tray=False,
                 may_remove_either_key=False,hardware_commands=0,layer_commits=0)
def n(x):return type(x) in (int,float)and math.isfinite(x)
def integer_sha(x):return type(x)is str and re.fullmatch(r'[0-9a-f]{64}',x)is not None
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(p,reason):
    if not p:raise ValueError(reason)
def interval(x,reason):
    check(isinstance(x,list) and len(x)==2 and all(n(y)for y in x)and x[0]<x[1],reason)
    return x
def covers(inner,outer,why='CERTIFIED_WINDOW_NOT_COVERED'):
    check(outer[0]<=inner[0] and inner[1]<=outer[1],why)
def assess(doc,ledger):
    result=REVIEW_ONLY.copy()
    complete=[]
    try:
        mode=doc.get('mode')
        check(mode in ('synthetic','reviewed_external_records') and ledger.get('mode')==mode,'UNBOUND_REVIEW_MODE')
        orig='synthetic' if mode=='synthetic' else 'independent_review'
        x=doc.get('binding',{})
        check(x==ledger.get('binding') and isinstance(x,dict) and
              all(isinstance(x.get(k),str) and len(x[k])>0 for k in ('run','machine','cube','clock','epoch'))
              and x.get('scope')=='FIXED_B0_F65_HIGH_TRAY' and all(integer_sha(x.get(k))for k in('build','calibration','setup','route')) and
              doc.get('plan_hash')==ledger.get('plan_hash') and integer_sha(doc.get('plan_hash')),
              'RUN_OR_PLAN_UNBOUND')
        # This separately supplied ledger must be frozen at each first decision. This
        # code cannot authenticate a signature, recorder, source or a physical claim.
        minimum=ledger.get('predeclared_bridge_duration')
        check(n(minimum)and minimum>0,'NO_PREDECLARED_BRIDGE_DURATION')
        claimed=doc.get('claims',{})
        c={p:interval(claimed.get(p),'UNSTATED_STAGE_WINDOW') for p in PHASES}
        check(c['manual'][0]<c['F'][0]<c['transfer'][0] and c['manual'][1]<c['F'][1]<c['transfer'][1],
              'WRONG_STAGE_WINDOW_ORDER')
        bridges={}
        for a,b in zip(PHASES,PHASES[1:]):
            overlap=[max(c[a][0],c[b][0]),min(c[a][1],c[b][1])]
            check(overlap[1]-overlap[0]>=minimum,'NO_ADJACENT_OBSERVATION_BRIDGE')
            bridges[a+'->'+b]=overlap
        anchors=ledger.get('anchors',{})
        def anc(k):
            v=anchors.get(k)
            check(isinstance(v,list)and len(v)==2 and all(n(y)for y in v) and v[1]>=0,
                  'MISSING_OR_BAD_ANCHOR')
            return [v[0]-v[1],v[0]+v[1]]
        D={p:anc(p+'_decision') for p in PHASES}
        f0,f1,fz,fb,full=(anc(k) for k in ('F_begin','F_end','F_zero_settled','transfer_begin','FB_full_support'))
        check(D['manual'][1]<f0[0] and D['F'][1]<fb[0],
              'ACTION_BEFORE_PRIOR_DECISION')
        check(f0[1]<f1[0] and f1[1]<fz[0] and fz[1]<D['F'][0] and fb[1]<full[0]
              and full[1]<D['transfer'][0],'ACTION_OR_SETTLED_ANCHOR_ORDER')
        for p in PHASES:check(c[p][1]<D[p][0],'DECISION_PRECEDES_OBSERVATION')
        covers([f0[0],fz[1]],c['F'])
        covers([fb[0],full[1]],c['transfer'])
        sign={s:[anc(s+'_start')[0],anc(s+'_end')[1]] for s in ('minus','plus')}
        s0,s1=sorted(sign.values())
        check(all(a<b and full[1]<a for a,b in sign.values()) and s0[1]<s1[0],
              'SIGN_WINDOWS_OVERLAP_OR_BEFORE_FULL_SUPPORT')
        for s in sign.values():covers(s,c['transfer'])
        slips=doc.get('receipts')
        check(isinstance(slips,list) and all(isinstance(r,dict)for r in slips),'RECEIPT_MISSING')
        idx={r.get('id'):r for r in slips}
        check(len(idx)==len(slips),'RECEIPT_REPLAY_OR_DUPLICATE_ID')
        raw=set(); cached={}
        def get(p,role,method,proof=None,pre=None):
            k=p+':'+role
            if k in cached:return cached[k]
            r=idx.get(k); pin=ledger.get('receipts',{}).get(k)
            check(isinstance(r,dict) and isinstance(pin,dict),'RECEIPT_MISSING')
            check(pin.get('digest')==sha256(canon(r).encode()).hexdigest(),'SEALED_PAYLOAD_CHANGED')
            check(r.get('phase')==p and r.get('role')==role and r.get('method')==method,'WRONG_OR_PROXY_EVIDENCE')
            check(r.get('raw_class')==orig and pin.get('origin')==orig,'SOURCE_CLASS_MISMATCH')
            check(r.get('binding')==x and r.get('path')==x['route'] and r.get('plan_hash')==doc['plan_hash'],
                  'IDENTITY_PATH_OR_CLOCK_MISMATCH')
            digest=r.get('raw_sha')
            check(integer_sha(digest) and isinstance(r.get('channel'),str)and r['channel'],'RAW_REFERENCE_REQUIRED')
            check(digest not in raw,'RAW_REPLAY')
            raw.add(digest)
            seal=pin.get('available_at'); es=pin.get('available_error')
            check(n(seal)and n(es)and es>=0 and seal+es<=D[p][0] and (pre is None or seal+es<pre),
                  'RECEIPT_UNAVAILABLE_AT_FIRST_DECISION')
            if proof is not None:
                w=interval(r.get('window'),'GAP_OR_BAD_TIME')
                e=r.get('error')
                check(r.get('gap')is False and n(e) and e>=0 and w[0]+e<w[1]-e,
                      'GAP_OR_BAD_TIME')
                check(w[1]+e<=seal-es,'RECEIPT_CLAIMS_FUTURE_SAMPLES')
                safe=[w[0]+e,w[1]-e]
                covers(proof,safe)
            else:
                check(r.get('window') is None,'GEOMETRY_IS_NOT_A_SENSOR_RECEIPT')
                safe=None
            d=r.get('details',{})
            check(isinstance(d,dict),'EVIDENCE_DETAIL_MISSING')
            cached[k]=(safe,d)
            return safe,d
        def guards(p):
            ds={k:get(p,k,v,c[p])[1] for k,v in GUARDS.items()}
            b=ds['actual_B_zero']
            check(b.get('observed_B_index')==0 and b.get('distinguished_from_true_180') is True
                  and integer_sha(b.get('independent_reference_sha')),
                  'B_ZERO_OR_180_AMBIGUOUS')
            cap=ds['B_mechanical_capture']
            check(all(integer_sha(cap.get(k)) for k in
                  ('negative_stop_witness_sha','positive_stop_witness_sha','axial_capture_witness_sha')) and
                  len({cap['negative_stop_witness_sha'],cap['positive_stop_witness_sha'],cap['axial_capture_witness_sha']})==3,
                  'B_PHYSICAL_LOCK_INCOMPLETE')
            ta=ds['high_tray_station']
            check(ta.get('actual_station')=='retained_high' and integer_sha(ta.get('datum_sha')),'ACTUAL_HIGH_STATION_UNKNOWN')
            for side in ('left','right'):
                key=ds['tray_key_'+side]
                check(key.get('physically_observed_key')=='32054_'+side and
                      integer_sha(key.get('end_retention_sha')),'EITHER_KEY_NOT_PHYSICALLY_RETAINED')
            clear=ds['space_and_external_contacts_clear']
            check(clear.get('unobserved_volume') is False and clear.get('hand_or_aux_contact') is False and
                  integer_sha(clear.get('registered_hazard_volume_sha')),'OCCLUSION_OR_HAND_NOT_CLEARED')
        def f_actual_zero(p,window):
            _,fz=get(p,'F_zero','external_signed_zero_and_stationary',window)
            check(fz.get('observed_F_index')==0 and fz.get('distinguished_from_other_detents')is True and
                  integer_sha(fz.get('independent_reference_sha')),'F_ZERO_UNPROVEN')
        guards('manual')
        get('manual','tray_independent_support','direct_tray_custody_with_no_other_upward_source',c['manual'])
        _,pd=get('manual','actual_open_pose','external_signed_pose_and_jaw_readback',c['manual'])
        check(pd.get('angles')=={'B':0,'F':65,'R':65,'L':65} and pd.get('all_open')is True,'WRONG_INSTALLED_OPEN_POSE')
        complete.append('MANUAL_DOSSIER')
        guards('F')
        get('F','tray_support_during_return','direct_tray_custody_with_no_other_upward_source',c['F'])
        _,geo=get('F','geometry','continuous_full_loaded_rig_certificate',pre=f0[0])
        check(geo.get('transitions_exhaustive')is True and geo.get('covers_candidate_error_domain')is True and
              geo.get('old_sample_count_not_a_certificate')is True,'WHOLE_RIG_CERTIFICATE_INCOMPLETE')
        _,fa=get('F','F_actual_return','independent_actual_motion_continuity',[f0[0],f1[1]])
        check(fa.get('start_F')==65 and fa.get('end_F')==0 and fa.get('no_unobserved_interval')is True,
              'F_RETURN_TRACE_INCOMPLETE')
        f_actual_zero('F',[fz[0],c['F'][1]])
        complete.append('F_TRACE_DOSSIER')
        guards('transfer')
        f_actual_zero('transfer',c['transfer'])
        # Existing before-state weight dossier is reused, rather than constructing a new
        # force calculation. The separately reviewed continuous bridge binds the handoff.
        get('transfer','tray_pre_transfer','direct_tray_custody_with_no_other_upward_source',
            [c['transfer'][0],fb[1]])
        get('transfer','continuous_tray_to_FB','audited_continuous_tray_to_FB_load_transfer',[fb[0],full[1]])
        for jaw in ('F','B'):
            _,load=get('transfer',jaw+'_actual_load','locally_attributed_positive_receiver_load',[fb[1],c['transfer'][1]])
            check(load.get('jaw')==jaw and load.get('loads_tared_at_same_configuration')is True,'ACTUAL_JAW_LOAD_MISSING')
        _,total=get('transfer','FB_reconciled','independent_full_cube_weight_reconciliation',[full[1],c['transfer'][1]])
        check(total.get('predeclared_bounds_reconciled')is True and total.get('other_support_or_donor_within_bound')is True,
              'PAIR_NOT_SHOWN_TO_TAKE_FULL_WEIGHT')
        for k,w in sign.items():
            _,v=get('transfer','torque_'+k,'actual_signed_reaction_and_no_slip',w)
            check(v.get('sign')==(-1 if k=='minus' else 1)and v.get('full_hold_during_signed_window')is True,
                  'SIGNED_TORQUE_INVALID')
        complete.append('TRANSFER_DOSSIER')
        check(set(idx)==set(cached),'UNREVIEWED_EXTRA_RECEIPT')
        return dict(result,reason='SYNTHETIC_SHAPE_ONLY' if mode=='synthetic'else 'INDEPENDENT_RAW_PHYSICAL_REVIEW_REQUIRED',
                    retained_geometry_and_observation_bridges=bridges,
                    structural_dossiers=complete)
    except (KeyError,TypeError,ValueError,AttributeError) as exc:
        return dict(result,reason=str(exc),structural_dossiers=complete)

if __name__=='__main__':
    import sys
    if len(sys.argv)!=3:
        raise SystemExit('expected packet.json and independently frozen first-decision ledger.json')
    packets=[json.loads(Path(p).read_text(encoding='utf8'))for p in sys.argv[1:]]
    print(json.dumps(assess(*packets),ensure_ascii=False,indent=2))
