"""Original spring cartridge, real hard stops and local two-eye selector test; no drive permission."""
from pathlib import Path
import json,math,sys
import numpy as np
H=Path(__file__).resolve().parent
P=H.parent
sys.path[:0]=[str(P/'phase-float'),str(P/'preload')]
import floating as F,fixture as S
L=F.L;A=F.A;Q=F.Q;R=F.R
X,Y,W=np.eye(3)
HOLD=52.;FREE=60.;RAIL_FIRST_CHARGE_A=16.;RAIL_FULL_CHARGE_A=24.;FRONT_A=32.
def cartridge(l):
    r=S.build(limits={-1:120.-l,1:64.})
    # No cube-contact body on this experimental outlet. The original hard guide and cylinder remain.
    return [p for p in r if not p['id'].startswith(('R ','L original-dry-shoe','L pad-fork','L keyed-45590','L key-45590'))]
def rows(l,keeper_in=False,add_out=True,certificate_b=F.PRE):
    r=cartridge(l)
    if not add_out:return r
    px=l-112.
    # Actual C shoulder is mounted through its original upper round eye (Y0), translating 1:1 with piston.
    # Outer guide (two parallel original bores) drawn but not fixed to main carriage.
    main=next(p for p in r if p['id']=='L slider-tail-piston-axle')
    main['part']='3708.dat'; main['xyz_mm'][2]=8.
    r += [L.put(43857,'C-driven-native-shoulder',(px,-4.,36.),F.P),
          L.put(43857,'C-two-eye-companion',(px,-4.,28.),F.P),
          L.put(4519,'C-second-eye-axle',(px,-8.,32.),F.YA,color=0),
          L.put('32123a','C-outer-retainer',(px,0.,42.),np.eye(3),color=14),
          L.put(3705,'coupon-independent-AND-key',(-60.,-4.,20+certificate_b),F.YA,color=0),
          L.put(43857,'C-keeper-independent-unmounted',(-52.,-4.,36. if keeper_in else 52.),F.P,color=14)]
    return r
def mating(a,b):
    pair={a,b}
    if 'L slider-tail-piston-axle' in pair and any(n.startswith(('L slider-tail-piston-axle-collar','L spring-piston','L slide-crossblock','C-driven-native','C-two-eye','C-outer-retainer')) for n in pair):return True
    return 'C-second-eye-axle' in pair and any(n.startswith(('C-driven-native','C-two-eye')) for n in pair)
def strict(l,keeper_in=False,add_out=True,certificate_b=F.PRE):
    r=rows(l,keeper_in,add_out,certificate_b)
    def check(a,b):
        if mating(a,b):return False
        names=a+' '+b
        return ('C-' in names or 'coupon-independent' in names or
                ('linear-fixed-hard-stop--' in names and 'L slide-main-guide-block-' in names) or
                ('L spring-cylinder' in names and 'L spring-piston' in names))
    return L.scan(r,check)
def compression():
    out=[]
    for a in (16.,20.,23.9,24.,24.1,25.,28.,28.1,30.,32.):
        l=60.-max(0.,a-16.) # naive direct charge left attached for rest of advance
        h=strict(l,False,False)
        out.append(dict(old_requested_A_mm=a,eye_pitch_mm=l,hard=h))
    return out
def run():
    x=[]
    for l in (52.,52.75,52.85,53.,54.,56.,58.,60.,60.1):
        for keeper in (False,True):
            q=strict(l,keeper,True,F.POST)
            x.append(dict(native_eye_mm=l,keeper_in=keeper,certificate_B=F.POST,hard=q))
            print(l,keeper,len(q),q[:2],flush=True)
    for n,l,k in [('HELD-charged',52.,True),('HOLD-released',60.,False),('REJECTED-forced-early',53.,True),
                  ('REJECTED-after-output-hardstop',60.1,False)]:
        Q.C.mpd(rows(l,k,True,F.POST),H/f'spring-{n}.mpd')
    c=compression()
    Q.C.mpd(rows(44.,False,False),H/'spring-REJECTED-direct-charge-44mm.mpd')
    d=dict(status='HOLD; real spring cartridge/output coupon only; independent keeper is not coupled or frame-supported',
       source_eye_mesh_mm=[S.D_MIN,S.D_MAX],hard_eye_limits_mm=[HOLD,FREE],
       plan_charge_A_mm=[RAIL_FIRST_CHARGE_A,RAIL_FULL_CHARGE_A],front_hard_A_mm=FRONT_A,
       safe_eye_pitch_released_minus_charged_mm=FREE-HOLD,positive_nominal_compression_ends_mm=[S.D_MAX-HOLD,S.D_MAX-FREE],
       native_outlet_probes=x,naive_charge_remains_attached=c,
       warning='Spring cylinder and piston meshes are genuine; the active spring coil is not rescaled or asserted load-rated.')
    (H/'spring-audit.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':run()
