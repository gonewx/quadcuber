"""Continuous radial/axial separating screen for the new real stock 3L output."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('tp',P/'coordinator-twin-axial-port.py')
T=importlib.util.module_from_spec(sp)
sp.loader.exec_module(T)
H=T.H

def clip(poly,slot,sign):
    out=[]
    if len(poly)==0:return out
    p=poly[-1];a=sign*(p[0]-slot)
    for q in poly:
        b=sign*(q[0]-slot)
        if (a>0)!=(b>0):out.append(p+(q-p)*a/(a-b))
        if b<=0:out.append(q)
        p,a=q,b
    return out

def dist(poly):
    p=np.array(poly)[:,1:]
    q=np.roll(p,-1,axis=0)
    e=q-p
    cross=p[:,0]*q[:,1]-p[:,1]*q[:,0]
    if abs(np.sum(cross))>1e-15 and (np.all(cross>=-1e-14) or np.all(cross<=1e-14)):
        return 0.
    ell=np.einsum('ij,ij->i',e,e)
    t=np.clip(np.divide(-np.einsum('ij,ij->i',p,e),ell,out=np.zeros_like(ell),where=ell>0),0,1)
    return float(np.min(np.linalg.norm(p+e*t[:,None],axis=1)))

def radial_min(m,xlo,xhi):
    v=m.reshape(-1,3)
    lo,hi=v.min(0),v.max(0)
    if lo[0]>=xhi-1e-9 or hi[0]<=xlo+1e-9:
        return None
    r=float('inf')
    for t in m[(m[:,:,0].min(1)<xhi-1e-9)&(m[:,:,0].max(1)>xlo+1e-9)]:
        cut=clip(clip(t,xlo,-1),xhi,+1)
        if len(cut): r=min(r,dist(cut))
    return r if np.isfinite(r) else None

def main():
    a=T.rows(0.,0.,False,True)
    b=T.rows(16.,0.,True,True)
    a={x['id']:x for x in a}
    b={x['id']:x for x in b}
    checks=[]
    for key,n in a.items():
        if n['group']!='twin-moving-port': continue
        m=H.N.mesh(n)
        xlo,xhi=m[:,:,0].min(),m[:,:,0].max()
        roy=float(np.linalg.norm(m[:,:,1:],axis=2).max())
        for part,q in b.items():
            if q['group']=='twin-moving-port' or q['group'] in ('roll-input-manual','nose-slide-roll'):
                continue # same-axis co-rotating stock interface, checked separately
            if part not in a:
                scope='locked_at_s16_only'
                w=radial_min(H.N.mesh(q),xlo+16.,xhi+16.)
            else:
                r=a[part]
                offset=q['xyz_mm'][0]-r['xyz_mm'][0]
                assert np.allclose(q['rot'],r['rot']) and np.allclose(q['xyz_mm'][1:],r['xyz_mm'][1:])
                if abs(offset-16.)<1e-9:
                    scope='nonrotating_carriage_common_U_shift'
                    w=radial_min(H.N.mesh(r),xlo,xhi)
                elif abs(offset)<1e-9:
                    scope='fixed_world_U_hull_for_all_0_to_16'
                    w=radial_min(H.N.mesh(r),xlo,xhi+16.)
                else:
                    raise ValueError((part,offset))
            if w is not None:
                checks.append(dict(new=key,old=part,scope=scope,rotating_radius_mm=roy,
                                   stationary_min_radius_in_axial_interval_mm=w,certified_radial_gap_mm=w-roy))
    checks.sort(key=lambda x:x['certified_radial_gap_mm'])
    out={"status":"HOLD_LOAD_AND_POSITIVE_REAR_END_RETENTION",
         "source_geometry":H.source_geometry(),
         "method":"All-angle projected radial bounds over exact stock triangle intersections and each moving/fixed axial overlap interval. Single missed gap does not prove collision. Contact at a shared x face is excluded; same-axis co-rotating pairs are excluded and rely on separate nominal fitting audits. No final clamp or real load.",
         "comparisons_with_axial_overlap":checks,"minimum":checks[:3],
         "unresolved_due_cylinder_overapprox":len([c for c in checks if c['certified_radial_gap_mm']<=1e-9])}
    folder=H.output_dir()/'twin-axial-port-3L-experiment'
    folder.mkdir(exist_ok=True)
    (folder/'twin-port-continuous-cylinder.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({"number":len(checks),"minimum":checks[:5],"unresolved":out['unresolved_due_cylinder_overapprox']},indent=2))
if __name__=='__main__':main()
