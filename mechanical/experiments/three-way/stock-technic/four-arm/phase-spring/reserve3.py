"""Positive isolated hard holding shoulder using OEM re-indexed remote cartridge."""
from pathlib import Path
import json
import numpy as np
import reserve2 as T
S,F,L,A,Q=T.S,T.F,T.L,T.A,T.Q
H=Path(__file__).resolve().parent
def rows(l,k,b):
    p=T.build(l,k,b)
    for q in p:
        n=q['id']
        if n=='C-driven-native-shoulder':
            q.update(part='32523.dat')
            q['xyz_mm'][1]=0.
        if n=='C-two-eye-companion':q['xyz_mm'][1]=4.
        if n=='C-second-eye-axle':q['xyz_mm'][1]=8.
        if n=='coupon-independent-AND-key':q['xyz_mm'][1]=-6.25
        if n=='C-keeper-guide-needs-frame-84.0':q['xyz_mm'][2]=88.
        if n=='C-keeper-guide-needs-frame-100.0':q['xyz_mm'][2]=104.
    return p
def check(l,k,b):
    def active(a,z):return any(n.startswith(('C-','coupon-')) for n in (a,z))
    return [i for i in L.scan(rows(l,k,b),active) if not T.permitted(*i['pair'])]
def run():
    q=[]
    for n,l,k,b in [
      ('charged',52.,60.,F.PRE),('force-output-too-soon',52.85,60.,F.PRE),
      ('force-selector-too-soon',52.,60.,F.POST),('hold-during-keeper-opening',52.,70.,F.PRE),
      ('keeper-open-cartridge-charged',52.,80.,F.PRE),('spring-release-middle',56.,80.,F.PRE),
      ('spring-release-to-hard-stop',60.,80.,F.PRE),('postrelease-selector-test',60.,80.,F.POST),
      ('REJECTED-early-rearm',60.,60.,F.PRE),('recharge-first',52.,80.,F.PRE),('keeper-rearm-last',52.,60.,F.PRE)]:
        hard=check(l,k,b)
        print(n,len(hard),hard[:3],flush=True)
        q.append(dict(name=n,eye=l,keeper=k,B=b,hard=hard))
        if n in ('charged','force-output-too-soon','postrelease-selector-test','REJECTED-early-rearm'):
            Q.C.mpd(rows(l,k,b),H/f'keeper-{n}.mpd')
    sweep=[]
    for l in np.linspace(52,60,9):
        sweep.append(dict(l=l,k=80,B=F.PRE,hard=check(l,80.,F.PRE)))
    for k in np.linspace(60,80,9):
        sweep.append(dict(l=52,k=k,B=F.PRE,hard=check(52.,k,F.PRE)))
    # Overtravel along W of the intact guided keeper mechanically hits the first cage.
    parked_overtravel=check(52.,80.1,F.PRE)
    qout=dict(status='HOLD: true local supported spring pad and guided keeper geometry only; connection to old actuator and true contact witness missing',
      spring_natural_eye_min_max_mm=[S.S.D_MIN,S.S.D_MAX],
      keeper_slider_pins_original='2x3707 guided by 43857 W88/104 mock assigned fixed; their attachments into old machine are not present',
      output_remaining_physical_rotation_dof='Piston/two-eye plate still needs anchored anti-roll; no new driver or mains current detector',
      poses=q,sweep=sweep,parked_overtravel=parked_overtravel)
    (H/'keeper-audit.json').write_text(json.dumps(qout,indent=2)+'\n')
if __name__=='__main__':run()
