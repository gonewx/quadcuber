#!/usr/bin/env python3
"""Rigid -2 deg parked, unbelted angular assumption, not an automatic lock."""
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('heel',H/'five-x-heel-audit.py')
g=importlib.util.module_from_spec(S);S.loader.exec_module(g)
def run(D,angle=-2):
    P=D['parts']
    for o in P:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3)
        o['bbox']=g.g.native.bb(o['mesh'])
    parked=[g.moved(o,angle) if o.get('turnBy') else o for o in P]
    move=[o for o in parked if o['group']=='sliding']
    changed=[o for o in move if o['added']]
    fixture=[o for o in parked if o['group']=='fixed']
    samples=[]
    for x0,x1 in [(i,i) for i in (0,2,4,8,12,16,20,24,28,32,36,40)]+[(0,40),(40,0),(0,16),(16,0)]:
        dx=lambda o: (x0 if o['side']<0 else x1)
        conflicts=[]
        for o in changed:
            for f in fixture+[k for k in move if k['side']!=o['side']]:
                if f['id']<o['id'] and f['side']!=o['side'] and f['added'] and f['group']=='sliding':continue
                if hit:=g.g.collides(o,f,dx(o),dx(f) if f['group']=='sliding' else 0):conflicts.append(hit)
        samples.append({'xn_withdraw_mm':x0,'xp_withdraw_mm':x1,'strict_pairs':conflicts})
    # Open box union covers X/Z +/- 0.5 and Y [0,+0.25] for the ideal 56 cube.
    lo=np.array([-28.5,-28,-28.5])+1e-5
    hi=np.array([28.5,28.25,28.5])-1e-5
    strict=[]
    for o in changed:
        if g.g.native.pairgap(o['bbox'],np.stack((lo,hi)))>0:continue
        for tri in o['mesh'][np.all((o['mesh'].max(1)>lo)&(o['mesh'].min(1)<hi),axis=1)]:
            pts=list(tri)
            for i in range(3):
                pts=g.g.clipped(pts,i,lo[i],+1); pts=g.g.clipped(pts,i,hi[i],-1)
            if len(pts)>=3 and np.all((r:=np.mean(pts,axis=0))>lo) and np.all(r<hi):
                strict.append({'part_id':o['id'],'point_mm':r.round(7).tolist()});break
    side_min=min(float((o['mesh'][:,:,0]*o['side']).min()) for o in changed)
    return {'status':'NO_POWER_NO_RELEASE_HOLD','checked_angle_deg':angle,'physical_park_lock_exists':False,'belt_installed':False,
        'scope':'changed stock pieces vs fixed palm/opposite station at 16 standing samples; no continuous machine self sweep',
        'fixed_column_up':True,'stand_motion_mm':0,'commits':0,'min_new_signed_x_mm':side_min,'strict_closed_ideal_cube_union':strict,
        'strict_machine_samples':samples,'does_not_retest_inherited_inherited_or_pin_insert':True}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-heel-approach.json');p.add_argument('--angle',type=float,default=-2);A=p.parse_args()
    report=run(json.loads(A.input.read_text()),A.angle);tmp=A.output.with_suffix('.tmp');tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(A.output)
