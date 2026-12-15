#!/usr/bin/env python3
"""Exact hard-mesh hit at angular samples, locally around native shoe hinge."""
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('heel',H/'five-x-heel-audit.py')
a=importlib.util.module_from_spec(S);S.loader.exec_module(a)
def movable_face(o):
    """Exclude intended stock fit fasteners from body-only hard stops."""
    return o['part'] in {'6536.dat','32316.dat'}

def against(o,p):
    if p['id'].endswith('-shallow-stop-step'):return True
    return not (o.get('turnBy')==p.get('turnBy') or p['part'] in {'2780.dat','6558.dat','3705.dat','3706.dat','3707.dat','3708.dat','32073.dat','87083.dat','18654.dat','32123a.dat','15100.dat'})

def run(D,limit=15):
    P=D['parts']
    for o in P:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3)
        o['bbox']=a.g.native.bb(o['mesh'])
    dataset={}
    for key in sorted({o['turnBy'] for o in P if o.get('turnBy')}):
        movers=[o for o in P if o.get('turnBy')==key and movable_face(o)]
        dynamic=[o for o in P if o.get('turnBy')==key]
        static=[o for o in P if o.get('turnBy')!=key]
        def hits(angle):
            out=[]
            for o in movers:
                t=a.moved(o,angle)
                for p in static:
                    if against(o,p) and (w:=a.g.collides(t,p)):out.append(w)
            return out
        stop={}
        for sign in [-1,1]:
            last=0
            for angle in np.arange(0,limit+.0001,.1)*sign:
                if found:=hits(angle):
                    stop[str(sign)]={'last_clear_angle_deg':round(last,5),'observed_first_angle_deg':round(float(angle),5),'rigid_hits':found};break
                last=float(angle)
            else:
                stop[str(sign)]={'last_clear_angle_deg':round(last,5),'observed_first_angle_deg':None}
        # Whole added movable mesh at fixed locked X facing exact union of target boxes.
        def strict_w(o,lo,hi):
            m=o['mesh'];L=lo+1e-5;U=hi-1e-5
            for tri in m[np.all((m.max(1)>L)&(m.min(1)<U),axis=1)]:
                poly=list(tri)
                for j in range(3):
                    poly=a.g.clipped(poly,j,L[j],+1);poly=a.g.clipped(poly,j,U[j],-1)
                if len(poly)>=3 and np.all((w:=np.mean(poly,axis=0))>L) and np.all(w<U):
                    return w.round(7).tolist()
            return None
        def parked(angle):
            lo=np.array([-28.5,-28,-28.5]);hi=np.array([28.5,28.25,28.5])
            found=[]
            for p in dynamic:
                o=a.moved(p,angle)
                if (w:=strict_w(o,lo,hi)) is not None:found.append({'id':p['id'],'part':p['part'],'witness_mm':w})
            return found
        dataset[key]={'native_mover_body_stop_samples':stop,'parked_negative_2deg_box_intrusions':parked(-2),
                      'raised_pos_3p8deg_box_intrusions':parked(3.8)}
    return {'status':'CAD_HOLD','continuous_stop_or_load_proven':False,'stand_motion_mm':0,'layer_commits':0,
            'scope':'two independent native hard body directions per shoe; coil/belt/pin/force/fatigue not certified', 'heels':dataset}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-heel-stops.json');p.add_argument('--limit',type=float,default=15);v=p.parse_args()
    out=run(json.loads(v.input.read_text()),v.limit);t=v.output.with_suffix('.tmp');t.write_text(json.dumps(out,indent=2)+'\n');t.replace(v.output)
