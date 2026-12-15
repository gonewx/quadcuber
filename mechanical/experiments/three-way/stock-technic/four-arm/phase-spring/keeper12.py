"""Move OEM keeper's two guide axes below power rod; use 12 mm rather than 20 mm release."""
from pathlib import Path
import json
import numpy as np
import reserve3 as S
T,F,L,Q=S.T,S.F,S.L,S.Q
H=Path(__file__).resolve().parent
def rows(l,k,b):
    p=S.rows(l,k,b)
    for r in p:
        n=r['id']
        if n=='C-keeper-guided':
            r.update(part='32316.dat')
            r['xyz_mm'][1]=-12.
        if n.startswith('C-keeper-slide-axis-'):r['xyz_mm'][1]-=12.
        if n.startswith('C-keeper-guide-needs-frame-'):
            r['xyz_mm'][1]=-16.
            r['xyz_mm'][2]-=8.
    return p
def hard(l,k,b):
    def active(a,z):return any(n.startswith(('C-','coupon-')) for n in (a,z))
    return [i for i in L.scan(rows(l,k,b),active) if not T.permitted(*i['pair'])]
def main():
    d=[]
    for k in np.linspace(60,72,7):
        d.append(dict(eye=52,keeper=k,B=F.PRE,hard=hard(52,k,F.PRE)))
    for l in np.linspace(52,60,9):
        d.append(dict(eye=l,keeper=72,B=F.PRE,hard=hard(l,72,F.PRE)))
    test=[]
    for n,l,k,b in [('charged',52,60,F.PRE),('held-about-to-overtravel',52.85,60,F.PRE),
          ('pole-keeper-overtravel',52,72.1,F.PRE),('force-selector-before-release',52,60,F.POST),
          ('keeper-cleared-and-C-released',60,72,F.POST),('force-rearm-before-recharge',60,60,F.PRE),
          ('reverse-ok-keep-retracted',52,72,F.PRE),('reverse-ok-rearm',52,60,F.PRE)]:
        h=hard(l,k,b)
        print(n,len(h),h[:2],flush=True)
        test.append(dict(name=n,eye=l,keeper=k,B=b,hard=h))
        if n in ('charged','keeper-cleared-and-C-released','force-rearm-before-recharge'):
            Q.C.mpd(rows(l,k,b),H/f'12mm-keeper-{n}.mpd')
    out=dict(status='HOLD: reduced keeper local geometric route only; its rails are not mounted to original R24 frame',
      keeper_travel_mm=12,old_stage_contact_latch_not_present=True,declared_jaw_guard_held_outside_this_variant=True,
      validation=dict(sweep=d,poses=test))
    (H/'keeper12-audit.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
