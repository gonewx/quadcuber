#!/usr/bin/env python3
"""Flat plane/near-plane projection of actual shoe surfaces; not friction/force."""
import argparse,importlib.util,itertools,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('heel',H/'five-x-heel-audit.py')
a=importlib.util.module_from_spec(S);S.loader.exec_module(a)
def contact(D):
    p=[x for x in D['parts'] if x['id'].endswith('native-5l-shoe')]
    caps=[x for x in D['parts'] if x['id'].startswith('center-cap-')]
    for q in p+caps:
        q['mesh']=np.array(q.pop('positions')).reshape(-1,3,3)
    rows=[]
    for y in [0,.25]:
        floor=-28+y
        for x,z in itertools.product([-.5,0,.5],repeat=2):
            out=[]
            for o in p:
                angle=a.choose_angle(o,y); Q=a.moved(o,angle)
                box=np.array([x,y,z]);seat=a.g.signed_seat(Q,box,56)
                high=float(Q['mesh'][:,:,1].max())
                assert abs(high-floor)<1e-6
                near=[]
                for h in (.01,.05,.10):
                    area=0
                    # Only upwards-facing triangles; top-caps normal in source may
                    # be BFC-mirrored, so disallow underside facets by height
                    # and report only a mathematical top skin projection.
                    for tri in Q['mesh'][Q['mesh'][:,:,1].max(1)>=floor-h]:
                        q=list(tri)
                        q=a.g.clipped(q,1,floor-h,+1)
                        q=a.g.clipped(q,1,floor+1e-8,-1)
                        for j in (0,2):
                            q=a.g.clipped(q,j,box[j]-28,+1)
                            q=a.g.clipped(q,j,box[j]+28,-1)
                        if len(q)>2:area+=a.g.area_xz(q)
                    near.append({'band_below_floor_mm':h,'summed_surface_projection_mm2':round(area,6)})
                out.append(dict(angle_deg=round(angle,7),geometry_only=seat,skin_band=near))
            rows.append({'center_mm':[x,y,z],'shoe_geometry':out,'central_cap_gaps_mm':{
                q['id']:round(floor-float(q['mesh'][:,:,1].max()),7) for q in caps}})
    return {'status':'GEOMETRIC_CONTACT_ONLY_HOLD','rows':rows,
            'area_comment':'flat CAD face overlap, not effective friction area; each band is a sum of skin projection, not a certified union or contact area',
            'force_n':None,'torque_N_mm':None,'allow_existing_center_column_lowering':False,'commits':0}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-heel-centre-spine-contact.json');A=p.parse_args()
    o=contact(json.loads(A.input.read_text()));t=A.output.with_suffix('.tmp');t.write_text(json.dumps(o,indent=2)+'\n');t.replace(A.output)
