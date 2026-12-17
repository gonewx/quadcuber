#!/usr/bin/env python3
"""Two distinct signed-source stock-only views; not a trajectory or fixture experiment."""
import argparse
import collections
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

PIN='01321c40cc47153fc0a72be018c29b23aa7c972c'
T='mechanical/experiments/three-way/'
U=T+'stock-technic/four-arm/B-upper-handoff/'
W=T+'stock-technic/four-arm/fixed-B-cheek-stop/'
SOURCE_SHA='65b548d1d9361180552192c1f0e0b84b29ad72a9ee19e824bdf9d997647db4aa'
UPPER_AUDIT_SHA='1a3d40546d215b9d0dddb465ab394560f8d5e6c1b8a8cbea29356d3a6fe3d3eb'
UPPER_REPORT_SHA='382ec511ea5987b94840ad5c98299cd179b14595aef50ad9643f841cc12fe60a'
OMIT={'geekservo.dat':4,'50945_nominal.dat':8}
ROLES={'b0-work-lock-static':True,'b50-high-tray-unlocked-static':False}
OUTPUT_SHA={'b0-work-lock-static':'c72d1c4512b28b8c83d9989e8b21bbe844958e724da44df148e85349fd65823b',
            'b50-high-tray-unlocked-static':'763dc5d4ccdd1f7b491732cf674166d49fa4943a8dbcd5d5d93509714e14ea99'}


def need(x,msg):
    if not x:raise ValueError(msg)


def pin(p,h,label):
    b=p.read_bytes();need(sha256(b).hexdigest()==h,label+' exact SHA mismatch')
    return b


def verified_tree(root,report):
    manifest=pin(root/(U+'SOURCE-SHA256SUMS'),SOURCE_SHA,'frozen source manifest')
    need(len(manifest.splitlines())==14,'unexpected published source dependency count')
    for row in manifest.decode().splitlines():
        h,n=row.split('  ',1)
        pin(root/n,h,n)
    extras={x.name for x in (root/'mechanical/parts').glob('*.dat')}
    need(extras=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'},'extra part override in verified tree')
    pin(root/(U+'audit.py'),UPPER_AUDIT_SHA,'upper geometry source')
    upper=json.loads(pin(report or root/(U+'report.json'),UPPER_REPORT_SHA,'upper report'))
    work=json.loads((root/(W+'report.json')).read_bytes())
    need(work['status']=='HOLD_B0_STATIC_FORM_LOCK_CANDIDATE_NOT_B50' and not work['physicalAcceptance'] and
         not work['approvesB50OrHighTray'] and len(work['new'])==14,'not the B0 frozen scope')
    need(upper['status']=='HOLD_MANUAL_ONLY_NOT_PRODUCT' and upper['highFixtureInstances']==311 and
         upper['cageAlreadyInstalledB50To0HardSamples'][0][0]==46 and not upper['actualSupportMeasured'],
         'not the separate high-tray source')
    return work,upper


def global_build(root):
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location('exact_four_arm_native',root/(T+'four-arm/build.py'))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def original_roots(b,work):
    import numpy as np
    c,m=b.C,b.M
    drop=40.8 if work else 0
    keys=b.index_parts()
    if work:
        keys=[p.moved(np.eye(3),[0,0,(1 if arm=='R' else -1)*60]) for arm,p in zip('RL',keys)]
    seat=(b.frame_parts()+b.pivot_parts()+[p for p in c.core_parts(drop) if b.ROLE[p.note]!='lever']+
          b.lever(drop)+keys)
    # These are copied settings, not a new physical transition. High comes from the
    # start source of B-upper-handoff, never from the low sample rotated or relabelled.
    allj={a:(m.OPEN_S if not work or a in 'RL' else 0,0 if work else 50) for a in m.ARMS}
    physical=seat+c.state_parts(allj,candidate=True)
    need(len(seat)==311 and len(physical)==979 and len(keys)==2 and
         {p.note for p in keys}=={'R_working_key','L_working_key'},'wrong original state or key count')
    return physical,keys


def genuine_root(c,name):
    ls=c.files[c.resolve(name)]
    return any(l.startswith('0 !LDRAW_ORG Part') or l.startswith('0 !LDRAW_ORG Shortcut') for l in ls) and any(l.startswith('0 !LICENSE') for l in ls)


def view(b,cage,key):
    import numpy as np
    work=ROLES[key]; pp,keys=original_roots(b,work);c,mod=b.C,b.M
    lines=[f'0 {key}: OEM-ONLY STATIC HOLD; NOT A MOVE.',
           '0 Independent configurations, no transition or Next. No cube, browser acceptance or powered hardware.',
           '0 Original source uses 979 placements including 12 not displayed here; they are NOT removed from the mechanism.',
           '0 Omitted references in this display only: 4 gearbox-size servo proxies and 8 project nominal tire meshes.',
           '0 Omitted objects were not omitted from the original source reports. DO NOT BUILD FROM THIS VIEW.']
    if work:
        lines+=['0 Low tray 40.8 mm; B/F nominally closed at zero; R/L open; fourteen lock references in neutral color.',
                '0 Geometry-at-rest form-lock candidate, not demonstrated holding force or real custody.']
    else:
        lines+=['0 High tray, original two keys seated, four old arms open at 50 degrees, NO added cage or lock fasteners.',
                '0 No support measurement or correct zero readback. Not the old cage rotated.']
    omitted=collections.Counter(); numbered=collections.Counter(); disclosed={}
    for i,p in enumerate(pp):
        label=f'base-{i}'
        if p.arm:
            label=p.arm+str(numbered[p.arm]);numbered[p.arm]+=1
        if p.name in OMIT:
            omitted[p.name]+=1;continue
        need(genuine_root(c,p.name),'reference not frozen genuine stock direct part: '+p.name)
        if label in ('B40','B99','B100') or p.note in ('R_working_key','L_working_key'):
            disclosed[label]=p.ldraw();lines.append('0 witness '+label)
        lines.append(p.ldraw())
    need(omitted==OMIT and set(('B40','B99','B100'))<=disclosed.keys(),'wrong raw/proxy or original witness count')
    if work:
        for a in cage:
            need(genuine_root(c,a['part']),'non-OEM added fixture part')
            # Original report has no claimed physical colors for these 14 parts.
            p=mod.Part(a['part'],16,np.asarray(a['xyz'],dtype=float)/.4,np.asarray(a['rotation']),0,a['id'])
            lines += ['0 lock '+a['id'],p.ldraw()]
    total=sum(l.startswith('1 ') for l in lines)
    need(total==(981 if work else 967),'unexpected rendered reference count')
    out=('\n'.join(lines)+'\n').encode()
    need(sha256(out).hexdigest()==OUTPUT_SHA[key],'static output differs from frozen comparison')
    result=dict(key=key,role='independent-static',originalInstances=979,displayedOriginalStock=967,cageInstances=14 if work else 0,
                omittedDisplayOnly=OMIT,rootReferences=total,trayDropMm=40.8 if work else 0,
                allFourArmsRollDeg=0 if work else 50,clampOpen='RL' if work else 'RLFB',
                keyXYZMm={p.note:(p.pos*.4).round(6).tolist() for p in keys},originalWitnessType1=disclosed,
                referencesOnlySHA256=sha256(out).hexdigest())
    return out,result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source-tree',type=Path,required=True,help='authorised checkout of pinned source bytes or explicitly approved exact source archive')
    ap.add_argument('--upper-report',type=Path,help='optional explicit exact same-repository report for an archived checkout; hash is always checked')
    g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--view',choices=list(ROLES));g.add_argument('--audit',action='store_true')
    a=ap.parse_args();src=a.source_tree.resolve()
    try:
        work,upper=verified_tree(src,a.upper_report)
        b=global_build(src)
        if a.view:sys.stdout.buffer.write(view(b,work['new'],a.view)[0]);return 0
        summary=dict(publishedSourceCommit=PIN,sourceManifestSha256=SOURCE_SHA,upperReportSha256=UPPER_REPORT_SHA,
            states=[view(b,work['new'],k)[1] for k in ROLES],
            firstWrongInstalledSweepAngleSample=upper['cageAlreadyInstalledB50To0HardSamples'][0][0],
            upper50CanFalselyTakeCage=upper['B50CanFalselyAcceptPhysicalInstallation'],
            canSequence=False,hardwareOrBrowserVerified=False,hasCubeOrRealSupportEvidence=False)
        print(json.dumps(summary,indent=2));return 0
    except (ValueError,KeyError,OSError,TypeError,ImportError,AssertionError) as exc:
        print(f'BLOCKED: {exc}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
