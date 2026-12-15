#!/usr/bin/env python3
"""Independent front OEM cradle. OPEN for rearward loss and unmeasured loads."""
from collections import Counter
from itertools import product
import csv,json
import numpy as np
from native_check import bounds,crossing
from build_551_return_cup_keeper import exact_box_tri,cube_box
from screen_600_detachable_bench_catch import b,d,lay,verify,poses
from rank_600_side_release_routes import OUT
Z=d.rot('y',90);Y=d.rot('z',90);QY=[-.5,-.5,-.5,.5]

def build():
    S,*_=lay();G={-1:[],1:[]};M={}
    def add(label,p,xyz,q=d.I):
        n='N4-front-'+label
        assert str(p)+'.dat' in b.ac.RAW,p
        S[n]=dict(id=n,parent='frame',partId=str(p),meshId=str(p)+'.dat',position=list(xyz),quaternion=q,color=72,includeInBom=True)
        G[1].append(n);return n
    def mate(pin,*members):
        for z in members:M[frozenset((pin,z))]='verified native matching shaft/bore nominated for geometric fit review'
    L=add('near-true-64179',64179,[0,-32,48],Z)
    U=add('upper-true-39790',39790,[0,-24,88],Z)
    F=add('floor-true-39790',39790,[0,-144,64])
    for s in (-1,1):
        K=add(f'tongue-lower-bridge-{s}',32523,[24*s,-40,56])
        P=add(f'three-layer-tongue-48-{s}',6558,[24*s,-32,48],Y)
        mate(P,L,U,K)
        for z in (56,64):
            p=add(f'tongue-lower-two-layer-pin-{s}-{z}',2780,[24*s,-36,z],Y)
            mate(p,L,K)
        J=add(f'two-foot-bearing-keel-{s}',32278,[40*s,-136,96])
        for z in (56,64,96,120):
            p=add(f'multihole-keel-to-floor-{s}-{z}',2780,[40*s,-140,z],Y)
            mate(p,J,F)
        for tag,x,z,ux,q,lk in (('leading',32,120,24,d.rot('x',-90),112),
                                 ('trailing',48,136,40,d.rot('x',90),144)):
            E=add(f'{tag}-outboard-leg-{s}',32278,[x*s,-80 if tag=='leading' else -88,z],QY)
            for ya,px,rot,key in ((-32,ux,q,128),(-128,40,d.rot('x',-90 if lk>z else 90),lk)):
                T=add(f'{tag}-mount-elbow-{s}-{ya}',6536,[px*s,ya,z],rot)
                full=tag=='leading' and ya==-128
                j=add(f'{tag}-mount-deck-pin-{s}-{ya}',6558 if full else 2780,[px*s,ya+(4 if ya==-32 else -8 if full else -4),key],Y)
                mate(j,T,U if ya==-32 else J)
                if full:mate(j,F)
                mid=(x+px)*s/2
                a=add(f'{tag}-swingless-axle-{s}-{ya}',4519,[mid,ya,z])
                mate(a,T,E)
                for sign in (-1,1):
                    cap=add(f'{tag}-positive-axle-end-{s}-{ya}-{sign}','32123a',[mid+10*sign,ya,z],Z)
                    mate(a,cap)
    return S,G,M,L,U

def verify_fits(S,G,M):
    A={k:b.mv(S[k],S) for k in G[1]}
    return [{'nominal_parts':sorted(k),'strict_contact_witness_if_any':crossing(*[A[j] for j in sorted(k)])} for k in M]

def first_contact(S,L,U):
    probe=poses()['held_flip'][::3];N={k:b.mv(S[k],S) for k in (L,U)}
    D={}
    for i,row in enumerate(probe):
        C=cube_box(row['c'],row['r']);both={}
        for k,v in N.items():
            lo,hi=bounds(v)
            for mm in np.linspace(0,90,181):
                n=tuple(x+[0,-mm,0] for x in C)
                if np.maximum(lo-n[1],n[0]-hi).max()<-1e-7 and (w:=exact_box_tri(v,n)):
                    both[k]={'down_mm':float(mm),'witness_xyz_mm':w};break
        D[str(i*3)]=both
    return D

def main():
    OUT.mkdir(exist_ok=True)
    S,G,M,L,U=build()
    fit=verify_fits(S,G,M)
    rec,path,_=verify(S,G,M)
    probe=first_contact(S,L,U)
    R={'physicalAcceptance':False,'automaticPoweredRelease':False,'uncontrolled_capture_claimed':False,
       'absolute_datum':'device native floor y=-124; cradle underside y=-148. requires separate rigid work-level 24mm step; not modeled or measured; do not assume same worktop gets these positions',
       'front_open_geometry_excludes_rearward_throw':True,
       'structure_load_path':'near 64179 through two 3L pins and return tie to paired upper 39790; opposing fore/aft outside legs through locked stock cross axles back to longitudinal keel and lower 39790',
       'fixture_parts':len(G[1]),'native_mating_test':fit,'actual_native_stationary_roll_release_return':rec,
       'actual_two_park_pose_outward_Z_path':path,'virtual_downward_only_first_native_surface_61':probe,
       'vertical_contact_count_only':sum(bool(v) for v in probe.values()),
       'notes':'Assemblability, torsion, impact, rebound, containment in all directions, and step/base stiffness are not certified. Mating exceptions are only listed pinned parts; a digital collision-free window alone does not permit operation.'}
    (OUT/'600-front-oem-cradle-proof.json').write_text(json.dumps(R,indent=2)+'\n')
    print('manual paths',[(i,len(a['strict_stock_or_cube'])) for i,a in path.items()],'single native contacts',R['vertical_contact_count_only'],flush=True)
    Q=[];todo=set(S)
    def add(i):
        if i not in todo:return
        if S[i]['parent']:add(S[i]['parent'])
        todo.remove(i);Q.append(S[i])
    for i in sorted(S):add(i)
    b.b.write_mpd(Q,b.b.joints(),b.ac.RAW,OUT/'600-front-oem-cradle-study.mpd',{})
    with (OUT/'600-front-oem-cradle-added-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['oem_id','count']);w.writerows(sorted(Counter(S[k]['partId'] for k in G[1]).items()))
if __name__=='__main__':main()
