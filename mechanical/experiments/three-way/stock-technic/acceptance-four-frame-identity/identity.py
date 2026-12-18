#!/usr/bin/env python3
"""Source identity boundary of the frozen empty four-arm coupon. Never grants acceptance."""
import argparse
from dataclasses import dataclass, replace
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

PINS = {
    'OEM-relocated-ring-empty-V-stage.mpd':'6bd55b5de19a5f83251ccfc3babcbf990df5fddbd84f628104a1eb1b2d466dcc',
    'report.json':'859fb19fa8c60c48e35c1aa415dc3f902f58bb893bb4f0130af153c5ce1d957d',
    'SOURCE-SHA256SUMS':'55dc37ef67b38b8a75197df26c61935add9338478d262e99edb14d28aeb02362',
    'SHA256SUMS':'4c005f7e3a2dae3a42e6c765984f0cb87b8c5c281d2ceb1b1d1254ee8369163a',
}
PREFIX = 'new-ring-empty-V-stage-'
NAMES = ('zero-all-closed','R-lower-only','R-upper-only','R-both-halves','both-R-and-L','both-R-and-L-mid')
ARM, GROUP = ('R','L','F','B'), ('stationary','lower','upper')
CONFIG = 'relocated-18938-18939-11L-new-four-arm-fixture'
SCOPE = ('EMPTY_NO_CUBE','ZERO_ROTOR_ANGLE','R_L_GROSS_STRAIGHT_NO_LAYER','CAD_ONLY')
OLD_LOADED = ('CUBE_PRESENT_LOADED','ACTUAL_ROTOR_TURNS','R_LAYER_BOTH_SIGNS','PHYSICAL_WITNESS')

def sha(raw):
    return sha256(raw).hexdigest()

def digest(x):
    return sha(json.dumps(x, ensure_ascii=True, separators=(',', ':'), sort_keys=True).encode())

def need(ok, code):
    if not ok:
        raise ValueError(code)

def pin(root, filename):
    try:
        raw = (root / filename).read_bytes()
    except OSError as exc:
        raise ValueError('FROZEN_BUNDLE_MEMBER_UNAVAILABLE: '+filename) from exc
    need(sha(raw) == PINS[filename], 'FROZEN_BUNDLE_MEMBER_CHANGED: '+filename)
    return raw

def scalar(x):
    d = Decimal(x)
    need(d.is_finite(), 'NON_FINITE_MPD_TRANSFORMATION')
    return format(d.normalize(), 'f') if d else '0'

def parse(raw):
    result = {}
    current = note = None
    for raw_line in raw.decode('utf-8').splitlines():
        line = raw_line.strip()
        if line.startswith('0 FILE '):
            current, note = line[7:], None
            need(current not in result, 'DUPLICATE_MPD_SECTION')
            result[current] = {}
        elif line == '0 NOFILE':
            current = note = None
        elif line.startswith('0 // '):
            note = line[5:]
        elif line.startswith('1 '):
            terms = line.split(maxsplit=14)
            need(current in result and note and note not in result[current] and len(terms)==15,
                 'MISSING_OR_DUPLICATE_SEMANTIC_INSTANCE')
            # Both parent and child transforms are part of identity. No meshes or display colors.
            result[current][note] = (terms[14], tuple(scalar(t) for t in terms[2:14]))
            note = None
    return result

def expand(sections, stage):
    root = sections[PREFIX+stage+'.ldr']
    need(set(root)=={a+' '+g for a in ARM for g in GROUP}, 'BAD_FOUR_ARM_ROOT_SET')
    result = {}
    for a in ARM:
        for g in GROUP:
            sub, root_t = root[a+' '+g]
            need(sub=='OEM-ZERO-'+g+'.ldr', 'ROLE_OR_SOURCE_REASSIGNMENT')
            for leaf, (part, local_t) in sections[sub].items():
                result[(a,g,leaf)] = (part, root_t, local_t)
    return result

def membership(x):
    return tuple(digest([[list(k),list(v)] for k,v in sorted(x[s].items())]) for s in NAMES)

@dataclass(frozen=True)
class Identity:
    config: str
    bundle: str
    scope: tuple
    sources: tuple

def compare(base, proposed):
    return [code for different,code in (
        (base.config!=proposed.config,'DIFFERENT_CONFIG_ID'),
        (base.bundle!=proposed.bundle,'DIFFERENT_FROZEN_BUNDLE'),
        (base.scope!=proposed.scope,'DIFFERENT_OPERATION_SCOPE'),
        (base.sources!=proposed.sources,'DIFFERENT_COMPLETE_INSTANCE_SET'),
    ) if different]

def physical():
    return {'status':'HOLD', 'commands':0, 'physicalFaceletsCommitted':0}

def replay(root):
    raw={k:pin(root,k) for k in PINS}
    rep=json.loads(raw['report.json'])
    need(rep['old_machine_separate_and_untouched'] and rep['missing_gear_mount_live_output_and_stator_base_and_real_pan'],
         'MISMATCHED_PHYSICAL_BOUNDARY')
    paths=rep['first_empty_nominal_parallel_closed_to_gross_and_back_R_L_only']
    need(set(paths)==set(NAMES[1:5]),'MISMATCHED_ZERO_ANGLE_SWEEP_GROUPS')
    need(all(p['no_cube'] is True and p['rotor_angle_world_deg']==0 and p['exact_return_reverses_same_nominal_geometric_h_domain'] is True
             for p in paths.values()),'MISMATCHED_EMPTY_SWEEP_SCOPE')
    # Six authored stills are not six independently measured trajectories.
    m=parse(raw['OEM-relocated-ring-empty-V-stage.mpd'])
    need(tuple(k for k in m if k.startswith(PREFIX))==tuple(PREFIX+n+'.ldr' for n in NAMES),
         'MISMATCHED_DISPLAY_STATIONS')
    source={n:expand(m,n) for n in NAMES}
    pack=Identity(CONFIG,digest(PINS),SCOPE,membership(source))
    stations=[]
    for i,(n,rows) in enumerate(source.items()):
        stationary=sum(k[1]=='stationary' for k in rows)
        ring=[k for k,v in rows.items() if v[0]=='18939.dat']
        motion=sum(rows[k][1]!=source[NAMES[0]][k][1] for k in rows)
        need(len(rows)==988 and stationary==292 and len(ring)==4 and all(k[1]=='stationary' for k in ring),
             'FROZEN_MEMBER_COUNT_OR_ROLE_CHANGED')
        stations.append({'name':n,'instances':len(rows),'stationaryForThisStroke':stationary,
                         'nonrotating18939':len(ring),'displacedFromZero':motion,'rootsDigest':pack.sources[i]})
    need([s['displacedFromZero'] for s in stations]==[0,87,87,174,348,348],'FROZEN_STROKE_ACTOR_CHANGED')

    hide = {n:{k:v for k,v in rows.items() if not (v[0]=='62462.dat' and k[1]=='stationary')} for n,rows in source.items()}
    no_rim = {n:{k:v for k,v in rows.items() if v[0]!='18939.dat'} for n,rows in source.items()}
    aliased = {n:{k:('18938.dat',v[1],v[2]) if v[0]=='18939.dat' else v for k,v in rows.items()} for n,rows in source.items()}
    example={
        'report_only_with_wrong_bundle':(replace(pack,bundle=digest({'report.json':PINS['report.json']})),source),
        'same_exact_mpd_relabeled_as_old_loaded_layer':(replace(pack,config='old-four-arm-dd9887',scope=OLD_LOADED),source),
        'loaded_with_same_fixture_id':(replace(pack,scope=('CUBE_PRESENT_LOADED',*SCOPE[1:])),source),
        'same_fixture_nonzero_rotor':(replace(pack,scope=(SCOPE[0],'NONZERO_ROTOR_ANGLE',*SCOPE[2:])),source),
        'omit_48_static_62462':(replace(pack,sources=membership(hide)),hide),
        'delete_one_shared_nonrotating_18939':(replace(pack,sources=membership(no_rim)),no_rim),
        'replace_18939_with_rotor_18938':(replace(pack,sources=membership(aliased)),aliased),
    }
    bad={name:{'reasons':compare(pack,claim),'displayedInstances':[len(data[n]) for n in NAMES]} for name,(claim,data) in example.items()}
    need(all(value['reasons'] for value in bad.values()),'MUTATION_WAS_NOT_REJECTED')
    need(not compare(pack,pack),'EXACT_IDENTITY_REJECTED')
    return {'physical':physical(),'dataClass':'FROZEN_CAD_METADATA_AND_IN_MEMORY_MISMATCHES_ONLY',
            'exactLocalReference':{'membership':'MATCHED_LOCAL_SOURCE_REFERENCE_ONLY',
              'config':pack.config,'bundleAggregateSHA256':pack.bundle,'pinnedFiles':PINS,'scope':list(pack.scope),'stations':stations},
            'negative':bad}

if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--bundle',required=True,type=Path)
    args=cmd.parse_args()
    try:
        print(json.dumps(replay(args.bundle),indent=2))
    except (OSError,ValueError,KeyError) as exc:
        print(json.dumps({'physical':physical(),'reason':str(exc)}))
        raise SystemExit(2)
