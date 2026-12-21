#!/usr/bin/env python3
"""Validate the HOLD crop references only, not local LDraw mesh equality."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

def check(mpd, data, ldraw=None):
    assert hashlib.sha256(mpd.encode('utf-8')).hexdigest() == data['mpdSha256']
    assert data['status'] == 'HOLD'
    assert data['coordinateFrame']['noModelOffsets'] is True
    assert data['coordinateFrame']['cubeCenterLdu'] == [0, 0, 0]
    models = []
    name = part_id = None
    for line in mpd.splitlines():
        if line.startswith('0 FILE '):
            assert name is None
            name = line[7:]
            models.append({'model': name, 'parts': []})
        elif line == '0 NOFILE':
            assert name is not None and part_id is None
            name = None
        elif line.startswith('0 // '):
            assert name is not None and part_id is None
            part_id = line[5:]
        elif line.startswith('1 '):
            tokens = line.split()
            assert name is not None and part_id is not None and len(tokens) == 15
            stock = tokens[-1]
            assert re.fullmatch(r'[0-9]+[a-z]?\.dat', stock)
            x = list(map(float, tokens[2:14]))
            assert all(map(math.isfinite, x))
            R = x[3:]
            assert all(abs(sum(R[3*i+k]*R[3*j+k] for k in range(3))-(i==j))<1e-10 for i in range(3) for j in range(3))
            a,b,c,d,e,f,g,h,i=R
            assert abs(a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)-1)<1e-10
            models[-1]['parts'].append(dict(id=part_id, stock=stock, color=int(tokens[1]),
                                       originLdu=x[:3], matrixRowMajor=R))
            if ldraw is not None:
                assert (ldraw/'parts'/stock).is_file(), stock
            part_id = None
        else:
            assert line.startswith('0 ') and name is not None, line
    assert name is None and part_id is None
    assert [len(g['parts']) for g in models] == [8, 10]
    assert [len({p['id'] for p in g['parts']}) for g in models] == [8, 10]
    assert models == [{k:m[k] for k in ('model','parts')} for m in data['models']]
    return 'HOLD: two independent exact stock-reference crops, 8 legacy / 10 planar; no embedded surfaces.'

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ldraw', type=Path, help='Optional local LDraw root; checks stock filenames only.')
    args = ap.parse_args()
    root = Path(__file__).resolve().parent
    manifest = json.loads((root/'four-arm-head-width-compare-hold.json').read_text(encoding='utf-8'))
    p = root/manifest['mpdFile']
    print(check(p.read_bytes().decode('utf-8'), manifest, args.ldraw))
