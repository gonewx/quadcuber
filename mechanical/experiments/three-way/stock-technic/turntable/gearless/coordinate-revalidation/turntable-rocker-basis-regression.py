"""Vertex-for-vertex test of the nominal viewer basis against the original source transform."""
import importlib.util,json,subprocess
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('r',P/'turntable-rocker.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
N=r.assembly(); r.B.ac.N=N
js="""const m=require('./mechanism'),s=m.initial();
console.log(JSON.stringify([{crank:0,deckDeg:0,jaw:0},{crank:35,deckDeg:90,jaw:6},{crank:90,deckDeg:90,jaw:12}].map(x=>m.geom({...s,...x}))));"""
states=json.loads(subprocess.check_output(['node','-e',js],cwd=r.B.td))
pairs=['motor-table','motor-rocker','adaptor-right-frame','rack-yoke--44','bottom-lip-32','vertical-1-interface']
rows=[]
for i,pose in enumerate(states):
    for key in pairs:
        a=N[key]
        part='99550c01.dat' if key in ('motor-table','motor-rocker') else a['meshId']
        A,T=r.B.ac.transform(a,{},pose)
        raw=r.native(part)
        want=r.B.mv(a,N,pose,k=part)
        good=raw@r.CV@A.T+T
        old=raw@A.T+T
        E=float(np.max(np.abs(good-want)));D=float(np.max(np.abs(old-want)))
        assert E<1e-8,(key,i,E)
        rows.append(dict(name=key,state=i,native_part=part,maximum_vertex_coordinate_error_mm=round(E,9),
              earlier_unconverted_max_mm=round(D,6),faces=len(raw)))
assert any(x['earlier_unconverted_max_mm']>100. for x in rows)
data={'scope':'Unchanged legacy meshes only; new local native constructors are instead converted when exporting quaternions. This verifies coordinate consistency, not global minimum clearance or physical assembly.',
      'formula':'For legacy Q,t in RH viewer: world = (.4 * raw LDraw vertex) @ diag(1,-1,-1) @ Q.T + t. The old optimized dynamic code omitted the diagonal on legacy target triangles; B.mv/local checks and MPD export already applied their correct conversions.',
      'states':len(states),'matches':rows,'max_coordinate_diff':max(x['maximum_vertex_coordinate_error_mm']for x in rows)}
(P/'turntable-rocker-basis-regression.json').write_text(json.dumps(data,indent=2)+'\n')
print('vertex matches:', len(rows),'max corrected axis error',data['max_coordinate_diff'],'mm',
      'largest stale transform',max(x['earlier_unconverted_max_mm']for x in rows),'mm')
