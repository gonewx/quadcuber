"""Fixed OEM preload bench structure: classify identified native press fits."""
import json
from itertools import combinations
import numpy as np
import fixture as F
from sweep_assembly import mesh_cross
H=F.H
def why(a,b):
    n=(a,b)
    if any(x.startswith('32L-closed-stator-tie-') for x in n) and any(x.startswith(('bridge-','fixed-spacer-','32L-stator-tie-collar-')) for x in n):return 'beam round bearing or keyed ring on structural tie'
    if any(x.startswith('station-upright-pin-') for x in n) and any(x.startswith(('bridge-','linear-fixed-hard-stop-','station-upright-8-24-')) for x in n):return 'fixed OEM 2780 friction snap to specified neighboring hole'
    if any('fixed-linear-rail-' in x for x in n) and any('fixed-guide-collar-' in x or x.startswith('linear-fixed-hard-stop-') for x in n):return 'fixed guide axle to round station hole / exterior collar'
    if any('spring-fixed-eye-flank-mount-pin-' in x for x in n) and any('spring-fixed-eye-flank-' in x and 'mount' not in x or x.startswith('bridge-') for x in n):return 'fixed 6536-to-32316 radial snap pin'
    if any('stationary-spring-eye-axle' in x for x in n) and any('spring-fixed-eye-flank-' in x or 'stationary-spring-eye-collar-' in x for x in n):return 'fixed native eye traverse and keyed shaft/collar'
    return None
def run():
    js=F.build(0.)
    m={p['id']:F.A.world(p) for p in js if p['group']=='fixed'}
    b={k:(t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)) for k,t in m.items()}
    non,ok=[],[]
    for j,k in combinations(m,2):
        if np.any(np.maximum(b[j][0]-b[k][1],b[k][0]-b[j][1])>=-1.e-6):continue
        x=mesh_cross(m[j],m[k])
        if x is not None:
            a=why(j,k)
            (ok if a else non).append(dict(pair=[j,k],point_mm=x[0].round(6).tolist(),expected_native_join=a))
    out={'status':'HOLD','moving_excluded':True,'counts':{'instances':len(m),'aabb_candidates_with_intended_strict_mesh_crossing':len(ok),'unexpected':len(non)},'expected':ok,'unexpected':non}
    (H/'preload-fixed-witnesses.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['counts'],out['unexpected'][:16],flush=True)
if __name__=='__main__':run()
