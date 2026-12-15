#!/usr/bin/env python3
"""OEM part trial slot and instrument datum only. Never exports an invented servo mesh."""
from collections import Counter
from itertools import product
from pathlib import Path
import csv,json,math
import numpy as np
from native_check import crossing,bounds,gap
from screen_wide_reaction_bridge import candidate,b,QX,QY,round_Z,Z_NX
H=Path(__file__).resolve().parent/'geekservo-fit'
d=b.d
SOURCE='https://nettigo.eu/attachments/589'
FY=d.rot('z',90)
# p.5, mount-axis reconstruction with gear's physical Z-axis & shoulder Z=-92.
DOC={
 'status':'manufacturer outline only; physical variant and units on user motor unconfirmed',
 'catalog_name':'JiBei DP3009-01 JM9G (Geekservo, Rev A, drawing GKRD-03-JY-0905 p.5)',
 'source':SOURCE,
 'body_max_XY_mm':[40.,16.],
 'housing_center_box_mm':[[-16,40,-120.8],[8,56,-92]],
 'reference_outer_bracket_box_mm':[[-24,40,-120.8],[16,56,-92]],
 'ears_front_view_XY_mm':[[-20,44],[-20,52],[12,44],[12,52]],
 'ear_column_pitch_mm':32.,'ear_spacing_in_row_mm':8.,'ear_cyl_drawing_diameter_mm':4.8,
 'output_Z_cross_male_nominal_mm':5.6,'output_axis_to_right_ear_column_mm':12.,
 'ear_axial_block_from_drawing_interpretation_mm':[-111.2,-101.6],
 'ear_slot_front_view_nominal_mm':1.6,
 'drawn_geometry_does_not_specify_tolerance_rear_exit_or_snap_details':True,
 'physical_model_in_MPD':False,
}
def lay():
    S,_,_=candidate();new=[];fits={}
    def put(k,pid,xyz,q=b.d.I,c=72):
        assert str(pid)+'.dat' in b.ac.RAW
        S[k]=dict(id=k,partId=str(pid),meshId=str(pid)+'.dat',position=list(xyz),quaternion=q,parent='coupler',color=c,includeInBom=True)
        new.append(k);return k
    def m(x,y):fits[frozenset((x,y))]='designed native press fit or cross shaft'
    # vertical Z bore for cage uprights: Z unchanged, native Y becomes Z, native Z becomes Y.
    # Y points +: native X maps to -X, Y -> Z, Z -> Y produces det+1.
    zy=[0,math.sqrt(.5),math.sqrt(.5),0]
    toY=[0,0,math.sqrt(.5),math.sqrt(.5)]
    # cage connector round bore Z at inner end and top cross bore Y, 8mm outwards.
    # native X -> +Y, local -Y -> +X for right; left mirrored by 180° about Y to preserve cross axis.
    for y in (36,60):put(f'GEK-reaction-rail-{y}',40490,(0,y,-108),QX)
    for si in (-1,1):
        x=lambda a:si*a
        rear=put(f'GEK-rear-keel-{si}',32524,(x(32),44,-116),zy)
        j=put(f'GEK-keel-low-pin-{si}',2780,(x(32),36,-112),round_Z,0)
        m(rear,j);m(j,'GEK-reaction-rail-36')
        # One OEM 3L shaft through the three real bores. Two opposing 2L noses
        # both enter the middle beam and fail; fore upright here overlaps the 6536.
        q=toY if si>0 else b.b.qmul(d.rot('y',180),toY)
        # x = right/left outer cross eye. Round pin eye x=32. Reverse signs if rebuilt.
        q=b.b.qmul(d.rot('z',180),q)
        fore=put(f'GEK-slot-cross-{si}',6536,(x(40),60,-100),q)
        pp=put(f'GEK-slot-cross-pin-{si}',6558,(x(32),60,-108),round_Z,0)
        m(fore,pp);m(rear,pp);m(pp,'GEK-reaction-rail-60')
        f=put(f'GEK-bridge-cross-{si}',6536,(x(40),64,-84),q)
        u=put(f'GEK-bridge-shoulder-pin-{si}',2780,(x(32),64,-80),round_Z,0)
        m(f,u);m(u,'reaction-15L-shoulder')
        rail=put(f'GEK-support-fore-aft-{si}',32316,(x(40),72,-92),d.I)
        for y,z,target in ((60,-100,fore),(64,-84,f)):
            a=put(f'GEK-vertical-axle-{si}-{z}',32073,(x(40),(y+72)/2,z),FY,0)
            m(a,rail);m(a,target)
            for yy in ([54,66,78] if y==60 else [58,78]):
                c=put(f'GEK-retain-{si}-{z}-{yy}','32123a',(x(40),yy,z),d.rot('x',90),0)
                m(c,a)
    return S,new,fits
def rect_gap(points,yc):
    return min(yc[1]-points[:,1].max(),points[:,1].min()-yc[0])
def experiment():
    S,new,fit=lay()
    # Suppress false leaf when a quadrant never gets a native mate witness.
    Q={k:b.mv(n,S) for k,n in S.items() if n.get('meshId')}
    BB={k:bounds(q) for k,q in Q.items()}
    done=set();positive={};negative={}
    for i in new:
        for j in Q:
            pair=frozenset((i,j))
            if i==j or pair in done:continue
            done.add(pair)
            if gap(Q[i],Q[j])>=-1.0e-7:continue
            if (w:=crossing(Q[i],Q[j])) is not None:
                (positive if pair in fit else negative)[i+' + '+j]=w
    a,t=BB['GEK-reaction-rail-36']; l,h=BB['GEK-reaction-rail-60']
    inner=(round(float(t[1]),6),round(float(l[1]),6))
    def envelope(k,dx=0,dY=0,Zroll=0):
        a,w=DOC[k]
        xyz=np.array(list(product(*zip(a,w))))
        v=math.radians(Zroll);R=[[math.cos(v),-math.sin(v),0],[math.sin(v),math.cos(v),0],[0,0,1]]
        c=np.array([0,48,-92]);return (xyz-c)@np.array(R).T+c+[dx,dY,0]
    rejected={}
    for u in [0.,.4,.41,1.0]:
        B=envelope('housing_center_box_mm',dY=u)
        rejected[f'Y_wrong_center_{u:.2f}mm']=round(float(rect_gap(B,inner)),6)
    for deg in [0.,1.,2.,3.]:
        B=envelope('housing_center_box_mm',Zroll=deg)
        rejected[f'core_box_roll_{deg:.2f}deg']=round(float(rect_gap(B,inner)),6)
    # Keep intentional rail contacts out of a made-up shell mesh. All other parts must
    # escape the conservative swept outer-box or the entire hypothesis is flagged.
    keepout=DOC['reference_outer_bracket_box_mm']
    K=np.array(keepout)
    collisions={}
    for k in new:
        if k.startswith('GEK-reaction-rail-'):continue
        a,h=BB[k]
        dd=float(np.maximum(a-K[1],K[0]-h).max())
        if dd<-.0001:collisions[k]=round(dd,6)
    out={'physicalAcceptance':False,'servo_case_mounted':False,'automaticPoweredRelease':False,
         'drawing':DOC,'new_parts':new,'strict_nonmating_Home':negative,'actual_native_fit_witness':positive,
         'y_slot_faces_at_nominal_mm':inner,'y_slot_nominal_mm':round(inner[1]-inner[0],6),
         'drawing_outer_envelope_intersections_AABB_robust_fail_cases':collisions,
         'slot_geometry_rejection_samples_signed_mm':rejected,
         'caveats':['Rigid Y slot is a reaction gauge with nominal clearance, not demonstrated X/Z retention or powered actuator mount.',
                    'A hard nominal gap can be exhausted by unknown actual width, centre bias, flex or thermal growth.',
                    'Genuine coil/retainer, cable exit, drawing tolerance, ear bore shape and snap/pullout unmeasured.']}
    return S,new,out
def main():
    H.mkdir(exist_ok=True)
    S,new,out=experiment()
    todo=set(S);ordered=[]
    def take(k):
        if k not in todo:return
        if S[k]['parent']:take(S[k]['parent'])
        ordered.append(S[k]);todo.remove(k)
    for k in sorted(todo):take(k)
    b.b.write_mpd(ordered,b.b.joints(),b.ac.RAW,H/'turntable-geekservo-slot-study.mpd',{})
    with (H/'geekservo-slot-added-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','quantity']);w.writerows(sorted(Counter(S[k]['partId'] for k in new).items()))
    (H/'geekservo-slot-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:v for k,v in out.items() if k not in ('actual_native_fit_witness','drawing','new_parts','caveats')},'mates',len(out['actual_native_fit_witness']),flush=True)
if __name__=='__main__':main()
