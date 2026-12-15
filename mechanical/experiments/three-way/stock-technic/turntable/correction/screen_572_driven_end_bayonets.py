#!/usr/bin/env python3
"""Actual candidate exterior 18651 coupled drive eyes on the 572 OEM study. Not a force or powered release."""
from collections import Counter
from pathlib import Path
import csv,json
import numpy as np
from native_check import crossing,bounds
import screen_oem_preload_on_moving_carriers as base
from screen_551_independent_preload_lanes import H,b,d,f
OUT=H/'drive-end-n2'

def build():
    S,_,MA=base.model()
    N=[];D=[];M={**MA}
    Q=d.rot('y',90)
    def put(name,part,xyz,q=d.I,parent='coupler'):
        assert str(part)+'.dat' in b.ac.RAW,part
        S[name]=f(part,xyz,q,parent,name);N.append(name);return name
    def drop(k):del S[k];D.append(k)
    def fit(x,j):M[frozenset((x,j))]='designed true stock engagement; no fit force assumed'
    for y,a,z,obsolete in ((32,16,8,()),(64,-16,-8,('wide-crown-smooth-pin--24-64',))):
        drop(f'wide-crown-smooth-pin-{a}-{y}')
        drop(f'wide-crown-body-tie-{z}-{y}')
        for q in obsolete:drop(q)
        if y==64:
            drop('reaction-shoulder-pin--16')
            k=put(f'TAIL-stock-crown-reused-tie-{a}-{y}',6558,[a,y,-68],Q)
            fit(k,'reaction-15L-shoulder')
        else:k=put(f'TAIL-stock-crown-reused-tie-{a}-{y}',2780,[a,y,-64],Q)
        for j in (f'wide-crown-centre-{y}',f'wide-crown-rear-{y}'):fit(k,j)
        g=put(f'TAIL-relocated-round-crown-{z}-{y}',3673,[z,y,-56],Q)
        fit(g,f'wide-crown-centre-{y}')
    for low in (True,False):
        sg=1 if low else -1
        jaw='jaw-right' if low else 'jaw-left'
        tag='low' if low else 'high'
        rack='jaw-rack-right' if low else 'jaw-rack-left'
        q=d.rot('z',-90*sg)
        edge=d.rot('z',90*sg)
        pin=put(f'TAIL-exterior-2L-cross-18651-{tag}',18651,[19*sg,31.2 if low else 64.8,-52],q,jaw)
        # Separate keyed guide legs on the moving native boom. True Y slip is
        # retained at the cross section; bore transmits X from jaw carriage.
        y=24 if low else 72
        base0=put(f'TAIL-keyed-guide-{tag}',6536,[19*sg,y,-52],edge,jaw)
        m=put(f'TAIL-boom-join-pin-{tag}',2780,[27*sg,y,-56],Q,jaw)
        fit(pin,rack);fit(pin,base0);fit(m,base0);fit(m,'LOW-co-moving-15L' if low else 'HIGH-co-moving-15L')
        # A real ring for a future independent OEM pressure follower, not a
        # positive axial lock or a claimed preload. Test pullout physically.
        sleeve=put(f'TAIL-instrumented-collar-{tag}','32123a',[19*sg,32 if low else 64,-52],d.rot('x',90),jaw)
        fit(pin,sleeve)
   
        old='positive-floating-pull-right' if low else 'positive-floating-pull-left'
        drop(old)
    M={k:v for k,v in M.items() if not set(D)&k}
    return S,N,D,M

def check(S,N,M):
    key=[k for k,n in S.items() if n.get('meshId') and n['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion')]
    A={k:b.mv(S[k],S) for k in key};B={k:bounds(V) for k,V in A.items()}
    dy={k:0 for k in A}
    for k,sg,include in [(k,1,('jaw-rack-right','TAIL-exterior-2L-cross-18651-low','TAIL-instrumented-collar-low','PICK-low-free-43093','PICK-low-open-force-eye')) for k in A]+[(k,-1,('jaw-rack-left','TAIL-exterior-2L-cross-18651-high','TAIL-instrumented-collar-high','PICK-high-free-43093','PICK-high-open-force-eye')) for k in A]:
        if k in include:dy[k]=sg
    def s(k):return 1 if S[k]['parent']=='jaw-right' else -1 if S[k]['parent']=='jaw-left' else 0
    U={};seen=set();good={};bad={}
    for i in N:
        for j in A:
            p=frozenset((i,j))
            if i==j or p in seen:continue
            seen.add(p)
            a,h=B[i];l,r=B[j];dx=s(i)-s(j)
            if np.maximum(a+[min(0,dx*12),0,0]-r,l-h-[max(0,dx*12),0,0]).max()>=-1e-7:continue
            for q in np.linspace(0,12,49) if dx else [0.]:
                w=crossing(A[i]+[q*dx,0,0],A[j])
                if w:
                    (good if p in M else bad)[i+' + '+j]=dict(q=q,w=w)
                    break
    supports={}
    for st,r,sg in [('low','jaw-rack-right',1),('high','jaw-rack-left',-1)]:
        cand=[x for x in A if x.endswith('-32' if st=='low' else '-64') and x.startswith(('TAIL-relocated-round-crown','PICK-relocated-round-crown','wide-crown-smooth-pin'))]
        U=[]
        for q in np.linspace(0,12,121):
            U.append(sum(crossing(A[r]+[sg*q,-sg*.02,0],A[k]) is not None for k in cand))
        supports[st]={ 'tested_supports':cand,'min_independent_flat_contacts_after_outward_0p02mm_probe':min(U),'n_poses':len(U)}
    lands={}
    for label,sg in (('low',1),('high',-1)):
        leaf=f'TAIL-exterior-2L-cross-18651-{label}';guid=f'TAIL-keyed-guide-{label}'
        O,H=B[leaf];L,V=B[guid]
        sw={}
        for x in (0,.05,.1,.15,.20):
            actual=[O[1]+sg*x,H[1]+sg*x]
            # Native round-pin side reaches into its rack: only outboard tail
            # before its original shoulder is usable by the Y sliding receiver.
            end=[O[1]+sg*x,(35.2+sg*x) if sg>0 else H[1]+sg*x] if sg>0 else [60.8+sg*x,H[1]+sg*x]
            substantial=[max(L[1],end[0]),min(V[1],end[1])]
            sw[str(x)]={'stock_guide_coverage_Y_mm':max(0.,substantial[1]-substantial[0]),'same_axis_clearance_only':True}
        lands[label]={'guide_Y_mm':[float(L[1]),float(V[1])],'long_tail_extent_Y_mm':[float(O[1]),float(H[1])],'coverage_by_adverse_inward_mm':sw}
    return {'strict_new_native':bad,'true_fitted_stock_pairs':good,'outward_geometry_probe':supports,'axial_floating_guide_insertion':lands}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    S,N,D,M=build()
    P=check(S,N,M)
    P.update(physicalAcceptance=False,automaticPoweredRelease=False,physical_preload_fitted_at_driven_ends=False,
             note='Geometric translation interfaces only. Actual detent and independent driven springs still require axially retained functional fit and true force.')
    (OUT/'572-driven-exterior-cage-proof.json').write_text(json.dumps(P,indent=2)+'\n')
    ordered=[];left=set(S)
    def take(k):
        if k not in left:return
        if S[k]['parent']:take(S[k]['parent'])
        ordered.append(S[k]);left.remove(k)
    for k in sorted(left):take(k)
    b.b.write_mpd(ordered,b.b.joints(),b.ac.RAW,OUT/'572-driven-exterior-cage-trial.mpd',{})
    with (OUT/'572-driven-exterior-cage-added-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','qty']);w.writerows(sorted(Counter(S[k]['partId'] for k in N).items()))
    print('added',len(N),'drops',D,'strict',P['strict_new_native'],'stock mates',len(P['true_fitted_stock_pairs']),'bearing',P['outward_geometry_probe'],'coverage',P['axial_floating_guide_insertion'],flush=True)
if __name__=='__main__':main()
