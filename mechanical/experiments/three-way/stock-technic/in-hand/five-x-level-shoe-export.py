#!/usr/bin/env python3
"""One native 36-piece standalone example. No central column or palm is fabricated in CAD."""
import argparse,importlib.util,json,re
from pathlib import Path
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('native',H/'five-x-module-v2-export.py')
n=importlib.util.module_from_spec(S);S.loader.exec_module(n)
P=argparse.ArgumentParser();P.add_argument('input',type=Path);P.add_argument('--root',type=Path,default=H.parents[4]);P.add_argument('--output',type=Path,default=H/'five-x-level-shoe-inspection.mpd')
A=P.parse_args();D=json.loads(A.input.read_text())
assert D['dy_mm']==.25 and D['commits']==0 and not D['reference_mount_present_in_single_palm']
text=['0 FILE five-x-level-shoe-inspection.ldr','0 ISOLATED STOCK 36-PART LINKAGE / ONE UNPOWERED +0.25 MM SAMPLE',
      '0 No physical load results. Existing palm, stand, cube, force and spring not included.']
for o in D['parts']:
    color=1 if o['group']=='bar' else 25 if o['group']=='lifted' else 72
    text.extend(['0 QC '+o['id'],n.ldu.line(o,color)])
text.append('0 NOFILE')
names={}
for f in (H/'five-x-tolerant-a.mpd',A.root/'generated/mechanical/models/FB0-held.mpd'):
    for b in re.split(r'(?m)^0 FILE ',f.read_text())[1:]:
        name,_,s=b.partition('\n');name=n.normal(name)
        if name.endswith('.dat') and name not in names:names[name]=[l for l in s.splitlines() if l!='0 NOFILE']
seen=set()
def walk(k):
    if k in seen:return
    seen.add(k)
    for x in n.refs(names[k]):walk(x)
for k in n.refs(text):walk(k)
for k in sorted(seen):text.extend(['0 FILE '+k,*names[k],'0 NOFILE'])
A.output.write_text('\n'.join(text)+'\n')
print(json.dumps({'objects':len(D['parts']),'ldraw_definitions':len(seen),'unresolved':0,'position_y_mm':D['dy_mm']}))
