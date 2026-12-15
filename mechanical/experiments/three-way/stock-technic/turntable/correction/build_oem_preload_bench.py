#!/usr/bin/env python3
"""OEM 45590 two-end hand fixture. Native rest shape only; forces and fatigue unmeasured."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import csv,json,math,os,subprocess
import numpy as np
from native_check import crossing,bounds,gap
import build_stock_rack_datum as src
b=src.b;d=b.d
H=Path(__file__).resolve().parent/'geekservo-fit'/'preload-fixture'
QX=[.5,.5,.5,.5]
PIN=d.rot('y',90)
CV=d.rot('z',90)
# The frozen branch already includes licensed OEM 45590 and its primitive provenance.
PATH='mechanical/experiments/three-way/stock-technic/four-arm/ldraw/'
REF='cdd8e07'
def stock():
    src.fixture()
    root=Path(os.environ.get('QC_FROZEN','/tmp/qc-stock-base'))
    names=subprocess.check_output(['git','-C',str(root),'ls-tree','-r','--name-only',REF,PATH],text=True).splitlines()
    for a in names:
        k=a.removeprefix(PATH).lower()
        if k in b.ac.RAW and k!='45590.dat':continue
        t=subprocess.check_output(['git','-C',str(root),'show',REF+':'+a],text=True,encoding='utf-8-sig')
        b.ac.RAW[k]=['0 FILE '+k,*t.splitlines()]
def build():
    stock()
    S={'frame':dict(id='frame',parent=None,position=[0,0,0],quaternion=d.I)}
    mate={}
    def add(x,p,v,q=d.I,col=72):
        assert str(p)+'.dat' in b.ac.RAW,p
        S[x]=dict(id=x,parent='frame',partId=str(p),meshId=str(p)+'.dat',position=list(v),quaternion=q,color=col,includeInBom=True)
        return x
    def pin(a,j):mate[frozenset((a,j))]='intended native press/clamp bore (does not quantify strength)'
    rack=add('tested-raw-87761',87761,(-5,39.2,-52))
    stand=add('base-45590-witness',32525,(-5,40,-28),QX)
    rest=add('crown-bench-40490',40490,(-5,32,-60),QX)
    for x in (-21,-5,11):
        a=add(f'crown-bench-3673-{x}',3673,(x,32,-56),PIN,0)
        pin(a,rest)
    for x in (-29,19):
        p=add(f'positively-snap-rack-{x}',43093,(x,43.2,-52),CV,0)
        pin(p,rack)
        e=add(f'rack-turned-through-6536-{x}',6536,(x,48,-52),CV)
        pin(p,e)
        # 45590 eye-to-eye nominal 8 mm in Y. The 0° free shape does not
        # presume any force; the two bench pivots below may be moved separately.
        f=add(f'oem-flex-45590-{x}',45590,(x+8,40,-44),CV,0)
        e0=add(f'yoke-to-flex-3L-axle-{x}',4519,(x+8,48,-48),PIN,0)
        pin(e0,e);pin(e0,f)
        arm=add(f'bench-short-lever-{x}',43857,(x+4,40,-36),QX)
        anchor=add(f'bench-fixed-pivot-{x}',2780,(x,40,-32),PIN,1)
        for a in (arm,stand):pin(a,anchor)
        a=add(f'bench-lever-end-axle-{x}',32062,(x+8,40,-40),PIN,0)
        pin(a,arm);pin(a,f)
    for sign, xx in ((-1,-37),(1,27)):
        ox=xx+sign*8
        cv=CV if sign<0 else d.rot('z',-90)
        bridge=add(f'bench-side-Z-spine-{sign}',32524,(ox,24,-44))
        for y,z,body in ((32,-68,rest),(40,-20,stand)):
            ang=add(f'bench-turn-port-{sign}-{z}',6536,(ox,y,z),cv)
            donor=add(f'bench-turn-port-pin-{sign}-{z}',2780,(xx,y,(-60-68)/2 if z==-68 else (-28-20)/2),PIN,0)
            pin(donor,ang);pin(donor,body)
            joint=add(f'bench-side-Y-axle-{sign}-{z}',32073,(ox,(y+24)/2,z),CV,0)
            pin(joint,ang);pin(joint,bridge)
            if y==40:
                spacer=add(f'bench-port-gap-{sign}-{z}',3713,(ox,32,z),d.rot('x',90),0)
                pin(joint,spacer)
            for yy in ([18,38] if y==32 else [18,46]):
                stop=add(f'bench-port-stop-{sign}-{z}-{yy}','32123a',(ox,yy,z),d.rot('x',90),0)
                pin(joint,stop)
    return S,mate

def main():
    H.mkdir(parents=True,exist_ok=True)
    S,m=build()
    A={k:b.mv(v,S) for k,v in S.items() if v.get('meshId')}
    good={};bad={}
    for i,j in combinations(A,2):
        if gap(A[i],A[j])>=-1e-7:continue
        t=crossing(A[i],A[j])
        if t is not None:(good if frozenset((i,j)) in m else bad)[i+' + '+j]=t
    # These are commandable fixture geometry points only, not a cable rating.
    planned=[]
    for phi in (0.,-2.5,-5.,-10.,-15.):
        u=math.radians(phi)
        end=[8*math.cos(u),40+8*math.sin(u)]
        toR=[8.,48.]
        L=math.dist(end,toR)
        planned.append({'hand_fixture_degrees_candidate':phi,'axis_separation_mm_if_rack_seated':L,
                        'anchor_x_mm_from_pivot':end[0],'anchor_y_mm':end[1],
                        'seated_nominal_axis_y':39.2,'actual_extension_mm':None,
                        'actual_outward_force_N':None,'measured_pose_accepted':False})
    example={'physicalAcceptance':False,'poweredRelease':False,'trial_isolation':'Test one rack end independently, then both ends, then mirror upper rack. No load-transfer claim.',
           'strict_nonnative_pairing':bad,'native_fit_witnesses':good,'commandable_hand_fixture_geometry':planned,
           'parts_source':'Official LDraw local archived assets '+REF+'; arm and spring sizing is not real force.',
           'mandatory_measurements':['fixture axis zero','actual 45590 variant/aging','both end outward force, deflection and hysteresis','real rack contact site/slop','same four channels under single-end failure','instrument calibrations'],
           'rigid_45590_scope':'Only original undeformed shape at neutral is assembled. No guessed elastomer force or deformed mesh is drawn.'}
    b.b.write_mpd(list(S.values()),[],b.ac.RAW,H/'oem-two-end-preload-test-fixture.mpd',{})
    with (H/'oem-two-end-preload-test-fixture-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['stock_part','qty']);w.writerows(sorted(Counter(n['partId'] for n in S.values() if n.get('partId')).items()))
    (H/'oem-two-end-preload-fixture-proof.json').write_text(json.dumps(example,indent=2)+'\n')
    print('initial nonmating',bad,'native mates',len(good),flush=True)
if __name__=='__main__':main()
