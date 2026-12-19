"""Offline synthetic matrix prototype. No acquisition, hardware, or release path.

trusted_pair_id is supplied independently from owner pre-registration.
trusted_ledgers are independently recorded capture-ledger identities, NOT built
from the candidate submission. The caller is responsible for custody of both
trust inputs and for assigning canonical original-byte IDs. Matching IDs here
do not authenticate real observations. This adapter handles only synthetic rows.
The model carries observer channel IDs for left, right, cup, angle, and scan;
native force/angle readbacks use sampleMs, and scan uses native ms normalized
into sampleMs. Clock epoch and acquisition digests are out-of-band provenance
extensions, not fields read from real equipment. Use this model only with a
common capture timeline (i.e. normalized channel milliseconds comparable with
the enclosing frame ms, with mandatory separate original nativeSampleMs); it does not derive or verify physical time alignment.
No real owner-approved A/B or authenticated capture is present in this file.
"""
import hashlib
import itertools
import json
import re
# Independent facelet permutation model, extracted from the existing offline checker.
F = 'URFDLB'
solved = ''.join(f*9 for f in F)
axes = (
    ((0,1,0),(1,0,0),(0,0,1)),
    ((1,0,0),(0,0,-1),(0,-1,0)),
    ((0,0,1),(1,0,0),(0,-1,0)),
    ((0,-1,0),(1,0,0),(0,0,-1)),
    ((-1,0,0),(0,0,1),(0,-1,0)),
    ((0,0,-1),(-1,0,0),(0,-1,0)),
)
keys = [(tuple(n[i]+(c-1)*r[i]+(h-1)*d[i] for i in range(3)),n)
        for n,r,d in axes for h in range(3) for c in range(3)]

def _dot(a, b):
    return sum(x*y for x,y in zip(a,b))

def _cw(v, n):
    x,y,z = n
    a,b,c = v
    return tuple(_dot(v,n)*v0+v1 for v0,v1 in zip(n,(b*z-c*y,c*x-a*z,a*y-b*x)))

def apply(state, move):
    n = axes[F.index(move[0])][0]
    for _ in range(3 if move.endswith("'") else 2 if move.endswith("2") else 1):
        after = list(state)
        for i,(p,f) in enumerate(keys):
            if _dot(p,n) == 1:
                after[keys.index((_cw(p,n),_cw(f,n)))] = state[i]
        state = ''.join(after)
    return state

MECH = ('four-arm', 'arm-turntable', 'single-palm')
CASES = ('A', 'B')
ROLES = ('initial', 'interlocks', 'hold', 'transitions', 'final')
CELLS = tuple(itertools.product(MECH, CASES))
IDENTITY = {'mechanism', 'case', 'pairId', 'captureId', 'epoch', 'recordingId',
            'station', 'calibrationId', 'axisConfigId', 'channelMap', 'clockEpoch'}
FIELDS = IDENTITY | {'synthetic', 'humanAssisted', 'restarted',
                     'initial', 'moves', 'final', 'evidence'}
EVENT = {'role', 'ref', 'contentId', 'epoch', 'counter', 'frames'}
CHANNELS = ('left', 'right', 'cup', 'angle', 'scan')
FRAME = {'ms', 'samples'}
SAMPLE = {'channel', 'sampleMs', 'nativeSampleMs', 'clockEpoch', 'sampleId'}
MAX_MS = 2**53 - 1
HEX = re.compile('[0-9a-f]{64}')
LABEL = re.compile('[A-Za-z0-9_.:-]{1,128}')
MOVE = re.compile("[URFDLB](?:2|')?")
NO_HARDWARE = {'commandsIssued': 0, 'physicalRelease': False}

class Reject(Exception):
    pass

def need(ok, reason):
    if not ok:
        raise Reject(reason)

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()

def matches(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None

def shape(obj, fields, reason):
    need(type(obj) is dict and set(obj) == fields, reason)

def sequence(state, moves):
    need(type(moves) is list and 0 < len(moves) <= 300, 'MOVE_SEQUENCE')
    for move in moves:
        need(matches(MOVE, move), 'MOVE_SEQUENCE')
        state = apply(state, move)
    return state

def identity(row, pair_id):
    mech, case = row['mechanism'], row['case']
    need((mech, case) in CELLS and row['pairId'] == pair_id, 'WRONG_CELL_OR_PAIR')
    need(all(matches(LABEL, row[k]) for k in ('captureId', 'epoch', 'station', 'clockEpoch'))
         and all(matches(HEX, row[k]) for k in ('recordingId', 'calibrationId', 'axisConfigId')),
         'CAPTURE_IDENTITY')
    channel_map = row['channelMap']
    shape(channel_map, set(CHANNELS), 'NATIVE_CHANNEL_MAP_MISMATCH')
    need(all(matches(LABEL, v) for v in channel_map.values()) and
         len(set(channel_map.values())) == len(CHANNELS), 'NATIVE_CHANNEL_MAP_MISMATCH')
    return mech, case

def _fresh_frames(frames, role, anchor, stream_times, frame_ms, seen_slots, seen_samples):
    required = ('scan',) if role in ('initial', 'final') else CHANNELS[:-1]
    expected_ids = {anchor['channelMap'][k] for k in required}
    need(type(frames) is list and (3 if role == 'transitions' else 1)
         <= len(frames) <= 4096, 'NATIVE_FRAME_COUNT')
    for frame in frames:
        shape(frame, FRAME, 'NATIVE_FRAME_SHAPE')
        ms, samples = frame['ms'], frame['samples']
        need(type(ms) is int and frame_ms < ms <= MAX_MS, 'NATIVE_FRAME_TIMESTAMP')
        need(type(samples) is list and len(samples) == len(required), 'NATIVE_FRAME_SHAPE')
        frame_ms = ms
        channels = set()
        for sample in samples:
            shape(sample, SAMPLE, 'NATIVE_SAMPLE_SHAPE')
            ch, t = sample['channel'], sample['sampleMs']
            boot, aid, raw_t = sample['clockEpoch'], sample['sampleId'], sample['nativeSampleMs']
            need(matches(LABEL,ch) and ch in expected_ids and ch not in channels and
                 boot == anchor['clockEpoch'], 'NATIVE_CHANNEL_MAP_MISMATCH')
            channels.add(ch)
            need(type(t) is int and 0 <= t <= ms, 'NATIVE_SAMPLE_TIMESTAMP')
            old_t, old_raw = stream_times.get(ch,(-1,-1))
            need(t > old_t, 'CHANNEL_TIMESTAMP_NOT_ADVANCING')
            need(type(raw_t) is int and 0 <= raw_t <= MAX_MS, 'NATIVE_SAMPLE_TIMESTAMP')
            need(raw_t > old_raw, 'NATIVE_CLOCK_NOT_ADVANCING')
            need(matches(HEX,aid), 'NATIVE_SAMPLE_ID')
            slot = (ch,boot,raw_t)
            need(slot not in seen_slots and aid not in seen_samples, 'NATIVE_ACQUISITION_REUSED')
            stream_times[ch] = (t,raw_t)
            seen_slots.add(slot)
            seen_samples.add(aid)
    return frame_ms

def matrix(pair, ledgers, trusted_pair_id, trusted_ledgers):
    """Return scoped evidence states, never an output facelet string or release."""
    try:
        need(matches(HEX, trusted_pair_id) and digest(pair) == trusted_pair_id, 'PAIR_PIN_MISMATCH')
        shape(pair, {'schema', 'ownerApproval', 'centers', 'cases'}, 'PAIR_SHAPE')
        need(pair['schema'] == 'qc/matrix-pair/2' and matches(LABEL, pair['ownerApproval']),
             'PAIR_SHAPE')
        centers = pair['centers']
        need(type(centers) is list and len(centers) == 6 and
             all(matches(LABEL, c) for c in centers) and len(set(centers)) == 6, 'PAIR_SHAPE')
        shape(pair['cases'], set(CASES), 'PAIR_SHAPE')
        starts = {}
        for c in CASES:
            cfg = pair['cases'][c]
            shape(cfg, {'scramble', 'start'}, 'PAIR_SHAPE')
            start = sequence(solved, cfg['scramble'])
            need(start != solved and start == cfg['start'], 'PAIR_START')
            starts[c] = start
        need(starts['A'] != starts['B'], 'PAIR_NOT_DISTINCT')

        need(type(trusted_ledgers) is list and len(trusted_ledgers) <= len(CELLS), 'CAPTURE_INDEX')
        anchors = {}
        used = {k: set() for k in ('captureId', 'recordingId', 'ledgerId')}
        for anchor in trusted_ledgers:
            shape(anchor, IDENTITY | {'ledgerId'}, 'CAPTURE_INDEX')
            key = identity(anchor, trusted_pair_id)
            need(key not in anchors and matches(HEX, anchor['ledgerId']), 'CAPTURE_INDEX')
            for field, ids in used.items():
                need(anchor[field] not in ids, 'CAPTURE_REUSED')
                ids.add(anchor[field])
            anchors[key] = anchor

        need(type(ledgers) is list and len(ledgers) <= len(CELLS), 'LEDGER_BATCH')
        accepted = {}
        seen_refs, seen_content = set(), set()
        seen_slots, seen_samples = set(), set()
        for row in ledgers:
            shape(row, FIELDS, 'LEDGER_SHAPE')
            key = identity(row, trusted_pair_id)
            anchor = anchors.get(key)
            need(anchor is not None and all(row[k] == anchor[k] for k in IDENTITY)
                 and digest(row) == anchor['ledgerId'], 'LEDGER_PIN_MISMATCH')
            need(key not in accepted, 'DUPLICATE_LEDGER')
            need(row['synthetic'] is True and row['humanAssisted'] is False
                 and row['restarted'] is False, 'UNSUPPORTED_CAPTURE')
            case = key[1]
            need(row['initial'] == starts[case], 'WRONG_CASE_START')
            need(sequence(starts[case], row['moves']) == solved == row['final'], 'WRONG_CASE_ENDPOINT')
            evidence = row['evidence']
            need(type(evidence) is list and len(evidence) == len(ROLES), 'PARTIAL_CAPTURE')
            last = frame_ms = -1
            stream_times = {}
            for expected, event in zip(ROLES, evidence):
                shape(event, EVENT, 'EVENT_SHAPE')
                i, ref, content = event['counter'], event['ref'], event['contentId']
                need(event['role'] == expected and event['epoch'] == anchor['epoch']
                     and type(i) is int and i > last and matches(LABEL, ref)
                     and matches(HEX, content), 'EVENT_NOT_SAME_ORDERED_CAPTURE')
                need(ref not in seen_refs and content not in seen_content, 'EVIDENCE_REUSED')
                seen_refs.add(ref)
                seen_content.add(content)
                last = i
                frame_ms = _fresh_frames(event['frames'], expected, anchor, stream_times, frame_ms,
                                         seen_slots, seen_samples)
            accepted[key] = anchor['ledgerId']
        return {**NO_HARDWARE,
                'state': ('SYNTHETIC_MATRIX_SHAPE_COMPLETE' if len(accepted) == len(CELLS)
                          else 'SYNTHETIC_MATRIX_INCOMPLETE'),
                'pairId': trusted_pair_id,
                'cells': [{'mechanism': m, 'case': c,
                           'state': 'SYNTHETIC_LEDGER_BOUND' if (m,c) in accepted else 'EVIDENCE_ABSENT',
                           **({'ledgerId': accepted[(m,c)]} if (m,c) in accepted else {})}
                          for m,c in CELLS]}
    except Reject as exc:
        return {**NO_HARDWARE, 'state': 'REJECTED', 'reason': str(exc), 'cells': []}
    except (TypeError, ValueError, OverflowError, RecursionError):
        return {**NO_HARDWARE, 'state': 'REJECTED', 'reason': 'INVALID_DATA', 'cells': []}

import copy, unittest
SYNTHETIC_PAIR_PIN='dc63600328da7534848d0a80fedaf0e1be378f8e7a313ea23554bcb25da4abef'
class Matrix(unittest.TestCase):
 def setUp(self):
  self.p={'schema':'qc/matrix-pair/2','ownerApproval':'synthetic-only','centers':list('URFDLB'),'cases':{
   'A':{'scramble':['D'],'start':'UUUUUUUUURRRRRRFFFFFFFFFLLLDDDDDDDDDLLLLLLBBBBBBBBBRRR'},
   'B':{'scramble':['R2'],'start':'UUDUUDUUDRRRRRRRRRFFBFFBFFBDDUDDUDDULLLLLLLLLFBBFBBFBB'}}}
  self.rows=[]
  for mech in MECH:
   for case in CASES:
    i=len(self.rows)
    m=self.p['cases'][case]['scramble'][0]
    initial=self.p['cases'][case]['start']
    ev=[{'role':r,'ref':f'capture:{i}:{j}','contentId':digest([i,j]),'epoch':f'epoch:{i}','counter':j+1} for j,r in enumerate(ROLES)]
    channels={k:f'{mech}:{k}' for k in ('left','right','cup','angle','scan')}
    for j,e in enumerate(ev):
     required=('scan',) if e['role'] in ('initial','final') else ('left','right','cup','angle')
     e['frames']=[{'ms':1000*i+100*j+25*k+20,'samples':[
        {'channel':channels[c],'sampleMs':1000*i+100*j+25*k+15,
         'clockEpoch':f'boot:{mech}','nativeSampleMs':1000*i+100*j+25*k+15,'sampleId':digest(['sample',i,j,k,c])} for c in required
      ]} for k in range(3 if e['role']=='transitions' else 1)]
    self.rows.append({'mechanism':mech,'case':case,'pairId':digest(self.p),
     'captureId':f'run:{i}','epoch':f'epoch:{i}','recordingId':digest(['run',i]),
     'channelMap':channels,'clockEpoch':f'boot:{mech}','station':f'station:{mech}','calibrationId':digest(['cal',mech]),'axisConfigId':digest(['axis',mech]),'synthetic':True,'humanAssisted':False,'restarted':False,
     'initial':initial,'moves':[m if m.endswith('2') else m+"'"],'final':solved,'evidence':ev})
  self.trust=[self.anchor(r) for r in self.rows]
 def anchor(self,r):
  return {k:r[k] for k in ('mechanism','case','pairId','captureId','epoch','recordingId','station','calibrationId','axisConfigId','channelMap','clockEpoch')}|{'ledgerId':digest(r)}
 def run_gate(self, *, rows=None, trust=None, pair=None):
  result=matrix(self.p if pair is None else pair,self.rows if rows is None else rows,SYNTHETIC_PAIR_PIN,self.trust if trust is None else trust)
  self.assertIs(result['physicalRelease'],False);self.assertEqual(result['commandsIssued'],0)
  for cell in result['cells']:self.assertNotIn('solved',cell);self.assertNotIn('verified',cell)
  return result
 def test_bound_complete_rows_without_release(self):
  self.assertEqual(self.run_gate()['state'],'SYNTHETIC_MATRIX_SHAPE_COMPLETE')
 def test_fresh_legal_distinct_pair_does_not_inherit_owner_approval(self):
  p=copy.deepcopy(self.p)
  for k,m in zip(CASES,['U','F']):p['cases'][k]={'scramble':[m],'start':apply(solved,m)}
  rows=copy.deepcopy(self.rows)
  for r in rows:
   obj=p['cases'][r['case']];r.update(pairId=digest(p),initial=obj['start'],moves=[obj['scramble'][0]+"'"])
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)),pair=p)['reason'],'PAIR_PIN_MISMATCH')
 def test_changed_capture_identity_does_not_inherit_pin(self):
  rows=copy.deepcopy(self.rows);rows[0]['captureId']='another-run'
  self.assertEqual(self.run_gate(rows=rows)['reason'],'LEDGER_PIN_MISMATCH')
 def test_relabelled_station_and_calibration_does_not_inherit_capture_pin(self):
  rows=copy.deepcopy(self.rows);rows[0].update(station='otherStation',calibrationId=digest(['other-cal']),axisConfigId=digest(['other-axis']))
  self.assertEqual(self.run_gate(rows=rows)['reason'],'LEDGER_PIN_MISMATCH')
 def test_renamed_duplicate_evidence_is_rejected(self):
  rows=copy.deepcopy(self.rows);rows[1]['evidence'][0]['contentId']=rows[0]['evidence'][0]['contentId']
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'EVIDENCE_REUSED')
 def test_duplicate_capture_under_different_labels(self):
  rows=copy.deepcopy(self.rows);rows[1]['recordingId']=rows[0]['recordingId']
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'CAPTURE_REUSED')
 def test_glued_partials_with_relabelled_epoch(self):
  rows=copy.deepcopy(self.rows);target=rows[0]['evidence'][3]
  target.update(contentId=rows[1]['evidence'][3]['contentId'],ref='new-label')
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'EVIDENCE_REUSED')
 def test_glued_partial_even_if_donor_missing_from_submission(self):
  rows=copy.deepcopy(self.rows);target=rows[0]['evidence'][3]
  target.update(contentId=rows[1]['evidence'][3]['contentId'],ref='new-label')
  self.assertEqual(self.run_gate(rows=rows[:1])['reason'],'LEDGER_PIN_MISMATCH')
 def test_two_partial_ledgers_cannot_net_complete(self):
  a,b=copy.deepcopy(self.rows[0]),copy.deepcopy(self.rows[0])
  a['evidence']=a['evidence'][:2];b['evidence']=b['evidence'][2:]
  self.assertEqual(self.run_gate(rows=[a,b])['reason'],'LEDGER_PIN_MISMATCH')
 def test_bound_other_solved_state_is_not_this_cell(self):
  rows=copy.deepcopy(self.rows);rows[0].update(initial=apply(solved,'F'),moves=["F'"])
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'WRONG_CASE_START')
 def test_missing_cells_stay_missing(self):
  result=self.run_gate(rows=self.rows[:1]);self.assertEqual(result['state'],'SYNTHETIC_MATRIX_INCOMPLETE')
  self.assertEqual([c['state'] for c in result['cells']].count('EVIDENCE_ABSENT'),5)
 def test_no_synthetic_downgrade_or_extra_solved_field(self):
  rows=copy.deepcopy(self.rows);rows[0]['solved']=True
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'LEDGER_SHAPE')
  del rows[0]['solved'];rows[0]['synthetic']=False
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'UNSUPPORTED_CAPTURE')
 def test_equivalent_scramble_not_exact_registration(self):
  p=copy.deepcopy(self.p)
  p['cases']['B']['scramble']=['R','R']
  self.assertEqual(sequence(solved,['R','R']),p['cases']['B']['start'])
  self.assertEqual(self.run_gate(pair=p)['reason'],'PAIR_PIN_MISMATCH')
 def test_two_scrambles_with_same_state_not_distinct_even_when_pinned(self):
  p=copy.deepcopy(self.p)
  p['cases']['B']={'scramble':['D2',"D'"],'start':p['cases']['A']['start']}
  self.assertEqual(matrix(p,[],digest(p),[])['reason'],'PAIR_NOT_DISTINCT')
 def test_same_sensor_timestamp_cannot_be_renamed_within_cell(self):
  rows=copy.deepcopy(self.rows)
  p,q=rows[0]['evidence'][3]['frames'][0:2]
  q['samples'][1]['sampleMs']=p['samples'][1]['sampleMs']
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'CHANNEL_TIMESTAMP_NOT_ADVANCING')
 def test_same_native_clock_timestamp_cannot_be_relabelled_across_cells(self):
  rows=copy.deepcopy(self.rows); a,b=rows[:2]
  e1,e2=a['evidence'][0],b['evidence'][0]
  e2['frames'][0]['samples'][0]['nativeSampleMs']=e1['frames'][0]['samples'][0]['nativeSampleMs']
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'NATIVE_ACQUISITION_REUSED')
 def test_restamped_within_capture_keeps_native_duplicate_identity(self):
  rows=copy.deepcopy(self.rows);a,b=rows[0]['evidence'][3]['frames'][:2]
  b['samples'][0]['nativeSampleMs']=a['samples'][0]['nativeSampleMs']
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'NATIVE_CLOCK_NOT_ADVANCING')
 def test_sample_id_reused_with_fresh_timestamps_and_labels(self):
  rows=copy.deepcopy(self.rows); a,b=rows[:2]
  e1,e2=a['evidence'][0],b['evidence'][0]
  e2['frames'][0]['samples'][0]['sampleId']=e1['frames'][0]['samples'][0]['sampleId']
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'NATIVE_ACQUISITION_REUSED')
 def test_one_labeled_channel_cannot_impersonate_another(self):
  rows=copy.deepcopy(self.rows);e=rows[0]['evidence'][1]['frames'][0]
  e['samples'][1]['channel']=e['samples'][0]['channel']
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'NATIVE_CHANNEL_MAP_MISMATCH')
 def test_native_epoch_cannot_be_relabelled_by_submission(self):
  rows=copy.deepcopy(self.rows);rows[0]['clockEpoch']='new-boot'
  for e in rows[0]['evidence']:
   for f in e['frames']:
    for s in f['samples']: s['clockEpoch']='new-boot'
  self.assertEqual(self.run_gate(rows=rows)['reason'],'LEDGER_PIN_MISMATCH')
 def test_packet_time_must_not_follow_frame(self):
  rows=copy.deepcopy(self.rows);f=rows[0]['evidence'][0]['frames'][0]; f['samples'][0]['sampleMs']=f['ms']+1
  self.assertEqual(self.run_gate(rows=rows,trust=list(map(self.anchor,rows)))['reason'],'NATIVE_SAMPLE_TIMESTAMP')
 def test_expected_same_time_in_different_channels_is_valid(self):
  frame=self.rows[0]['evidence'][1]['frames'][0]
  self.assertEqual(len({s['sampleMs'] for s in frame['samples']}),1)
  self.assertEqual(self.run_gate()['state'],'SYNTHETIC_MATRIX_SHAPE_COMPLETE')
if __name__ == '__main__':
 unittest.main()
