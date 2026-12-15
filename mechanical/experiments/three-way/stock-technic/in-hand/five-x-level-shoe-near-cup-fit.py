#!/usr/bin/env python3
"""Near-cup combined pulley/guarded belt packaging, never a preload or fixed mount."""
import argparse,importlib.util,itertools,json,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('service',H/'five-x-level-shoe-band-install-path.py')
V=importlib.util.module_from_spec(s);s.loader.exec_module(V);G=V.B.a.g
Y2=-40+math.sqrt(8**2-4**2)
targets=[
 ('mixed_original_reference_near',-32,8,'42610'),
 ('small-both-unshifted-slack',-32,8,'3713'),
 ('small-both-target-Z-plus-0p8',-32,8.8,'3713'),
 ('small-both-target-Z-plus-1p6',-32,9.6,'3713'),
 ('small-both-target-Y-plus-0p8',-31.2,8,'3713'),
 ('small-both-target-Y-plus-1p6',-30.4,8,'3713'),
 ('small-both-target-Y-plus-1p2',-30.8,8,'3713'),
 ('small-both-target-both-plus-0p8',-31.2,8.8,'3713'),
 ('small-both-predicted-two-8mm-link-triangle',Y2,12,'3713'),
 ('small-both-unmounted-16mm-diagonal-target',-40+8*math.sqrt(2),16-8*math.sqrt(2),'3713')]
X=[71.5,71.6,71.8,72,72.2,72.4,72.5]

def scan(raw):
    P=raw['parts']; out={};D={}
    assert raw['standMotionMm']==0 and raw['layerCommits']==0
    for o in P:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=G.native.bb(o['mesh']);D[o['id']]=o
    for arm,sign in [('x-p',1),('x-n',-1)]:
        k=arm+'-level-'; f=D[k+'fixed-stock-groove-wheel']; old=D[k+'moving-stock-groove-wheel']
        a=np.asarray(f['center']);b=np.asarray(old['center']);omit={f['id'],old['id']}|{p for p in D if p.startswith(k+'fixed-band-')}|{k+n for n in ('moving-stock-belt-spacer','moving-stock-belt-spacer-forward','moving-collar--40-102')}
        keep=[o for i,o in D.items() if i not in omit]
        # Cull only meshes far from both real wheels and the conservative tube X slab.
        lo,hi=sorted([65*sign,79*sign])
        keep=[o for o in keep if o['bbox'][0,0]<=hi and o['bbox'][1,0]>=lo]
        def checks(p):
            return [h for o in keep if (h:=G.collides(p,o))]
        rows=[]
        for (label,y,z,motion),x in itertools.product(targets,X):
            a0=np.asarray([x*sign,y,z*sign]);b0=np.asarray([x*sign,b[1],b[2]])
            body=old if motion=='42610' else f
            src=b if motion=='42610' else a
            fw={**V.moved(f,a0-a),'id':k+'packaging-fixed-'+f['part']}
            mw={**V.moved(body,b0-src),'id':k+'packaging-moving-'+body['part']}
            direct=checks(fw)
            allowed_move=k+'moving-crossshaft--40'
            motion_contacts=checks(mw)
            direct.extend(h for h in motion_contacts if h['b']!=allowed_move)
            if x==72 or not direct:
                p,L,g=V.path3(a0,b0,3.68,5.12 if motion=='42610' else 3.68)
                band=V.tube_hits([*keep,fw,mw],p,g)
                margin=round(L-math.pi*15,7)
            else:
                band=None;margin=None
            rows.append({'candidate':label,'X_abs_mm':x,'side':arm,'upper_yz_mm':a0[1:].round(7).tolist(),
             'lower_yz_mm':b0[1:].round(7).tolist(),'moving_part':body['part'],'tube_guarded_surface_contacts_or_null_if_early_rigid_failure':band,
             'allowed_existing_moving_cross_axle_same_bore':[h for h in motion_contacts if h['b']==allowed_move],
             'strict_rigid_unexpected':direct,'nominal_geometric_length_minus_47p124_free_mm':margin})
        out[arm]={'omitted_previous_far_band_module_ids':sorted(omit),'preserved_checked_stock_root_count':len(keep),'candidate_rows':rows}
    return {'platform_height_mm':raw['dy_mm'],'original_center_stand_mm':0,'layer_commits':0,'sides':out}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('inputs',nargs='+',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-near-cup-fit.json');a=p.parse_args()
    report={'status':'HOLD_PACKAGING_ONLY_NO_REAL_BRACKETS_OR_FORCE',
      'physical_acceptance':False,'nominal_free_length_mm':round(math.pi*15,7),'root_mount_constructed':False,
      'model_scope':'Native pair and exact ideal tube at discrete planes and four rest heights, original X Z tolerances not a coupled force test. Tube in old/far removed bracket is meaningless. A positive length difference is not real pretension.',
      'samples':[scan(json.loads(f.read_text())) for f in a.inputs]}
    t=a.output.with_suffix('.tmp');t.write_text(json.dumps(report,indent=2)+'\n');t.replace(a.output)
    for s0 in report['samples']:
        a0=s0['sides']['x-p']['candidate_rows'];print(s0['platform_height_mm'],
            [(p['candidate'],p['nominal_geometric_length_minus_47p124_free_mm'],
             (not p['strict_rigid_unexpected'] and p['tube_guarded_surface_contacts_or_null_if_early_rigid_failure']==[])) for p in a0 if p['X_abs_mm']==72])
