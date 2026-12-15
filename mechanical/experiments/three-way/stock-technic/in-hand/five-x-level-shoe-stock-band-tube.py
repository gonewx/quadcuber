#!/usr/bin/env python3
"""Reproducible ideal belt path on the SAME rotating shell, no force model."""
import argparse,importlib.util,json,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('tube',H/'five-x-heel-belt-tube.py')
B=importlib.util.module_from_spec(S);S.loader.exec_module(B)
def run(data):
    D=data['parts']
    for o in D:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=B.a.g.native.bb(o['mesh'])
    y=data['dy_mm'];out={}
    rr=B.R
    for side in ('x-p','x-n'):
        stem=side+'-level-'
        fixed=next(p for p in D if p['id']==stem+'fixed-stock-groove-wheel')
        moving=next(p for p in D if p['id']==stem+'moving-stock-groove-wheel')
        A=np.asarray(fixed['center']);P=np.asarray(moving['center'])
        assert abs(float(A[0]-P[0]))<1e-8
        clip,L,eps=B.route(A,P,3.4)
        # dL/dY integrates the stock parallelogram's signed side drift.
        def p_at(Y):
            z=16*(1-math.sqrt(1-(Y/16)**2))
            return np.asarray([P[0],P[1]-y+Y,z*(1 if side=='x-p' else -1)])
        Lminus=B.route(A,p_at(y-.005),3.4)[1]
        Lplus=B.route(A,p_at(y+.005),3.4)[1]
        envelope=np.asarray([clip.min(0)-rr-eps,clip.max(0)+rr+eps])
        hits=[]
        for o in D:
            if o['id'] in (fixed['id'],moving['id']):continue
            if B.a.g.native.pairgap(o['bbox'],envelope)>0:continue
            mesh=o['mesh'];keep=np.all((mesh.max(1)>envelope[0])&(mesh.min(1)<envelope[1]),axis=1)
            chunk=mesh[keep]
            if not len(chunk):continue
            tests=[]
            for k in range(0,len(clip),96):
                d,i,j=B.distance(clip[k:k+96],chunk);tests.append((d,i+k,j))
            d,i,j=min(tests)
            if d-rr>eps:continue
            hits.append({'native_id':o['id'],'part':o['part'],'strict':d<rr-1e-7,'sample_radial_gap_mm':round(d-rr,7),
             'arc_interval_guard_mm':round(d-rr-eps,7),'centreline_witness_mm':clip[i].round(7).tolist(),
             'triangle_mm':chunk[j].round(7).tolist()})
        out[side]={'fixed_bore_mm':A.round(7).tolist(),'moving_bore_mm':P.round(7).tolist(),
         'model_length_mm':round(L,7),'minus_free_85543_mm':round(L-math.pi*15,7),
         'ideal_virtual_upward_force_per_1N_uniform_belt_tension_N':round((Lminus-Lplus)/.01,7),
         'sample_guard_mm':round(eps,7),'guarded_native_surface_candidates':hits}
    return {'dy_mm':y,'z_drift_mm':data['dz_mm'],'same_shell_two_pulley_samples':out,
            'stand_mm':0,'layer_commits':0}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('files',type=Path,nargs='+');p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-stock-band-tube.json')
    A=p.parse_args();report={'status':'GEOMETRIC_HOLD_NO_FORCE_MODEL','belt':'85543 nominal centre diameter 15 mm, circular section 1.6 mm',
      'pulley_centreline_radii_mm':[3.4,4.6],'not_real_belt_deformation':True,
      'samples':[run(json.loads(f.read_text())) for f in A.files]}
    t=A.output.with_suffix('.tmp');t.write_text(json.dumps(report,indent=2)+'\n');t.replace(A.output)
    for x in report['samples']:
        print(x['dy_mm'],[(m,v['minus_free_85543_mm'],len(v['guarded_native_surface_candidates'])) for m,v in x['same_shell_two_pulley_samples'].items()])
