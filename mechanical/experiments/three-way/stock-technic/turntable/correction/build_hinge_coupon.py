#!/usr/bin/env python3
"""Original-stock adjacent-layer X pin coupon for the two candidate planar four-bars."""
import json,math
from itertools import combinations
import numpy as np
import verify_cartridge as vc
from native_check import crossing,bounds
b=vc.b;d=b.d
R=d.rot('z',-90) # native beam hole axis Y -> world +X; long axis Z unchanged.
NAMES=('P_yoke','P_crank','P_pin','Q_follower','Q_pin')
STOCK=('32526','32524','2780','32525','2780')

def stocknodes(mode):
    if mode=='legacy-planar':
        a,p,q,h=(-48,-48),(-48,0),(-32,-16),(-32,-96)
        aa=90.
    else:
        a,p,q,h=(-48,-24),(-48,16),(-32,-16),(-32,-96)
        aa=126.86989764584402
    return np.array(a,float),np.array(p,float),np.array(q,float),np.array(h,float),aa

def R2(t):return np.array(((math.cos(t),-math.sin(t)),(math.sin(t),math.cos(t))))

def locate(mode,value):
    a,p0,q0,B,maxdeg=stocknodes(mode)
    alfa=math.radians(value)
    p=a+R2(-alfa)@(p0-a); v=B-p; dist=np.linalg.norm(v);e=v/dist;n=np.array([-e[1],e[0]])
    r,s=np.linalg.norm(q0-p0),np.linalg.norm(q0-B)
    base=(r*r+dist*dist-s*s)/(2*dist)
    height=math.sqrt(r*r-base*base)
    default=np.sign((B-p0)[0]*(q0-p0)[1]-(B-p0)[1]*(q0-p0)[0])
    q=p+base*e+default*height*n
    atan=lambda z:math.atan2(z[1],z[0])
    roll=atan(q-p)-atan(q0-p0)
    phi=atan(q-B)-atan(q0-B)
    return a,p,q,B,roll,phi,maxdeg

def nodes(mode,value):
    a,p,q,B,roll,phi,hi=locate(mode,value)
    # Root/candidate P0->corner is +16 in world Y. Q0 is negative Z from same corner.
    yoke_c=p+R2(roll)@[16,0]
    poses=[(72,yoke_c,b.b.qmul(d.rot('x',math.degrees(roll)),R)),
           (64,(a+p)/2,b.b.qmul(d.rot('x',-value),R)),
           (68,p,d.I),(80,(B+q)/2,b.b.qmul(d.rot('x',math.degrees(phi)),R)),(76,q,d.I)]
    part=dict(zip(NAMES,STOCK));raw=[]
    for k,(x,z,q) in zip(NAMES,poses):
        if mode=='root-grid-6L' and k=='P_crank':
            for y in (62,66):raw.append(dict(id=f'P_thin_{y}',parent='frame',partId='32063',meshId='32063.dat',position=[y,*z],quaternion=q,color=4,includeInBom=True))
            continue
        raw.append(dict(id=k,parent='frame',partId=part[k],meshId=part[k]+'.dat',position=[x,*z],quaternion=q,color=71,includeInBom=True))
    return {n['id']:n for n in [{'id':'frame','parent':None,'position':[0,0,0],'quaternion':d.I},*raw]}

def audit(mode):
    _,_,_,_,_,_,hi=locate(mode,0)
    opts={'native_bearing_axis':'X in all coincident openings',
        'adjacent_thickness_centres_mm':{'P':[64,72] if mode=='legacy-planar' else [62,66,72],'Q':[72,80]},
        'joint_coordinates_nominal_mm':{'P':list(locate(mode,0)[1]),'Q':list(locate(mode,0)[2])},
        'exception_force':'2780 groove/press fits are not printed or glued; no claim about pin fit or motor torque under load.',
        'guide_adapter_to_main_yoke':False,'motor_input_hub_keyed':False,'physicalAcceptance':False}
    blocks={};mates={}
    for q in np.linspace(0,hi,130):
        nd=nodes(mode,q)
        M={k:b.mv(n,nd) for k,n in nd.items() if 'meshId' in n}
        for i,j in combinations(M,2):
            key=i+' + '+j
            if key in blocks or key in mates:continue
            A,B=M[i],M[j]
            ai,aj=bounds(A);bi,bj=bounds(B)
            if min(aj[0],bj[0])-max(ai[0],bi[0])<1e-6:continue
            v=crossing(A,B)
            if not v:continue
            pin=(i if i.endswith('_pin') else j if j.endswith('_pin') else None)
            if pin is None:
                blocks[key]={'angle_deg':q,'witness_mm':v}
                continue
            _,y,z=nd[pin]['position']
            if math.hypot(v[1]-y,v[2]-z)<=3.3:
                mates[key]={'angle_deg':q,'stock_pin_in_round_bore_witness_mm':v}
            else:
                blocks[key]={'angle_deg':q,'witness_mm':v}
    opts.update(hard_crossings=blocks,expected_pin_mates=mates)
    return opts

def main():
    old,*_=vc.layout('vertical') # loads attributed optional meshes
    r={}
    for mode in ('legacy-planar','root-grid-6L'):
        result=audit(mode)
        nd=nodes(mode,0)
        b.b.write_mpd(list(nd.values()),[],b.ac.RAW,b.here/f'hinge-coupon-{mode}.mpd',{})
        r[mode]=result;print(mode,result)
    (b.here/'hinge-coupon-proof.json').write_text(json.dumps(r,indent=2)+'\n')
    assert not any(x['hard_crossings'] for x in r.values()),r
if __name__=='__main__':main()
