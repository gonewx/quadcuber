"""OEM static stop-cage retrofit to the independent AND-latch coupon. No hardware."""
from pathlib import Path
from itertools import combinations
import math,json,sys
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'and-latch'))
import and_latch as B
import frame_and_engagement_check as F
from sweep_assembly import mesh_cross
A=B.A; X,Y,W=np.eye(3);R=A.R
def fixture(c,j,b):
    rows=B.fixture(c,j,0.)
    for q in rows:
        if q['id']=='transverse-32mm-keyed-bolt':q['xyz_mm'][2]=b
        # Move ONLY the x+8 sidewall fixed brace to the existing frame's x−16 grid hole.
        if q['id'].startswith(('fixed-frame-upright-8.0','fixed-frame-upright-pin-8.0-','fixed-frame-sidewall-foot-8.0',
                               'fixed-frame-sidewall-deck-bridge-8.0','fixed-frame-sidewall-deck-pin-8.0-')):
            q['id']='OMIT-old-interfering-'+q['id']
    rows=[q for q in rows if not q['id'].startswith('OMIT-old-interfering-')]
    def add(n,k,p,r=np.eye(3),step=5,color=71):
        assert np.allclose(np.asarray(r).T@r,np.eye(3)) and np.linalg.det(r)>.999
        rows.append(dict(id=k,part=str(n)+'.dat',xyz_mm=list(p),rot=np.array(r).tolist(),group='OEM W cage fixed',step=step,color=color))
    add(64179,'cage-mirror-fixed-frame',(8.,0.,-24.),R(Y,W,X))
    # Second main fixed 32524 anchor returns below moving key, not through the W+ rail.
    add(15100,'low-second-guard-bracket',(0.,-16.,32.),R(-W,Y,X),5,0)
    add(32523,'low-guard-deck',(0.,-8.,24.),np.eye(3),5,71)
    add(2780,'low-deck-to-guard-Y-pin',(0.,-4.,16.),R(Y,-X,W),5,0)
    add(2780,'low-deck-to-bracket-Y-pin',(0.,-12.,32.),R(Y,-X,W),5,0)
    for t in (-1,1):
        # Two real unperforated side faces; hole axes Y, not W. Both share the fixed cage.
        for x in (4.,20.):
            add(43857,f'W-catch-sidewall-{t}-{x}',(x,0.,32.*t),R(-W,Y,X),6,4)
    for x in (8.,16.):
        add(32278,f'W-catch-top-crossbrace-{x}',(x,8.,0.),step=6,color=72)
        for t in (-1,1):
            tw=32.*t
            add(15100,f'W-catch-top-frame-elbow-{x}-{t}',(x,16.,tw),R(-W*t,Y,X*t),6,0)
            add(6558,f'W-catch-three-layer-Y-pin-{x}-{t}',(x,8.,tw),R(Y,-X,W),6,0)
    # Both side frames physically tied together. Front-only double-height tie keeps
    # the original +W x32,y8 15100 socket seat free; use y0/-8 instead.
    for x,y,dx in [(-16.,-8.,-8.),(32.,0.,8.),(32.,-8.,8.)]:
        add(32278,f'return-path-crossbridge-{x}-{y}',(x+dx,y,0.),A.TO_W_HOLES_X,7)
        for t in (-1,1):
            tw=32.*t
            add(15100,f'return-path-frame-elbow-{x}-{y}-{t}',(x,y,tw),R(-W*t,X,-Y*t),7,0)
            add(2780,f'return-path-X-pin-{x}-{y}-{t}',(x+dx/2.,y,tw),np.eye(3),7,0)
    return rows

def allowed(j,k):
    # Original mate look-up: IDs retained for ABI, including brace x+8→x−16.
    v=F.fits(j,k)
    if v:return v
    d={j,k}
    if 'low-second-guard-bracket' in d and 'fixed-frame-5x7' in d:return 'lower sidewall anchor pin into fixed frame'
    if 'low-deck-to-guard-Y-pin' in d and any(k in d for k in ('low-guard-deck','fixed-solid-sidewall-crosswise-holes')):
        return 'single native radial snap into low beam and sidewall'
    if 'low-deck-to-bracket-Y-pin' in d and any(k in d for k in ('low-guard-deck','low-second-guard-bracket')):
        return 'single original snap captures the second sidewall anchor'
    for x in (8.,16.):
        for s in (-1,1):
            # lower stations for wall segment with hole at X8 and X16
            sx=4. if x==8. else 20.
            if f'W-catch-three-layer-Y-pin-{x}-{s}' in d and any(t in d for t in (
                    f'W-catch-sidewall-{s}-{sx}',f'W-catch-top-crossbrace-{x}',f'W-catch-top-frame-elbow-{x}-{s}')):
                return 'single original 6558 snap through all 3x8mm layers'
            if f'W-catch-top-frame-elbow-{x}-{s}' in d and ('fixed-frame-5x7' if s==1 else 'cage-mirror-fixed-frame') in d:
                return 'anchor elbow native snap into closed frame'
    for x,y in [(-16.,-8.),(32.,0.),(32.,-8.)]:
        for s in (-1,1):
            if f'return-path-X-pin-{x}-{y}-{s}' in d and any(t in d for t in (
                    f'return-path-frame-elbow-{x}-{y}-{s}',f'return-path-crossbridge-{x}-{y}')):
                return 'positive W tie load through X pins in shear'
            if f'return-path-frame-elbow-{x}-{y}-{s}' in d and ('fixed-frame-5x7' if s==1 else 'cage-mirror-fixed-frame') in d:
                return 'outer frame keyed-side support snap'
    return None

STATIC_CACHE={}
def audit(c,j,b):
    rows=fixture(c,j,b); pp={p['id']:p for p in rows}; tri={i:A.world(p) for i,p in pp.items()}
    aabb={k:(t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)) for k,t in tri.items()}
    listed=[]; others=[]
    for x,y in combinations(pp,2):
        lo,hi=aabb[x];mlo,mhi=aabb[y]
        if np.any(np.maximum(lo-mhi,mlo-hi)>=-1.e-5):continue
        st=not any(pp[i]['group'] in ('carriage','jaw','bolt') for i in (x,y))
        if st and (x,y) in STATIC_CACHE:
            r=STATIC_CACHE[(x,y)]
        else:
            r=mesh_cross(tri[x],tri[y])
            if st:STATIC_CACHE[(x,y)]=r
        if r is None:continue
        q=allowed(x,y)
        v={'pair':[x,y],'point_mm':r[0].round(5).tolist(),'fit':q}
        (listed if q else others).append(v)
    return dict(c_mm=c,j_mm=j,b_mm=b,unexpected=others,intended_fit_count=len(listed))

def cage_contact(c,b):
    parts=fixture(c,0.,b)
    bolt=A.world(next(p for p in parts if p['id']=='transverse-32mm-keyed-bolt'))
    matches=[]
    for q in parts:
        if not q['id'].startswith('W-catch-sidewall-'):continue
        hit=mesh_cross(bolt,A.world(q))
        if hit is not None:matches.append({'part':q['id'],'mm':hit[0].round(5).tolist()})
    return matches

def main():
    fix=[]
    for c,j,b in [(0,0,-8),(8,0,-8),(12,0.,-8.),(16,0,-8),(23.9,0,-8),
                  (24,0,-8),(24,0,0),(24,0,8),(24,3.811,8)]:
        q=audit(c,j,b);fix.append(q);print('assembly',c,j,b,q['unexpected'],flush=True)
    ranges=[]
    for c in (0.,.5,4.,8.,10.5,11.5,12.,12.5,13.5,16.,20.,23.5,24.):
        for s in (-1,1):
            # Individual slope path scan near stop (samples only).
            stop=None
            for b in (8.,12.,12.25,12.4,12.5,12.75,13.,13.25,13.5,14.):
                r=cage_contact(c,b*s)
                if r:stop={'B_mm':b*s,'strict':r};break
            ranges.append({'C_mm':c,'side':s,'first_W_wall_strict_sample':stop})
            print('stop',c,s,stop,flush=True)
    for label,c,j,b in [('travel',12.,0.,-8.),('two-latches',24.,0.,0.),('grip',24.,3.811,8.),
                        ('REJECTED-W-overrun',24.,0.,13.)]:
        AO=B.AO;AO.mpd(fixture(c,j,b),H/f'captive-2-{label}.mpd')
    m={'status':'HOLD unpowered CAD with fixed captive rails; same-actuator cam and physical clearance still absent',
      'structure':'2×64179 and three transverse 32278 stays, two top ties from Y8 to OEM 15100 sockets, twin rigid 43857 side walls on each W side',
      'scope':__doc__,'nominal_B_mm':[-8.,8.],'raw_side_faces_nominal_W_mm':[-28.4,28.4],
      'fixed-endcap-lead-in-admitted-W-slack_mm':4.4,
      'project_frame_sets':fix,'escape_wall_challenges_both_sides':ranges,
      'limits':['Actual cage caps B broader than control command; must separately stop commanded excursion before load.',
                'After bearing engagement there is no claim of physical load limit, moulded play, or pin withdrawal.',
                'This version uses one independent manually imposed W coordinate. No driver mechanism credited.']}
    (H/'captive-v2-audit.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':main()
