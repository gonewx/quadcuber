#!/usr/bin/env python3
"""True native mixed geometry for all four mounted pressure paths, not a preload or force certification."""
import json,math
from pathlib import Path
import numpy as np
from native_check import bounds,crossing
import build_wide_rack_full_fit as whole
import verify_rack_action_dual_views as views
from screen_wide_reaction_bridge import candidate
from build_572_four_point_preload_trial import lay,OUT,b
from screen_572_driven_end_bayonets import build as ex_build

def axial_motion(S,M):
    # These two adjuster collars are physically separate. The old 45590
    # bodies are kept in the neutral-model path for full-pose scan and not
    # interpreted as actual deformed rubber in this motion proof.
    L0={
      'low_in':('jaw-rack-right','PICK-low-free-43093','PICK-low-open-force-eye','TAIL-exterior-2L-cross-18651-low','DRV-oem-thin-pawl-low','DRV-pawl-to-first-spring-eye-low'),
      'high_in':('jaw-rack-left','PICK-high-free-43093','PICK-high-open-force-eye','TAIL-exterior-2L-cross-18651-high','DRV-oem-thin-pawl-high','DRV-pawl-to-first-spring-eye-high'),
      'low_adjust':('DRV-adjustable-measure-collar-low-32',),
      'high_adjust':('DRV-adjustable-measure-collar-high-64',),
    }
    scope=[k for k,n in S.items() if n.get('meshId') and n['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion')
           and '45590-neutral' not in k]
    A={k:b.mv(S[k],S) for k in scope};G={k:bounds(v) for k,v in A.items()}
    good=set(M)
    for face in ('left','right'):
        good.add(frozenset(('jaw-rack-'+face,'jaw-12t')))
    motion={k:1 if S[k]['parent']=='jaw-right' else -1 if S[k]['parent']=='jaw-left' else 0 for k in scope}
    focus=set(k for case in L0.values() for k in case)
    mats={}
    for arl,arh in ((1,0),(0,1),(1,1),(1,-1)):
        for lIn,hIn in ((1,0),(0,1),(1,1)):
            dis={}
            for k in scope:
                dis[k]=np.array([int(k in L0['low_in'])*lIn-int(k in L0['high_in'])*hIn,
                                  int(k in L0['low_adjust'])*arl+int(k in L0['high_adjust'])*arh])
            pairs=[];results={}
            for k in focus:
                for j in scope:
                    if k==j or frozenset((k,j)) in good or (j in focus and k>j):continue
                    lo,hi=G[k];a,c=G[j]
                    dx=12*(motion[k]-motion[j]);dr=dis[k]-dis[j]
                    V=[dr[0]*i+dr[1]*q for i in (0,.2) for q in (-.25,.25)]
                    if np.maximum(lo+[min(0,dx),min(V),0]-c,a-hi-[max(0,dx),max(V),0]).max()>-1e-7:continue
                    pairs.append((k,j,dr,dx/12))
            for k,j,ds,d in pairs:
                lo,hi=G[k];a,c=G[j];stop=False
                for travel in np.linspace(0,12,49) if d else [0.]:
                    for drift in (0.,.05,.10,.15,.20) if ds[0] else [0.]:
                        for setpoint in (-.25,-.125,0.,.125,.25) if ds[1] else [0.]:
                            V=np.array([travel*d,drift*ds[0]+setpoint*ds[1],0])
                            if np.maximum(lo+V-c,a-hi-V).max()>-1e-7:continue
                            if witness:=crossing(A[k]+V,A[j]):
                                results[k+' + '+j]={'q_mm':float(travel),'adverse_inward_mm':drift,'collar_adjust_mm':setpoint,'witness_mm':witness}
                                stop=True;break
                        if stop: break
                    if stop: break
            mats[f'{arl},{arh},{lIn},{hIn}']={'narrow_cands':len(pairs),'native_hard_crossing':results}
    return mats

def main():
    S,N,M=lay()
    _,N0,_,_=ex_build()
    M0=candidate()[2]
    P=axial_motion(S,M)
    print('driven-end geometry windows',P,flush=True)
    whole.wide.SWAP=tuple(N+N0)
    A=whole.audit(S,{**M0,**M})
    o=dict(physicalAcceptance=False,automaticPoweredRelease=False,four_physical_nominal_oem_elastomer_mounts=True,actual_signed_restoring_force_measured=False,
           native_instances=sum(1 for n in S.values() if n.get('meshId')),
           true_collar_axial_adverse_out_of_loop_geometry=P,mixed_592_native_poses=A,
           scope='Bent OEM elastic shapes excluded from axial motion proof. Retainer positive pull-out, real loaded force, independent physical catch, wired sensors and exact installed servo remain unmeasured.')
    (OUT/'572-four-point-mixed-motion-proof.json').write_text(json.dumps(o,indent=2)+'\n')
    views.H=OUT;views.lay=lambda:(S,N,M);views.main()
    (OUT/'wide-rack-action-dual-views-proof.json').replace(OUT/'572-four-point-dual-readback-proof.json')
    print('mixed hard crossings',A['strict_nonmating_crossings'],'actual total OEM count',o['native_instances'],flush=True)
if __name__=='__main__':main()
