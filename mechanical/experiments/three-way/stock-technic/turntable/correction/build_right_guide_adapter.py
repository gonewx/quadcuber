#!/usr/bin/env python3
"""Positive stock-only 3-D offset guide-frame to native P/Q yoke adaptor prototype."""
from collections import Counter
from itertools import combinations
import csv,json
import numpy as np
import build_rack_fixture as r
from native_check import bounds,crossing,gap
b,d=r.b,r.d
qZ=d.I; qX=d.rot('y',90); pinX=d.I; pinY=d.rot('z',90)
conn_into_Z=[-.5,-.5,-.5,.5] # native axle X -> world Z, pin axis Z -> Y and centre offset -X
conn_out_X=d.rot('y',90) # native axle X -> world -Z, pin axis Z -> X, offset -Y
upL=b.b.qmul(d.rot('z',180),[-.5,-.5,-.5,.5])

def build():
    nd,mov,fixed,oldpairs,stops,base=r.build()
    extra=[];pairs=dict(oldpairs)
    def A(key,part,pt,q=qZ,col=72):
        dct=dict(id=key,parent='coupler',position=list(pt),quaternion=q,partId=str(part),meshId=str(part)+'.dat',includeInBom=True,color=col)
        assert dct['meshId'] in b.ac.RAW
        nd[key]=dct;extra.append(key);return key
    def F(k,j):
        pairs[frozenset((k,j))]='stock matched pin or sleeve interface'
    for y in (0,-8):
        A(f'adaptor-branch-two-level-{y}',32523,(75,y,-60))
    for z in (-60,-52):
        k=A(f'adaptor-branch-spacer-pin-{z}',6558,(75,0,z),pinY,1)
        for other in ('guide-fixed-long-75','adaptor-branch-two-level-0','adaptor-branch-two-level--8'):F(k,other)
    for nid,y,in_z,early,dr_sz in ((1,0,-44,'guide-fixed-long-75',5),(2,-16,-68,'adaptor-branch-two-level--8',8)):
        left=A(f'adaptor-inlet-{nid}',6536,(83,y,in_z),conn_into_Z)
        p=A(f'adaptor-inlet-pin-{nid}',2780,(75,y+4,in_z),pinY,0)
        F(left,p);F(early,p)
        right=A(f'adaptor-outlet-{nid}',6536,(83,y,-24),conn_out_X)
        q=A(f'adaptor-outlet-pin-{nid}',2780,(87,y-8,-24),pinX,0)
        F(right,q)
        k=A(f'adaptor-axial-Z-{nid}',32073 if dr_sz==5 else 3707,(83,y,(in_z-24)/2),qX,0)
        F(left,k);F(right,k)
        z=in_z+4
        while z+8<=-28+1e-6:
            t=A(f'adaptor-Z-gap-{nid}-{z}',3713,(83,y,z+4),qZ,7);F(k,t)
            z+=8
        if z < -28-1e-6:
            assert abs(-28-z-4)<1e-6
            t=A(f'adaptor-Z-gap-{nid}-{z}','32123a',(83,y,z+2),qZ,7);F(k,t)
        for cap in (in_z-6,-18):
            t=A(f'adaptor-Z-end-{nid}-{cap}','32123a',(83,y,cap),qZ,0);F(k,t)
    riser=A('adaptor-right-frame',64179,(91,-16,0),d.rot('z',-90))
    for nid in (1,2):F(riser,f'adaptor-outlet-pin-{nid}')
    # Z=0 and -16 align with both 32526 variants; the 7×5 right frame gives a clear return at Z=0.
    yoke=A('adaptor-X-PQ-L',32526,(71,-32,0),d.rot('z',-90))
    for z in (-16,0):
        axle=A(f'adaptor-X-axle-{z}',32073,(81,-32,z),qZ,0)
        F(axle,yoke);F(axle,riser)
        # The 8mm spacer at Z=-16 is a bench substitute for the actual 8mm Q follower, on this same shaft.
        reducer=A(f'adaptor-X-inner8-{z}',3713,(79,-32,z),qX,7);F(axle,reducer)
        pack=A(f'adaptor-X-inner4-{z}','32123a',(85,-32,z),qX,7);F(axle,pack)
        for x in (65,97):
            k=A(f'adaptor-X-end-{x}-{z}','32123a',(x,-32,z),qX,0);F(axle,k)
    return nd,mov,fixed,extra,pairs,base

def audit(nd,mov,fixed,ex,mates):
    allparts=mov+fixed+ex;P={k:b.mv(nd[k],nd) for k in allparts}
    pairs=set();issues={};slider={}
    for k in ex:
        for j in allparts:
            pair=frozenset((k,j))
            if j==k or pair in pairs:continue
            pairs.add(pair)
            A=P[k];B=P[j]
            if j in mov:
                al,ah=bounds(A);bl,bh=bounds(B)
                if np.maximum(al-bh-[16,0,0],bl-ah).max() >= -1e-7:continue
                for ja in np.linspace(0,16,65):
                    C=B+[ja,0,0]
                    if gap(A,C)>=-1e-7:continue
                    w=crossing(A,C)
                    if w:
                        slider[k+' + '+j]={'jaw_travel_mm':float(ja),'witness_mm':w};break
                continue
            if pair in mates or gap(A,B)>=-1e-7:continue
            w=crossing(A,B)
            if w:issues[k+' + '+j]=w
    return {'adapter_vs_local_fixed_strict_crossings_mm':issues,'adapter_vs_slide_strict_crossings_mm':slider}

def main():
    nd,mov,fixed,ex,mt,meta=build()
    evidence=audit(nd,mov,fixed,ex,mt)
    ids=['frame','center-y','center-z','coupler','jaw-right','jaw-left','jaw-pinion','jaw-12t','jaw-rack-left']+mov+fixed+ex
    cad=[nd[k] for k in ids]
    b.b.write_mpd(cad,b.b.joints(),b.ac.RAW,b.here/'rack-right-offset-adapter.mpd',{'jaw_gear':r.GEAR_PHASE})
    with (b.here/'rack-right-offset-adapter-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','quantity']);w.writerows(sorted(Counter(n['partId'] for n in cad if n.get('partId')).items()))
    out={'native_reference':'right rack fixture and X-axis 32526 coupon, not old impossible post',**evidence,
        'adapter_added_parts':len(ex),'components':[nd[k] for k in ex],
        'Q_follower_is_8mm_surrogate_in_THIS_MP D'.replace(' ',''):True,
        'mount_to_legacy_fixed_carriage':False,'whole_machine_and_physical_acceptance':False}
    (b.here/'rack-right-offset-adapter-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print(evidence,flush=True)
if __name__=='__main__':main()
