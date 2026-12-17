#!/usr/bin/env python3
"""Inventory exact local MPD poses; do not render, activate, or infer mechanisms."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

PIN = {
    'r8': '6d490f755cf7be1dec955e4c4ea57729facc6d84dd7b45190f0b0c3168448342',
    'palm': '403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e',
    'table': '542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c',
    'matrix': '90e840960de0b8aa833a3fa8344d529a82690cbfaf481497edc528289edaf18a',
    'fixed-b': '6ff3b3ef5403f00076c7e4ee562261ec623766beb6dd015e7d67ed0fa6273fce',
}
REFERENCE_COMMIT = '715631e16490529a1a8d2ecdc930d7d416231ae4'
PAYLOAD = re.compile(rb'<script id="payload"[^>]*>([\s\S]*?)</script>')
ANGLES = (-180, -90, 90, 180)

# There is no released angular action in any of these three exact page identities.
# These are audit targets from the physical matrix, not constraints imposed on preview pages.
CASE = {
    'r8': {
        'first': 'feed0',
        'halt': 'Verify assembly and physical positive retention of the real Y58 32123a '
                'on the unchanged R8 build; isolated seated CAD is not an insertion path.',
        'routes': (
            ('whole', 'each actually declared installed overturn axis',
             'Independent receiving pair carries the measured cube; both released paths clear and passive catch available.',
             'Measure actual signed cube reorientation, lock and receiving reaction; intrinsic 54 facelets unchanged.'),
            ('layer', 'each installed working head',
             'Read true target-layer clamp and independent reaction head; exclude adjacent layer contact over signed path.',
             'Measure physical angle and pose; independent 54 facelets differ by exactly this layer.'),
        ),
    },
    'palm': {
        'first': 'approach-13',
        'halt': 'Four 3673 carrier pins: record actual signed-X entry and positive retention before '
                'leaving the still-supported cassette; 39-piece closed reference does not carry the cube.',
        'routes': (
            ('whole', 'X', 'Prove real seated cassette, X-route in-palm support and independent receiving pad reaction before pillars withdraw.', 'Observe signed X reorientation, completed in-palm custody and unchanged intrinsic 54 facelets.'),
            ('whole', 'Z', 'Prove real seated cassette, Z-route in-palm support and independent receiving pad reaction before pillars withdraw.', 'Observe signed Z reorientation, completed in-palm custody and unchanged intrinsic 54 facelets.'),
            ('layer', 'U', 'Prove both sides carry load and restrained layers react; positively lock U drive and withdraw parked driver safely.', 'Measure U angle and recovery lock; independent 54 facelets differ only by the commanded U move.'),
        ),
    },
    'table': {
        'first': 'yf34',
        'halt': 'Show actual synchronised A linkage and independent left/right passive retention at +34; '
                'nominal +2 mm separation is not retention, and no +31.75 hold-loss frame is bound in this default page.',
        'routes': (
            ('whole', 'X', 'Both clamp sides independently confirmed bearing; physical backdrive and independent catch validated.', 'Observe exact signed X reorientation, actual stable reseat before unclamping and unchanged intrinsic 54 facelets.'),
            ('whole', 'Y', 'Cup carries cube; both clamps genuinely withdrawn and retained; actual cup phase and clearance verified.', 'Observe measured signed Y cup angle, locked custody and unchanged intrinsic 54 facelets.'),
            ('layer', 'D', 'Cup supports cube; real two-way output stop and signed drive train; both upper-layer reactions and true cup phase verified.', 'Measure physical D angle, recaptured output and independent 54 facelets matching exactly the D move.'),
        ),
    },
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_pinned(label, path):
    data = path.read_bytes()
    require(digest(data) == PIN[label], f'{label}: exact SHA-256 mismatch')
    return data


def station(d, v):
    blocks = d['mpdBlocks']
    root = blocks[v['parts'][0]]
    require(root.splitlines()[0] == '0 FILE ' + v['root'], v['id'] + ': root mismatch')
    rows = [line.split() for line in root.splitlines() if line.startswith('1 ')]
    n = v['leaves']
    require(len(rows) == v['indexed']['instances'] == n, v['id'] + ': count mismatch')
    saved_pose = v.get('poseSha256')
    exported = digest(''.join(blocks[i] for i in v['parts']).encode())
    if saved_pose:
        require(saved_pose == digest(root.encode()) and v['placementBlock'] == root and
                v['exportSha256'] == exported, v['id'] + ': embedded evidence mismatch')
    return ({'key': v['id'], 'root': v['root'], 'instances': n,
             'placementBlockSHA256': digest(root.encode()),
             'viewerExportSHA256': exported}, rows)


def inventory(label, data):
    matches = PAYLOAD.findall(data)
    require(len(matches) == 1, label + ': one unique frozen payload required')
    d = json.loads(matches[0]); [family] = d['families']; normal, *other = family['variants']
    local = [station(d, v) for v in normal['samples']]
    red, independent = [], []
    if label == 'palm':
        [alternates] = other
        for v in alternates['samples']:
            dest = independent if v['id'] == 'independent-closed' else red
            dest.append(station(d, v))
    if label == 'table':
        red = [local.pop()] + [station(d, v) for v in d['shaftFault']['samples']]
        require([x['pose'] for x in d['reviewEntries']] ==
                [x[0]['key'] for x in local + red[:1]], 'table: review key order mismatch')
    moved = {'r8': 1, 'palm': 13, 'table': 16}[label]
    anchor = local[0][1]
    require(all(len(station_rows) == len(anchor) and
                sum(x != y for x, y in zip(anchor, station_rows)) == moved
                for _, station_rows in local[1:]), label + ': actual moving row count mismatch')
    if label == 'r8':
        require(all(a[-1] == b[-1] == '3706.dat' for _, rows in local[1:]
                    for a, b in zip(anchor, rows) if a != b), 'r8: unexpected moved part')
    if label == 'table':
        red_anchor = red[1][1]
        require(all(len(rows) == 50 and
                    [(a[-1],b[-1]) for a,b in zip(red_anchor,rows) if a != b] == [('3708.dat','3708.dat')]
                    for _, rows in red[2:]), 'table: red path is not single-3708 motion')
    spec = CASE[label]
    require(local[-1][0]['key'] == spec['first'], label + ': gate changed')
    rows = [dict(kind=kind, route=route, angleDegrees=angle,
                 beforeRequires=before, afterRequires=after,
                 boundBeforeKey=None, boundAfterKey=None)
            for kind, route, before, after in spec['routes'] for angle in ANGLES]
    return dict(htmlSHA256=PIN[label], keys={k: [v[0] for v in items]
                for k,items in [('local',local),('independent',independent),('red',red)]},
                fixedRootRows=len(anchor)-moved, movingRootRows=moved,
                lastLocalKey=spec['first'], earliestUnopenedGate=spec['halt'], acceptanceRows=rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for k in PIN:
        cli.add_argument('--'+k, type=Path, required=True)
    args = vars(cli.parse_args())
    try:
        inp = {k: read_pinned(k, args[k.replace('-', '_')]) for k in PIN}
        cases = {k: inventory(k, inp[k]) for k in CASE}
        digital = json.loads(inp['fixed-b'])
        n = sum(len(x['acceptanceRows']) for x in cases.values())
        result = dict(referenceCommit=REFERENCE_COMMIT, physicalMatrixSHA256=PIN['matrix'],
            browserExecuted=False, hardwareExecuted=False,
            countBoundary=('8 route categories expanded as separately signed physical paths; '
                '24 rows if one half-turn direction is stipulated per route. R8 placeholders expand '
                'by actual installed axes/heads. Bookends are missing bindings, not the full test count.'),
            angleBoundary=('Whole rotations about the declared positive fixture axis; layer angles by '
                'declared face sign. Opposite half-turn paths never inherit evidence from a shared endpoint.'),
            cases=cases, totals=dict(signedRows=n, minimumOneHalfDirectionRows=n*3//4,
                boundBefore=0, boundAfter=0, missingBookendBindings=n*2),
            fixedBSeparateDigital=dict(sha256=PIN['fixed-b'], status=digital['status'],
                workStartsAlreadyLoaded=digital['workStartsAlreadyLoaded'],
                legalTurnChecks=digital['legalTurnChecks'], cases=digital['cases'],
                legacyFixedB0InsertRejects=digital['legacyFixedB0InsertRejects'],
                legacyFixedB50TrayHandoffRejects=digital['legacyFixedB50TrayHandoffRejects'],
                oemBridgeStatus=digital['oneNativeReversibleBridgeAttempt']['status'],
                eligibleViewerBindings=0, physicalAcceptance=False))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, KeyError, TypeError, ValueError, IndexError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
