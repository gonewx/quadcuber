#!/usr/bin/env python3
"""OEM outboard torque bridge first geometry check; not accepted by construction."""
import json
from pathlib import Path
from itertools import combinations
import numpy as np
from native_check import crossing,bounds
import build_integrated_turntable_candidate as whole
import build_wide_rack_cartridge as wide
b=whole.b;d=b.d
H=Path(__file__).resolve().parent/'wide-full-fit'
QX=[.5,.5,.5,.5]
QY=[-.5,-.5,-.5,.5]
round_Z=d.rot('y',90);round_X=d.I
Z_NX=d.rot('z',90)

def candidate():
    S,*_=whole.lay()
    S,wide_m,_=wide.native(S)
    new=[]
    paired={}
    def B(k,pid,xyz,q=d.I,c=72):
        S[k]=dict(id=k,partId=str(pid),meshId=str(pid)+'.dat',position=list(xyz),quaternion=q,parent='coupler',color=c,includeInBom=True)
        new.append(k)
        return k
    def pair(x,y):paired[frozenset((x,y))]=1
    top=B('reaction-15L-shoulder',32278,(0,64,-76),QX)
    for x in (-24,-16,16,24):
        pin=B(f'reaction-shoulder-pin-{x}',2780,(x,64,-72),round_Z,0)
        pair(pin,top);pair(pin,'wide-crown-rear-64')
    for sign in [-1,1]:
        px=lambda x:x*sign
        own='' if sign>0 else 'left:'
        ear=B(f'reaction-bound-6536-{sign}',6536,(px(48),72,-68))
        pin=B(f'reaction-bound-ear-pin-{sign}',2780,(px(48),64,-72),round_Z,0)
        pair(pin,ear);pair(pin,top)
        dophy=B(f'reaction-outer-top-link-{sign}',32524,(px(104),72,-52),Z_NX)
        upp=B(f'reaction-outer-drive-cross-axle-{sign}',3708,(px(74),72,-68),round_X,0)
        pair(upp,ear);pair(upp,dophy)
        for z in (-68,-36):
            upr=B(f'reaction-upright-{sign}-{z}',40490,(px(96),48,z),QY)
            pair(upr,upp)
            if z==-36:
                j=B(f'reaction-outer-top-3L-pin-{sign}',2780,(px(100),72,z),round_X,0)
                pair(j,dophy);pair(j,upr)
            ax=own+f'guide-8L-{z}'
            S[ax].update(partId='3708',meshId='3708.dat',position=[px(64),24,z])
            new.append(ax)
            pair(ax,upr)
            for k in S:
                if k.startswith(own+'guide-') or k.startswith(own+'hard-stop-') or k.startswith(own+'open-stop-additional-'):
                    if k==ax or S[k].get('partId') not in ('15100','32123a','3713'):continue
                    if S[k]['position'][2]==z:pair(k,ax)
            r=B(f'reaction-lower-retainer-{sign}-{z}','32123a',(px(102),24,z),round_Z,0)
            pair(r,ax)
        r=B(f'reaction-upper-retainer-{sign}','32123a',(px(110),72,-68),round_Z,0)
        pair(r,upp)
    return S,new,{**wide_m,**paired}

def main():
    S,focus,expects=candidate()
    acts={k:b.mv(n,S) for k,n in S.items() if n.get('meshId')}
    limits={k:bounds(v) for k,v in acts.items()}
    hit={};joint={}
    seen=set()
    for i in focus:
        for j in acts:
            pp=frozenset((i,j))
            if i==j or pp in seen:continue
            seen.add(pp)
            a,t=limits[i];l,h=limits[j]
            if np.maximum(a-h,l-t).max()>-1e-7:continue
            if (w:=crossing(acts[i],acts[j])) is not None:
                (joint if pp in expects else hit)[i+' + '+j]=w
    v={'strict_unexpected_HOME':hit,'true_native_pin_axis_witnesses':joint,'physicalAcceptance':False,'servo_case_mounted':False,
       'scope':'Experimental receipt of 8.8 outward datum loads into existing guide crossbars; positive retention, motor reaction at actual ears, angular sweep and loaded design not released.'}
    (H/'wide-reaction-bridge-first-screen.json').write_text(json.dumps(v,indent=2)+'\n')
    print('unexpected',hit,'expected',len(joint),flush=True)
if __name__=='__main__':main()
