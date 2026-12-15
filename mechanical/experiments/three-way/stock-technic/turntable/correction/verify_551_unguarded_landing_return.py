#!/usr/bin/env python3
"""Actual OEM receiving cup and immutable 56 mm cage; still no proof of caught loss while airborne."""
import json,math,subprocess
import numpy as np
from scipy.spatial import ConvexHull
from build_551_return_cup_keeper import cube_box,exact_box_tri,H
from build_geekservo_positive_zlock import build,b
from native_check import bounds
from verify_opposed_machine_envelope import hull
def contact_hull(S):
    P=[];details={}
    for k,n in S.items():
        if n['parent']!='table' or not k.startswith('seat-') or n['partId']!='32524':continue
        A=b.mv(n,S,{'table':90})
        lo,hi=bounds(A)
        at=A[(abs(A[:,:,1]+28)<1.e-6).all(1)][:,:,[0,2]]
        # Keep only exact native top facets inside nominal cube XY footprint
        # to conservatively characterize the in-plane support polygon.
        good=[]
        for tri in at:
            if abs(tri).max()<=28.+1e-6:
                good.extend(tri.tolist())
        details[k]={'exact_native_flat_y_mm':float(hi[1]),'fully_in_cube_footprint_top_facets':len(good)//3}
        P.extend(good)
    poly=ConvexHull(np.array(P))
    eq=poly.equations
    return {'stock_member_evidence':details,
            'projected_centre_hull_margin_mm':float((-eq[:,-1]).min()),
            'support_hull_XZ_vertices':[P[i] for i in poly.vertices],
            'physical_feet_stiffness_proved':False,
            'scope':'Conservative convex hull of contained native Y=-28 top triangles of existing physical tray seats at fixed yaw90. Actual unmeasured friction, unloading dynamics, fall, and ballistic retention not inferred.'}
def main():
    H.mkdir(exist_ok=True)
    S,*_=build()
    JS="""const e=require('./mechanism'),s=e.initial();
let X={};
const path=(N,f)=>Array.from({length:N+1},(_,i)=>e.geom({...s,...f(i/N)}));
X.handoff_while_seated=path(48,t=>({crank:90,deckDeg:90,jaw:12*t}));
X.retreat_from_real_seated_cube=path(360,t=>({crank:90*(1-t),deckDeg:90,jaw:12}));
const reach=Array.from({length:901},(_,i)=>e.linkage(i/10));
console.log(JSON.stringify({X,reach}));"""
    data=json.loads(subprocess.check_output(['node','-e',JS],cwd=b.td,text=True))
    R={k:hull(n) for k,n in S.items() if n.get('meshId') and n['parent'] in ('jaw-left','jaw-right','jaw-pinion','coupler','crank-root','follower-root')}
    Q=cube_box([0,0,0],0)
    W={}
    b.ac.N=S
    for phase,rows in data['X'].items():
        hits={};tyre={};tally=0
        for i,p in enumerate(rows):
            p['jaw_gear']=p['jaw_left']*30/3.2
            T={}
            for k,h in R.items():
                A,u=b.ac.transform(S[k],T,p);ext=h@A.T+u
                l,v=ext.min(0),ext.max(0)
                if np.maximum(l-Q[1],Q[0]-v).max()>=-1.e-7:continue
                tally+=1
                if k in hits or k in tyre:continue
                q=exact_box_tri(b.mv(S[k],S,p),Q)
                if q is not None:
                    (tyre if i==0 and phase=='handoff_while_seated' and 'tyre' in k else hits)[k]={'sample':i,'witness_mm':q,'jaw':p['jaw_left']}
        W[phase]={'native_cube_crossings':hits,'initial_native_tyre_touch':tyre,'samples':len(rows),'shape_narrow_candidates':tally}
    xyz=np.array([t['center'] for t in data['reach']])
    corner=np.array([p for t in data['reach'] for p in cube_box([0,*t['center']],t['roll'])[2]])
    drop={'phase_samples':len(xyz),
          'static_vertical_drop_held_pose_start_projection_XZ_mm':[corner[:,[0,2]].min(0).tolist(),corner[:,[0,2]].max(0).tolist()],
          'unconstrained_orientation_launch_sphere_min_projection_if_lateral_velocity_ignored_XZ_mm':[
              [-math.sqrt(3)*28,float(xyz[:,1].min())-math.sqrt(3)*28],
              [math.sqrt(3)*28,float(xyz[:,1].max())+math.sqrt(3)*28]],
          'X_Z_velocity_rebound_vertical_catch_depth_and_load_unknown':True}
    output={'physicalAcceptance':False,'hardwareCommand':False,'closure_success_contains_no_sticker_update':True,
        'actual_condition_is_already_seated_and_closed_catch_reported_not_proved':True,
        'stock_receiving_surface':contact_hull(S),'complete_open_return_sweeps':W,
        'in_flight_loss_requires_independent_protected_drop_receiver':drop}
    (H/'551-original-cup-seated-return-proof.json').write_text(json.dumps(output,indent=2)+'\n')
    print('actual stock top tray',output['stock_receiving_surface'],'return sample',W,'held drop',drop,flush=True)
if __name__=='__main__':main()
