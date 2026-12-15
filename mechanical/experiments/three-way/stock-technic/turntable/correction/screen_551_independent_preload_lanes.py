#!/usr/bin/env python3
"""Stock 551 rack pickup alternatives and four split-Z pressure nose candidates, not a drive or mounted spring."""
from pathlib import Path
import json,math
import numpy as np
from native_check import bounds,gap,crossing
from build_geekservo_positive_zlock import build,b
H=Path(__file__).resolve().parent/'geekservo-fit'/'combined-preload'
d=b.d
def f(part,xyz,q,parent,k):
    return dict(id=k,parent=parent,partId=str(part),meshId=str(part)+'.dat',position=list(xyz),quaternion=q,includeInBom=True,color=72)
def opts(S):
    return {q:{('lower_free' if i==1 else 'upper_free'):
      f(43093,[i*-29,(43.2 if i>0 else 52.8) if q=='in' else (35.2 if i>0 else 60.8),-52],
        d.rot('z',90*i if q=='in' else -90*i),'jaw-right' if i>0 else 'jaw-left',
        f'trial-{q}-{"lower" if i>0 else "upper"}') for i in (1,-1)} for q in ('in','out')}
def pose(q):return {'jaw_right':q,'jaw_left':q,'jaw_gear':q*30/3.2}
def pins(S):
    options=opts(S)
    alln={**S,**{v['id']:v for k,o in options.items() for v in o.values()}}
    look={k:b.mv(n,alln) for k,n in alln.items() if n.get('partId') and n['parent'] in ('jaw-left','jaw-right','coupler')}
    B={k:bounds(V) for k,V in look.items()};out={}
    def s(n):return 1. if n['parent']=='jaw-right' else -1. if n['parent']=='jaw-left' else 0.
    for key,v in options.items():
        focus=[n['id'] for n in v.values()]
        bad={};fit={}
        pairs=set()
        for i in focus:
            for j in look:
                if i==j or (j.startswith('trial-') and j not in focus):continue
                ix=frozenset((i,j))
                if ix in pairs:continue
                pairs.add(ix)
                me=alln[i];partner=alln[j]
                factor=s(me)-s(partner)
                L,U=B[i];a,t=B[j]
                if np.maximum(L+[min(0,12*factor),0,0]-t,a-U-[max(0,12*factor),0,0]).max()>-1e-7:continue
                exact_own_rack=j in ('jaw-rack-left','jaw-rack-right') and me['parent']==partner['parent']
                for q in np.linspace(0.,12.,49) if factor!=0 else [0.]:
                    z=look[i]+[q*factor,0,0]
                    if (w:=crossing(z,look[j])) is not None:
                        (fit if exact_own_rack else bad)[i+' + '+j]={'q_mm':float(q),'xyz_local_mm':w}
                        break
        out[key]={'strict_nonmating_native_witnesses':bad,'own_RACK_round_pin_intent':fit,'pose_count_per_moving_pair':49}
    return out
def nose_trial(S):
    # One 16-mm rail made from two 1L bush profiles at each separate endpoint station.
    # Long axis X. Separate Z lanes need not cross or share a load-bearing yoke.
    NN={}
    for si in (1,-1):
        y=48.-si*1.25
        z=-47.9 if si>0 else -56.1
        for end,sx in [('free',-si),('driven',si)]:
            for k,xx in enumerate((21,29)):
                name=f'nose-{"low" if si>0 else "high"}-{end}-{k}'
                NN[name]=f(3713,[sx*xx,y,z],d.rot('y',90),'coupler',name)
    ALL={**S,**NN}
    base={k:b.mv(n,ALL) for k,n in ALL.items() if n.get('partId') and n['parent'] in ('jaw-left','jaw-right','coupler')}
    B={k:bounds(v) for k,v in base.items()}
    RR={'nose-low-free':'jaw-rack-right','nose-high-free':'jaw-rack-left','nose-low-driven':'jaw-rack-right','nose-high-driven':'jaw-rack-left'}
    capture={}
    def factor(k):return 1 if ALL[k]['parent']=='jaw-right' else -1 if ALL[k]['parent']=='jaw-left' else 0
    possible={}
    for k in NN:
        A,C=B[k]
        for j in base:
            if k==j or (j in NN and k>j):continue
            a,c=B[j]
            g=12*factor(j)
            if np.maximum(A-c-[max(0,g),0,0],a+[min(0,g),0,0]-C).max()>-1e-7:continue
            possible[(k,j)]=RR[k.rsplit('-',1)[0]]==j
    for v in (0.0,.025,.050,.1,.20,.25):
        t={o:[] for o in RR};hits={}
        for q in np.linspace(0.,12.,49):
            local={k:base[k]+[0.,(-1 if 'low' in k else 1)*v,0.] for k in NN}
            touched=set()
            for (k,j),intention in possible.items():
                other=local[j] if j in local else base[j]+[q*factor(j),0,0]
                if (w:=crossing(local[k],other)) is not None:
                    if intention:touched.add(k.rsplit('-',1)[0])
                    elif (k,j) not in hits:hits[k,j]={'q_mm':float(q),'witness_mm':w}
            for name in RR:
                if name in touched:t[name].append(float(q))
        capture[str(v)]={'own_nominal_boss_intersections_not_force':{k:len(x) for k,x in t.items()},
                        'other_native_strict_crossings':{k+' + '+j:r for (k,j),r in hits.items()}}
    # Conditional evidence only; scalar thickness management and axis/retainer undemonstrated.
    return capture
def main():
    H.mkdir(exist_ok=True)
    S,*_=build()
    P=pins(S)
    print('trial pickup native',P,flush=True)
    N=nose_trial(S)
    A={'part_count_baseline':sum(1 for k,n in S.items() if 'partId'in n),
       'pin_pickup_options':P,'independent_sleeve_patches_unmounted':N,
       'minimum_candidate_stroke_for_pointwise_fixture_mm':.25,'motion_allowance_not_actual_rack_permitted_mm':.2,
       'independent_sensor_max_u_mm_for_initial_trial':.05,'hinge_8mm_min_candidate_deflection_deg':math.degrees(math.asin(.25/8)),
       'rotation_contact_bearing_bodies_added_to_production':False,
       'physicalAcceptance':False,'automaticPoweredRelease':False,
       'scope':'Native 551 part screening of opposite pickup topology and split-Z unmounted sleeve locations. Own rack controlled penetration is a geometric probe only, never a physical command or a stiffness/holding force prediction.'}
    (H/'551-independent-preload-lane-proof.json').write_text(json.dumps(A,indent=2)+'\n')
    print('sleeve candidate own/other counts',[(z,p['own_nominal_boss_intersections_not_force'],len(p['other_native_strict_crossings'])) for z,p in N.items()],flush=True)
if __name__=='__main__':main()
