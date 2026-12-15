#!/usr/bin/env python3
"""Stream native base rows to avoid holding duplicated 50 MB native meshes in Node."""
import argparse,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('additions',type=Path);p.add_argument('out',type=Path);p.add_argument('--two-stops',action='store_true');v=p.parse_args()
clean=json.loads(v.additions.read_text())
text=v.base.read_text()
decoder=json.JSONDecoder()
begin=re.search(r'"parts"\s*:\s*\[',text).end()
drop=re.compile(r'shelf-(?:under-brace|bridge-pin|shoe-pin)-?1$|-v5-longer-5l-gravity-shoe--?1$|^(?:x-p-shelf-(?:outer-brace|inner-bush|outer-bush)1|x-n-shelf-(?:outer-brace|inner-bush|outer-bush)-1|x-p-shell-corner-1-1b|x-n-shell-corner-1-1b)$')
t=v.out.with_suffix('.tmp')
base_keep=0;removed=[]
with t.open('w') as f:
    f.write('{"parts":[')
    at=begin
    while text[at]!=']':
        item,until=decoder.raw_decode(text,at)
        if drop.search(item['id']) or (v.two_stops and re.match(r'^x-[pn]-couple-torque-pin-1-(48|56)$',item['id'])):removed.append(item['id'])
        else:
            if base_keep:f.write(',')
            f.write(text[at:until-1]+',"added":false}')
            base_keep+=1
        at=until+(text[until]==',')
    for i,s in enumerate(clean.pop('parts')):
        if base_keep or i:f.write(',')
        json.dump(s,f,separators=(',',':'))
    f.write('],"removed":')
    json.dump(removed,f)
    clean.pop('removed',None)
    f.write(','+json.dumps(clean)[1:])
t.replace(v.out)
