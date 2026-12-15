#!/usr/bin/env python3
"""Motion scope for the stock servo slot; manufacturer bbox independent and never installed in MPD."""
import json,math,subprocess
from itertools import product
import numpy as np
import build_wide_rack_full_fit as full
import verify_opposed_machine_envelope as cup
from build_geekservo_slot_study import lay,H,b,DOC
from screen_wide_reaction_bridge import candidate
from native_check import crossing

def test_a(S):
    qlo,qhi=DOC['reference_outer_bracket_box_mm']
    X=np.array(list(product(*zip(qlo,qhi))))
    targets=[k for k,n in S.items() if n.get('meshId') and n['parent'] in ('frame','table','crank-root','follower-root','jaw-left','jaw-right')]
    raw=[cup.hull(S[k]) for k in targets]
    JS="""const m=require('./mechanism'),s=m.initial();
let A=[];
for(const jaw of [0,6,12]) for(let i=0;i<181;i++) A.push(m.geom({...s,deckDeg:90,crank:i/2,jaw}));
for(let i=0;i<49;i++) A.push(m.geom({...s,deckDeg:90,crank:90,jaw:i/4}));
console.log(JSON.stringify(A));"""
    poses=json.loads(subprocess.check_output(['node','-e',JS],cwd=b.td,text=True))
    closest=(10000.,None,None)
    ambient={}
    cases={'sampled':len(poses),'closest_nominal_exclusion_AABB':None,'bbox_overlaps_are_unresolved':ambient,'known_servo_outline_only_not_actual_solid':True}
    b.ac.N=S
    for ix,p in enumerate(poses):
        p['jaw_gear']=p['jaw_left']*30/3.2
        c={}
        R,t=b.ac.transform(S['coupler'],c,p)
        B=X@R.T+t
        Lo=B.min(0);Hi=B.max(0)
        for k,a in zip(targets,raw):
            M,z=b.ac.transform(S[k],c,p);T=a@M.T+z
            sep=float(np.maximum(Lo-T.max(0),T.min(0)-Hi).max())
            if sep<closest[0]:closest=(sep,k,ix)
            if sep<=0 and k not in ambient:
                ambient[k]={'gap':sep,'sample':ix,'jaw':p['jaw_left'],'crank':p['crank']}
    cases['closest_nominal_exclusion_AABB']=closest
    return cases

def test_b(S):
    # A nominal housing side reaction (not ear pin force, wire fit, or torque rating).
    ylo,yhi=39.6,56.4
    lo,hi=DOC['housing_center_box_mm']
    X=np.array(list(product(*zip(lo,hi))))
    got={}
    for s in (-1,1):
        def position(t):
            a=s*math.radians(t);R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]])
            c=np.array([0,48,-92]);q=(X-c)@R.T+c
            a=int(np.argmin(q[:,1]));b=int(np.argmax(q[:,1]))
            W=[q[a,1]-ylo,yhi-q[b,1]]
            p=min(range(2),key=W.__getitem__)
            return W[p],('lower' if p==0 else 'upper'),q[[a,b][p]].tolist(),X[[a,b][p]].tolist()
        a,z=0.,3.
        for _ in range(32):
            m=(a+z)*.5
            if position(m)[0]>0:a=m
            else:z=m
        u,k,q,r=position(z)
        got[s]={'free_geometry_roll_deg_at_first_nominal_wall':round(z,6),'wall':k,'corner_moved_world':q,'original_envelope_corner':r,'not_measured':True}
    return got

def main():
    S,N,F=lay()
    _,S0,M0=candidate()
    names=set(N)
    # Call full helper for servo-slot changes only; don't re-judge dual A/P/Q.
    full.wide.SWAP=tuple(names)
    original=full.audit
    o=original(S,{**M0,**F})
    e=test_a(S)
    v={'positive_pivot_geometry':test_b(S),'fixed_frame_window':e,'stock_slot_native_fit':o,
       'has_axial_capture_test':False,'has_identified_physical_sku':False,'physicalAcceptance':False,'automaticPoweredRelease':False}
    (H/'geekservo-slot-motion-proof.json').write_text(json.dumps(v,indent=2)+'\n')
    print({k:z for k,z in v.items() if k!='stock_slot_native_fit'},'strict native',o['strict_nonmating_crossings'],flush=True)
if __name__=='__main__':main()
