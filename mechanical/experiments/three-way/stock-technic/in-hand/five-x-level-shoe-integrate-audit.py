#!/usr/bin/env python3
"""Do not equate stock pin named contact with known hardware strength."""
import argparse,importlib.util,itertools,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('base',H/'five-x-heel-audit.py')
a=importlib.util.module_from_spec(S);S.loader.exec_module(a)
def run(m):
    for o in m['parts']:
        o['mesh']=np.array(o.pop('positions')).reshape(-1,3,3);o['bbox']=a.g.native.bb(o['mesh'])
    P=m.pop('parts');K=[o for o in P if o['added']]
    old=[o for o in P if not o['added']]
    pair=[];internal=[]
    for o in K:
        for p in old:
            if h:=a.g.collides(o,p):pair.append(h)
    for o,p in itertools.combinations(K,2):
        if h:=a.g.collides(o,p):internal.append(h)
    offsets=[];y=m['dy_mm']
    for x,z in itertools.product([-.5,0,.5],repeat=2):
        C=np.array([x,y,z]);Q=np.stack([C-28,C+28]);hit=[];seat=[]
        for p in P:
            if a.g.native.pairgap(p['bbox'],Q)<=1e-7 and (w:=a.g.cube_intrusion(p['mesh'],C,56)) is not None:
                hit.append({'part_id':p['id'],'part':p['part'],'point_mm':w})
            if p['id'].endswith(('-real-flat-shoe-1','-real-flat-shoe--1')):seat.append(a.g.signed_seat(p,C,56))
        offsets.append({'offset_mm':C.tolist(),'strict':hit,'seat':seat})
    return {**m,'rigid_parts':len(P),'changed':len(K),'against_old_station_pins_or_bodies':pair,'new_station_inters':internal,'signed':offsets}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);v=p.parse_args()
    report=run(json.loads(v.input.read_text()));tmp=v.output.with_suffix('.tmp');tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(v.output)
    print(report['rigid_parts'],len(report['against_old_station_pins_or_bodies']),len(report['new_station_inters']))
