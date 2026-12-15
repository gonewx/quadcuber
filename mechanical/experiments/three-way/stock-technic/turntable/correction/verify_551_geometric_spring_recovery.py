#!/usr/bin/env python3
"""Two physically separate mounted free-end springs. Does not infer rubber strain/force."""
import json,math
import numpy as np
from native_check import bounds,crossing
import build_wide_rack_full_fit as whole
import verify_rack_action_dual_views as views
from screen_wide_reaction_bridge import candidate
from screen_oem_preload_on_moving_carriers import model,H,b
from build_551_independent_free_pickups import layout

def sweep(S,MA):
    keys=[k for k,n in S.items() if n.get('meshId') and n['parent'] in ('jaw-left','jaw-right','jaw-pinion','coupler')]
    A={k:b.mv(S[k],S) for k in keys};B={k:bounds(V) for k,V in A.items()}
    mov={'LOW':('LOW-OEM-2L-adjuster','LOW-spring-anchor-cross'),'HIGH':('HIGH-OEM-2L-adjuster','HIGH-spring-anchor-cross')}
    P={'LOW':np.array([-45.,24.,-52.]),'HIGH':np.array([45.,72.,-52.])}
    s={k:1 if S[k]['parent']=='jaw-right' else -1 if S[k]['parent']=='jaw-left' else 0 for k in keys}
    body=set(mov['LOW']+mov['HIGH'])
    delta=[]
    data={}
    for label,x,y in [('lower_only',1.,0.),('upper_only',0.,1.),('both_in_phase',1.,1.),('both_opposite',1.,-1.)]:
      bad={};spread=set();count=0;steps=np.linspace(-.25,.25,41)
      for dY in steps:
        state={}
        for side,members in mov.items():
            lo=side=='LOW';m=x if lo else y
            a0=math.asin(.8/8.)
            a1=math.asin((.8+(m*dY))/8.)
            change=-(a1-a0)
            R=np.array([[math.cos(change),-math.sin(change),0],[math.sin(change),math.cos(change),0],[0,0,1]])
            for k in members:
                state[k]=(A[k]-P[side])@R.T+P[side]
                if dY in (-.25,.25):
                    delta.append(dict(mode=label,side=side,applied_mm=float(m*dY),amount_degrees=math.degrees(change)))
        for i in sorted(body):
          l,h=bounds(state[i])
          for j in keys:
            if i==j or (j in body and i>j) or '45590-neutral' in j or frozenset((i,j)) in MA:
                continue
            u,v=bounds(state[j]) if j in body else B[j]
            dv=s[i]-s[j]
            if np.maximum(l+[min(0,12*dv),0,0]-v,u-h-[max(0,12*dv),0,0]).max()>=-1e-7:continue
            count+=1
            spread.add(i+' / '+j)
            for q in np.linspace(0,12,49) if dv else [0.]:
                V=state[i]+[q*dv,0,0]
                Ti=state[j] if j in body else A[j]
                lo0,hi0=l+[q*dv,0,0],h+[q*dv,0,0]
                if np.maximum(lo0-v,u-hi0).max()>=-1e-7:continue
                if w:=crossing(V,Ti):
                    bad.setdefault(i+' / '+j,{'virtual_mm':float(dY),'q_mm':float(q),'witness_mm':w})
                    break
      data[label]={'narrow_unique_pairs':len(spread),'narrow_exposed_states':count,'strict_mixed':bad}
    return {'extent_in_out_mm':[-.25,.25],'increment_per_endpoint_mm':.0125,'check_jaw_open_mm':[0.,12.],
            'mode_cases':data,'signed_actual_lever_angles_relative_to_native_plane':delta,
            'excludes_deformed_rubber_mesh':True,'both_mounted_free_ends_only':True}
def main():
    H.mkdir(exist_ok=True)
    S,N,M=model()
    F=sweep(S,M)
    print('geometric spring carrier in/out',F['mode_cases'],flush=True)
    whole.wide.SWAP=tuple(N)
    _,_,prior=candidate()
    f=whole.audit(S,{**prior,**M})
    data={'physicalAcceptance':False,'automaticPoweredRelease':False,'native_units':sum(n.get('partId') is not None for n in S.values()),
          'adjuster_detent_and_actual_power_off_restoring_force_measured':False,
          'driven_end_springs_installed':False,'neutral_native_rigid_pose_proof':f,'independent_free_end_theoretical_stroke':F}
    (H/'551-moving-carrier-preload-full-proof.json').write_text(json.dumps(data,indent=2)+'\n')
    print('native complete and both-free-only',data['native_units'],f['strict_nonmating_crossings'],flush=True)
    views.H=H;views.lay=lambda:(S,N,M)
    views.main()
    (H/'wide-rack-action-dual-views-proof.json').replace(H/'551-moving-spring-dual-views-proof.json')
if __name__=='__main__':main()
