"""Stock detailed preload design surface intersections. Physical commissioning HOLD."""
import json,sys,numpy as np
from itertools import combinations
import fixture as F
A,H=F.A,F.H
from sweep_assembly import mesh_cross
GROUP={'slider','spring-slider','spring-fixed','rubber'}
def mounted(a,b):
    k=(a,b)
    t=('L' if a.startswith('L ') else 'R' if a.startswith('R ') else '')
    ta=set()
    if any('spring-spring' in p for p in k):pass
    for side in ('L','R'):
        if set(k)=={side+' spring-cylinder-9L',side+' spring-piston-9L'}:return 'official telescoping hard subparts'
        for stem,pieces in [
          ('keyed-45590-through-axle',('original-dry-shoe','pad-fork-double-cheek-','key-45590-through-axle-collar-')),
          ('slider-tail-piston-axle',('spring-piston-9L','pad-fork-double-cheek-','slide-crossblock-','slider-tail-piston-axle-collar-')),
          ('stationary-spring-eye-axle',('spring-cylinder-9L','spring-fixed-eye-flank-','stationary-spring-eye-collar-')),
          ('slide-crossblock-mount-pin-',('slide-crossblock-','slide-main-guide-block-')),
          ('fixed-linear-rail-',('slide-main-guide-block-',))]:
            if any(q.startswith(side+' '+stem) for q in k) and any(q.startswith(tuple(side+' '+name for name in pieces)) for q in k):return 'intended native pin/key/round sliding fit'
    return None
def cube_scan(mesh,box):
    lo,hi=box
    first=mesh[(mesh.max(1)>=lo).all(1)&(mesh.min(1)<=hi).all(1)]
    for tri in first:
        p=list(tri)
        for a in range(3):
            p=F.poly_clip(p,a,lo[a],-1.)
            p=F.poly_clip(p,a,hi[a],1.)
            if not len(p):break
        if len(p) and any(np.all((np.array(v)>lo+1.e-6)&(np.array(v)<hi-1.e-6)) for v in p):return p[0].round(6).tolist()
    return None
def audit(name,delta,limit=None):
    pp=F.build(delta,limit); d={p['id']:p for p in pp}; ts={k:A.world(p) for k,p in d.items()}
    b={k:(t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)) for k,t in ts.items()}
    hits=[]; fits=[]; cb=[]
    for a,c in combinations(ts,2):
        if not any(d[k]['group'] in GROUP for k in (a,c)):continue
        if np.any(np.maximum(b[a][0]-b[c][1],b[c][0]-b[a][1])>=-1.e-5):continue
        res=mesh_cross(ts[a],ts[c])
        if res is not None:
            fit=mounted(a,c)
            (fits if fit else hits).append(dict(pair=[a,c],parts=[d[a]['part'],d[c]['part']],witness_mm=res[0].round(6).tolist(),fit=fit))
    if limit is None:
        box=np.array([[delta-28.,-28.,-28.],[delta+28.,28.,28.]])
        for id,p in d.items():
            if p['group']=='rubber':continue
            cross=cube_scan(ts[id],box)
            if cross is not None:cb.append(dict(id=id,xyz=cross))
    return {'name':name,'delta_mm':delta,'planned_force_transfer_hard_collisions':hits,'intended_contact_cad_crossings':fits,
            'strict_hard_intrusion_into_axis_aligned_cube':cb}
if __name__=='__main__':
    rr=[]
    for name,d,l in [('offset_minus1',-1,None),('offset_minus0p5',-.5,None),('offset_0',0,None),('offset_plus0p5',.5,None),('offset_plus1',1,None),
                     ('hard_close_no_cube',0.,{-1:60.,1:60.}),('hard_open_no_cube',0.,{-1:68.,1:68.})]:
        e=audit(name,d,l);rr.append(e);print(name,[(r['pair'],r['witness_mm']) for r in e['planned_force_transfer_hard_collisions']],e['strict_hard_intrusion_into_axis_aligned_cube'],flush=True)
    (H/'preload-rigid-witnesses.json').write_text(json.dumps({'status':'HOLD','scope':__doc__,
        'limitations':['No aged or deformed rubber or spring-coil geometry.','Only moving fork/cylinder pair checks; disjoint stator tie CAD reviewed separately.','Mesh surface crossing can miss containment/coplanarity; positive results not an actual assembly release.'],'results':rr},indent=2)+'\n')
