#!/usr/bin/env python3
"""Hand-bench rigid swing only, and same native tilted-rack false-seat analysis."""
import json,math,sys
import numpy as np
from native_check import crossing,bounds
from build_oem_preload_bench import H,build,b
from reproduce_geekservo_fixture_rejections import racks as independent_false_seat

def main():
    S,M=build()
    A={k:b.mv(n,S) for k,n in S.items() if n.get('meshId')}
    # No fictitious bent elastomer! Remove those bodies from moving-rigid check.
    exclude=[k for k in A if k.startswith('oem-flex-45590-')]
    moving={
      x:(f'bench-short-lever-{x}',f'bench-lever-end-axle-{x}') for x in (-29,19)}
    stops={}
    for pos,keys in moving.items():
        O=np.array([pos,40,-48])
        for degree in np.linspace(-15,15,61):
            t=math.radians(float(degree));R=np.array([[math.cos(t),-math.sin(t),0.],[math.sin(t),math.cos(t),0.],[0.,0.,1.]])
            for k in keys:
                B=(A[k]-O)@R.T+O
                l,h=bounds(B)
                for i,V in A.items():
                    if i in [*keys,*exclude] or frozenset((k,i)) in M:continue
                    a,q=bounds(V)
                    if np.maximum(l-q,a-h).max()>=-1.e-7:continue
                    z=crossing(B,V)
                    if z is None:continue
                    name=k+' / '+i
                    if name not in stops:
                        stops[name]={'bench_degrees':float(degree),'native_witness_xyz_mm':z}
    anchors=[]
    for degree in (-15,-10,-5,-2.5,0,2.5,5,10,15):
        a=math.radians(degree)
        Y=float(40+8.*math.sin(a))
        L=math.hypot(8.0-8.*math.cos(a),48.-Y)
        anchors.append({'hand_angle_from_reference_deg':degree,'reference_lower_anchor_y_at_free_pose_mm':Y,
                        'unchanged_loaded_rack_seat_centreline_y_mm':48.,
                        'imposed_eye_length_if_axle_held_mm':L,
                        'relative_free_stock_nominal_length_mm':L-8.0,
                        'spring_force_N':None,'pulling_outward_only_if_actually_elastic_no_contact_loss':degree<0})
    neg=independent_false_seat()
    assert neg['-1/0.6mm/-0.75deg']['actual_native_strict_intersections_per_49']==11
    out={'physicalAcceptance':False,'poweredRelease':False,
         'checked_degrees_each_of_two_ends':[-15,15], 'step_deg':.5, 'checked_poses_each':61,
         'strict_native_rigid_collisions_including_wrong_sense':stops,
         'rigid_sweep_deliberately_excluded_any_deformed_elastomer':exclude,'fixture_anchor_stroke':anchors,
         'same_native_false_confirmation_near_zero_free_end_tilt':neg['-1/0.6mm/-0.75deg'],
         'scope':'A test fixture for one rack; mirror fixture for upper rack with physical D/O direction independently verified. Force response, elastic reach, post-fit shaft axial retention and temperature unknown and therefore not permitted for machine use.'}
    (H/'oem-two-end-preload-stroke-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print('very first interference per unique rigid pair',stops,'independent near-only negative',out['same_native_false_confirmation_near_zero_free_end_tilt'],flush=True)
if __name__=='__main__':main()
