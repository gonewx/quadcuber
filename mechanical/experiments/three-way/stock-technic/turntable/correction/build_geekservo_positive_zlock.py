#!/usr/bin/env python3
"""Original stock two-direction Z ear-shoulder stops. Measured variant/retention gate is separate."""
from collections import Counter
from itertools import product
from pathlib import Path
import csv,json,math
import numpy as np
from native_check import crossing,bounds,gap
from build_geekservo_slot_study import lay as source_lay, DOC,b,QX,round_Z,FY
H=Path(__file__).resolve().parent/'geekservo-fit'/'z-lock'
d=b.d
# The 9.6 mm ear-depth description and mapping are conditional. The CAD never
# names a bore or optional cable feature as a load-bearing hard-stop surface.
EAR_REF=(-111.2,-101.6)
FRONT_CAP=-96.0
REAR_CAP=-116.0
NOSE_RADIUS=3.6
def build():
    S,prev,M=source_lay()
    keys=[];mates={**M};rear_remove=[]
    zy=[0,2**-.5,2**-.5,0]
    def k(n,p,v,q=d.I,c=72,back=False):
        assert str(p)+'.dat' in b.ac.RAW,p
        S[n]=dict(id=n,parent='coupler',partId=str(p),meshId=str(p)+'.dat',position=list(v),quaternion=q,color=c,includeInBom=True)
        keys.append(n)
        if back:rear_remove.append(n)
        return n
    def m(a,j):mates[frozenset((a,j))]='intended native pin/axle sleeve'
    for side in (-1,1):
        left=side==-1
        x=side*32
        ox=-24 if left else 16
        bore=-28 if left else 24
        toe_id=43857 if left else 32523
        leg=k(f'ZLOCK-front-leg-{side}',32523,(x,44,-96),zy)
        # 12 mm center-to-center without a half-hole fake: full beams, real 4 mm sleeve, keyed through-axle.
        old=f'GEK-keel-low-pin-{side}';del S[old]
        mates={k:v for k,v in mates.items() if old not in k}
        stem=k(f'ZLOCK-lower-rail-axle-{side}',32073,(x,36,-104),round_Z,0)
        m(stem,leg);m(stem,'GEK-reaction-rail-36');m(stem,f'GEK-rear-keel-{side}')
        g=k(f'ZLOCK-lower-gap-{side}','32123a',(x,36,-102),d.I,0);m(stem,g)
        for zz in (-122,-90):
            g=k(f'ZLOCK-lower-cap-{side}-{zz}','32123a',(x,36,zz),d.I,0);m(stem,g)
        for front,plate_z,cap_z in ((True,-88,FRONT_CAP),(False,-124,REAR_CAP)):
            which='front' if front else 'rear'
            # Front toes and rear ears occupy separate layers from support uprights.
            for y in (44,52):
                toe=k(f'ZLOCK-{which}-toe-{side}-{y}',toe_id,(bore,y,plate_z),QX,back=not front)
                nativepin=k(f'ZLOCK-{which}-removable-anchor-{side}-{y}',2780,(x,y,-92 if front else -120),round_Z,0,back=not front)
                m(nativepin,toe)
                m(nativepin,leg if front else f'GEK-rear-keel-{side}')
                catch=k(f'ZLOCK-{which}-positive-stop-{side}-{y}',3713,(ox,y,cap_z),d.I,0,back=not front)
                # The part seats directly against the toe plate. Its axle's head
                # does not bear the housing load nor project into the nominal ear.
                ax=k(f'ZLOCK-{which}-keeper-axle-{side}-{y}',4519,(ox,y,plate_z),round_Z,0,back=not front)
                tail=k(f'ZLOCK-{which}-keeper-cap-{side}-{y}','32123a',(ox,y,-82 if front else -130),d.I,0,back=not front)
                for v in (toe,catch,tail):m(ax,v)
    return S,keys,mates,rear_remove
def box(a,t):
    return np.array(list(product(*zip(a,t))))
def intersecting_bbox(B,C,tol=1e-5):
    l,h=B;u,v=C
    return np.maximum(l-v,u-h).max() < -tol
def verify_home(S,keys,M,rear_remove):
    A={k:b.mv(n,S) for k,n in S.items() if n.get('meshId')}
    B={k:bounds(v) for k,v in A.items()}
    bad={};fit={};done=set()
    for i in keys:
        for j in A:
            a=frozenset((i,j))
            if i==j or a in done:continue
            done.add(a)
            if not intersecting_bbox(B[i],B[j]):continue
            if (w:=crossing(A[i],A[j])) is not None:(fit if a in M else bad)[i+' + '+j]=w
    ref=DOC['housing_center_box_mm']
    earliest={}
    for direction in (-1,1):
        stopers=[k for k in keys if 'positive-stop' in k and (('rear' in k) if direction<0 else ('front' in k))]
        rec={}
        for k in stopers:
            lo,hi=B[k]
            rec[k]={'outer_face_Z_mm':round(float(hi[2] if direction<0 else lo[2]),6),
                    'terminal_contact_band_XY_mm':[[round(float(v),6) for v in lo[:2]],[round(float(v),6) for v in hi[:2]]]}
        earliest[str(direction)]=rec
    core=(np.array(ref[0]),np.array(ref[1]))
    lb=np.array([-24.,40.,EAR_REF[0]]);ub=np.array([-16.,56.,EAR_REF[1]])
    erb=np.array([8.,40.,EAR_REF[0]]);eub=np.array([16.,56.,EAR_REF[1]])
    modules=(('central_box_documented',core),('left_wing_depth_interpreted',(lb,ub)),('right_wing_depth_interpreted',(erb,eub)))
    bounds_vs=[(k,name) for k in keys for name,rb in modules if intersecting_bbox(B[k],rb)]
    # Remove rear gate – the front stop geometry remains and represents endpoint.
    rules={}
    for name,bb in modules:
        block={}
        for z in np.linspace(-36,0,145):
            moved=(bb[0]+[0,0,z],bb[1]+[0,0,z])
            for k,M0 in B.items():
                if k in rear_remove or S[k]['parent'] not in ('coupler','jaw-left','jaw-right','jaw-pinion'):continue
                if (k in ('OEM-2L-stock-joiner','OEM-7L-pinion-axle')):continue
                if k in block: continue
                if intersecting_bbox(M0,moved):block[k]=round(float(z),4)
        rules[name]=block
    return {'strict_native_crossings':bad,'intended_fit_witnesses':fit,'conditional_ear_cap_contact_planes_native':earliest,
           'new_native_part_box_overlaps_with_documented_core_or_conditional_wings':bounds_vs,
           'clearance_insertion_rear_gate_removed_conservative_AABB':rules,
           'physicalAcceptance':False,'actualSkuConfirmed':False,'automaticPoweredRelease':False,
           'drawing_source':DOC['source'],'positive_rear_hard_cap_release_bolts':rear_remove,
           'interpretation_not_factory_tolerance':True,
           'material_overlap_note':'Cap addresses the exterior ear strips only, not holes. Boxes are conditional kinematic exclusion, not a true fabricated OEM envelope.',
           'wire_route':'Do not infer real cable exit. Require actual separate cable envelope and protected bend keeps clear in both install directions / motion.'}

def main():
    H.mkdir(exist_ok=True)
    S,N,m,R=build()
    R0=verify_home(S,N,m,R)
    order=[];left=set(S)
    def visit(x):
        if x not in left:return
        if S[x]['parent']:visit(S[x]['parent'])
        order.append(S[x]);left.remove(x)
    for x in sorted(left):visit(x)
    b.b.write_mpd(order,b.b.joints(),b.ac.RAW,H/'oem-servo-zlock-study.mpd',{})
    rows=Counter(S[x]['partId'] for x in N)
    with (H/'oem-servo-zlock-added-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','count']);w.writerows(sorted(rows.items()))
    R0.update(total_added=len(N),total_instances=sum(n.get('partId') is not None for n in order))
    (H/'oem-servo-zlock-proof.json').write_text(json.dumps(R0,indent=2)+'\n')
    print({k:v for k,v in R0.items() if k not in ('intended_fit_witnesses','conditional_ear_cap_contact_planes_native','positive_rear_hard_cap_release_bolts','interpretation_not_factory_tolerance','material_overlap_note','wire_route')},'fit',len(R0['intended_fit_witnesses']),flush=True)
if __name__=='__main__':main()
