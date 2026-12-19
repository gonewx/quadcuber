"""Validate structure of case registration and ledgers; never authenticate real observations."""
import hashlib
import itertools
import json
import re
from baseline import apply, solved

KINDS = ('four-arm', 'arm-turntable', 'single-palm')
CASES = ('A', 'B')
OBS = ('initial', 'interlocks', 'hold', 'transitions', 'final')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()

def sequence(state, moves):
    require(isinstance(moves, list) and 0 < len(moves) <= 300, 'move sequence')
    for move in moves:
        require(isinstance(move, str) and re.fullmatch("[URFDLB](?:2|')?",move), 'move')
        state=apply(state,move)
    return state

def register(reg, trusted_approval_token):
    require(isinstance(trusted_approval_token,str) and
            re.fullmatch('[a-zA-Z0-9_-]{16,96}',trusted_approval_token) and
            reg.get('approval_token')==trusted_approval_token, 'independent approval token')
    require(type(reg.get('centers_URFDLB')) is list, 'center map')
    centers=reg['centers_URFDLB']
    require(len(centers)==6 and all(isinstance(v,str) and v.strip() for v in centers)
            and len(set(centers))==6, 'distinct centers')
    rows=reg['cases']
    require(set(rows)==set(CASES), 'case set')
    states={}
    for k in CASES:
        state=sequence(solved,rows[k]['scramble_moves'])
        require(state==rows[k]['initial_URFDLB'] and state!=solved, 'registered legal initial state')
        states[k]=state
    require(states['A']!=states['B'], 'distinct scrambles')
    return digest(reg),states

def check(reg, ledgers, trusted_approval_token):
    frozen, states=register(reg,trusted_approval_token)
    keys=[(row['mechanism'],row['case']) for row in ledgers]
    require(len(keys)==6 and set(keys)==set(itertools.product(KINDS,CASES)), 'six distinct run rows')
    used=set()
    for row in ledgers:
        require(row['registration_sha256']==frozen, 'registration mismatch')
        require(row['kind']=='physical' and row['human_assisted'] is False and
                row['restarted'] is False, 'unsupported run kind, assistance or restart')
        start,end=states[row['case']],solved
        require(row['observed_initial_URFDLB']==start and row['observed_final_URFDLB']==end,
                'wrong observed endpoint')
        require(sequence(start,row['observed_moves'])==end, 'wrong move transitions')
        for field in OBS:
            ref=row['observations'][field]
            require(isinstance(ref,str) and bool(ref.strip()) and ref not in used,
                    'missing or reused evidence reference')
            used.add(ref)
    return {'status':'EVIDENCE_SHAPE_ONLY_MANUAL_AUTHENTICITY_REVIEW_REQUIRED',
            'registration_sha256':frozen,'run_rows':len(ledgers),'release_verified':False}
