#!/usr/bin/env python3
"""Continuous projection counterexample for front-only OEM receiving surfaces."""
import json
from build_600_front_release_cradle import build, poses,b,OUT
from native_check import bounds
from build_551_return_cup_keeper import cube_box

def evidence():
    S,_,_,L,U=build()
    lower={k:float(bounds(b.mv(S[k],S))[0][2]) for k in (L,U)}
    rows=poses()['held_flip']
    examples=[]
    for i,w in [(3,-.10),(60,-4.),(90,-8.),(150,-16.)]:
        pose=rows[i];_,hi,_=cube_box(pose['c'],pose['r'])
        z=float(hi[2]);gap=min(lower.values())-z-w
        assert gap>.05, (i,w,gap)
        examples.append({'sample_index':i,'four_bar_input_deg':i/2,
                         'original_cube_max_Z_mm':z,'applied_rearward_offset_Z_mm':w,
                         'separating_Z_gap_mm_all_Y':gap})
    return {'physicalAcceptance':False,'automaticPoweredRelease':False,
            'no_actual_loss_dynamics_claimed':True,
            'native_receiver_meshes_min_Z_mm':lower,
            'witness_static_cube_projection_case':examples,
            'proof':'The upper/lower guard receiving surface triangles all lie at or ahead of the reported minimum Z. Fixed-pitch cube AABB max Z is exact for the nominal six flat faces; pure falling translation along Y cannot change that coordinate. A positive separation certifies that the cube cannot touch either receiver at any fall distance for this frozen adverse state, independent of sampling along Y. Original cup/other structure are not included and not inferred.'}

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    a=evidence();print(a)
    (OUT/'600-front-oem-cradle-axial-loss-counterexample.json').write_text(json.dumps(a,indent=2)+'\n')
