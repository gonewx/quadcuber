"""Stock-only one-actuator jaw equalizer coupon, not a four-arm retrofit.

Runs the actual B5 rubber-shoe native CAD and original 32-mm jaw links.
Positive Y is down in the stock LDraw frame; x points toward the cube.
The isolated carrier attaches at W=+8 mm. It does not have a validated
connection through the parent's rotating 60T ring, so it is a bench coupon.
"""
from __future__ import annotations

from hashlib import sha256
import json
from math import cos, sin, radians, degrees, sqrt
from pathlib import Path
import os
import sys

import numpy as np
from scipy.optimize import brentq

HERE=Path(__file__).resolve().parent
STOCK=HERE.parent if (HERE.parent/'stock_head.py').is_file() else HERE.parent/'one'
if 'QC_STOCK_BASE' not in os.environ:
    for parent in HERE.parents:
        if (parent/'mechanical'/'candidate.py').is_file():
            os.environ['QC_STOCK_BASE']=str(parent)
            break
sys.path[:0]=[str(STOCK/'b4'),str(STOCK/'b2'),str(STOCK)]
import b5_head as B5

B,M,C=B5.B,B5.B.M,B5.B.C
RADIUS,LEN,TARGET=8.,32.,.15


def j(beta, sy):
    a=radians(beta)
    return np.array([-64.-16.*cos(a),sy*(32.-16.*sin(a))])


def rocker_end(phi_deg,sy):
    p=radians(phi_deg)
    return np.array([sy*RADIUS*sin(p),sy*RADIUS*cos(p)])


def centre_needed(phi,beta,sy):
    q=rocker_end(phi,sy)
    p=j(beta,sy)
    return p[0]+sqrt(LEN**2-(q[1]-p[1])**2)-q[0]


def solve(up,de):
    phi=brentq(lambda p:centre_needed(p,up,-1)-centre_needed(p,de,1),-39.,39.)
    return centre_needed(phi,up,-1),phi


def closure_residual(x,phi,up,de):
    return max(abs(np.linalg.norm([x,0]+rocker_end(phi,sy)-j(b,sy))-LEN)
               for sy,b in [(-1,up),(1,de)])


def pressure(beta, sy, dy):
    return B._pressure(B5.pad_at(radians(beta),sy),sy)['gap_mm']+sy*dy


def measure(dy):
    B5.assets()
    betas=[brentq(lambda b: pressure(b,sy,dy)+TARGET,5.5,20.) for sy in (-1,1)]
    x,phi=solve(*betas)
    return {"assumed_dy_mm":dy,"beta_degrees":betas,"carrier_x_mm":x,"rocker_yaw_degrees":phi,
           "pad_gaps_mm":[pressure(beta,sy,dy) for beta,sy in zip(betas,(-1,1))],
           "link_length_error_max_mm":closure_residual(x,phi,*betas),
           "pins_xyz_mm":{"upper":list(np.r_[[x,0.]+rocker_end(phi,-1),-8.]),
                          "carrier": [x,0.,8.],
                          "lower":list(np.r_[[x,0.]+rocker_end(phi,1),8.])}}


def cases():
    B5.assets()
    return [measure(y) for y in (-1.,-.5,0.,.5,1.)]


def rows(dy, bench_guides=False, actuator=False, open_deg=None):
    if open_deg is None:
        v=measure(dy)
    else:
        x,p=solve(open_deg,open_deg)
        v=dict(carrier_x_mm=x,rocker_yaw_degrees=p,beta_degrees=[open_deg,open_deg])
    x=v['carrier_x_mm']; phi=v['rocker_yaw_degrees']
    rows=[]
    def push(label,part,pos,rot,color):
        rows.append(dict(label=label,part=part,p=np.array(pos),r=np.array(rot),color=color))
    w=np.array([0.,0.,1.])
    def link_rotation(a):
        d=np.array(a,dtype=float)
        d/=np.linalg.norm(d)
        return M.orient(np.cross(w,d),'+z',d)
    push('three-hole equalizer','32523.dat',[x,0.,0.],link_rotation(np.r_[rocker_end(phi,1),0.]),14)
    push('offset axial entry (fixture only)','32013.dat',[x,0.,8.],M.CROSSHEAD_ROT,1)
    push('carrier pivot axle','3705.dat',[x,0.,0.],M.ALONG_Z,0)
    # centre pivot ferrules outside the rocker / carrier layers
    for z in (-6.,14.):
        push('carrier pivot half-bush','32123a.dat',[x,0.,z],M.BUSH_Z,71)
    push('single axial input: use hand push before existing servo','3708.dat',[x-52.,0.,8.],M.ALONG_X,0)
    for sy,beta in zip((-1,1),v['beta_degrees']):
        side='upper' if sy<0 else 'lower'
        z=8.*sy
        p=np.r_[j(beta,sy),z]
        q=np.r_[[x,0.]+rocker_end(phi,sy),z]
        push(side+' 32-mm link','32316.dat',(p+q)/2.,link_rotation(p-q),4 if sy<0 else 2)
        push(side+' output axle','4519.dat',[q[0],q[1],z/2.],M.ALONG_Z,0)
        for end in (z/2.-10.,z/2.+10.):
            push(side+' output half-bush','32123a.dat',[q[0],q[1],end],M.BUSH_Z,71)
        push(side+' root-joint pin (attach to same original jaw joint)','3673.dat',p-[0,0,4*sy],M.ALONG_Z,0)
    if bench_guides:
        # Two isolated stock bearing seats. One round hole each for the input
        # axle; outside holes share two stationary keyed braces and spacers.
        for ax in (-112.,-88.):
            push('bench stationary 5L guide','32316.dat',[ax,0.,8.],M.orient('+z','+x','+y'),71)
        for yy in (-16.,16.):
            push('bench external 6L guide brace','3706.dat',[-100.,yy,8.],M.ALONG_X,0)
            for ax in (-104.,-96.):
                push('bench 8mm span bush','3713.dat',[ax,yy,8.],M.BUSH_X,71)
            for ax in (-118.,-82.):
                push('bench external brace collar','32123a.dat',[ax,yy,8.],M.BUSH_X,71)
    if actuator:
        # Raster-shift the known actuator link stack. The side mount has its
        # actual existing Geekservo envelope, not validated vendor clearance.
        # The nominal centre is positioned by the original opposed collars.
        s=(x-drive_home_x())/.4
        for i,p in enumerate(C.module(s,0),1):
            if i in {59,60,61,62,72,73,74} or 87<=i<=96:
                push(f'provisional existing actuator/coupling {i}',p.name,p.pos*.4+[8.,0.,8.],p.rot,p.color)
    return rows


def drive_home_x():
    return measure(0.)['carrier_x_mm']-.2


def mpd(seq,path):
    seen=set()
    def reg(name):
        if name in seen: return
        seen.add(name)
        for l in C.files[name]:
            p=l.lower().replace('\\','/').split()
            if p and p[0]=='1':
                child=' '.join(p[14:])
                options=(child,'p/'+child,'parts/'+child)
                reg(next(k for k in options if k in C.files))
    for e in seq:
        reg(e['part'])
    head=['0 FILE stock-pressure-equalizer.ldr','0 CAD-ONLY TEST COUPON, UNPOWERED, NOT AN INTEGRATED HEAD.']
    for e in seq:
        head+=['0 '+e['label'],
               '1 '+str(e['color'])+' '+' '.join(f'{v:.9g}' for v in np.r_[e['p']/.4,e['r'].ravel()])+' '+e['part']]
    head+=['0 STEP']
    for k in sorted(seen):
        head+=['0 FILE '+k.removeprefix('p/').removeprefix('parts/'),*C.files[k]]
    path.write_text('\n'.join(head)+'\n')


def main():
    p=HERE/'equalizer'
    p.mkdir(exist_ok=True)
    x=cases()
    for y,label in [(-.5,'left-offset'),(0.,'center'),(.5,'right-offset')]:
        mpd(rows(y),p/f'equalizer-{label}.mpd')
        mpd(rows(y,True),p/f'equalizer-bench-{label}.mpd')
    mpd(rows(0.,True,True),p/'equalizer-existing-servo-neutral.mpd')
    mpd(rows(.5,True,True),p/'equalizer-existing-servo-offset.mpd')
    mpd(rows(0.,True,True,25.),p/'equalizer-existing-servo-open.mpd')
    doc={"status":"HOLD_LOAD_AND_ROTATING_INTERFACE",
         "source_sha256":sha256((STOCK/'b4'/'b5_head.py').read_bytes()).hexdigest(),
         "actual_jaw_joint":"B5 original root X=-64 Y=±32 mm, output pin 16 mm behind each pivot",
         "equalizer":"Three circular holes in 32523 at 8 mm spacing. Same two stock 32316 links operate in their original W=±8 planes. Pivot is a single input along X, at W=+8 in this fixture.",
         "contact_target_mm_assumed":TARGET,"cases":x,
         "existing_servo_fixture":{"drive_mount_translation_mm":[8.,0.,8.],
             "authority":"Demo geometry for existing motor from repository. Pitch offset by one hole in each of X&W only for separate bench fixture. Actual torque, backlash, travel limits and frame grounding not measured.",
             "geometric_end_angles_degrees":[degrees(M.servo_theta_for(.2/.4)[0]),
                 degrees(M.servo_theta_for((solve(25,25)[0]-drive_home_x())/.4)[0])]},
         "physical_caveats":["No stiffness, friction, actuation, positive hold after power loss, or CAD full-head clearance is claimed.",
           "Offset provisional carrier allows this disconnected coupon only. Original machine push rod is centred at W=0; it cannot be reused in-place without a new carrier.",
           "Bench files add a two-station hand-support guide (24 mm spacing) to the single actuator shaft. External spring/reaction and rotating drive are not supplied. Do not use servo or turn a cube with the coupon alone."] }
    (p/'equalizer-kinematics.json').write_text(json.dumps(doc,indent=2)+'\n')
    for one in x:
        print("Input",one["assumed_dy_mm"],"mm",one["carrier_x_mm"],one["rocker_yaw_degrees"],one["beta_degrees"])

if __name__=='__main__': main()
