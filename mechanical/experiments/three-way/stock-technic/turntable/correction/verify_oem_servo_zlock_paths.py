#!/usr/bin/env python3
"""Native axial stop faces, removable gate path, and stock frame motion. No true servo body asserted."""
import json
import numpy as np
from native_check import bounds,crossing,gap
import build_wide_rack_full_fit as whole
from build_geekservo_positive_zlock import build,H,b,EAR_REF,NOSE_RADIUS
from build_geekservo_slot_study import DOC
from screen_wide_reaction_bridge import candidate
def clip(X,a,v,k):
    if not len(X):return []
    E=[]
    for p,q in zip(X,X[1:]+X[:1]):
        P=p[a]*k>=v*k-1.e-9
        Q=q[a]*k>=v*k-1.e-9
        if P:E.append(p)
        if P!=Q:
            u=v-p[a]
            E.append(p+((q-p)*u/(q[a]-p[a])))
    return E
def area(T,x0,x1,y0,y1,z):
    V=T[(np.abs(T[:,:,2]-z)<1.e-6).all(1)];count=0.;Q=[]
    for t in V:
        K=list(t[:,:2])
        for a,x,k in [(0,x0,1),(0,x1,-1),(1,y0,1),(1,y1,-1)]:
            K=clip(K,a,x,k)
        if len(K)>=3:
            a=abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(K,K[1:]+K[:1])))/2.
            if a>1.e-10:Q.append(a);count+=a
    return count,len(Q)
def analyze(S,keys,M,rear):
    V={k:b.mv(n,S) for k,n in S.items() if n.get('meshId')}
    AABB={k:bounds(t) for k,t in V.items()}
    caps={}
    for k in keys:
        if 'positive-stop' not in k:continue
        side=S[k]['position'][0]>0
        x0,x1=(8,16) if side else (-24,-16)
        yy=S[k]['position'][1]
        y0,y1=(48.8,56) if yy>48 else (40,47.2)
        l,h=bounds(V[k]);zz=h[2] if 'rear' in k else l[2]
        a,n=area(V[k],x0,x1,y0,y1,zz)
        diff=EAR_REF[0]-zz if 'rear' in k else zz-EAR_REF[1]
        caps[k]=dict(stock_face_z=float(zz),conditional_drawing_rectangular_contact_area_mm2=round(a,5),
                     contributing_native_flat_face_triangles=n,nominal_travel_before_contact_mm=round(float(diff),5),
                     not_verified_actual_ear_shoulder_or_force=True)
    pin=[k for k in rear if 'removable-anchor' in k]
    gate=[k for k in rear if k not in pin]
    output={}
    for phase,W,removed in (('pull_all_four_anchor_pins_by_Z_first',pin,[]),
                            ('pull_stock_gate_modules_after_pins_removed',gate,pin)):
        fixed=[k for k in V if k not in W+removed]
        errors={}
        for i in W:
            for j in fixed:
                if phase.startswith('pull_all') and frozenset((i,j)) in M:continue # intended sleeve until clear
                lo,hi=AABB[i];u,v=AABB[j]
                if np.maximum(lo+[0,0,-16]-v,u-hi).max()>=-1.e-7:continue
                for delta in np.linspace(0.,-16.,65):
                    move=np.array([0,0,delta])
                    if np.maximum(lo+move-v,u-hi-move).max()>=-1.e-7:continue
                    w=crossing(V[i]+move,V[j])
                    if w is not None:
                        errors[f'{i} + {j}']={'retract_Z_mm':float(delta),'native_witness_mm':w}
                        break
        output[phase]={'native_candidate_crossings':errors,'checked_each_0p25mm':65}
    return caps,output
def main():
    S,N,M,R=build()
    C,E=analyze(S,N,M,R)
    print('axial face and stock withdrawal sweep:',C,E,flush=True)
    # Do not re-evaluate earlier stock against itself or score named press fits as collisions.
    _,_,earlier=candidate()
    whole.wide.SWAP=tuple(N)
    o=whole.audit(S,{**earlier,**M})
    a={'physicalAcceptance':False,'automaticPoweredRelease':False,'stock_hard_contacts_native_faces_vs_interpreted_ear_boxes':C,
       'detached_rear_fixing_sequence':E,'stock_pose_dynamic_proof':o,'factory_drawing':DOC['source'],
       'scope':'Original stock only. Rear toe modules and original friction pins slide out without an actuator command.',
       'beyond_scope':'Published ear outline, cable routing, actual 4-lug contact, 3-actuator loads, joins and retention measurements remain unresolved.'}
    (H/'oem-servo-zlock-motion-proof.json').write_text(json.dumps(a,indent=2)+'\n')
    print('capacitive logical positive patches',C,flush=True)
    print('removal',E,'motion strict crossings',o['strict_nonmating_crossings'],flush=True)
if __name__=='__main__':main()
