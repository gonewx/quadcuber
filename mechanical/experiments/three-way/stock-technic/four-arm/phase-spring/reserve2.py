"""Native remote spring shoulder / guided keeper availability; proof stage still unlatched from main carriage."""
from pathlib import Path
import json,math,sys
import numpy as np
import reserve as S
H=Path(__file__).resolve().parent
F,L,A,Q=S.F,S.L,S.A,S.Q
def build(l,keeper_w,b):
    p=S.cartridge(l);x=l-112.
    # Re-index the key center within the 43857 web, off the coaxial output shaft.
    # W clearance from the old spring holder obtained at the price of a long outboard shaft.
    p=[i for i in p if i['id']!='L slider-tail-piston-axle-collar-22.0']
    a=next(i for i in p if i['id']=='L slider-tail-piston-axle')
    a['part']='50451.dat';a['xyz_mm'][2]=8.
    p += [L.put(43857,'C-driven-native-shoulder',(x,-4.,60.),F.P),
          L.put(43857,'C-two-eye-companion',(x,-4.,52.),F.P),
          L.put(4519,'C-second-eye-axle',(x,-8.,56.),F.YA,color=0),
          L.put('32123a','C-outer-retainer',(x,0.,70.),np.eye(3),color=14),
          L.put(3705,'coupon-independent-AND-key',(-60.,-5.2,44+b),F.YA,color=0),
          L.put(43857,'C-keeper-guided',(-52.,-4.,keeper_w),F.P,color=14)]
    for y in (0.,-8.):
        p.append(L.put(3707,'C-keeper-slide-axis-'+str(y),(-52.,y,keeper_w+28.),F.YA,color=0))
    for w in (84.,100.):
        p.append(L.put(43857,'C-keeper-guide-needs-frame-'+str(w),(-52.,-4.,w),F.P,color=71))
    return p
def permitted(a,b):
    pair=(a,b)
    if S.mating(a,b):return True
    return any(n.startswith('C-keeper-slide-axis-') for n in pair) and any(n.startswith(('C-keeper-guide-needs-frame-','C-keeper-guided')) for n in pair)
def check(l,k,b):
    r=build(l,k,b)
    def test(a,z):
        return any(i.startswith(('C-','coupon-')) for i in (a,z))
    return [h for h in L.scan(r,test) if not permitted(*h['pair'])]
def main():
    traces=[]
    for name,l,k,b in [
        ('charged-held',52.,60.,F.PRE),('charged-forced-selector',52.,60.,F.POST),
        ('nominal-keeper-approach',52.75,60.,F.PRE),('forced-keeper-overtravel',52.85,60.,F.PRE),
        ('half-retract-keeper',52.,70.,F.PRE),('keeper-retracted',52.,80.,F.PRE),
        ('release-mid',56.,80.,F.PRE),('release-end',60.,80.,F.PRE),
        ('selector-allowed-at-openC',60.,80.,F.POST),
        ('reverse-keeper-before-shoulder-return',60.,60.,F.PRE),
        ('recover-spring-pusher-first',52.,80.,F.PRE),('rearm-keeper-after-spring-pusher',52.,60.,F.PRE)]:
        h=check(l,k,b)
        traces.append(dict(name=name,eye_mm=l,keeper_W_mm=k,B_mm=b,hard=h))
        print(name,len(h),h[:4],flush=True)
        if name in ('charged-held','forced-keeper-overtravel','release-end','reverse-keeper-before-shoulder-return'):
            Q.C.mpd(build(l,k,b),H/('remote-'+name+'.mpd'))
    open_scan=[]
    for w in np.linspace(60,80,5):
        open_scan.append(dict(keeper_W_mm=w,hard=check(52.,w,F.PRE)))
    output_sweep=[]
    for l in np.linspace(52,60,9):
        output_sweep.append(dict(eye_mm=l,hard=check(l,80.,F.PRE)))
    d=dict(status='HOLD: unchanged longitudinal motor; keeper support and actual stop coupling are still not installed',
           keeper_guides_held_in_model_W_mm=[84,100],keeper_axis_length_mm=64,
           keeper_command_hold_to_off_mm=[60,80],spring_release_eye_mm=[52,60],
           labels='Remote spring carrier and keeper mechanics are isolated from real actuator, true front sensing and jaw-lock states. No forced passes.',
           poses=traces,keeper_open_scan=open_scan,output_sweep=output_sweep)
    (H/'remote-mesh.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
