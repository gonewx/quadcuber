"""A genuine two-axial-pin output bridge, replacing the single W circular eye."""
from __future__ import annotations
from functools import lru_cache
from itertools import combinations,product
import json
from pathlib import Path
import numpy as np
import coordinator_native_housing as H

P=Path(__file__).resolve().parent
N=H.N
AX=np.array([1.,0.,0.])
YY=np.array([0.,1.,0.])
ZZ=np.array([0.,0.,1.])

def rows(s,phi,docked,collars=True):
    a=16.+s
    r=N.rX(phi)
    data=[p for p in N.one(s,phi,docked) if p['id']!='front-output-key-bearing']
    def part(id,n,p,rot,co):
        data.append(dict(id=id,part=n,xyz_mm=(r@np.array(p,dtype=float)).tolist(),
                         rot=(r@np.array(rot,dtype=float)).tolist(),color=co,group='twin-moving-port',
                         note='New native stock bridge, geometric fit only, manual assembly.',step=13))
    for side in (1.,-1.):
        sign='P' if side>0 else 'N'
        d=side*YY
        u=a+(10. if side>0 else 14.)
        shell=np.column_stack((np.cross(AX,d),AX,d))
        part('twin-root-41677-'+sign,'41677.dat',[u,0.,0.],shell,4)
        part('twin-rail-'+sign,'4519.dat',[a+20.,8.*side,0.],np.eye(3),0)
        spacer = ('3713.dat',a+16.) if side>0 else ('32123a.dat',a+18.)
        part('twin-rigid-spacer-'+sign,spacer[0],[spacer[1],8.*side,0.],N.GEAR_X,71)
        if collars:
            for i in (30.,):
                part(f'twin-collar-{sign}-{i:g}','32123a.dat',[a+i,8.*side,0.],N.GEAR_X,71)
    part('twin-output-32523','32523.dat',[a+24.,0.,0.],N.T.UP_HOLES_X,14)
    return data

def expected(a,b):
    a,b=a['id'],b['id']
    for t,v in ((a,b),(b,a)):
        if t.startswith('twin-root-41677-') and v in ('moving-8L-stop-spindle','front-real-compression-spacer'):
            return True
        if t.startswith('twin-rail-'):
            side=t[-1]
            if v.startswith('twin-collar-'+side+'-') or v in ('twin-root-41677-'+side,'twin-output-32523','twin-rigid-spacer-'+side):
                return True
    return False

def marker(q):
    return q['id'],q['part'],tuple(q['xyz_mm']),tuple(np.array(q['rot']).ravel())

@lru_cache(None)
def boxed(pid,part,x,r):
    m=N.C.mesh(part)*.4@np.array(r).reshape(3,3).T + np.array(x)
    return m,m.min((0,1)),m.max((0,1))


@lru_cache(None)
def witness(a,b):
    x,xl,xh=boxed(*a)
    y,yl,yh=boxed(*b)
    if np.any(xh<yl-1e-9) or np.any(yh<xl-1e-9): return None
    h=H.TREE.mesh_cross(x,y)
    return None if h is None else (h[0].tolist(),[h[1],h[2]])


def audit(s,phi,dock,collars):
    objects=rows(s,phi,dock,collars)
    ok,bad=[],[]
    for a,b in combinations(objects,2):
        if not any(p['group']=='twin-moving-port' for p in (a,b)): continue
        w=witness(marker(a),marker(b))
        if w:
            r={"ids":[a['id'],b['id']],"ldraw":[a['part'],b['part']],
                          "native_point_mm":w[0],"triangles":w[1]}
            (ok if expected(a,b) else bad).append(r)
    return dict(s_mm=s,local_phi_deg=phi,manual_dock_pins=dock,front_end_collar_pair=collars,
                expected_nominal_joint_hits=ok,unmodelled_or_strict_interferences=bad)


def main():
    out=H.output_dir()/'twin-axial-port-3L-experiment'
    out.mkdir(exist_ok=True)
    reports=[]
    for collars in (True,False):
        for s,phi in product((0.,8.,16.),(-135.,-90.,-45.,0.,15.,45.,90.,135.,180.)):
            case=audit(s,phi,s==16.,collars)
            reports.append(case)
            hit=case['unmodelled_or_strict_interferences']
            print(collars,s,phi,len(hit),hit[0] if hit else 'clear of unmodelled pairs',flush=True)
        for label,t,phase in (('early-shift',8.,0.),('seated',16.,0.),('seated15',16.,15.)):
            H.mpd(rows(t,phase,t==16.,collars),out/f'twin-axial-{label}-{int(collars)}.mpd')
    doc={"status":"HOLD_ACTUAL_TORQUE_AND_END_CAPTIVITY_UNKNOWN",
         "source_geometry":H.source_geometry(),
         "scope":"Two keyed parallel axial pins and a separated output crossbeam, before connecting any clamping arm. Source stage unchanged except replacing the central bare 6536. All motions are virtual.",
         "true_geometry":"Two OEM half-width 41677 share the 8mm U stack between the original spacer and molded 55013 shoulder, centred opposite about Y. Two real 3L 4519 connect to original thick 32523 at U56 when s16, with 8/4mm original spacer stacks and optional front collars. No independent rear axial lock: sleeves/key friction are not an approved pullout stop. Keep unloaded.",
         "reports":reports}
    (out/'twin-axial-port-results.json').write_text(json.dumps(doc,indent=2)+'\n')

if __name__=='__main__': main()
