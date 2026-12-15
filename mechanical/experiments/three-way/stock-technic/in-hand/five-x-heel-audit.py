"""Rejection-first native four shoe audit. Does not approve forces or operations."""
from __future__ import annotations
import argparse, importlib.util, itertools, json, math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('mesh',H/'five-x-module-audit.py')
g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
e=importlib.util.spec_from_file_location('ev',H/'five-ev3-medium-audit.py')
ev=importlib.util.module_from_spec(e);e.loader.exec_module(ev)
def moved(p,angle):
    t=ev.xrot(p['mesh'],angle*p['localZ']*p['side'],np.asarray(p['pivot'])) if p.get('turnBy') else p['mesh']
    return {**p,'mesh':t,'bbox':g.native.bb(t)}
def choose_angle(p,oy):
    # Match highest of actual shoe mesh to horizontal plane. No forces.
    bounds=(-7,0) if oy<0 else (0,7)
    if oy==0:return 0.0
    lo,hi=bounds
    for _ in range(50):
        mid=(lo+hi)/2
        if moved(p,mid)['mesh'][:,:,1].max()<-28+oy:lo=mid
        else:hi=mid
    return (lo+hi)/2
def run(roots):
    for p in roots:
        p["mesh"]=np.asarray(p.pop("positions")).reshape(-1,3,3)
        p["bbox"]=g.native.bb(p["mesh"])
    new=[p for p in roots if p.get('added')]
    shoes=[p for p in new if p['id'].endswith('-native-5l-shoe')]
    stat=[]
    for i,p in enumerate(roots):
        for q in roots[i+1:]:
            if not (p['added'] or q['added']):continue
            if h:=g.collides(p,q):stat.append(h)
    cached={}
    for y in (-.25,0,.25):
        a={p['turnBy']:choose_angle(p,y) for p in shoes}
        P=[moved(p,a[p['turnBy']]) if p.get('turnBy') else p for p in roots]
        hard=[]
        for p in P:
            if not p.get('turnBy'):continue
            for q in P:
                if q.get('turnBy')==p['turnBy'] or any(x in p['id'] for x in ('-pin-','-retainer','-axis')) or any(x in q['id'] for x in ('-pin','-retainer','-axis','-spot-tube')):continue
                if hit:=g.collides(p,q):hard.append(hit)
        cached[y]=(a,P,hard)
    R=[]
    for x,y,z in itertools.product((-.5,0,.5),(-.25,0,.25),(-.5,0,.5)):
        a,P,hard=cached[y];offs=np.asarray([x,y,z]);box=np.stack((offs-28,offs+28))
        overlaps=[]
        for p in P:
            if g.native.pairgap(p['bbox'],box)>1e-7:continue
            if w:=g.cube_intrusion(p['mesh'],offs,56):
                overlaps.append({'id':p['id'],'part':p['part'],'witness_mm':w})
        R.append({'offset_mm':[x,y,z],'four_angles_deg':a,'strict_cube':overlaps,'hard_tool_crossings':hard})
    return dict(status='CAD_HOLD',original_stand_unchanged=True,power=False,force=None,commits=0,
       rigid_parts=len(roots),changed=len(new),native_static_inters=stat,signed_corner_sample=R)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input',type=Path);a.add_argument('--output',type=Path,default=H/'five-x-heel-audit.json');a=a.parse_args()
    d=json.loads(a.input.read_text());o=run(d['parts']);out=a.output.with_suffix('.tmp');out.write_text(json.dumps(o,indent=2)+'\n');out.replace(a.output)
    print(f"CAD HOLD, {o['rigid_parts']} hard pieces, {len(o['native_static_inters'])} native strict model pair samples")
