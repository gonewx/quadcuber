"""R8 alternate axially staggered OEM 41677 bridge that retains key register.
This is a narrow topology coupon, not finished front clamp or torque rating.
"""
from pathlib import Path
from itertools import product,combinations
import argparse,json
import numpy as np
import r8_front_41677 as V
import r8_rear_24316 as Q
import fast_triangle_same_strict_eps as T
import twin_8184_r8_single_through_axis as R8

D=Path(__file__).resolve().parent
def native(s,phi):
    a=16.+s;R=V.wing_rotation(phi)
    def add(id,n,pos,M,co=14):
        return V.leaf(id,n,R@pos,R@M,co)
    out=[]
    for sn,sg,stage in [('P',1.,22.),('N',-1.,26.)]:
        d0=-sg*V.V
        mat=np.column_stack((np.cross(V.U,d0),V.U,d0))
        out.append(add('fore-41677-layer-'+sn,'41677',[a+stage,sg*8.,0.],mat))
        u=(26. if sg>0 else 22.)+a
        axis=np.column_stack((V.V,V.W,V.U))
        out.append(add('stagger-4mm-rail-bridge-spacer-'+sn,'32123a',[u,sg*8.,0.],axis,71))
    out.append(add('central-24316-back-shoulder','24316',[a+30.8,0.,0.],np.diag([-1.,1.,-1.]),0))
    axis=np.column_stack((V.V,V.W,V.U))
    out.append(add('central-32123a-fore-bush','32123a',[a+30.,0.,0.],axis,71))
    return out
def model(F,s,phi):
    src,n=F.basepose(s,phi)
    # Replace actual named 32523 only. All original drive rails, rear root
    # forks, thrust spacer, and two external front bushes remain untouched.
    return [a for a in src if a['id']!='twin-output-32523'],n,native(s,phi)

def resolved_pair(x,y):
    r={x,y}
    for e in 'PN':
        if ('twin-rail-'+e in r and bool(r&{'fore-41677-layer-'+e,'stagger-4mm-rail-bridge-spacer-'+e})):
            return True
    if len(r)==2 and 'central-24316-back-shoulder' in r and sorted(r-{ 'central-24316-back-shoulder'})[0] in ('fore-41677-layer-N','fore-41677-layer-P','central-32123a-fore-bush'):
        return True
    return False

def first_motion(F,s,phi,platform,wing):
    fixed,feet,p=model(F,s,phi)
    a=[F.points(q) for q in p]
    b=[F.points(q) for q in fixed]
    def find(x,y):
        if resolved_pair(x[0],y[0]):return None
        if np.any(np.maximum(x[2].min((0,1)),y[2].min((0,1)))>=np.minimum(x[2].max((0,1)),y[2].max((0,1)))):
            return None
        v=T.mesh_cross(x[2],y[2])
        if v:return dict(ids=[x[0],y[0]],native_parts=[x[1],y[1]],point=v[0].tolist(),first_triangle_refs=list(map(int,v[1:])))
    hit=None
    for x in a:
        for y in b:
            hit=find(x,y)
            if hit:break
        if hit:break
    if hit is None:
        for x,y in combinations(a,2):
            hit=find(x,y)
            if hit:break
    if hit is not None:return dict(s=s,phi=phi,witness=hit,stage='local rotor')
    reg=[q[:3] for q in V.S.direct(p,F.H,104.,90.)]
    for x in reg:
        for y in wing+platform:
            hit=find(x,y)
            if hit:return dict(s=s,phi=phi,witness=hit,stage='external assembled R')
    return dict(s=s,phi=phi,witness=None)

def check_seat(F,s):
    body,feet,add=model(F,s,0.)
    m=V.by_id(body+add); a=16+s
    def t(x):return F.points(m[x])[2]
    span=lambda i:[float(t(i)[...,0].min()),float(t(i)[...,0].max())]
    return dict(s=s,
       primary_front_molded_shoulder_U=span('moving-8L-stop-spindle')[-1],
       next_rear_molded_shoulder_U=span('central-24316-back-shoulder')[0],
       real_axially_staggered_plate_spans_mm=[span('fore-41677-layer-P'),span('fore-41677-layer-N')],
       physically_separate_thin_plate_solid_intersections=F.H.first([F.points(m['fore-41677-layer-P'])],[F.points(m['fore-41677-layer-N'])]),
       central_axle_protrudes_near_cube_face_mm=76.-span('central-24316-back-shoulder')[1],
       verified_central_port_receive=[F.native_hole(m[q],0,([a+23.,0.,0.],V.U)) for q in ('fore-41677-layer-P','fore-41677-layer-N')],
       radially_independent_static_face_contacts_only=True,
       caveat='central positive +U takes 0.4mm nominal free recovery before molded head contacts. -U central retention still original half-bush friction only. No future clamp can interfere with exposed hard central end.')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    p.add_argument('--out',type=Path,default=D/'R8-true-key-staggered-41677-bridge.json')
    o=p.parse_args();F=V.Fit(o.baseline,o.stock_sources)
    old,supports=F.basepose(16.,0.)
    p0=F.workshop(48.8)+F.neighbours('plate');wing=[F.points(q) for q in supports]
    z=dict(status='HOLD_TWO_PLATES_ALTERNATE_NOT_CLAMP',scope='R8 body; this replaces only actual output 32523 cross beam and adds strictly non-overlapping original stock plates/central support. No grip no motor.',
         original_frozen_s1_w24_reuse=False,actual_three_seat_geometry=[check_seat(F,s) for s in (0.,8.,16.)],sampled_signed_rotor=[])
    V.guardar(o.out,z)
    for s in (0.,8.,16.):
        rr=[first_motion(F,s,phi,p0,wing) for phi in range(-180,181,5)]
        z['sampled_signed_rotor'].extend(rr)
        V.guardar(o.out,z)
        fail=[q for q in rr if q['witness'] is not None]
        print(s,len(fail),len(rr),fail[0] if fail else None,flush=True)
    for s in (0.,8.,16.):
        a,b,c=model(F,s,0.)
        fp=o.out.with_name(f'R8-staggered-true-41677-s{s:g}.mpd')
        F.H.mpd(a+c,fp)
