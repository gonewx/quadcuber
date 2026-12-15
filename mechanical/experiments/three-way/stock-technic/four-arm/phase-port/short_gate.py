"""Separate axial approach coupon; alignment/landing only, no sequencing claim."""
import json,math
from pathlib import Path
import numpy as np
import outboard as O
H=Path(__file__).resolve().parent
def pieces(t,w):
    rows=O.pieces(t);k=O.point(t)[2]
    pin=next(p for p in rows if p['id']=='aux-pin-to-slot')
    pin['part']='32062.dat'
    pin['xyz_mm'][2]=-62.
    z=next(p for p in rows if p['id']=='aux-free-41665-slot-unmounted')
    z['xyz_mm'][0]=float(O.point(O.FRONT)[2][0])
    z['xyz_mm'][2]=w
    return rows
def check(t,w):
    rows=pieces(t,w)
    hits=O.L.scan(rows,lambda a,b:'aux-free-41665-slot-unmounted' in (a,b) or (('aux-pin-to-slot' in (a,b)) and not O.allowed({'pair':[a,b]})))
    return dict(theta=t,slot_W=w,hits=hits)
def main():
    q=[check(t,-84.) for t in np.linspace(130.,O.FRONT,13)]
    r=[check(O.FRONT,w) for w in np.linspace(-84.,-68.,9)]
    early=[]
    for delta in (.01,.05,.1,.15,.25,.5,1.):
        a=check(O.FRONT+delta,-68.)
        a['delta_from_stop_deg']=delta
        a['carriage_undertravel_to_hard_front_mm']=32.-O.L.axial(math.radians(a['theta']),24)[0]
        early.append(a)
    counts=[sum(bool(x['hits']) for x in a) for a in (q,r)]
    print(counts, r[-1],flush=True)
    data=dict(status='HOLD; spatial isolation/early approach only; cross-axis return and force support not solved',
      working_stock=['11478','50451','32062','41665'],slot_nominal_side_shift_mm=16.,
      stock_pin_center_W_mm=-62.,off_slot_plane_minus_pin_tip_nominal_gap_mm=6.,
      no_actuation_or_frame_hold_implemented=True,approach_off=q,axial_front_entry=r,
      premature_engagement=early)
    (H/'short-slot-cross-axis.json').write_text(json.dumps(data,indent=2)+'\n')
    for name,w in (('off',-84),('entry',-68)):
        O.Q.C.mpd(pieces(O.FRONT,w),H/f'outboard-short-slot-HOLD-{name}.mpd')
    O.Q.C.mpd(pieces(O.FRONT+.25,-68.),H/'outboard-short-slot-REJECTED-early-acquire.mpd')
if __name__=='__main__':main()
