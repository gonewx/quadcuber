#!/usr/bin/env python3
"""Check numerical bindings on this exact generated HTML, without a browser."""
from hashlib import sha256
import json,math,re,sys
from pathlib import Path
home=Path(sys.argv[1]);raw=(home/'candidate.html').read_bytes()
a=json.loads((home/'audit.json').read_bytes())
assert sha256(raw).hexdigest()==a['htmlSHA256'] and not a['browserExecuted']
p=raw.decode(); assert "connect-src 'none'" in p and not re.search(r'<script[^>]+\bsrc=',p)
data,js=re.findall(r'<script(?: [^>]*)?>([\s\S]+?)</script>',p); data=json.loads(data)
assert 'id="orth-prev"' in p and 'id="orth-next"' in p
for word in ('setMatrixAt(i,mat(r))','renderer.render(scene,camera)','mesh.getMatrixAt(0,local)'):
    assert word in js
roots,axes,poses=(data[k] for k in ('roots','profile','stages'))
assert len(roots)==194 and len(axes)==70 and len(poses)==41 and len(data['credits'])==171
assert set(data['oldDirectPinsNotIncluded']).isdisjoint(roots)
assert len([x for x in axes.values() if x[2]==0])==14
assert set(roots)-set(axes)>={'B:fixedShell','B:movingHub'}
assert all(x['draw'] and all(len(g[2])==1 for g in x['draw']) for x in roots.values())
assert all(len(s['xyzMm'])==70 and set(s['xyzMm'])==set(axes) for s in poses)
for i,s in enumerate(poses):
    assert s['offsetMicrometres']==25*i and s['index']==i
    for k,v in s['xyzMm'].items():
        expected=[x+y*i*.025 for x,y in zip(roots[k]['xyzMm'],axes[k])]
        assert all(math.isclose(h,t,abs_tol=1e-9) for h,t in zip(v,expected)),(k,i)
        sign=int(k.split(':')[0]); x,y,z=axes[k]; assert x==sign and y==0 and z in (sign,0)
        assert k not in ('B:fixedShell','B:movingHub')
(home/'inline.js').write_text(js)
print('Verified original render wiring and 2870 actual stage-row bindings; no DOM event, browser or hardware was run.')
