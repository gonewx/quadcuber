#!/usr/bin/env python3
"""Prove continuous moving-part clearance to the new static EV3 case, for the frozen mechanism geometry."""
import json,math,subprocess
import numpy as np
import build_correction as b
from native_check import bounds,crossing,gap

def distance(l,h,ll,hh):
    return float(np.maximum(l-hh,ll-h).max())

def vertices(n,nd,pose):
    return np.unique(b.mv(n,nd,pose).reshape(-1,3),axis=0)

def ancestry(n,nd):
    roll=[]
    while n:
        roll.append(n['id'])
        n=nd.get(n['parent'])
    return roll

def main():
    old,nd,_=b.layout()
    case=b.mv(nd['motor-table'],nd,k='99550c01.dat')
    hub=b.mv(nd['motor-table'],nd,k='99617c01.dat')
    l,h=bounds(case)
    # Encode the full exposed domain, not just the video's selected frames. The cup and drive rotate
    # about world Y so their altitude bands remain exact for all angles (not sampled).
    js="""const m=require('./mechanism');
const out=Array.from({length:361},(_,i)=>m.geom({...m.initial(),jaw:0,crank:i/4}));
console.log(JSON.stringify(out));"""
    poses=json.loads(subprocess.check_output(['node','-e',js],cwd=b.td,text=True))
    moving={}; rotating={}; nearby={}
    # Frozen four-bar d²=4864−1536sin(a)+4608cos(a) decreases for 0≤a≤π/2.
    # If P is the crank lug, |P'|=48 mm/rad. For e=(B−P)/d, |arg(e)'|≤48/dmin.
    # Relative P-Q angle to e has derivative |m'|/sqrt(r²−m²), with m=(d²+r²−s²)/(2d).
    dmin,dmax=math.sqrt(3328),math.sqrt(9472)
    r,s=math.sqrt(512),80
    m=lambda d:(d*d+r*r-s*s)/(2*d)
    hmin=math.sqrt(r*r-max(abs(m(dmin)),abs(m(dmax)))**2)
    roll_rate=48/dmin + 48*.5*(1+(s*s-r*r)/(dmin*dmin))/hmin
    follower_rate=(48+r*roll_rate)/s
    half_grid_rad=math.radians(.125)
    for k,n in nd.items():
        if not n.get('meshId') or n['parent']=='frame':continue
        chain=ancestry(n,nd)
        base=vertices(n,nd,poses[0])
        if n['parent'] in ('table','input_drive'):
            floor=float(base.min(0)[1])
            rotating[k]={'continuous_y_clearance_mm':round(floor-h[1],6)}
            continue
        cart='coupler' in chain
        grip='jaw-left' in chain or 'jaw-right' in chain
        jawSign=-1 if 'jaw-left' in chain else 1
        pinion='jaw-pinion' in chain
        # Its local jaw angle may vary independently. A cubical envelope encloses its complete rotary
        # sweep: radius about the transverse axis decreases neither with four-bar nor jaw actuation.
        dev=0.0
        if pinion:
            dev=2*float(np.linalg.norm((base-np.array([0,48,-52]))[:,:2],axis=1).max())
        if cart:
            radius=float(np.linalg.norm(base[:,1:]-[-48,0],axis=1).max())+dev
            speed=48+radius*roll_rate
        else:
            if 'crank-root' in chain:anchor=(-48,-48);omega=1
            elif 'follower-root' in chain:anchor=(-32,-96);omega=follower_rate
            else:raise AssertionError(k)
            radius=float(np.linalg.norm(base[:,1:]-anchor,axis=1).max())
            speed=radius*omega
        min_gap=1e6
        where=None
        raw=np.unique((b.ac.tris(n['meshId'])@b.ac.c.a.CV).reshape(-1,3),axis=0)
        for i,pose in enumerate(poses):
            b.ac.N=nd
            mat,v=b.ac.transform(n,{},pose)
            P=raw@mat.T+v
            ll,hh=P.min(0)-dev,P.max(0)+dev
            if grip: # The three-point propagation is rigid along world X; covers entire 0..16 mm.
                ll[0]+=min(0,jawSign*16)
                hh[0]+=max(0,jawSign*16)
            gg=distance(l,h,ll,hh)
            if gg<min_gap:min_gap,where=gg,i*.25
        moving[k]={'nearest_sample_deg':where,'vertex_speed_upper_mm_per_rad':round(speed,6),
                   'sample_aabb_gap_mm':round(min_gap,6),
                   'continuous_gap_lower_mm':round(min_gap-half_grid_rad*speed,6)}
    assert all(item['continuous_gap_lower_mm']>0 for item in moving.values()),moving
    assert all(item['continuous_y_clearance_mm']>0 for item in rotating.values()),rotating
    shaft=b.mv(nd['motor-drive-axle'],nd)
    # These two meshes intentionally share the shaft bore. Nominal check at home is not a spin/fit proof.
    drive={'shaft_vs_case_home_strict_crossing_mm':crossing(shaft,case),
           'shaft_vs_output_bore_home_strict_crossing_mm':crossing(shaft,hub),
           'shaft_mm_Y':[round(v[1],5) for v in bounds(shaft)],
           'hub_mm_Y':[round(v[1],5) for v in bounds(hub)],
           'gear_mm_Y':[round(v[1],5) for v in bounds(b.mv(nd['pinion-20'],nd))]}
    near=min((v['continuous_gap_lower_mm'],k) for k,v in moving.items())
    rotnear=min((v['continuous_y_clearance_mm'],k) for k,v in rotating.items())
    result={'scope':'Motor case versus the frozen 4-bar and cup geometry only. Native motor shell excludes output gear and switch/cable additions. No physical force/fit acceptance.',
      'grid_deg':.25,'algebraic_roll_rate_upper_rad_per_rad':roll_rate,'algebraic_minimum_branch_height_mm':hmin,
      'worst_moving_proof_gap_mm':near,'worst_yaw_proof_gap_mm':rotnear,'rotary':rotating,'moving':moving,
      'shaft_bore_home':drive,'physicalAcceptance':False}
    (b.here/'motor-motion-proof.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(near,rotnear,drive)

if __name__=='__main__':main()
