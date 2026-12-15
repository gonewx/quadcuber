#!/usr/bin/env python3
"""Test native right-rack fixture substitution, without claiming it is already mounted."""
import json, subprocess
import numpy as np
from native_check import bounds,crossing,gap
import build_rack_fixture as f
c=f.vc;b=f.b

def fixed_old_carriage_hits(nodes,scope):
    stationary={k:v for k,v in nodes.items() if v.get('partId') and v['parent']=='coupler' and k not in scope and k!='jaw-servo'}
    frozen={k:b.mv(n,nodes) for k,n in stationary.items()}
    blocked={}
    for k in scope:
        n=nodes[k]
        home=b.mv(n,nodes)
        travel=np.array([16,0,0]) if n['parent']=='jaw-right' else np.zeros(3)
        l,h=bounds(home)
        for j,z in frozen.items():
            lo,hi=bounds(z)
            if np.maximum(l-hi,lo-h-travel).max()>-1e-6:continue
            if j in ('touch-clamp-left','touch-clamp-right'):categories='external touch sensor placeholder'
            else:categories='retained coupler structure'
            for t in np.linspace(0,16,65) if any(travel) else [0]:
                part=home+[t,0,0] if any(travel) else home
                if gap(part,z) > -1e-6:continue
                w=crossing(part,z)
                if w:
                    blocked[k+' + '+j]={'jaw_travel_mm':float(t),'case':categories,'witness_mm':w}
                    break
    return blocked

def rigid_body_witness(nodes,ids):
    # Cubic head relative to old 4-bar action poses. Overall relative cube result is lower fidelity
    # than a continuous solid mesh proof, but strict interior vertices block release immediately.
    script="""const m=require('./mechanism'),s=m.initial();
const x=a=>m.linkage(a);
const w=(crank,jaw,deckDeg,hold)=>{const h=x(crank);return {pose:m.geom({...s,crank,jaw,deckDeg}),center:hold?[0,...h.center]:[0,0,0],roll:hold?h.roll:90}};
const out={flip:Array.from({length:361},(_,i)=>w(i/4,0,90,true)),release:Array.from({length:65},(_,i)=>w(90,i/4,90,false)),
 recovery:Array.from({length:361},(_,i)=>w(i/4,16,90,false))};
console.log(JSON.stringify(out));"""
    route=json.loads(subprocess.check_output(['node','-e',script],cwd=b.td,text=True))
    raw={k:c.mesh_points(nodes[k],nodes) for k in ids}
    hits={}
    for phase,fs in route.items():
        problems={}
        for ii,f0 in enumerate(fs):
            cc={};p=np.array(f0['center']); rot=np.array(b.d.mat(b.d.rot('x',f0['roll'])))
            for k,P in raw.items():
                Q,v=b.ac.transform(nodes[k],cc,f0['pose'])
                world=P@Q.T+v
                local=(world-p)@rot
                dd=(28-np.abs(local)).min(1)
                h=int(np.argmax(dd)); penetration=float(dd[h])
                if penetration>1e-5 and not (k.startswith('vertical-1-tyre-') and phase in ('flip','release') and penetration<=.225):
                    if penetration>problems.get(k,{}).get('depth_mm',0):
                        problems[k]={'sample':ii,'depth_mm':round(penetration,6),'world_mm':world[h].round(6).tolist()}
        hits[phase]=problems
    return hits

def main():
    nodes,moving,frame,_,_,meta=f.build()
    scope=moving+frame
    active_geometry=c.sweep(nodes,scope)
    fixed=fixed_old_carriage_hits(nodes,scope)
    cube=rigid_body_witness(nodes,scope)
    deps=[('input-pin-64','coupler-post-64-0'),('input-link-64','coupler-post-64-0'),('follower-pin-72','coupler-post-64--16'),('input-pin--64','coupler-post--64-0')]
    upstream={'+'.join(p):crossing(b.mv(nodes[p[0]],nodes),b.mv(nodes[p[1]],nodes)) for p in deps}
    assert all(upstream.values()),upstream
    floor=min(float(bounds(b.mv(nodes[k],nodes))[0][1]) for k in scope)
    result={'scope':'Right linked and guideload fixture substituted in the frozen kinematic coordinate frame; source is unchanged. No physical mounting or electronics acceptance.',
            'legacy_wrong_axis_home_exact_witnesses_mm':upstream,
            'vs_cup_and_corrected_EV3':active_geometry,
            'either_direction_bottom_layer_y_gap':{'fixture_min_world_y_mm':floor,'turned_lower_layer_max_world_y_mm':-28/3,'continuous_vertical_gap_mm':floor+28/3},
            'retained_fixed_carriage_strict_witnesses':fixed,
            'nominal_56_cube_strict_interior_witnesses':cube, 'physicalAcceptance':False}
    (b.here/'rack-fixture-machine-screen.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('versus cup',[(key,x['min_sample_AABB_mm'],len(x['native_crossings']),list(x['native_crossings'].items())[:2]) for key,x in active_geometry.items()])
    print('retained fixed',fixed);print('cube',cube)
if __name__=='__main__':main()
