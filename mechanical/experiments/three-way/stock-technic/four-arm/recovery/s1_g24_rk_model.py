"""G24-RK: new rear monolithic bridge plus independent front captive stop.

No mixed 129/R6 geometry, no automatic latch, no integrated cube holder.
Unequivocally separate from frozen R2. Reuses the same nominal 16 mm
mechanics and original W±24 long guides/4F feet/48.8 tray.
"""
import argparse
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import s1_g24_r2 as Q
import s1_g24_r2_frontsplit as F
import s1_g24_r2_rearbridge as R
import s1_g24_r2_motion as M
from bare_s1_full import save_atomic
H=Q.H
ARCH='S1-G24-RK original-stock independent rear/front positive stop kit'

@lru_cache(maxsize=128)
def model(arm,s,phi,variant,lock=False):
    b,a=Q.local_body(arm,s,phi,'inner-splice',lock)
    rear,new_r,removed_r=R.geom(arm,s,phi)
    front,new_f=F.geom(arm,s,phi,'offset-6536')
    ok=set(i for i,p,q in rear)&set(i for i,p,q in front)
    b=[r for r in b if r[0] in ok]
    a=[r for r in a if r[0] in ok]
    a.extend((i.replace('-RS1-','-G24-RS1-'),n,q) for i,n,q in new_r)
    a.extend(new_f)
    return b,a

def fit(a,b):
    ow=Q.mating(a,b)
    if ow:return ow
    fw=F.typed(a,b)
    if fw:return fw
    u=a.replace('-G24-RS1-','-RS1-')
    v=b.replace('-G24-RS1-','-RS1-')
    if u==a and v==b:return None
    if '-RS1-' in v:u,v=v,u
    return R.kind(u,v,u[0])

def run(o,base,arms):
    F.setup(base);model.cache_clear()
    M.G=SimpleNamespace(local_body=model,mating=fit,rotate_x=Q.rotate_x,
                        C=Q.C,RAW=Q.RAW,TRAY=Q.TRAY,HASH=Q.HASH)
    d=dict(scope=__doc__,reference=Q.REF,source_bare_frame_sha256=Q.HASH,
           architecture=ARCH,
           no_release=True,no_grip_no_force_no_power=True,manual_latch_only=True,
           angular_sample_step_deg=5.,stroke_step_mm=2.,latch_stroke_step_mm=2.,
           new_front_assets=F.P.CFILE,phases={})
    for arm in arms:
        d['phases'][arm]=M.one(arm,[90.,-90.,180.,-180.])
        save_atomic(o,d)
    return d

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--base',type=Path,default=Q.BASE)
    a.add_argument('--arms',default='RLFB');a.add_argument('-o','--output',type=Path,default=H/'s1-g24-rk-motion.json')
    p=a.parse_args();run(p.output,p.base,p.arms)

