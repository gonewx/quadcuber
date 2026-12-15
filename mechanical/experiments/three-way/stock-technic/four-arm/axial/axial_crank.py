"""Original 32056/32524 crank-link fit coordinates; fixture adapter not approved."""
import json,math
import numpy as np
import axial as A
H=A.H
r,L,h,x0=16.,48.,-8.,-28.
def solve(deg):
    t=math.radians(deg)
    P=np.array([x0+r*math.cos(t),h+r*math.sin(t),0.])
    u=math.sqrt(L*L-P[1]**2)
    Q=np.array([P[0]+u,0.,0.])
    a=-(r*math.sin(t)+P[1]*r*math.cos(t)/u)
    return P,Q,a
def rows(deg):
    P,Q,_=solve(deg)
    start=np.array([x0,h,0])
    def rot(d):
        v=d/np.linalg.norm(d);n=np.array([0.,0.,1.])
        return np.column_stack((np.cross(n,v),n,v))
    return [('32056.dat',start,rot(P-start),4),('32524.dat',(P+Q)/2+[0,0,6],rot(Q-P),71),
            ('4519.dat',P+[0,0,4],A.BY_Z,0),('4519.dat',Q+[0,0,6],A.BY_Z,0),
            ('32062.dat',start,A.BY_Z,0)]
def write_mpd(deg):
    seen=set()
    lines=['0 FILE axial-crank.ldr','0 OEM crank link coupon (no installed carriage adapter, bench only).']
    for n,t,R,c in rows(deg):
        lines+=['1 '+str(c)+' '+' '.join(f'{v:.8g}' for v in np.r_[t/.4,R.ravel()])+' '+n]
        A.descendants(n,seen)
    for k in sorted(seen):
        lines+=['0 FILE '+k.removeprefix('p/').removeprefix('parts/'),*A.C.files[k]]
    (H/f'axial-crank-{deg:03d}deg.mpd').write_text('\n'.join(lines)+'\n')
def write():
    ranges={}
    for a,b in [(45,135),(30,150),(54,126)]:
        out=[]
        for t in range(a,b+1):
            P,Q,d=solve(t)
            aslope=abs(P[1])/math.sqrt(L*L-P[1]**2)
            out.append(dict(theta_deg=t,crank_pin_xy_mm=P[:2].tolist(),slide_pin_xy_mm=Q[:2].tolist(),
                            slope_dx_dtheta_mm_per_rad=d,absolute_side_to_axial_force_ratio=aslope))
        x=[q['slide_pin_xy_mm'][0] for q in out]
        ranges[f'{a}_{b}']={'net_travel_mm':max(x)-min(x),'slide_pin_u_mm':[min(x),max(x)],
            'max_frictionless_side_to_axial_ratio':max(q['absolute_side_to_axial_force_ratio'] for q in out),
            'minimum_abs_dx_dtheta_mm_per_rad':min(abs(q['slope_dx_dtheta_mm_per_rad']) for q in out)}
    note={'stock_crank':'32056 at its two 16mm separated cross holes (do not use perpendicular leg as pivot).',
    'stock_link':'32524 round holes 48 mm apart, stacked in W +6 mm relative to crank.',
    'crank_shaft_xy_mm':[x0,h],'slide_axis_y_mm':0.,'ranges':ranges,
    '24mm_core_hard_limits_at_carriage_centre_u_mm':[8.,32.],
    'limitations':['The output annulus/Q pin must still be coupled to the nonrotating carriage without crossing a guide, model and measure before driving.',
      'No off-axis mechanism is included in the stationary motor package, no measured Geekservo angles, force, or powered release.',
      'Nominal Jacobian is for rigid pin geometry only. Controller must remain before both hard stops and outside all pinch/singular zones.']}
    (H/'axial-crank-dimensions.json').write_text(json.dumps(note,indent=2)+'\n')
    for t in (45,90,135):write_mpd(t)
    print(json.dumps(ranges,indent=2))
if __name__=='__main__':write()
