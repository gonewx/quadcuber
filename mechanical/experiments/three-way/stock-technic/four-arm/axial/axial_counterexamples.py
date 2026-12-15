"""Rejected combination, exact positive mesh crossing witnesses."""
import json,sys,numpy as np
import axial as A
sys.path.insert(0,str(A.H.parent/'checks'))
from sweep_assembly import mesh_cross
rows=[]
for s in (0,8,16,24,32):
    p={q['id']:q for q in A.step(s)}
    for u,v in [('moving-nose-yoke','coaxial-sliding-key-12L'),('moving-oem-rack','12T-manual-pinion')]:
        g=mesh_cross(A.world(p[u]),A.world(p[v]))
        rows.append(dict(s_mm=s,pair=[u,v],point_mm=None if g is None else g[0].tolist(),
                         native_parts=[p[u]['part'],p[v]['part']]))
assert all(q['point_mm'] is not None for q in rows)
(A.H/'axial-rejected-transmission.json').write_text(json.dumps({'status':'REJECT current coordinates','witnesses':rows},indent=2)+'\n')
print(f'confirmed {len(rows)} strict mesh crossing witnesses')
