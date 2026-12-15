"""Virtual axial retreat bounds and sparse F/R contact witnesses, not stock CAD."""
import argparse
from pathlib import Path
import json
import sys
import numpy as np
import b5_head as M

HERE=Path(__file__).resolve().parent
def limits():
    M.assets(); C=M.B.C
    ring=C.mesh('18938.dat')*.4
    ring_true=list(ring.max(axis=(0,1))-ring.min(axis=(0,1)))
    x=min(float(p['triangles_mm'][...,0].min()) for p in M.parts('R',1,45.))
    return dict(ring_18938_size_mm=ring_true,R_b5_fully_open_min_native_world_X_mm=x,
        no_cube_face_overlap_retreat_lower_mm=28.-x,face_margin_1mm_retreat_lower_mm=29.-x,
        modular_test_retreat_mm=16.,
        hard_support_note='No source shaft/OPV gear/guide moves as modeled here. Any implied new telescoping joint is an unbuilt study, not approval.',
        operational_resolution=dict(
          mechanical_load='Dual co-rotating pads actively orbit the cube face center together; stationary arm brake path must remain engaged until independent holders confirm both target support contacts.',
          modes=['TRAY support, vertical pair confirm','Opposite vertical pair holds cube and same-axis active R moves only target face',
                 'Stop roll, verify counterpart still supports before increasing jaw clearance',
                 'After sufficient clearance verify axial park reached (geometry/feedback, not pulse count); then empty roll/return',
                 'Stop roll and approach along face axis only when receiving face support safe; no internally counted turn before measured completion.'],
          forbidden=['90-degree horizontal stationary gripper bearing across the target face layer','Opening further against 30-degree backed mechanical stop','Changing firmware or claiming a virtual translated mesh models a true moving carrier','Releasing the last valid support pair or changing two loaded degrees freely']))
def sampled(sweep_tools):
    sys.path.insert(0,str(sweep_tools))
    import sweep_assembly as tree
    def stockboxes(arm,opening,angle,include_fixed):
        return [(p,p['triangles_mm'].min(axis=(0,1)),p['triangles_mm'].max(axis=(0,1)))
                for p in M.parts(arm,opening,angle,include_fixed=include_fixed)]
    ref=stockboxes('F',0.,0.,True)
    stator=[x for x in stockboxes('R',0.,0.,True) if not x[0]['rotating']]
    results=[]
    for label,d in [('existing',0.),('virtual_full_head_16',16.),('virtual_nose_only_16',16.)]:
        for a in (90.,75.,60.,45.,30.,15.,0.):
            state=stockboxes('R',1.,a,False)
            row={'study':label,'phi_deg':a,'W_orientation':'F stays vertical 0 deg','crossings':{},'first_witness_mm':{}}
            for k,m in [('F complete static',ref),('R own stator',stator)]:
                pairs=[]
                for p,l,h in state:
                    shift=np.array([d,0.,0.]) if label=='virtual_full_head_16' or (
                        label=='virtual_nose_only_16' and p['group']=='stock-front' and 'short-backbone' not in p['id']) else np.zeros(3)
                    for q,x,y in m:
                        if np.min(np.minimum(h+shift,y)-np.maximum(l+shift,x))<=1e-5:
                            continue
                        found=tree.mesh_cross(p['triangles_mm']+shift,q['triangles_mm'])
                        if found:
                            pairs.append(([p['id'],q['id']],found[0].tolist()))
                row['crossings'][k]=len(pairs)
                row['first_witness_mm'][k]=pairs[0] if pairs else None
            results.append(row)
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sweep-tools',type=Path,default=HERE.parent.parent/'two')
    p.add_argument('--output',type=Path,default=HERE/'axial-stage-geometry.json')
    p.add_argument('--stress',action='store_true')
    a=p.parse_args();g=limits()
    if a.stress:g['sparse_collision_comparison']=sampled(a.sweep_tools)
    t=a.output.with_suffix('.tmp'); t.write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n');t.replace(a.output)
