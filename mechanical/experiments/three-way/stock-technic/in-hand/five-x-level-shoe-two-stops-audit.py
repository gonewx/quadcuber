#!/usr/bin/env python3
"""Direct native compression-stop witness, not a controlled motion or force test."""
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('base',H/'five-x-heel-audit.py')
a=importlib.util.module_from_spec(S);S.loader.exec_module(a)
def run(D):
    P=D['parts']
    for k in P:k['mesh']=np.array(k.pop('positions')).reshape(-1,3,3);k['bbox']=a.g.native.bb(k['mesh'])
    stop=[o for o in P if o['id'].endswith(('one-stock-lower-compression-stop','one-stock-upper-compression-stop'))]
    moving=[o for o in P if o.get('couponGroup') in ('bar','lifted')]
    assert len(stop)==4
    w=[]
    for s in stop:
        for h in moving:
            if h['side']==s['side'] and (x:=a.g.collides(s,h)):w.append(x)
    return {'assumed_platform_y_mm':D['dy_mm'],'parts_examined':len(P),'strict_native_stop_to_output':w,
      'cases_only_no_load':True,'stand_motion_mm':0,'layer_commits':0,
      'stop_fixed_native_high_mm':{o['id']:round(float(o['bbox'][1][1]),7) for o in stop}}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('inputs',type=Path,nargs='+');p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-two-stops-audit.json');A=p.parse_args()
    out={'status':'HOLD_NO_DRIVE_FORCE_OR_RELEASE','description':'2 keyed lower half beams and 2 verified stock bridges, no interpolation across stops','samples':[run(json.loads(f.read_text())) for f in A.inputs]}
    tmp=A.output.with_suffix('.tmp');tmp.write_text(json.dumps(out,indent=2)+'\n');tmp.replace(A.output)
    for s in out['samples']:print(s['assumed_platform_y_mm'],len(s['strict_native_stop_to_output']))
