"""A native shoulder can still be actuated early by a naive positional 1:1 link."""
import json
from pathlib import Path
import stop_budget as S
H=Path(__file__).resolve().parent
D=.10310633179079431
def run():
    offsets=[(-.2,-.2),(-.2,.2),(.2,-.2),(.2,.2),(0,0)]
    rr=[]
    for key in ('C-hard-shoulder-staged','J-hard-shoulder-staged'):
        for lag in (0.,D,.2,1.5,1.8,2.,8.):
            for x,y in offsets:
                h=S.collide(key,x,y,8-lag)
                rr.append(dict(shutter=key,input_not_at_actual_stop_mm=lag,guard_X_position_mm=8-lag,assumed_position_link_ratio=1.,X_perturb=x,Y_perturb=y,strict_point_mm=h))
    assert not any(q['strict_point_mm'] for q in rr if q['input_not_at_actual_stop_mm']==D)
    note=dict(status='HOLD; direct 1:1 C/J position linkage defeated; genuine contact witness structurally necessary',
      CAD_assumed_window_test=B,completed_shoulder_X_mm=8.,tested_early_mm=D,
      forced_lag_amplification_to_move_8_to_6p2_excluding_play=(8.-6.2)/D,
      note='This gain is only necessary for the worst sampled offset; guaranteeing rejection across every ±0.20 sign needs using the smallest clear shift of all evaluated channels, plus measured play.',
      p=rr)
    (H/'naive-position-counterexample.json').write_text(json.dumps(note,indent=2)+'\n')
B= 'No input linkage actually installed; physically set shutters to the positions the naive 1:1 relation claims.'
if __name__=='__main__':run()
