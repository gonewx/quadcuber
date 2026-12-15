"""Fast targeted check of the measured R-cheek-F bracket obstruction."""
import json
import sys
from pathlib import Path
import numpy as np
import b5_head as D

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'two'))
import sweep_assembly as T

def test_pair(a,b):
    if np.min(np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))-np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1))))<=1e-5:
        return None
    return T.mesh_cross(a,b)

def evaluate():
    fixed=next(q['triangles_mm'] for q in D.parts('F',0.,0.,include_fixed=True) if q['id']=='F-098')
    p=[]
    for f in (0.,.025,.05,.075,.1,.15,.25,.5,.75,1.):
        a=next(q['triangles_mm'] for q in D.parts('R',f,90.) if q['id']=='R-B5-upper-4L-cheek-P')
        row=[]
        for mm in (0.,2.,4.,6.,8.,12.,16.):
            r=test_pair(a+[mm,0.,0.],fixed)
            row.append(dict(virtual_head_retraction_mm=mm,mesh_crossing=bool(r),witness_world_mm=None if r is None else r[0].tolist()))
        p.append(dict(open_fraction=f,same_jaw_ideal_original_normal_gap_mm=D.contact(f)[0]['gap_mm'],R_roll_deg=90.,F_roll_deg=0.,states=row))
    return dict(pair=['R-B5-upper-4L-cheek-P','F-098'],
      method='Native mesh strict hit on one pair at static poses. Positive pad gap is nominal geometry. Rotation, true fixture, own body ingress and physical guide absent. One permitted physical joint is not modeled.',
      release=False,samples=p)
if __name__=='__main__':
    path=HERE/'axial-known-pair.json'
    tmp=path.with_suffix('.tmp')
    p=evaluate();tmp.write_text(json.dumps(p,indent=2)+'\n');tmp.replace(path)
    for v in p['samples']:
        print(v['open_fraction'],round(v['same_jaw_ideal_original_normal_gap_mm'],4),
            [x['virtual_head_retraction_mm'] for x in v['states'] if x['mesh_crossing']])
