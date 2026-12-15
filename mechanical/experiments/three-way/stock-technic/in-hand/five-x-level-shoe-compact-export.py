#!/usr/bin/env python3
"""One native-stock fixed-stand inspection of assembled level-platform fit."""
import argparse,importlib.util,json,re
from pathlib import Path
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('native',H/'five-x-module-v2-export.py')
n=importlib.util.module_from_spec(S);S.loader.exec_module(n)
P=argparse.ArgumentParser();P.add_argument('input',type=Path);P.add_argument('--root',type=Path,default=H.parents[4]);P.add_argument('--output',type=Path,default=H/'five-x-level-shoe-compact-inspection.mpd')
A=P.parse_args();D=json.loads(A.input.read_text())
assert D['dy_mm']==.25 and D['layerCommits']==0 and D['standMotionMm']==0
head=['0 FILE five-x-level-shoe-compact-inspection.ldr','0 DIGITAL STOCK HOLD / ONE +0.25 MM GEOMETRIC SAMPLE',
      '0 Native stock geometry. Central stand still up; no real contact, release or turn acceptance.',
      '0 Both independent platform links shown; force, limit control and motor protection not implemented.']
for P in D['parts']:
    if P['id']=='actual-ev3-medium-moving-hub':continue
    color=2 if P['id'].startswith('center-') else 25 if P['added'] else 72
    if P.get('couponGroup')=='bar':color=1
    p={**P,'part':('99455.dat' if P['id']=='actual-ev3-medium-housing' else P['part'].removesuffix('.dat')+'.dat')}
    head.extend(['0 QC '+p['id'],n.ldu.line(p,color)])
count=sum(s.startswith('1 ') for s in head)
head.append('0 NOFILE')
db={}
for path in [H/'five-x-tolerant-a.mpd',A.root/'generated/mechanical/models/FB0-held.mpd']:
 for s0 in re.split(r'(?m)^0 FILE ',path.read_text())[1:]:
    q,_,D=s0.partition('\n');label=n.normal(q)
    if label.endswith('.dat') and label not in db:db[label]=[l for l in D.splitlines() if l!='0 NOFILE']
seen=set()
def visit(k):
 if k in seen:return
 seen.add(k)
 for q in n.refs(db[k]):visit(q)
for q in n.refs(head):visit(q)
for q in sorted(seen):head.extend(['0 FILE '+q,*db[q],'0 NOFILE'])
A.output.write_text('\n'.join(head)+'\n')
print(json.dumps({'native_render_root_count':count,'definition_count':len(seen),'missing':0}))
