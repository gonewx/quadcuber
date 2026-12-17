"""No hardware I/O. These are entirely invented format examples, not measurements."""
from hashlib import sha256
import copy,json,sys,unittest
from witness import assess
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def h(x):return sha256(x.encode()).hexdigest()
def fixtures():
    ctx=dict(run='synthetic-run',machine='synthetic-machine',cube='synthetic-cube',scope='FIXED_B0_F65_HIGH_TRAY',
             clock='synthetic-clock',epoch='one',build=h('build'),calibration=h('cal'),setup=h('setup'),route=h('one-route'))
    ledger=dict(mode='synthetic',binding=ctx.copy(),plan_hash=h('predeclared-plan'),predeclared_bridge_duration=2,receipts={},
                anchors=dict(manual_decision=[134,0],F_decision=[224,0],transfer_decision=[304,0],
                 F_begin=[140,1],F_end=[179,1],F_zero_settled=[185,1],transfer_begin=[231,1],FB_full_support=[237,1],minus_start=[243,1],minus_end=[249,1],
                 plus_start=[261,1],plus_end=[267,1]))
    case=dict(mode='synthetic',binding=ctx.copy(),plan_hash=ledger['plan_hash'],
              claims=dict(manual=[110,130],F=[125,220],transfer=[215,300]),receipts=[])
    def put(phase,role,method,window,seal,**evidence):
        rid=f'{phase}:{role}'; entry=dict(id=rid,phase=phase,role=role,method=method,binding=ctx.copy(),
           raw_sha=h('invented-raw:'+rid),raw_class='synthetic',channel='invented-channel:'+role,
           window=window,error=1,gap=False,path=ctx['route'],plan_hash=ledger['plan_hash'],details=evidence)
        case['receipts'].append(entry)
        ledger['receipts'][rid]=dict(digest=h(pack(entry)),available_at=seal,available_error=0,origin='synthetic')
    guards={
       'actual_B_zero':('independent_signed_B_index',dict(observed_B_index=0,distinguished_from_true_180=True,independent_reference_sha=h('actual-b-phase-ref'))),
       'B_mechanical_capture':('reviewed_two_direction_end_stops_and_axial_capture',dict(
             negative_stop_witness_sha=h('negative'),positive_stop_witness_sha=h('positive'),axial_capture_witness_sha=h('axial'))),
       'high_tray_station':('actual_high_station_observation',dict(actual_station='retained_high',datum_sha=h('tray-datum'))),
       'tray_key_left':('independent_actual_32054_left_capture',dict(physically_observed_key='32054_left',end_retention_sha=h('left-key'))),
       'tray_key_right':('independent_actual_32054_right_capture',dict(physically_observed_key='32054_right',end_retention_sha=h('right-key'))),
       'space_and_external_contacts_clear':('independent_full_hazard_volume_and_no_external_load',
           dict(unobserved_volume=False,hand_or_aux_contact=False,registered_hazard_volume_sha=h('registered-volume'))),
    }
    finish={'manual':133,'F':223,'transfer':303}
    byphase={'manual':[108,132],'F':[123,222],'transfer':[213,302]}
    for phase,w in byphase.items():
        for role,(method,details) in guards.items():
            put(phase,role,method,w,finish[phase],**details)
    put('manual','tray_independent_support','direct_tray_custody_with_no_other_upward_source',[108,132],133)
    put('manual','actual_open_pose','external_signed_pose_and_jaw_readback',[108,132],133,
        angles={'B':0,'F':65,'R':65,'L':65}, all_open=True)
    put('F','tray_support_during_return','direct_tray_custody_with_no_other_upward_source',[123,222],223)
    put('F','geometry','continuous_full_loaded_rig_certificate',None,132,transitions_exhaustive=True,
        covers_candidate_error_domain=True, old_sample_count_not_a_certificate=True)
    put('F','F_actual_return','independent_actual_motion_continuity',[135,183],190,
        start_F=65,end_F=0, no_unobserved_interval=True)
    put('F','F_zero','external_signed_zero_and_stationary',[183,222],223,observed_F_index=0,distinguished_from_other_detents=True,independent_reference_sha=h('F-true-zero'))
    put('transfer','F_zero','external_signed_zero_and_stationary',[213,302],303,observed_F_index=0,distinguished_from_other_detents=True,independent_reference_sha=h('F-true-zero'))
    put('transfer','tray_pre_transfer','direct_tray_custody_with_no_other_upward_source',[213,234],235)
    put('transfer','continuous_tray_to_FB','audited_continuous_tray_to_FB_load_transfer',[228,240],241)
    for lr in ('F','B'):
        put('transfer',lr+'_actual_load','locally_attributed_positive_receiver_load',[231,302],303,
          jaw=lr,loads_tared_at_same_configuration=True)
    put('transfer','FB_reconciled','independent_full_cube_weight_reconciliation',[231,302],303,
        predeclared_bounds_reconciled=True,other_support_or_donor_within_bound=True)
    for sign,w,se in (('minus',[241,251],252),('plus',[259,269],270)):
        put('transfer','torque_'+sign,'actual_signed_reaction_and_no_slip',w,se,
          sign=(-1 if sign=='minus' else 1),full_hold_during_signed_window=True)
    return case,ledger

def find(case,id):return next(r for r in case['receipts'] if r['id']==id)
def resolder(case,L,id):
    L['receipts'][id]['digest']=h(pack(find(case,id)))
def tweak(id,attr,v,kind='root'):
    def call(c,L):
        r=find(c,id)
        if kind=='details':r['details'][attr]=v
        else:r[attr]=v
        resolder(c,L,id)
    return call

def reuse_raw(c,L):
    a='transfer:B_actual_load'
    find(c,a)['raw_sha']=find(c,'transfer:F_actual_load')['raw_sha']
    resolder(c,L,a)
def relabel(c,L):
    c['mode']=L['mode']='reviewed_external_records'
def late_join(c,L):
    L['receipts']['transfer:FB_reconciled']['available_at']=308
def lose_at_start(c,L):
    L['receipts']['manual:tray_independent_support']['available_at']=180
def forged_key(c,L):
    find(c,'manual:tray_key_left')['details']['only_visual']=True
def missing(c,L):del L['anchors']['F_end']
def miss(c,L):c['receipts']=[r for r in c['receipts']if r['id']!='transfer:torque_minus']
def async_clock(c,L):
    r=find(c,'transfer:torque_plus')
    r['binding']['clock']='other-clock';resolder(c,L,r['id'])
def late_case_shift(c,L):c['claims']['transfer']=[221,300]
def action_early(c,L):L['anchors']['F_begin']=[134,1]
def old_case(c,L):c['binding']['epoch']='previous-trial'
def plus_first(c,L):
    for x in ('start','end'):L['anchors']['minus_'+x],L['anchors']['plus_'+x]=L['anchors']['plus_'+x],L['anchors']['minus_'+x]
    for field in ('window',):
        a,b=find(c,'transfer:torque_minus'),find(c,'transfer:torque_plus'); a[field],b[field]=b[field],a[field]
    for nm,seal in (('minus',270),('plus',252)):
        id='transfer:torque_'+nm;resolder(c,L,id);L['receipts'][id]['available_at']=seal
def held_drop(c,L):c['claims']['manual']=[110,126]
def delayed_transfer(c,L):L['receipts']['transfer:torque_plus']['available_at']=305
def uncertain_seal(c,L):L['receipts']['manual:tray_key_left']['available_error']=2
def no_first_decision(c,L):del L['anchors']['transfer_decision']
def geometry_after_F_begins(c,L):L['receipts']['F:geometry']['available_at']=145
def overlapping_signs(c,L):L['anchors']['plus_start']=[249,1]
def external_shape_not_authenticated(c,L):
    relabel(c,L)
    for r in c['receipts']:
        r['raw_class']='independent_review'
        resolder(c,L,r['id'])
        L['receipts'][r['id']]['origin']='independent_review'

CASES=[
 ('complete synthetic structure',lambda c,l:None,'SYNTHETIC_SHAPE_ONLY'),
 ('reverse order of independent torque windows',plus_first,'SYNTHETIC_SHAPE_ONLY'),
 ('legacy grip flag as real load',tweak('manual:tray_independent_support','method','command_closed_boolean'),'WRONG_OR_PROXY_EVIDENCE'),
 ('old CAD sampled angles masquerading as full sweep',tweak('F:geometry','method','legacy_sparse_frames'),'WRONG_OR_PROXY_EVIDENCE'),
 ('continuous geometry replaced by false interval assertion',tweak('F:geometry','covers_candidate_error_domain',False,'details'),'WHOLE_RIG_CERTIFICATE_INCOMPLETE'),
 ('same torque wrench raw reused on two loads',reuse_raw,'RAW_REPLAY'),
 ('re-label synthetic as external',relabel,'SOURCE_CLASS_MISMATCH'),
 ('manual load material received after first decision',lose_at_start,'RECEIPT_UNAVAILABLE_AT_FIRST_DECISION'),
 ('comfortable data after original transfer decision',late_join,'RECEIPT_UNAVAILABLE_AT_FIRST_DECISION'),
 ('late torque proof after first transfer decision',delayed_transfer,'RECEIPT_UNAVAILABLE_AT_FIRST_DECISION'),
 ('modified immutable observation payload',forged_key,'SEALED_PAYLOAD_CHANGED'),
 ('lost action timestamp',missing,'MISSING_OR_BAD_ANCHOR'),
 ('negative torque missing',miss,'RECEIPT_MISSING'),
 ('two asynchronous source clocks',async_clock,'IDENTITY_PATH_OR_CLOCK_MISMATCH'),
 ('windows merely separated',late_case_shift,'NO_ADJACENT_OBSERVATION_BRIDGE'),
 ('uncertainty collapses authored bridge',held_drop,'NO_ADJACENT_OBSERVATION_BRIDGE'),
 ('F begins before proven manual first decision',action_early,'ACTION_BEFORE_PRIOR_DECISION'),
 ('historical cube trial replayed',old_case,'RUN_OR_PLAN_UNBOUND'),
 ('missing individual timestamp',tweak('F:F_actual_return','window',None),'GAP_OR_BAD_TIME'),
 ('handoff evidence with a continuity gap',tweak('transfer:continuous_tray_to_FB','gap',True),'GAP_OR_BAD_TIME'),
 ('B reads 180 as if zero',tweak('manual:actual_B_zero','distinguished_from_true_180',False,'details'),'B_ZERO_OR_180_AMBIGUOUS'),
 ('B lock angle but no physical axial stop',tweak('transfer:B_mechanical_capture','axial_capture_witness_sha',None,'details'),'B_PHYSICAL_LOCK_INCOMPLETE'),
 ('misidentified right key copied from left',tweak('F:tray_key_right','physically_observed_key','32054_left','details'),'EITHER_KEY_NOT_PHYSICALLY_RETAINED'),
 ('hands clear in view, but outside camera is occluded',tweak('F:space_and_external_contacts_clear','unobserved_volume',True,'details'),'OCCLUSION_OR_HAND_NOT_CLEARED'),
 ('seal-time uncertainty reaches past first decision',uncertain_seal,'RECEIPT_UNAVAILABLE_AT_FIRST_DECISION'),
 ('F command zero ambiguously reads detent',tweak('F:F_zero','distinguished_from_other_detents',False,'details'),'F_ZERO_UNPROVEN'),
 ('missing first irreversible decision timestamp',no_first_decision,'MISSING_OR_BAD_ANCHOR'),
 ('F certificate arriving after motion began',geometry_after_F_begins,'RECEIPT_UNAVAILABLE_AT_FIRST_DECISION'),
 ('overlapping incompatible signed torque intervals',overlapping_signs,'SIGN_WINDOWS_OVERLAP_OR_BEFORE_FULL_SUPPORT'),
 ('external-looking labels still not authenticated',external_shape_not_authenticated,'INDEPENDENT_RAW_PHYSICAL_REVIEW_REQUIRED'),
 ('hole in F actual observations',tweak('F:F_actual_return','gap',True),'GAP_OR_BAD_TIME'),
 ('frame at F0 does not cover final transfer',tweak('transfer:F_zero','window',[235,302]),'CERTIFIED_WINDOW_NOT_COVERED'),
 ('separate actual returns cannot be backdated before seal',tweak('F:F_actual_return','window',[150,183]),'CERTIFIED_WINDOW_NOT_COVERED'),
 ('second signed force malformed',tweak('transfer:torque_minus','sign',1,'details'),'SIGNED_TORQUE_INVALID')
]

class Checks(unittest.TestCase):
    def test_examples(self):
        for name,mutation,expected in CASES:
            with self.subTest(name=name):
                c,L=fixtures();mutation(c,L)
                y=assess(c,L)
                self.assertEqual(y['reason'],expected)
                self.assertEqual(y['state'],'HOLD')
                self.assertFalse(y['may_remove_either_key'])
                self.assertFalse(y['may_run_F'])
                self.assertFalse(y['may_lower_tray'])
                self.assertFalse(y['physical_acceptance'])
                self.assertEqual(y['hardware_commands'],0)
    def test_same_data_reordered_not_a_second_run(self):
        c,L=fixtures()
        a=assess(c,L); c['receipts'].reverse()
        self.assertEqual(a,assess(c,L))

if __name__=='__main__':
    if '--examples' in sys.argv:
        reports={}
        for name,mutation,expected in CASES:
            c,L=fixtures();mutation(c,L); reports[name]=assess(c,L)
        print(json.dumps(dict(scope='invented samples only',checks=reports),ensure_ascii=False,indent=2))
    else:unittest.main()
