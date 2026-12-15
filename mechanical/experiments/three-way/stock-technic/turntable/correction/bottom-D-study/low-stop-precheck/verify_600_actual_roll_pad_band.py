#!/usr/bin/env python3
"""Reject unbounded radial use of true stock roller's exact thrust lips."""
import json,sys
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from screen_native_upper_thrust_bridge import build,b,bounds
from bottom_D_external_geometry import overlap
def intervals_at_common_bottom(T):
 x=[]
 for tri in T:
  for a,c in zip(tri,np.roll(tri,-1,axis=0)):
   if abs(a[1]+43.6)<1e-7 and abs(c[1]+43.6)<1e-7 and max(abs(a[2]),abs(c[2]))<1e-7 and abs(a[0]-c[0])>1e-8:
    x.append(tuple(sorted((float(a[0]),float(c[0])))))
 q=[]
 for a,c in sorted(x):
  if q and a<=q[-1][1]+1e-7:q[-1][1]=max(c,q[-1][1])
  else:q.append([a,c])
 return q
def main():
 S,_,_=build(56,48)
 q={k:b.mv(S[k],S) for k in ('UB16-top-strike-32123a','UB16-captive-top-axle','UB16-earth-ear-56')}
 lip=intervals_at_common_bottom(q['UB16-top-strike-32123a']);assert len(lip)==2
 x1=bounds(q['UB16-top-strike-32123a'])
 x2=bounds(q['UB16-earth-ear-56'])
 x3=bounds(q['UB16-captive-top-axle'])
 cap_inboard=float(x3[0][0])+.8;ear_inner=float(x2[0][0]);axis_x=40.
 lo,hi=cap_inboard-float(x1[0][0]),ear_inner-float(x1[1][0])
 assert abs(lo+.2)<1e-7 and abs(hi-1.2)<1e-7
 r=[[a-axis_x,c-axis_x] for a,c in lip]
 band=[7.04,7.28]
 any_window=[band[0]-r[0][1],band[1]-r[0][0]]
 all_window=[band[1]-r[0][1],band[0]-r[0][0]]
 def calc(u):return [{'radius_interval_mm':[a+u,h+u],'certified_width_intersection_mm':overlap([a+u,h+u],band)} for a,h in r]
 assert calc(0)[0]['certified_width_intersection_mm']>.2
 assert all(x['certified_width_intersection_mm']==0 for x in calc(hi))
 o={'physicalAcceptance':False,'automaticPoweredRelease':False,'upper_stop_ready':False,'any_new_structural_cut_or_part_modification':False,
    'all_angle_native_coplanar_top_annulus_radius_mm':band,'nominal_32123a_two_lowest_lip_intervals_X_at_Y_minus43p6_and_Z0':lip,
    'candidate_theoretical_axial_roller_travel_with_inboard_shoulder_and_outboard_ear_mm':[lo,hi],
    'ideal_inner_roller_shift_for_any_band_intersection_mm':any_window,'ideal_inner_roller_shift_to_cover_entire_certified_width_mm':all_window,
    'shift_minus_0p2':calc(lo),'shift_zero':calc(0),'shift_plus_1p2':calc(hi),
    'narrow_ring_criterion':'An actual relief pad whose load is confined to the proven band would require total worst radial footprint plus shift at mid R7.16 no more than 0.12 mm in either direction. Current actual stock lips are each 1 mm and their float alone is larger. No physical tolerances assigned or presumed.',
    'true_positive_rejection':'At the physically available +1.2 mm station (outer ear), the inner lowest lip starts at R8.0 and misses all of the certified top ring; outer lip likewise misses. Another face outside the certified ring is not credited. Even nominal lip is not wholly confined to the ring. Do not use friction sleeve or CAD fixed transform to remove float.',
    'native_force_return_separate':'Mock upper two-row bracket through true holes X48 in fix-underpan-right-0/48, but no verified axle sleeve capture, no lower gate, no repeatable install/loaded validation. Current upper stop rejected.'}
 (H/'600-D-actual-32123a-narrow-ring-rejection.json').write_text(json.dumps(o,indent=2)+'\n')
 print(o,flush=True)
if __name__=='__main__':main()
