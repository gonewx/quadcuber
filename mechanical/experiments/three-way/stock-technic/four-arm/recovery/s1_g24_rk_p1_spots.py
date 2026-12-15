"""Rack RK and P1 coexistence screen—still no mechanically connected pad."""
import argparse
from pathlib import Path
from types import SimpleNamespace
import s1_g24_r2 as G
import s1_g24_p1_port as P
import s1_g24_r2_frontsplit as F
import s1_g24_rk_model as RK
from bare_s1_full import save_atomic
H=G.H
def run(out,base):
    F.setup(base)
    P.REQ={'11272.dat','6632.dat','24316.dat'}
    P.vendor(base)
    P.G=SimpleNamespace(local_body=RK.model,RAW=G.RAW,TRAY=G.TRAY,rotate_x=G.rotate_x,part=G.part,C=G.C)
    ext=P.scope(G.C,None,'R')
    d=dict(scope=__doc__,architecture='G24-RK + P1 four stationary-peer port meshes',native_assets=P.CFILE,
          no_release=True,no_jaw_mounting=True,one_direction_clutch_unproved=True,posts=[])
    for s,p in [(0.,0.),(0.,-45.),(0.,45.),(0.,-90.),(0.,90.),(0.,-180.),(0.,180.),
              (8.,90.),(8.,-90.),(16.,0.),(16.,-45.),(16.,45.),(16.,-90.),(16.,90.),(16.,-180.),(16.,180.)]:
        r=P.trial(s,p,ext);d['posts'].append(r)
        save_atomic(out,d)
        print(s,p,len(r['strict_unmatched']),len(r['same_frame_external']),flush=True)
    return d
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-rk-p1-ports-only.json')
    a=p.parse_args();run(a.output,a.base)

