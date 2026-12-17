#!/usr/bin/env python3
"""Render no geometry: emit only verified stock references for two local empty positions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
LOCK_SHA256='74e8f2d59ef0953e2aea71e17291f1abcbfdcc20514e8f882ce044399a5a257e'
COMMIT='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
MPD='generated/mechanical/models/support-raised.mpd'
BLOB='2df8a60383ab355d5f1e6cfbd3e36cb1dc670424'
MPD_SHA256='4b33aedabad790a9c929600d30ef1b74761721d0c1d8d6568db6ca5c8f94b8c1'
CLOSURE_SHA256='123ee2c33abbd4d1ba0da5701ccc6f5927d729dd30f0c4ac7df43c5c49be26a2'
OUTPUT={-90:'18febcc8013d11be44a67da3ffed671856662f1a60a4e121bba26f8641a627b8',
          90:'a73881eaccf9a093ea1a375e9eaaff9b5e382001fd08c964710cf3b3989a69e0'}
FIXED_IDS={'statorSill','ear:16.0','ear:32.0'}
STATIC45=[{'id':'45-z-minus32-plus40','role':'static-only','staticSha256':'456c9db748f87bfb9d5c36e8f1268cb0d57e4e4c7fd4d69c2151884bb7cb358d'},
          {'id':'45-z-plus-minus32','role':'static-only','staticSha256':'c1cba5d3702a235e28ffb3a976479c9add273e85997347620f31c18f3c7a9a31'}]


def need(ok, msg):
    if not ok: raise ValueError(msg)


def sha(data): return hashlib.sha256(data).hexdigest()


def read_reference_lock():
    raw=(HERE/'zero33.json').read_bytes()
    need(sha(raw)==LOCK_SHA256,'placement lock SHA mismatch')
    d=json.loads(raw)
    need(d['schema']=='quadcuber.95658.33.empty-zero-placement/v1' and len(d['rows'])==33,
         'wrong placement source')
    return d


def norm(n): return n.lower().replace('\\','/')


def read_git_stock(repo):
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_ALLOW_PROTOCOL':'','GIT_TERMINAL_PROMPT':'0',
         'GIT_OPTIONAL_LOCKS':'0','GIT_NO_REPLACE_OBJECTS':'1'}
    def g(*args):
        x=subprocess.run(['git','-C',str(repo),*args],env=env,stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE,timeout=12)
        need(not x.returncode,'missing pinned local Git object; no lazy fetch or fallback')
        return x.stdout
    need(g('rev-parse','--verify',f'{COMMIT}:{MPD}').decode().strip()==BLOB,
         'pinned Git blob mismatch')
    raw=g('cat-file','blob',BLOB)
    need(sha(raw)==MPD_SHA256,'pinned Git source bytes mismatch')
    parts={};cur=None
    for l in raw.decode('utf-8-sig').splitlines():
        m=re.fullmatch(r'0 FILE\s+(.+)',l,re.I)
        if m:
            cur=norm(m[1]);need(cur not in parts,'duplicate native FILE key');parts[cur]=[]
        elif l.upper()=='0 NOFILE':cur=None
        elif cur is not None:parts[cur].append(l)
    work=[v.split() for v in parts['95658.dat'] if v.startswith('1 ')]
    need([r[-1] for r in work]==['99550c01.dat','99617c01.dat'] and
         [r[1] for r in work]==['16','4'] and all(r[2:14]=='0 0 0 1 0 0 0 1 0 0 0 1'.split() for r in work),
         'frozen native shortcut changed')
    return parts,work


def closure(parts, rows, bus):
    keys={r['part'] for r in rows}-{'95658.dat'}|{v[-1] for v in bus}
    seen=set()
    def ask(key):
        if key in seen:return
        seen.add(key);need(key in parts,'missing stock exact part: '+key)
        s=parts[key]
        need(any(l.startswith('0 Author:') for l in s) and
             any(l.startswith('0 !LICENSE') and 'CC BY 4.0' in l for l in s),
             'missing required native credit: '+key)
        for l in s:
            if l.startswith('1 '):ask(norm(' '.join(l.split()[14:])))
    for k in sorted(keys):ask(k)
    h=sha(('\n'.join(sorted(seen))+'\n').encode())
    need(len(seen)==148 and h==CLOSURE_SHA256,'original stock dependency identity mismatch')
    return h


def print_refs(rows,bus,angle):
    co,si=0,angle//90
    def rot(v):
        x,y,z=v;return [co*x+si*z,y,-si*x+co*z]
    out=['0 Derived unpowered/empty stock position; HOLD. NOT A D-LAYER STATE.',
         '0 References only, no geometry embedded. Existing OEM library required.',
         f'0 Signed path label about native fixture +Y, degrees: {angle}']
    for r in rows:
        k=r['id']; part=r['part'];c=r['color'];t=r['xyzLdu'];m=r['matrixRowMajor'];
        q=[m[i:i+3] for i in (0,3,6)]
        todo=[(part,c,k not in FIXED_IDS)]
        if k=='nativeMotor':
            need(t==[0,0,0] and [v[0] for v in q]==[0,1,0],'frozen rotor origin/orientation changed')
            todo=[(bus[0][-1],c,False),(bus[1][-1],int(bus[1][1]),True)]
        for p,color,do in todo:
            tr=rot(t) if do else t
            qq=list(zip(*(rot(v) for v in zip(*q)))) if do else q
            flat=[v for row in qq for v in row]
            out.append(' '.join(map(str,['1',color,*tr,*flat,p])))
    payload=('\n'.join(out)+'\n').encode()
    need(len(out)==37 and sha(payload)==OUTPUT[angle],'unexpected generated placement bytes')
    return payload


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--repo',required=True,type=Path)
    mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--angle',type=int,choices=(-90,90));mode.add_argument('--audit',action='store_true')
    a=ap.parse_args()
    try:
        src=read_reference_lock();parts,bus=read_git_stock(a.repo);h=closure(parts,src['rows'],bus)
        if a.angle is not None:
            sys.stdout.buffer.write(print_refs(src['rows'],bus,a.angle));return 0
        for angle in OUTPUT:print_refs(src['rows'],bus,angle)
        print(json.dumps(dict(sourceObject=dict(commit=COMMIT,path=MPD,blob=BLOB,sha256=MPD_SHA256),
            placementLockSHA256=LOCK_SHA256,sourcePlacementFingerprints=src['sourceFingerprints'],
            sourceClosure=dict(attributedCCBY4=148,missing=0,nativeNamesSha256=h),
            refsOnlyOutputsSHA256=OUTPUT,angleDegrees=[-90,90],route='unpowered-empty-check-only-native-fixture-positive-Y',
            static45Comparison=STATIC45,physicalDLayerActionBound=False,upperTwoLayersHeld=False,
            old50Bindings=0,browserVerified=False),indent=2));return 0
    except (OSError,KeyError,TypeError,ValueError,subprocess.TimeoutExpired) as e:
        print('BLOCKED:',e,file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
