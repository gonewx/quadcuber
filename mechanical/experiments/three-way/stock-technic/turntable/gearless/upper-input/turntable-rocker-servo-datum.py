"""Gearless relay motor interface envelope, manufacturer extents only, no claim of housing fit."""
import importlib.util,json,math
from itertools import combinations,product
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('p',P/'turntable-rocker-servo-head-relay.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
r=h.r;X,Y,Z=r.X,r.Y,r.Z
def grow(q,side,orient):
    r.assembly() # initialise published integrated parts in the loader
    old,new,known,removed=h.geometry(q,48.,side,24.,'tube')
    base=old+new
    drive=next(a for a in base if a['id']=='input-relay-5713-spindle')
    c=np.asarray(drive['xyz_mm'])
    model_shoulder=c.copy()
    sig=1. if orient=='under' else -1.
    model_shoulder[1]=50. if orient=='under' else 128.
    motor_local=np.column_stack((sig*Z,X,sig*Y))
    socket_center=model_shoulder+motor_local@np.array([0.,0.,8.])
    # 59443 as mesh; original motor-shaft datum sleeved, not a known delivered motor.
    socket=dict(id='relay-direct-stock-joiner',part='59443.dat',xyz_mm=socket_center,rot=r.phase(q)@motor_local)
    if orient=='above':
        # Local shaft axis reverses but the actual native transverse bore remains coaxial with the head axle.
        drive['rot']=r.phase(q)@np.column_stack((Y,X,-Z))
    for pair in ((socket['id'],drive['id']),):
        known.add(frozenset(pair))
    # Conservative enclosing dry outline. Requires vendor measurements before any user install or hardware claim.
    lo=np.array([-24.,-8.,-28.8]);hi=np.array([16.,8.,0.])
    v=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
    v=v@motor_local.T+model_shoulder
    f=[[0,1,2],[1,3,2],[4,6,5],[5,6,7],[0,4,1],[1,4,5],[2,3,6],[3,7,6],[0,2,4],[2,6,4],[1,5,3],[3,5,7]]
    return base+[socket],known,v[f],removed,dict(candidate_input_pose=orient,servo_origin=tuple(model_shoulder.tolist()),eye_axes=motor_local.tolist(),male_stem_nominal_mm=5.6,body='manufacturer bounding proxy, not actual solid')
def audit(q,side,orient):
    rows,wh,box,removed,meta=grow(q,side,orient)
    t=[h.tup(a) for a in rows]
    new=[a for a in t if a[0] in ('input-relay-5713-spindle','relay-direct-stock-joiner')]
    other=[a for a in t if a[0] not in ('input-relay-5713-spindle','relay-direct-stock-joiner')]+[a for a in r.left_right(q,'v3') if a[0] not in removed]
    strict=[];outline=[]
    for x,y in list(product(new,other))+list(combinations(new,2)):
        if r.gap(x[2],y[2])>=-1e-7:continue
        v=r.crossing(x[2],y[2])
        if v is not None and frozenset((x[0],y[0])) not in wh:strict.append([x[0],y[0],v])
    for k,a,m in other:
        d=r.gap(box,m)
        if d>=-1e-7:continue
        v=r.crossing(box,m)
        outline.append(dict(part=k,overlap_AABB_mm=d,crossing_surface_proxy_mm=v))
    for n in t:
        if n[0]=='input-relay-5713-spindle':spindle=r.bounds(n[2])
        elif n[0]=='relay-direct-stock-joiner':socket=r.bounds(n[2])
    return {**meta,'q':q,'lateral_side':side,'new_true_nonmating':strict,'vendor_box_caution':outline,
            'socket_signed_y_overlap_mm':min(socket[1][1],spindle[1][1])-max(socket[0][1],spindle[0][1])}
if __name__=='__main__':
    rows=[]
    for way in ('under','above'):
        for side in (-1,1):
            for q in (0,6,12):
                d=audit(q,side,way);rows.append(d)
                print(way,side,q,len(d['new_true_nonmating']),len(d['vendor_box_caution']),d['socket_signed_y_overlap_mm'],d['new_true_nonmating'][:3],flush=True)
    (P/'turntable-rocker-servo-manufacturer-envelope.json').write_text(json.dumps({'scope':'Vendor dimensions nominal, not exact. Genuine axle/coupler CAD geometry separately reported. No installed mounting, electrical, torque or keeper approval.','source':'JiBei DP3009-01 JM9G p5 https://nettigo.eu/attachments/589','rows':rows},indent=2)+'\n')
