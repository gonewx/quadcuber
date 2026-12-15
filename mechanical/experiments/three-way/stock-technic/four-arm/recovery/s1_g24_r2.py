"""S1-G24 separate nominal mechanical candidate; no 129/R6/W24 recovery claims.

Actual OEM W24 guides replace redundant rear 32073 axes. Actual twin 3749,
standard lower stop, and two manually removable 32054. New moving cross-link,
original center 32316 rear support with actual round-pin route, original
feet and 48.8 platform. New CAD from published S1 reference, never a solver.
"""
from pathlib import Path
import argparse,json
from functools import lru_cache
import numpy as np
from s1_3749_32054_isolation import (BASE,H,REF,MODEL,EPS,vendor,part,strict,nearby,
    prove_latch,load_scene,low_tray,upcoming_c,worldmap,local,YOKE,WEB,p32054)
from bare_s1_full import native_x_motion,classify,save_atomic

R90=np.array([[0.,0.,1.],[0.,-1.,0.],[1.,0.,0.]])
BUSH_X=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
Z=np.eye(3)
C=None
RAW=None
TRAY=None
HASH=None
SNAP=(0.,0.)
def ready(base=BASE):
    global C,RAW,TRAY,HASH
    C=upcoming_c(base);RAW,HASH=load_scene(C,base);vendor(C);TRAY=low_tray(C,base)
    local_body.cache_clear()

REMOVE=('fixed-linear-guide-8L-', 'linear-guide-physical-end-collar-',
        'fixed-back-bridge-tie-lower-', 'fixed-back-bridge-end-lower-',
        'moving-round-through-hole-crossbar','gear-front-bearing-spacer-',
        '8mm-stop-insert-', '16mm-rear-hard-stop-', 'LOAD-DUAL-MANUAL-DOCK-PIN-')

def rotate_x(a):
    x=np.radians(a);s=np.sin(x);c=np.cos(x)
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])

@lru_cache(maxsize=120)
def local_body(arm,s,phi,variant,lock=False):
    O,T=worldmap(C,arm)
    b=[];new=[];crown=variant.endswith('-crown8');splice=variant.endswith('-splice');layout=variant.split('-')[0]
    for i,n,g in RAW:
        if not i.startswith(arm+'-'):continue
        n0=i[2:]
        if n0.startswith(REMOVE):continue
        if layout=='third' and n0=='lower-moving-round-crossbar':continue
        if splice and n0=='fixed-top-tie-0.0':continue
        if crown and (n0=='fixed-top-tie-0.0' or n0.startswith('common-centred-vertical-riser-0-') or (n0.startswith('common-centred-riser-pin-0-') and n0.endswith('-16') and not n0.endswith('--16'))):continue
        style=classify(i,arm);q=g if style=='fixed' else native_x_motion(C,arm,(s,phi),g,style)
        b.append((i,n,(q-O)@T))
    def add(id,n,p,r=Z):new.append((arm+'-G24-'+id,n+'.dat',part(C,n,p,r)))
    a=16.+s
    # Registration of output spindle, factory input and circular bare output
    # is untouched. Thin yoke's back plane is U=a-4, and new half collar
    # fills precisely U=a..a+4 to retain original compression thrust path.
    add('thin-11478-moving-yoke','11478',[a-2.,0.,0.],YOKE)
    q=rotate_x(phi)
    add('new-lower-thrust-face-half-ring','32123a',q@[a+2.,0.,0.],q@BUSH_X)
    add('upper-7L-cross-moving','32524',[a-16.,16.,0.],YOKE)
    # third route uses 7L travelling lower yoke, changing no common lower axes
    if layout=='third':add('wide-lower-moving-crossbar','32524',[a,-16.,0.],YOKE)
    if crown:add('raised-real-rear-top-tie','32278',[0.,24.,0.],YOKE)
    if splice:add('raised-real-rear-top-tie','32278',[-8.,24.,0.],YOKE)
    for sign,side in [(-1,'N'),(1,'P')]:
        if crown:
            add('rear-7L-tall-riser-'+side,'32524',[8.,8.,40.*sign],WEB)
            add('raised-top-2780-pin-'+side,'2780',[4.,24.,40.*sign])
        if splice:
            add('rear-3L-overlay-splice-'+side,'32523',[0.,16.,40.*sign],WEB)
            add('overlay-V8-2780-two-riser-holes-'+side,'2780',[4.,8.,40.*sign])
            add('raised-top-2780-pin-'+side,'2780',[-4.,24.,40.*sign])
        w=24.*sign
        add('guide-and-rear-tie-'+side,'3708',[16.,0.,w])
        # Complete third-hole architecture means W32 is used in the low
        # stationary stop itself, not pretending the original 2780 stays.
        for u in (-22.,54.):
            add(f'both-guide-end-half-bush-{side}-{u:g}','32123a',[u,0.,w],BUSH_X)
        add('rear-U12-two-hole-stop-'+side,'43857',[8.,0.,28.*sign],YOKE)
        # Rear center bearing has two independent, genuinely round
        # 8mm stages plus the 6536 round socket in the middle.
        add('rear-center-6536-round-spacer-'+side,'6536',[-8.,8.,16.*sign],R90)
        add('rear-center-native-6558-through-'+side,'6558',[-8.,0.,16.*sign])
        # 3749/inner webs at W16 and guide eyes at W24 gain the same
        # rigid moving attachment through upper cross link.
        add('inner-vertical-32523-'+side,'32523',[a-8.,8.,16.*sign],WEB)
        add('3749-inner-key-'+side,'3749',[a-4.,0.,16.*sign])
        add('upper-round-2780-to-inner-web-'+side,'2780',[a-12.,16.,16.*sign])
        add('outer-vertical-sliding-bearing-'+side,'32523',[a,8.,w],WEB)
        add('upper-6536-round-spacer-'+side,'6536',[a-8.,24.,w],R90)
        add('upper-6558-long-three-bore-pin-'+side,'6558',[a-8.,16.,w])
        f=(24.,32.) if layout=='third' else (16.,24.)
        add('front-U36-low-two-hole-stop-'+side,'43857',[40.,-16.,sum(f)*.5*sign],YOKE)
        for x in f:
            add(f'front-low-2780-{side}-{x:g}','2780',[44.,-16.,sign*x])
        if lock:
            if abs(s-16.)>1e-8:raise ValueError('32054 goes only on s16')
            new.append((arm+'-G24-hand-32054-'+side,'32054.dat',p32054(C,sign,0.)))
    return b,new

def part_id(q):
    return q[2:] if len(q)>2 else q

def mating(id0,id1):
    a,b=part_id(id0),part_id(id1)
    for a,b in [(a,b),(b,a)]:
        p=lambda s:a.startswith('G24-'+s)
        # Exact original/OEM holes, not a general exception for LEGO
        # interference; the separation and load power assertions stay open.
        def isN(s):return b.startswith('G24-'+s)
        if p('3749-inner-key-') and (isN('inner-vertical-32523-') or isN('thin-11478-moving-yoke')):
            return '3749 round snap/actual 32523 and keyed 11478 bore only'
        if p('rear-center-native-6558-through-') and (isN('rear-center-6536-round-spacer-') or b in ('input-back-bridge-lower','gear-positive-front-retaining-bearing')):
            return '6558 actual three rear U round bores'
        if p('upper-round-2780-to-inner-web-') and (isN('inner-vertical-32523-') or isN('upper-7L-cross-moving')):
            return '2780 actual matched upper round holes'
        if p('upper-6558-long-three-bore-pin-') and any(isN(s) for s in ('upper-7L-cross-moving','upper-6536-round-spacer-','outer-vertical-sliding-bearing-')):
            return '6558 real three U-round holes'
        if p('guide-and-rear-tie-') and (any(isN(s) for s in ('both-guide-end-half-bush-','rear-U12-two-hole-stop-','outer-vertical-sliding-bearing-')) or
           b.startswith(('fixed-guide-0.0-','fixed-guide-48.0-','fixed-back-bridge-spacing-lower-','input-back-bridge-lower'))):
            return 'true same W24 rail-support or carriage boring'
        if p('front-low-2780-') and (isN('front-U36-low-two-hole-stop-') or b=='dock-lower-fixed-bridge-48'):
            return 'matched pair native W axes from fixed lower beam to stop'
        if p('rear-U12-two-hole-stop-') and b.startswith('fixed-structural-tie-12L-'):
            return 'existing W32 keyed structural support'
        if p('new-lower-thrust-face-half-ring') and b=='moving-8L-stop-spindle':
            return 'native keyed central compression bushing interface'
        if p('thin-11478-moving-yoke') and (b.startswith('preload-rib-2780-through-') or b=='moving-8L-stop-spindle'):
            return 'true bore at W±8 or central spindle only'
        if p('wide-lower-moving-crossbar') and b.startswith(('preload-rib-2780-through-','moving-dock-seat-guiding-axle-')):
            return 'same linked former lower 32316 true holes'
        if p('raised-top-2780-pin-') and (isN('raised-real-rear-top-tie') or isN('rear-7L-tall-riser-') or isN('rear-3L-overlay-splice-')):
            return 'same two original W40 upper round bores, raised on real 7L spacings'
        if p('overlay-V8-2780-two-riser-holes-') and (isN('rear-3L-overlay-splice-') or b.startswith('common-centred-vertical-riser-0-')):
            return 'two adjacent actual stock round holes at V8,W40 in unchanged riser and splice'
        if p('rear-3L-overlay-splice-') and b.startswith('common-centred-riser-pin-0-') and b.endswith('-16') and not b.endswith('--16'):
            return 'reuse original V16 pin in a real round hole'
        if p('rear-7L-tall-riser-') and b.startswith('common-centred-riser-pin-0-'):
            return 'unchanged V−16/V0 receiving holes at W±40'
        if p('hand-32054-') and b.startswith(('dock-W-round-hole-7L-rail-','moving-dock-hard-seat-')):
            return 'same explicit two round lock holes, manual only'
    return None

def test(arm,s,phi,variant,lock=False,neighbor_new=False):
    b,z=local_body(arm,float(s),float(phi),variant,lock)
    cat=nearby(z,b+z);bad=[];m=[]
    for r in cat:
        a,c=r['parts']
        if a==c:continue
        why=mating(a,c)
        (m if why else bad).append(dict(**r,mate=why))
    feet_and_platform=local(C,[q for q in RAW if not q[0].startswith(tuple(a+'-' for a in 'RLFB'))]+TRAY,arm)
    E=nearby(z,feet_and_platform)
    # Other bays are fully positioned throughout; original bays form the
    # isolation first stage. A later optional exact same-variant neighbors
    # sweep is a separate branch, if current own mounting does not bind.
    arcs=[]
    for q in 'RLFB':
        if q==arm:continue
        O0,T0=worldmap(C,q);On,Tn=worldmap(C,arm)
        if neighbor_new:
            qb,qz=local_body(q,16.,0.,variant,True)
            a=[(i,n,(p@T0.T+O0-On)@Tn) for i,n,p in qb+qz]
        else:a=local(C,[row for row in RAW if row[0].startswith(q+'-')],arm)
        arcs+=nearby(z,a)
    return dict(s=s,phi=phi,latch=lock,external_floor_legs=E,external_neighbor=arcs,internal_unmatched=bad,
                own_native_fits_total=len(m),own_native_fits_examples=m[:12],seat_type=variant,counts=dict(reused=len(b),added=len(z)))

def run(out,base=BASE,variants=('third','inner'),arms='R'):
    ready(base)
    evidence=dict(scope=__doc__,reference=REF,source_mpd_sha=HASH,no_release=True,variants={})
    posture=[(16.,0.,True),(0.,0.,False),(2.,0.,False),(8.,0.,False),
        (16.,90.,True),(16.,-90.,True),(16.,180.,True),(16.,-180.,True),
        (0.,90.,False),(0.,-90.,False),(0.,180.,False),(0.,-180.,False)]
    for v in variants:
       records={};evidence['variants'][v]=records
       for arm in arms:
          records[arm]=[]
          for s,p,k in posture:
              q=test(arm,s,p,v,k)
              records[arm].append(q);save_atomic(out,evidence)
              print(v,arm,s,p,'own',len(q['internal_unmatched']),'external',
                    len(q['external_floor_legs'])+len(q['external_neighbor']),
                    [x['parts'] for x in q['internal_unmatched'][:15]],flush=True)
    return evidence

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-r2-splice.json')
    p.add_argument('--arm',default='R');p.add_argument('--variant',nargs='+',choices=('third','inner','third-crown8','inner-crown8','inner-splice'),default=['third','inner'])
    a=p.parse_args();run(a.output,a.base,a.variant,a.arm)

