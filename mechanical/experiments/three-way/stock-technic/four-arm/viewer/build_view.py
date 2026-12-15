"""Build offline A/B candidate viewer; keeps native LDraw meshes and marked scope."""
import argparse,json,sys
from pathlib import Path
import numpy as np

ap=argparse.ArgumentParser()
ap.add_argument('--models',type=Path,required=True)
ap.add_argument('--baseline',type=Path,required=True)
ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args()
sys.path.insert(0,str(a.models.resolve()))
import stock_head as s
from html import escape
try:
    sys.path.insert(0,str(a.models.resolve()/'b2'))
    import b2_head as b2
except (ModuleNotFoundError, ImportError):
    b2=None
mesh={}
def poses(name,opening,turn):
    parts=(b2.parts(opening_fraction=opening,roll_deg=turn,coord='viewer',include_fixed=True) if name=='B2-cage' else s.parts(name,opening_fraction=opening,roll_deg=turn,coord='viewer',include_fixed=True))
    for r in parts:
        key=r['part_id']
        if key not in mesh:
            mesh[key]=np.round(s.C.mesh(key).flatten()*.4,4).tolist()
    return [{'n':r['part_id'],'id':r['id'],'c':r['color'],'p':np.round(r['origin_mm'],4).tolist(),'r':np.round(r['rotation'],7).flatten().tolist(),'tip':r['group'] in ('stock-front','B2','stock-captive','b2-front') or r['id'].startswith('L-B2')} for r in parts]

variants={v:[poses(v,t,r) for t,r in [(0,0),(.25,0),(.50,0),(.75,0),(1,0),(0,30),(0,45),(0,60),(0,90),(0,180)]] for v in (*s.VARIANTS,*(['B2-cage'] if b2 is not None else []))}
j=json.dumps(dict(mesh=mesh,variants=variants),ensure_ascii=False,separators=(',',':'))
base=a.baseline/'mechanical/experiments/three-way/viewer'
data=json.loads((a.baseline/'web/native-presentation.json').read_text())
runtime=data['library']
used=set()
def trace(k):
    if k in used or k not in s.C.files:return
    used.add(k)
    for row in s.C.files[k]:
        x=row.split()
        if x and x[0]=='1':trace(' '.join(x[14:]).lower().replace(chr(92),'/'))
for n in mesh:trace(n)
notices=[k+'\n'+'\n'.join(row for row in s.C.files[k] if row.startswith(('0 Name:','0 Author:','0 !LICENSE','0 !LDRAW_ORG'))) for k in sorted(used)]
template=(Path(__file__).parent/'viewer.html').read_text()
for key,val in {'@RUNTIME@':runtime,'@DATA@':j,'@NOTICES@':escape((base/'THREE-LICENSE').read_text()+'\n'+'\n\n'.join(notices))}.items():template=template.replace(key,val)
a.out.write_text(template)
print(f'{len(variants)} candidates; {len(mesh)} mesh types; {a.out.stat().st_size} bytes')
