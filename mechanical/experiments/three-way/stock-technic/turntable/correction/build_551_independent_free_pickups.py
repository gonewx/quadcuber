#!/usr/bin/env python3
"""An actual outward stock rack pickup on each moving side, with separate outer guide supports."""
import csv,json,math
from collections import Counter
import numpy as np
from native_check import bounds,crossing
from screen_551_independent_preload_lanes import H,b,d,f
from build_geekservo_positive_zlock import build as base

def layout():
    S,_,old_m,_=base()
    added=[];removed=[];op={**old_m}
    Q=d.rot('y',90)
    def put(k,p,xyz,r,parent):
        S[k]=f(p,xyz,r,parent,k);added.append(k);return k
    def drop(k):del S[k];removed.append(k)
    def fit(i,j):op[frozenset((i,j))]='listed original round clip, press fit or guided collar'
    # Relocate, rather than blindly remove, each bearing support that the outward pin crosses.
    for y,a,z in ((32,-16,-8),(64,16,8)):
        drop(f'wide-crown-smooth-pin-{a}-{y}')
        drop(f'wide-crown-body-tie-{z}-{y}')
        # The right upper relocated stake and the old z=-72 reaction shoulder stake
        # overlap in the shared native rear beam. One true 3L pin ties three plates.
        if y==64:
            drop('reaction-shoulder-pin-16')
            op={k:v for k,v in op.items() if 'reaction-shoulder-pin-16' not in k}
            h=put(f'PICK-replaced-stock-tie-{a}-{y}',6558,[a,y,-68],Q,'coupler')
            fit(h,'reaction-15L-shoulder')
        else:
            h=put(f'PICK-replaced-stock-tie-{a}-{y}',2780,[a,y,-64],Q,'coupler')
        p=put(f'PICK-relocated-round-crown-{z}-{y}',3673,[z,y,-56],Q,'coupler')
        for k in (f'wide-crown-centre-{y}',f'wide-crown-rear-{y}'):fit(h,k)
        fit(p,f'wide-crown-centre-{y}')
    drop('wide-crown-smooth-pin-24-64')
    for side,jaw,rack,x,Y0,Y1,turn in (
      ('low','jaw-right','jaw-rack-right',-29,35.2,31.2,-90),
      ('high','jaw-left','jaw-rack-left',29,60.8,64.8,90)):
        p=put(f'PICK-{side}-free-43093',43093,[x,Y0,-52],d.rot('z',turn),jaw)
        fit(p,rack)
        # Cross block's X-native eye is now Y, and exterior lane branches away
        # from the driven pin. Its 8mm axial thickness sets the eye face (not a cut shim).
        a=put(f'PICK-{side}-open-force-eye',6536,[x,Y1,-52],d.rot('z',turn),jaw)
        fit(p,a)
    return S,added,removed,op

def scan(S,N,M):
    keys=[k for k,n in S.items() if n.get('partId') and n['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion')]
    A={k:b.mv(S[k],S) for k in keys};B={k:bounds(V) for k,V in A.items()}
    def s(k):
        n=S[k]['parent']
        return 1. if n=='jaw-right' else -1. if n=='jaw-left' else 0.
    jobs={}
    for i in N:
        for j in A:
            if i==j or frozenset((i,j)) in jobs:continue
            dv=s(i)-s(j)
            a,bound=B[i];c,d0=B[j]
            if np.maximum(a+[min(0,dv*12),0,0]-d0,c-bound-[max(0,dv*12),0,0]).max()>=-1.e-7:continue
            jobs[frozenset((i,j))]=(i,j,dv)
    got={};bad={}
    for pair,(i,j,f) in jobs.items():
        for q in np.linspace(0.,12.,49) if f else [0.]:
            if (w:=crossing(A[i]+[q*f,0,0],A[j])) is not None:
                (got if pair in M else bad)[i+' + '+j]={'qmm':float(q),'witness':w}
                break
    C=[]
    lo=[k for k in keys if k.startswith(('PICK-relocated-round-crown','wide-crown-smooth-pin')) and k.endswith('-32')]
    hi=[k for k in keys if k.startswith(('PICK-relocated-round-crown','wide-crown-smooth-pin')) and k.endswith('-64')]
    for j,sn,ts in [('jaw-rack-right',1,lo),('jaw-rack-left',-1,hi)]:
        W=[]
        for q in np.linspace(0,12,121):
            V=A[j]+[q*sn,-.02*sn,0.]
            W.append([k for k in ts if crossing(V,A[k]) is not None])
        C.append({'rack':j,'signed_virtual_outward_mm':-.02*sn,'native_separately_bearing_stations':ts,
            'minimum_contact_supports_per_121_sampled_q':min(map(len,W)),
            'count_of_unsupported_poses':sum(len(a)<2 for a in W)})
    return got,bad,C,len(jobs)
def main():
    S,N,R,M=layout();C,F,SUP,nb=scan(S,N,M)
    H.mkdir(exist_ok=True)
    o={'physicalAcceptance':False,'automaticPoweredRelease':False,'new_stock':N,'baseline_removed':R,'old_551_retained':True,
       'free_end_eyes_are_mounted_not_preloaded':True,'narrow_local_pairs':nb,'native_press_fits':C,'strict_unexpected':F,
       'actual_stock_crown_probe_witnesses':SUP,'scope':'No new actual elastic mount or measured force. Tests physical shape of independent external cross eye pickups, not yet revised mixed-cage sweep.'}
    (H/'551-free-end-pickup-prototype-proof.json').write_text(json.dumps(o,indent=2)+'\n')
    O=[];K=set(S)
    def visit(k):
        if k not in K:return
        if S[k]['parent']:visit(S[k]['parent'])
        O.append(S[k]);K.remove(k)
    for k in sorted(K):visit(k)
    b.b.write_mpd(O,b.b.joints(),b.ac.RAW,H/'551-free-end-pickup-prototype.mpd',{})
    with (H/'551-free-end-pickup-added-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['original','count']);w.writerows(sorted(Counter(S[k]['partId'] for k in N).items()))
    print('real outside free eyes results',o,flush=True)
if __name__=='__main__':main()
