"""Native OEM dual-end gate tolerance, positive engagement length, and original-hole bracket trial."""
from pathlib import Path
import json,sys,math,copy
import numpy as np
import itertools
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'phase-port'))
import outboard as O
A=O.A;L=O.L;Q=O.Q
from sweep_assembly import mesh_cross
original=H.parent/'and-latch'/'and_latch.py'
# Load the frozen original source read-only; the prior git export omitted the duplicate asset path.
ns={'__file__':str(original),'__name__':'isolated_prior_coupon'}
src=(H.parent/'phase-link'/'ldraw'/'32184.zip')
exec(original.read_text().replace("H.parent/'pocket_ldraw'/'32184.zip'",repr(str(src))).replace("with ZipFile(src)","with ZipFile(Path(src))"),ns)
old=ns['fixture'];defs={p['id']:p for p in old(24,0,0)}
R=A.R;X,Y,W=np.eye(3);I=np.eye(3)
KEY='transverse-32mm-keyed-bolt'
FIXED='fixed-front-only-cross-socket'
JAW='jaw-open-only-cross-socket'
B0={k:A.world(p) for k,p in defs.items() if k in (KEY,FIXED,JAW)}
def pure(k,b,dx=0.,dy=0.,phase=0.,d=0.,relief=0.):
    p=copy.deepcopy(defs[KEY]);m=A.M.rot_z(phase)@np.asarray(p['rot'])
    p['rot']=m.tolist()
    key=A.world(p)
    if relief:
        # Explicit CAD diagnostic only: uniformly scale transverse X,Y, not an OEM mod or tolerance.
        center=np.asarray(p["xyz_mm"])
        key=(key-center)*[1-relief/2.4,1-relief/2.4,1]+center
    key += [dx,dy,b]
    target=B0[k]+[d,0,0]
    h=mesh_cross(key,target)
    return None if h is None else h[0].round(8).tolist()
def tests():
    assert pure(FIXED,0.) is None and pure(JAW,0.) is None
    for e in (.10310633179079431,-.10310633179079431):
        assert pure(FIXED,0.,dx=e)
        assert pure(JAW,0.,d=e)
    assert pure(FIXED,-8.,dx=-.10310633179079431) is None
    assert pure(JAW,+8.,d=.10310633179079431) is None
def edge_window(k,delta,dy,phase,relief=0.):
    first=-4 if k==FIXED else 4
    sign=1 if k==FIXED else -1
    def chk(s):
        return (pure(k, first+sign*s,dx=delta,dy=dy,phase=phase,relief=relief) if k==FIXED
                else pure(k, first+sign*s,dy=dy,phase=phase,d=delta,relief=relief))
    table=[{'requested_seating_from_nominal_inner_face_mm':q,'point_mm':chk(q)}
           for q in (0.,.01,.05,.1,.2,.4,.8,1.2,2.,3.,4.,6.,8.)]
    idx=next((i for i,q in enumerate(table) if q['point_mm'] is not None),None)
    bracket=None
    if idx not in (None,0):
        lo=table[idx-1]['requested_seating_from_nominal_inner_face_mm'];hi=table[idx]['requested_seating_from_nominal_inner_face_mm']
        for _ in range(14):
            u=(lo+hi)*.5
            if chk(u) is None:lo=u
            else:hi=u
        bracket=[lo,hi]
    return dict(target=k,signed_X_mm=delta,signed_Y_mm=dy,phase_deg=phase,artificial_radial_relief_mm=relief,
      seating_probes=table,local_first_contact_bracket_mm=bracket,cut_at_nominal_double_transfer=chk(4.))
def bracket_trial(dz=0):
    # Extend existing pair of X-directed holes on left front #32523 stop,
    # W=-24 (occupied 2780, replaced) + W=-16 (spare) to the X56 third support.
    rows=L.old(O.FRONT,24)
    prev=next(p for p in rows if p['id']=='8mm-stop-insert-second-anchor--1');rows.remove(prev)
    for w in (-24.,-16.):
        # 6558 native X span -8,+16; place shorter end to approach side.
        rows.append(L.put(6558,'bridge-stock-long-pin-W'+str(int(w)),(44.,0.,w),I,color=0))
    rows.append(L.put(32523,'bridge-3L-paired-base',(56.,0.,-24.+dz),R(-Y,X,W)))
    q=L.scan(rows,lambda a,b:a.startswith('bridge-') or b.startswith('bridge-'))
    # Paired bore contacts are only allowed by explicit coincident hole centers.
    def approved(r):
        a,b=r['pair']
        if 'bridge-3L-paired-base' in (a,b):
            return any(z in (a,b) for z in ('bridge-stock-long-pin-W-24','bridge-stock-long-pin-W-16')) and dz==0
        for w in (-24,-16):
            if 'bridge-stock-long-pin-W'+str(w) in (a,b):
                return any(z in (a,b) for z in ('8mm-stop-insert--1','fixed-guide-48.0--1'))
        return False
    return rows,[r for r in q if not approved(r)]
def paired_stock_base(a):
    rows=[p for p in L.old(math.degrees(L.angle(a,24)),24) if p['id'] not in
        ('8mm-stop-insert-anchor--1','8mm-stop-insert-second-anchor--1')]
    for w in (-32.,-24.):
        rows.append(L.put(6558,'reuse-occupied-pin-'+str(int(w)),(48.,0.,w),I,color=0))
    rows.append(L.put(43857,'reuse-43857-outer-pair',(56.,0.,-28.),R(-Y,X,W)))
    hits=L.scan(rows,lambda a,b:a.startswith('reuse-') or b.startswith('reuse-'))
    mates=('reuse-43857-outer-pair','fixed-guide-48.0--1','8mm-stop-insert--1')
    ok=[r for r in hits if any(n in r['pair'] for n in mates) and any(k.startswith('reuse-occupied-pin-') for k in r['pair'])]
    return rows,dict(a=a,designed_joints=ok,nonmating=[r for r in hits if r not in ok])
def main():
    tests()
    report=[]
    for k in (FIXED,JAW):
        for d in (0.,.01,.025,.05,.075,.10310633179079431,.125,.15,.2,.25,.5,-.01,-.05,-.10310633179079431,-.2,-.5):
            report.append(edge_window(k,d,0.,0.))
        for d,y,phase in ((.10310633179079431,0.,.5),(.10310633179079431,0.,-.5),
             (0.,.05,0.),(0.,-.05,0.),(0.,0.,.5),(0.,0.,-.5)):
            report.append(edge_window(k,d,y,phase))
        for relief in (.025,.05,.075,.10,.125,.15,.20):
            report.append(edge_window(k,.10310633179079431,0.,0.,relief))
    mount=[]
    for dz in (0.,8.,-8.):
        rows,hits=bracket_trial(dz)
        mount.append(dict(outer_bracket_W_shift_mm=dz,unexpected=hits))
        if dz==0:Q.C.mpd(rows,H/'front-paired-hole-bridge-HOLD.mpd')
    base=[paired_stock_base(a)[1] for a in (8.,12.,16.,20.,24.,28.,31.8968936682092,32.)]
    Q.C.mpd(paired_stock_base(32.)[0],H/'front-existing-two-hole-base-HOLD.mpd')
    for label,c,j,b in [('hard-front',24.,0.,0.),('early-0p103',24-.10310633179079431,0.,0.),('reverse-J0p05',24.,.05,0.)]:
        Q.C.mpd(old(c,j,b),H/f'original-cross-bore-{label}.mpd')
    x={'status':'HOLD. Independent positive static gate only, no same-axle loaded release/two-way fit.',
       'meaning_positive_contact':'Rigid material crossings at given state, not physical tolerance or force.',
       'window':report, 'bridge_mount':mount,'paired_existing_holes_mount_samples':base,
       'signed_fixed_gate_tolerance_necessary':dict(early_rejection_required_mm=.10310633179079431,
         total_signed_effective_E_must_be_below_mm=.10310633179079431/2,
         note='For symmetric profile with free halfwidth c, allowing seated worst E requires c>=E; early rejection at delta requires c<delta-E. Unknown physical E; not an OEM tolerance.') }
    (H/'front-lock-audit.json').write_text(json.dumps(x,indent=2)+'\n')
    print(mount,flush=True)
if __name__=='__main__':main()
