#!/usr/bin/env python3
"""Namespaced CC BY native LDraw bundle for real stock add-on pieces."""
import argparse,zipfile,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ARCHIVES={'43093':'five-43093-source.zip','87083':'five-87083-source.zip','85543':'five-85543-belt-source.zip'}
def content(only=None):
    out=['0 FILE stock-heel-libraries.ldr','0 Empty model. Part records below preserve upstream author/CC license notes.','0 NOFILE']
    for id,filename in ARCHIVES.items():
        if only is not None and id not in only:continue
        with zipfile.ZipFile(HERE/filename) as z:
            names={i.split('/',1)[1].lower():z.read(i).decode('utf-8-sig').splitlines() for i in z.namelist() if i.endswith('.dat')}
        root=id+'.dat'
        alias=lambda k: k if k==root else 'v6-'+id+'/'+k
        assert root in names
        for k,text in sorted(names.items()):
            out.append('0 FILE '+alias(k))
            for l in text:
                if re.match(r'^1\s+',l):
                    a=l.split(maxsplit=14)
                    D=a[14].replace('\\','/').lower()
                    assert D in names,D
                    l=' '.join(a[:-1]+[alias(D)])
                out.append(l)
            out.append('0 NOFILE')
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--parts',choices=ARCHIVES,nargs='+');a=p.parse_args();a.output.write_text(content(a.parts))
