"""Original stock two-shoulder selector: gate coupon only, not an actuator or custody witness."""
from pathlib import Path
import json,sys,math,itertools
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'phase-lock'))
import front_lock as F
from sweep_assembly import mesh_cross
L=F.L;A=F.A;Q=F.Q;R=F.R
X,Y,W=np.eye(3)
P=R(X,W,-Y) # local hole Y is W, long beam Z is -Y
C=R(-Y,W,-X)
YA=R(W,X,Y)
PRE=-5.5;POST=5.5;ADV=POST-PRE
def rows(x=0.,y=0.,floating=True,b=PRE,front=False,jaw=False):
    r=[]
    for s in (-1,1):
        r.append(L.put(32524,f'cage-side-x{s}',(s*8,0,0),P,color=71))
        r.append(L.put(43857,f'cage-end-y{s}',(0,s*28,0),P,color=71))
    for y0 in (-24,-16,16,24):
        for s in (-1,1):
            r.append(L.put(32523,f'cage-W-bracket-y{y0}-s{s}',(0,y0,s*8),C,color=71))
        for x0 in (-8.,8.,*((0.,) if abs(y0)==24 else ())):
            r.append(L.put(6558,f'cage-pin-x{x0:g}-y{y0}',(x0,y0,0),YA,color=0))
    r.append(L.put(32316,'float-OEM-5L',(x if floating else 0.,y if floating else 0.,0),P,color=14))
    r.append(L.put(3705,'selector-original-3705',(x,y,b),YA,color=0))
    # Guard webs of 43857 at y=0. The two round holes are at y=±4.
    # Explicit pose assumption: x=8 means that an independent physical datum opened this guard.
    # The fixed frame / actuation of the two guards has NOT been implemented.
    r.append(L.put(43857,'C-hard-shoulder-staged',(8 if front else 0,0,16),P,color=4))
    r.append(L.put(43857,'J-hard-shoulder-staged',(8 if jaw else 0,0,24),P,color=4))
    return r
def check(x,y,following,s,front,jaw):
    r=rows(x,y,following,s,front,jaw)
    p={v['id']:v for v in r}
    t={k:A.world(p[k]) for k in p if k.startswith(('float-','selector','cage-','C-hard','J-hard'))}
    bounds={k:(v.reshape(-1,3).min(0),v.reshape(-1,3).max(0)) for k,v in t.items()}
    # Check real floating guide body against full cage; static cage snap fits separately.
    result=[]
    floatid='float-OEM-5L';key='selector-original-3705'
    for a,z in [(floatid,k) for k in t if k.startswith('cage-')]+[(key,k) for k in t if k!=key]:
        low,high=bounds[a]; low2,high2=bounds[z]
        if np.any(np.maximum(low-high2,low2-high)>=-1e-7):continue
        q=mesh_cross(t[a],t[z])
        if q is not None:result.append(dict(pair=[a,z],ids=[p[a]['part'],p[z]['part']],point_mm=q[0].round(7).tolist()))
    return result
def strict_fit(x,y,s,front,jaw):
    return not check(x,y,True,s,front,jaw)
def tested():
    assert strict_fit(0.,0.,POST,True,True)
    assert strict_fit(.2,-.2,POST,True,True)
    assert any(q['pair'][1].startswith('C-hard') for q in check(.2,-.2,True,POST,False,True))
    assert any(q['pair'][1].startswith('J-hard') for q in check(.2,-.2,True,POST,True,False))
    assert not strict_fit(.2,-.2,POST,True,False)
    assert check(.2,-.2,False,POST,True,True) # fixed-guide counterexample
def collar_capture(x,y):
    out=[]
    for axial in (-.2,0.,.2):
        rr=rows(x,y,True,PRE,False,False)
        id='float-OEM-5L';p=next(p for p in rr if p['id']==id)
        p['xyz_mm'][2]=axial
        h=L.scan(rr,lambda a,b:id in (a,b) and any(k.startswith('cage-') for k in (a,b)))
        out.append(dict(X=x,Y=y,perturbed_axially_W_mm=axial,strict_cage_intersections=h))
    return out
def fixed_assembly():
    # Only mark original coaxial 6558 pin/round hole interfaces as intended.
    q=rows()
    p=[i for i in q if i['id'].startswith('cage-')]
    h=L.scan(p,lambda a,b:True)
    good=[];bad=[]
    for j in h:
        p=list(j['pair']);pin=next((n for n in p if n.startswith('cage-pin')),None)
        if pin is None:bad.append(j);continue
        x0,y0=map(float,pin.split('-x')[1].split('-y'))
        peer=next(n for n in p if n!=pin)
        allowed=peer.startswith(f'cage-side-x{int(x0/8)}') if x0 else peer.startswith(f'cage-end-y{int(y0/24)}')
        allowed=allowed or peer.startswith(f'cage-W-bracket-y{int(y0)}-')
        (good if allowed else bad).append(j)
    return dict(intended=good,nonmating=bad)
def main():
    tested()
    offsets=list(itertools.product((-.2,-.1,0.,.1,.2),repeat=2))
    endpoint=[];tracking=[];false=[]
    for x,y in offsets:
        for f,j in ((True,True),(True,False),(False,True),(False,False)):
            h=check(x,y,True,POST,f,j)
            endpoint.append(dict(X=x,Y=y,C_shoulder_clear=f,J_shoulder_clear=j,strict=h))
            assert bool(h)==(not(f and j))
        stat=check(x,y,False,POST,True,True)
        false.append(dict(X=x,Y=y,fixed_32316_strict=stat))
    for x,y in ((0,0),(.2,.2),(-.2,-.2),(.2,-.2),(-.2,.2)):
        for b in np.linspace(PRE,POST,12):
            h=check(x,y,True,float(b),True,True)
            tracking.append(dict(X=x,Y=y,B=float(b),strict=h))
            assert not h
    for n,x,y,f,j in [('both-guards-unblocked',.2,-.2,True,True),('REJECTED-no-front',-.2,.2,False,True),
                   ('REJECTED-no-jaw',.2,.2,True,False),('REJECTED-neither',0.,0.,False,False)]:
        Q.C.mpd(rows(x,y,True,POST,f,j),H/f'float-{n}.mpd')
    # Pure geometric budget, not a real connector path, stiffness or clamp force rating.
    e_x=.2;e_y=.2
    slot=dict(floating_cage_XY_half_clearance_mm=.8,asserted_OEM_tolerance=False,
       min_free_LDraw_window_per_side_in_XY_after_0p2_mm=.8-e_x,
       open_shoulder_inner_edge_X=4.4,max_key_outer_X_after_0p2_mm=2.4+e_x,
       conservative_open_clearance_mm=4.4-2.4-e_x,
       required_open_translation_lower_bound_using_disjoint_AABB_mm=3.6+2.4+e_x,
       guarded_selector_first_plane_W_mm=12.,second_plane_W_mm=20.,key_leading_tip_range_mm=[16+PRE,16+POST],
       legitimate_completion_threshold_B_mm=POST,earliest_2nd_shoulder_encounter_B_mm=20-16,
       reverse_interlock_not_inferred=True)
    q=dict(status='HOLD: original-part pose truth table; no mechanical input for either guard, outlet, or reverse keeper',
       method='Physical collision at posed shoulders; independent truth conditions are not implemented by a UI flag or guessed from alignment.',
       geometry=slot,endpoint_grid=endpoint,forward_tracking_samples=tracking,
       fixed_guide_control= false,WW_capture=collar_capture(.2,-.2),fixed_cage_assembly=fixed_assembly())
    (H/'floating-audit.json').write_text(json.dumps(q,indent=2)+'\n')
    print(len(endpoint),len(tracking),len(q['fixed_cage_assembly']['nonmating']),flush=True)
if __name__=='__main__':main()
