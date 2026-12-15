"""Cut-down OEM axial geometry coupon. Hand stroke only; no rack or gripping."""
from itertools import combinations
from pathlib import Path
import json,sys,numpy as np
import axial as A
H=A.H
sys.path.insert(0,str(H.parent/'checks'))
from sweep_assembly import mesh_cross
GROUPS={'slide','slide-rotate'}
def core(s,limit):
    assert limit in (20,24,32) and 0<=s<=limit
    # Deliberately discard all failed rack/14720 integration data and axially floating motor gear.
    pp=[p for p in A.step(s) if p['step']<=3 and p['group']!='interface-fixed']
    carriage=next(p for p in pp if p['id']=='moving-nose-yoke')
    carriage.update(part='32316.dat',id='moving-round-through-hole-crossbar')
    def part(pid,id,u,w,r,group='fixed',color=71):
        pp.append(dict(part=str(pid)+'.dat',id=id,xyz_mm=[u,0.,w],rot=r.tolist(),group=group,step=4,color=color))
    if limit in (20,24):
        for sgn in (-1,1):
            part(32523,f'8mm-stop-insert-{sgn}',40.,24.*sgn,A.TO_W_HOLES_X,color=4)
            part(2780,f'8mm-stop-insert-anchor-{sgn}',44.,32.*sgn,A.I,color=0)
            if limit==24:
                part(2780,f'8mm-stop-insert-second-anchor-{sgn}',44.,24.*sgn,A.I,color=0)
            else:
                part(32449,f'4mm-non-all-round-thin-insert-{sgn}',34.,20.*sgn,A.TO_W_HOLES_X,color=4)
                # 3/4 pin centred on the 4+8mm stack; inspect physical lip engagement by hand.
                part(32002,f'4mm-stop-insert-snap-{sgn}',36.,24.*sgn,np.diag([-1.,1.,-1.]),color=0)
    return pp
def mpd(pp,path):
    seen=set()
    lines=['0 FILE axial-core.ldr','0 OEM HAND-PUSH LINEAR COUPON. HOLD. NO CUBE OR MOTOR.']
    n=1
    for p in sorted(pp,key=lambda x:x['step']):
        if n!=p['step']:lines.append('0 STEP');n=p['step']
        lines+=['0 '+p['id'],'1 '+str(p['color'])+' '+' '.join(f'{x:.8g}' for x in np.r_[np.array(p['xyz_mm'])/.4,np.array(p['rot']).ravel()])+' '+p['part']]
        A.descendants(p['part'],seen)
    for k in sorted(seen):lines += ['0 FILE '+k.removeprefix('p/').removeprefix('parts/'),*A.C.files[k]]
    path.write_text('\n'.join(lines)+'\n')
def screen(pp):
    inside=[]; allparts={p['id']:p for p in pp}; bb={}; mesh={}
    for p in pp:
        k=p['id']; mesh[k]=A.world(p); f=mesh[k].reshape(-1,3);bb[k]=[f.min(0),f.max(0)]
    for k,m in combinations(allparts,2):
        if not any(allparts[t]['group'] in GROUPS for t in (k,m)):continue
        a,b=bb[k];c,d=bb[m]
        if np.any(np.maximum(a-d,c-b)>-.0001):continue
        r=mesh_cross(mesh[k],mesh[m])
        if r is not None:inside.append(dict(a=k,b=m,point_mm=r[0].tolist()))
    return inside
def run():
    out={}
    for limit in (20,24,32):
        out[str(limit)]={}
        for s in [0.,limit/2.,float(limit)]:
            k=f'{s:g}'; pp=core(s,limit)
            y=next(x for x in pp if x['id']=='moving-round-through-hole-crossbar')
            bounds=A.mesh_bounds(y)[:,0]
            out[str(limit)][k]={'yoke_u_bounds_mm':bounds.tolist(),'strict_crossings':screen(pp)}
            print('limit',limit,'stroke',s,'strict',out[str(limit)][k]['strict_crossings'],flush=True)
            if s in (0,limit):mpd(pp,H/f'axial-core-{limit}limit-{int(s):02d}mm.mpd')
        assert out[str(limit)][str(limit)]['yoke_u_bounds_mm'][1]-out[str(limit)]['0']['yoke_u_bounds_mm'][1]==limit
    (H/'axial-core-results.json').write_text(json.dumps({'scope':__doc__,
        'notes':['Only moving assembly versus fixed and internal edges checked.',
                 'Nominal revolute and press-fit CAD crossings are logged; physical fit is not approved.',
                 'Catch/closing force, aged original parts, shaft retention, nose output and CAD mismatch must be physically checked.'],
        'results':out},indent=2)+'\n')
if __name__=='__main__':run()
