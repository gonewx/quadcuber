"""S1 original-only compact nose stand. Actual inferred geometry, no robot release.

Keep the verified bare 16mm slide, fixed-X manual torque key, real keyed output
and lower dock. Change the neighboring-stator envelope at its front frame on
true LEGO X/W hole lines. An enlarged-orbit moving coupler is a separate item.
"""
from pathlib import Path
from collections import Counter
import argparse
import json
import hashlib
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
H=HERE.parent.parent
sys.path.insert(0,str(HERE.parent/'nose24'))
import nose24 as A
T,CORE,C=A.T,A.CORE,A.C
I=np.eye(3)
INPUT_X=A.INPUT_X
TOUCH_LIMIT=A.TOUCH_LIMIT
mesh=A.mesh
FROZEN_SOURCE='60a5e18512497c434304b305d6c34de3f851e2cf09fad5356a2f7db3f1abb57e'
C_OLD_SHA='288700c6926704cc0f65b16af53ccb760c376d30698f59b7bf58cbde9b05161e'

def one(stage=0.,phi=0.,docked=False,phase=A.DRIVE_PHASE_DEG):
    raw=[p.copy() for p in A.one(stage,phi,docked,phase)]
    out=[]
    for q0 in raw:
        q=q0.copy()
        q['xyz_mm']=np.array(q['xyz_mm'],float).tolist()
        n=q['id'];u,y,w=q['xyz_mm']
        sign=(-1. if w<0 else 1.)
        if n.startswith('fixed-guide-48.0-'):
            q['part']='32523.dat'; q['xyz_mm']=[48.,0.,24.*sign]
            q['note']='Compact 3L real holes on W=±16,24,32 along X; same front station.'
        elif n in ('fixed-top-tie-48.0','dock-lower-fixed-bridge-48'):
            q['part']='40490.dat'
            q['note']='Front cross tie now 9L with native final holes W±32.'
        elif n.startswith('common-centred-vertical-riser-48-'):
            q['xyz_mm']=[40.,0.,32.*sign]
            q['note']='Reverse the front upright to sit behind the U48 guide, so it is axially away from the other arms.'
        elif n.startswith('common-centred-riser-pin-48-'):
            if y==0.:
                continue  # actual structural through-axle occupies this same X-bore.
            q['xyz_mm']=[44.,y,32.*sign]
        elif n.startswith('8mm-stop-insert-anchor-') or n.startswith('8mm-stop-insert-second-anchor-'):
            if abs(w)==32.:
                continue  # 2L end is not occupied at W32.
            q['note']='Only snap in W24 round hole; the other X hole W16 is on the stationary straight guide.'
        elif n.startswith('8mm-stop-insert-'):
            q['part']='60483.dat'
            q['xyz_mm']=[40.,0.,16.*sign]
            rot=T.TO_W_HOLES_X if w>0 else np.diag([1.,-1.,-1.])@T.TO_W_HOLES_X
            q['rot']=rot.tolist()
            q['note']='Native 2L two holes; W16 cross end on guide; other round hole W24 is pinned to the narrow W24 front station.'
        elif n.startswith(('fixed-structural-tie-12L-','fixed-structural-tie-spacing-','fixed-tie-collar-')):
            if n.startswith('fixed-structural-tie-spacing-') and (abs(u-8.)<1.e-8 or abs(u-40.)<1.e-8):
                # Rear stop and reverse front upright now occupy these physical bores.
                continue
            q['xyz_mm']=[u,y,32.*sign]
            if n.startswith('fixed-structural-tie-12L-'):
                q['part']='3707.dat'
                q['note']='An actual OEM 8L tie reaches U−8…56 and does not protrude to former U72. Its original collars U−6 and U54 remain real.'
            else:
                q['note']='Tie moves from W48 to native W32. No duplicate spacer in either locked part.'
        elif n.startswith('16mm-rear-stop-anchor-'):
            if abs(w)==32.:continue  # W32 is positively pinned by the long structural axle already.
        elif n.startswith('dock-side-5L-riser-front-'):
            q['xyz_mm']=[56.,-24.,16.*sign]
            q['note']='Pack front dock riser inboard; the same upper and lower genuine W holes remain in use.'
        elif n.startswith('dock-side-through-pin-front-'):
            q['xyz_mm']=[u,y,20.*sign]
        out.append(q)
    return out

def bounds(p):
    q=A.mesh(p);return [q.min(axis=(0,1)),q.max(axis=(0,1))]
def subset_model(s,phi,lock):
    p=one(s,phi,lock)
    maps={x['id']:x for x in p}
    ref={x['id']:x for x in A.one(s,phi,lock)}
    active=('turning-stock-60483-manual-key','moving-8L-stop-spindle','front-output-key-bearing',
                'moving-round-through-hole-crossbar','LOAD-DUAL-MANUAL-DOCK-PIN-P','LOAD-DUAL-MANUAL-DOCK-PIN-N')
    for k in active:
        if k in ref:
            assert maps[k]==ref[k],k
    fs=maps['fixed-guide-48.0-1']
    fr=ref['fixed-guide-48.0-1']
    return dict(stator_scope='Bare OEM; no rotating bridge, motor, cage mounts, loaded pad or spring.',
        release=False,source_sha256=hashlib.sha256(Path(A.__file__).read_bytes()).hexdigest(),
        frozen_old_four_arm_witness_sha256=C_OLD_SHA,
        support_blocks=[dict(variant='original',W_min_max_mm=[p[2] for p in bounds(fr)]),dict(variant='S1',W_min_max_mm=[p[2] for p in bounds(fs)])],
        input_axis_kept_U_mm=INPUT_X,
        active_original_components_identical=[k for k in active if k in ref],
        U48_actual_guide_axis_YW_mm=[(0.,-16.),(0.,16.)],front_cradle_stop_face_U_mm=36.,manual_lock_at_s_mm=16.,
        note='Longitudinal W32 ties pass the reversed forward riser at U40 and front bearing at U48; replace duplicate original snaps. Exact no powered approval.',
        BOM=dict(sorted(Counter(q['part'] for q in p).items())))

def write(out):
    out.mkdir(parents=True,exist_ok=True)
    for s,phi,l in [(0.,0.,False),(8.,30.,False),(16.,0.,True),(16.,45.,True),(16.,90.,True)]:
        CORE.mpd(one(s,phi,l),out/f'S1-s{s:02.0f}-phi{phi:03.0f}.mpd')
    (out/'S1-model.json').write_text(json.dumps(subset_model(16.,0.,True),indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'models')
    a=p.parse_args();write(a.out)
