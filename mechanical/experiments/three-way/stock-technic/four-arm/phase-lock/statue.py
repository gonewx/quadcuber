"""OEM second support on frame retaining old near-side support and hole coordinates."""
import json
from pathlib import Path
import math
import numpy as np
import front_lock as F
H=Path(__file__).resolve().parent
Q=F.Q;L=F.L;R=F.R;X=F.X;Y=F.Y;W=F.W
def build(a):
    rows,_=F.paired_stock_base(a)
    for p in rows:
        if p['id']=='reuse-43857-outer-pair':
            p.update(part='32140.dat',id='reuse-tower32140',xyz_mm=[56.,24.,-24.],rot=R(-W,X,-Y).tolist())
        if p['id']=='fixed-upright-48.0--1':
            p.update(part='32316.dat',id='reuse-extend-old-upright',xyz_mm=[56.,16.,-40.])
    rows += [L.put(32184,'reuse-stator-socket',(64.,16.,-24.),R(W,Y,-X)),
             L.put(2780,'reuse-stator-X-center-pin',(60.,16.,-24.)),
             L.put(15100,'reuse-top-right-angle-eye',(64.,24.,-40.),R(-X,W,Y)),
             L.put(3705,'reuse-stator-W-top-key',(64.,24.,-32.),R(W,Y,-X)),
             L.put('32123a','reuse-stator-W-left-collar',(64.,24.,-46.),np.eye(3),color=14),
             L.put('32123a','reuse-stator-W-right-collar',(64.,24.,-18.),np.eye(3),color=14)]
    return rows
def approval(q):
    a,b=q['pair']
    pairs={'reuse-tower32140':('reuse-stator-X-center-pin','reuse-occupied-pin--32','reuse-occupied-pin--24'),
      'reuse-stator-socket':('reuse-stator-X-center-pin','reuse-stator-W-top-key'),
      'reuse-top-right-angle-eye':('reuse-extend-old-upright','reuse-stator-W-top-key'),
      'reuse-stator-W-top-key':('reuse-stator-W-left-collar','reuse-stator-W-right-collar'),
      'reuse-extend-old-upright':('fixed-upright-pin-48.0--1-0.0','fixed-upright-pin-48.0--1-16.0'),
      '8mm-stop-insert--1':('reuse-occupied-pin--32','reuse-occupied-pin--24'),
      'fixed-guide-48.0--1':('reuse-occupied-pin--32','reuse-occupied-pin--24')}
    return (b in pairs.get(a,()) or a in pairs.get(b,()))
def audit(a):
    rows=build(a)
    q=L.scan(rows,lambda a,b:a.startswith('reuse-') or b.startswith('reuse-'))
    return dict(a=a,hard=[x for x in q if not approval(x)],mating=[x for x in q if approval(x)])
def main():
    x=[audit(a) for a in (8.,12.,16.,20.,24.,28.,31.8968936682092,32.)]
    for q in x: print(q['a'],q['hard'],flush=True)
    Q.C.mpd(build(32.),H/'stator-two-axis-datum-HOLD.mpd')
    (H/'stator-two-axis.json').write_text(json.dumps(dict(status='HOLD: stationary X/W two-axis seat isolation only; no moving gate guide or outboard transfer attached',
      support='Replace original left front 32523 upright 3L with 32316 5L at X56 W-40, retain original Y0/16 pins; add Y24 eye and W axle, retain original X stop and X input',
      socket_bridge='Two existing W-32/W-24 stock anchor positions unchanged; 2x6558 pass existing 32523/32524 and outer 32140',
      original_hard_stop_X_mm=36,probes=x),indent=2)+'\n')
if __name__=='__main__':main()
