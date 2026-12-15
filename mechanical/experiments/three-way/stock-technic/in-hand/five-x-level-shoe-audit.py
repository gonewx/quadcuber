#!/usr/bin/env python3
"""Stock level-platform one-cup coupon test, no stand release."""
import argparse, importlib.util,itertools,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('base',H/'five-x-heel-audit.py')
a=importlib.util.module_from_spec(S);S.loader.exec_module(a)
def pairs():
    ok=set()
    def seat(pin,parts):
        ok.update(frozenset([pin,p]) for p in parts)
    for y in (-40,-48):
        seat(f"fixed-eye-pin-{y}",['fixed-3L-reference',f"rod-3L-{y}"])
        seat(f"moving-eye-pin-{y}",['moving-5L-upright',f"rod-3L-{y}"])
        if y==-48:
            seat(f"fixed-eye-pin-{y}",['fixed-lower-rod-spacer'])
            seat(f"moving-eye-pin-{y}",['moving-lower-rod-spacer'])
    for y in (-24,-32):
        seat(f"centre-crossbar-axle-{y}",["moving-5L-upright",f"crossbar-5L-{y}",f"centre-crossbar-collar-42-{y}",f"centre-crossbar-collar-70-{y}"])
        for z in [-1,1]:
            seat(f"carrier-tie-pin-{y}-{z}",[f"crossbar-5L-{y}",f"vertical-carrier-tie-{z}"])
    for z in [-1,1]:
        seat(f"shaft-to-carrier-{z}",[f"shoe-coupling-{z}","crossbar-5L--24",f"carrier-shaft-collar-42-{z}",f"carrier-shaft-collar-70-{z}"])
        seat(f"shoe-anchor-pin-{z}",[f"shoe-coupling-{z}",f"real-flat-shoe-{z}"])
    return ok
def run(D):
    P=D.pop('parts');declared=pairs();check=[]
    for p in P:
        p["mesh"]=np.array(p.pop("positions")).reshape(-1,3,3);p["bbox"]=a.g.native.bb(p["mesh"])
    fits=[];other=[]
    for L,R in itertools.combinations(P,2):
        if w:=a.g.collides(L,R):
            (fits if frozenset([w['a'],w['b']]) in declared else other).append(w)
    Y=D['dy_mm'];foot=[p for p in P if p['id'].startswith('real-flat-shoe-')]
    for x,z in itertools.product([-.5,0,.5],repeat=2):
        xyz=np.array([x,Y,z]);B=np.stack((xyz-28,xyz+28))
        intrudes=[]
        for p in P:
            if a.g.native.pairgap(p['bbox'],B)>1e-7:continue
            if pt:=a.g.cube_intrusion(p['mesh'],xyz,56):intrudes.append(dict(id=p['id'],point_mm=pt))
        check.append(dict(offset_mm=xyz.tolist(),native_strict_cube=intrudes,projected_flat=[a.g.signed_seat(p,xyz,56) for p in foot]))
    return dict(**D,pieces=len(P),named_pin_fits=fits,unexpected_native_intersections=other,signed_positions=check,
       condition='isolated stock hardware alignments; named pin interfaces are still unmeasured; actual mount/stand/force unproved')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('inputs',type=Path,nargs='+');p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-audit.json');A=p.parse_args()
    d={'status':'HOLD_LEVEL_SHOE_COUPON_ONLY','cases':[run(json.loads(f.read_text())) for f in A.inputs]}
    t=A.output.with_suffix('.tmp');t.write_text(json.dumps(d,indent=2)+'\n');t.replace(A.output)
