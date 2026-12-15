"""Stock 4 mm safe-envelope budget over 12mm foil; verified local only."""
import json
from pathlib import Path
import numpy as np
import keeper12 as K
S,T,F,L,Q=K.S,K.T,K.F,K.L,K.Q
H=Path(__file__).resolve().parent
def rows(l,k,b):
    p=K.rows(l,k,b)
    for r in p:
        n=r['id']
        if n=='L slider-tail-piston-axle':r['xyz_mm'][2]=4.
        if n=='C-outer-retainer':r['xyz_mm'][2]=66.
        if n.startswith('C-keeper-guide-needs-frame-'):r['xyz_mm'][2]+=4.
    return p
def hard(l,k,b):
    return [i for i in L.scan(rows(l,k,b),lambda a,z:any(n.startswith(('C-','coupon-')) for n in (a,z))) if not T.permitted(*i['pair'])]
def main():
    shots=[]
    for label,l,k,b in [('charged',52,60,F.PRE),('reject-early-spring-release',52.85,60,F.PRE),
        ('reject-premature-selector',52,60,F.POST),('on-release-hard-stop',60,76,F.POST),
        ('reject-rearm-before-recharge',60,60,F.PRE),('recharge-before-rearm',52,76,F.PRE),
        ('rearm-last',52,60,F.PRE),('reject-keeper-overtravel',52,76.1,F.PRE)]:
        q=hard(l,k,b);shots.append(dict(label=label,l=l,k=k,b=b,hard=q))
        print(label,len(q),q[:2],flush=True)
        if label in ('charged','on-release-hard-stop','reject-early-spring-release','reject-rearm-before-recharge'):
            Q.C.mpd(rows(l,k,b),H/f'16mm-keeper-{label}.mpd')
    ss=[dict(l=52,k=w,hard=hard(52,w,F.PRE)) for w in np.linspace(60,76,9)]
    ss += [dict(l=l,k=76,hard=hard(l,76,F.PRE)) for l in np.linspace(52,60,9)]
    d=dict(status='HOLD: true local motion; physical front contact, stable reverse state and R24 escapement still unsolved',
        settled_output_actuator='Existing axis not touched; precharged OEM spring eventually supplies 8mm only if local keeper receives its real physical release.',
        keeper_W_range_mm=[60,76],support_W_mm=[84,100],release_nominal_C_shoulder_keepout_W_gap_mm=4,
        cap_outer_W_mm=68,keeper_open_min_W_mm=72,poses=shots,samples=ss)
    (H/'keeper16-audit.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
