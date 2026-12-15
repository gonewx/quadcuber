"""Independent B5 true-part envelope and G24 R2 realized-port planning.

Shows the real F/B pad contacts and any hold/neighbor-layer conflict for
56 mm ideal split cube. The B5 open tip axial pose is a dimensional probe
ONLY: no B5 output bridge is assembled to the OEM G24 W eye. No power.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
import s1_g24_r2 as G
from bare_s1_full import save_atomic,worldmap
from r3_pin_local import strict,section,radial
from s1_3749_32054_isolation import local

H=Path(__file__).resolve().parent
PUBLISHED=H/'published-cdd8e07'/'mechanical/experiments/three-way/stock-technic/four-arm'
HALF=28.
BAND=56./6.
RADIUS=math.sqrt(2)*HALF
TOL=1e-7

def clipped(poly,ax,p,sg):
    if not poly:return []
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        na=sg*(a[ax]-p);nb=sg*(b[ax]-p)
        if na>=0:out.append(a)
        if na*nb<0:
            out.append(a+(b-a)*na/(na-nb))
    return out

def best_radius(poly,ax):
    axes=[a for a in range(3) if a!=ax]
    best=(float('inf'),None)
    for p,q in zip(poly,poly[1:]+poly[:1]):
        A=p[axes];D=q[axes]-A;dd=float(D@D)
        t=0. if dd<1.e-15 else float(np.clip(-(A@D)/dd,0.,1.))
        m=p+t*(q-p);d=float(np.linalg.norm(m[axes]))
        if d<best[0]:best=d,m
    # For collision witnesses edges alone suffice generally. Also handle
    # projected very large triangles/boxes straddling the active axis.
    zz=[]
    for k in range(1,len(poly)-1):
        a,b,c=poly[0],poly[k],poly[k+1]
        m=np.stack([(b-a)[axes],(c-a)[axes]],axis=1)
        if abs(np.linalg.det(m))>1.e-12:
            l,r=np.linalg.solve(m,-a[axes])
            if l>=0 and r>=0 and l+r<=1:return 0.,a+l*(b-a)+r*(c-a)
    return best

def angle_cert(p,ax,sign):
    axes=[a for a in range(3) if a!=ax]
    alpha=math.atan2(p[axes[1]],p[axes[0]])
    # There is one ideal face diagonal direction in any 90° sweep.
    target=(alpha-math.pi/4)%(math.pi/2)
    if sign<0 and target>1.e-10:target-=math.pi/2
    a,b=p[axes]
    q=[a*math.cos(target)+b*math.sin(target),-a*math.sin(target)+b*math.cos(target)]
    return [math.degrees(target),q,HALF-max(abs(a) for a in q)]

def contact_zone(data,arm):
    rods=[]
    for p in data:
        if p['part_id']!='45590.dat':continue
        T=p['triangles_mm']
        # Permute to plane-normal axis 0 for actual rigid undeformed skin
        # intersecting nominal cube's y=±28 face. Clip all lateral section
        # lines at the actual box boundaries, not the rubber component AABB.
        f=p['origin_mm'][1]
        y=math.copysign(HALF,f)
        z=section(T[...,[1,0,2]],y)
        pts=[]
        for a,b in z:
            p0=0.;p1=1.;D=b-a
            for ax in [0,1]:
                if abs(D[ax])<1.e-10:
                    if abs(a[ax])>HALF:p0,p1=1.,0.
                    continue
                w=sorted([(-HALF-a[ax])/D[ax],(HALF-a[ax])/D[ax]])
                p0=max(p0,w[0]);p1=min(p1,w[1])
            if p0<=p1:pts += [a+p0*D,a+p1*D]
        if pts:
            lo=np.min(pts,0);hi=np.max(pts,0)
            rods.append(dict(id=p['id'],hard_not_asserted=False,y_face_mm=y,
                     world_X_range_mm=[float(lo[0]),float(hi[0])],world_Z_range_mm=[float(lo[1]),float(hi[1])],
                     X_center_layer_margin_mm=BAND-max(abs(lo[0]),abs(hi[0])),
                     Z_center_layer_margin_mm=BAND-max(abs(lo[1]),abs(hi[1])),
                     not_force_or_preload_measurement=True))
    return rods

def layer_check(parts,ax=0,sg=1):
    wit=[]
    for p in parts:
        T=p['triangles_mm']
        rr=sg*T[...,ax]
        ids=np.flatnonzero((rr.max(1)>BAND+1e-5)&(rr.min(1)<HALF-1.e-5))
        best=(RADIUS,None,None)
        for i in ids:
            poly=clipped(list(T[i]),ax,sg*(BAND+1.e-5),sg)
            poly=clipped(poly,ax,sg*(HALF-1.e-5),-sg)
            if len(poly)<2:continue
            r,q=best_radius(poly,ax)
            if r<best[0]:best=(r,q,int(i))
        if best[1] is not None and RADIUS-best[0]>1.e-6:
            a,b,c=angle_cert(best[1],ax,1)
            an,bn,cn=angle_cert(best[1],ax,-1)
            wit.append(dict(id=p['id'],part=p['part_id'],material=p['material'],
                  min_radius_mm=best[0],witness_world_ldraw_mm=best[1].tolist(),triangle=best[2],
                  ideal_positive_angle_deg=a,inside_ideal_target_positive_mm=c,
                  ideal_negative_angle_deg=an,inside_ideal_target_negative_mm=cn))
    return wit

def b5_front(y):
    return [p for p in y if p.get('group')=='stock-front']

def mesh_pair(a,b):
    x=a['triangles_mm'];y=b['triangles_mm']
    hit=strict(x,y)
    if not hit:return None
    return dict(ids=[a['id'],b['id']],ldraw=[a['part_id'],b['part_id']],materials=[a['material'],b['material']],
        witness_world_ldraw_mm=hit['witness_UVW_mm'],triangles=[hit['moving_triangle'],hit['fixed_triangle']])

def empty_snapshot(D,cassette,hold,roll,s,opening):
    # The real meshes are not re-generated envelope approximations. The
    # shift physically translates ONLY the published B5 front subset;
    # there's no mounting relation to the G24 cassette yet.
    z=b5_front(D.parts('R',opening,roll,include_fixed=False))
    q=[]
    for p in z:
        r=p.copy();r['triangles_mm']=p['triangles_mm']+[16.-s,0.,0.];q.append(r)
    all_checks={}
    for key,d in [('actual holding F/B B5 fronts',hold),('real G24 stock around R (no joint)',cassette)]:
        b=np.array([[x['triangles_mm'].min((0,1)),x['triangles_mm'].max((0,1))] for x in d])
        contacts=[]
        for p in q:
            a=p['triangles_mm'];ids=np.flatnonzero(np.all(np.minimum(a.max((0,1)),b[:,1])-np.maximum(a.min((0,1)),b[:,0])>1.e-7,axis=1))
            for i in ids:
                k=mesh_pair(p,d[i])
                if k:contacts.append(k)
        all_checks[key]=contacts
    # Precise 56mm body (cube still held by opposite clamp, not in air).
    # Classifies hard/soft against the square world AABB at reset, no layer
    # rotation in empty-return phase; use native triangle clipping.
    blockers=[]
    for p in q:
       T=p['triangles_mm'];lo=T.min(1);hi=T.max(1)
       cand=np.flatnonzero(np.all((hi>-28.+1.e-7)&(lo<28.-1.e-7),axis=1))
       for i in cand:
          poly=list(T[i])
          for a in range(3):
             poly=clipped(poly,a,-28.,1)
             poly=clipped(poly,a,28.,-1)
          if not poly:continue
          w=np.mean(poly,axis=0);d=28.-float(np.max(abs(w)))
          if d>1.e-7:
            blockers.append(dict(part=p['id'],part_id=p['part_id'],material=p['material'],
                    cube_strict_interior_depth_mm=d,witness_xyz_mm=w.tolist(),tri=i))
            break
    return dict(s_mm=s,roll_deg=roll,open_fraction=opening,no_kinematic_attachment=True,
                meshes=all_checks,cube_strict=blockers)

def true_port():
    x=G.local_body('R',16.,0.,'inner-splice',False)
    hub=next(t for i,n,t in sum(x,[]) if i=='R-front-output-key-bearing')
    rounds=[]
    ang=np.radians(np.arange(.5,360.,.5))
    J=hub[...,[2,0,1]]
    for p in (-2.1,0.1,2.1):
        ri,ro=radial(section(J,p,44.,8.),ang)
        assert np.all(np.isfinite(ri))
        rounds.append(dict(abs_W_mm=p,ring_radius_min_mm=float(ri.min()),ring_radius_max_mm=float(ri.max())))
    o,T=worldmap(G.C,'R')
    w=T@[44.,8.,0.]+o
    return dict(native_part='6536.dat',world_center_R_XYZ_mm=w.tolist(),R_face_plane_X_mm=28.,
        parallel_gap_eye_center_to_face_mm=float(w[0]-28.),
        actual_W_round_radial_probe=rounds,
        port_actual_rotation_axis_around_U=True,
        jaw_pivots_proposed_independent_original_R_XYZ_mm=[[64.,-32.,0.],[64.,32.,0.]],
        relative_pivots_to_true_eye_xyz_mm=[[12.,-40.,0.],[12.,24.,0.]],
        mid_layer_B5_R_pressure_position_nominal_xyz_mm=[[26.422,-27.7,0.],[26.422,27.7,0.]],
        pitch_bending_about_free_W_hinge_Nmm_per_each_1N_pad=25.578,
        release_evidence='One W transverse round pin carries double shear only with a two-ear stock structure; it is still a free hinge about W. Need a second noncoaxial link/positive two-sided hard shoulder, a captured U torque transfer and actual actuation with independent real clutch proof. B5 roots are not physically attached.')

def audit(out,base,source):
    G.ready(base)
    sys.path.insert(0,str(source/'b4'))
    import b5_head as D
    D.assets()
    holds={a:D.parts(a,0,0,include_fixed=False) for a in 'FBRL'}
    rtrue=true_port()
    d=dict(scope=__doc__,source=G.REF,contact_hardware_name='OEM B5-recessed-5713 published real pitch',G24_real_port=rtrue,
       nominal_contact_face_sections={a:contact_zone(q,a) for a,q in holds.items()},adjacent_layer_r_scan=[],r_empty_shape_probes=[],release=False)
    for a in 'FB':
        for s in (-1,1):
            x=layer_check(holds[a],0,s)
            d['adjacent_layer_r_scan'].append(dict(orthogonal_support=a,R_X_layer_sign=s,hold_roll_deg=0.,
                sup_parts=len(holds[a]),radial_ideal_box_union_radius_mm=RADIUS,
                hard=[],rubber=[]))
            z=d['adjacent_layer_r_scan'][-1]
            for y in x:z[y['material']].append(y)
            print(a,s,'hard',len(z['hard']),'rubber',len(z['rubber']),flush=True)
    orig=[]
    for a in 'RLFB':
        o,T=worldmap(G.C,a)
        C=G.local_body(a,0. if a=='R' else 16.,0.,'inner-splice',False)
        orig.extend(dict(id=i,part_id=n,triangles_mm=q@T.T+o,material='hard') for i,n,q in sum(C,[]))
    dest=b5_front(holds['F'])+b5_front(holds['B'])
    for a in [-90.,-60.,-45.,-30.,0.,30.,45.,60.,90.,180.,-180.]:
        current=empty_snapshot(D,orig,dest,a,0.,1.)
        d['r_empty_shape_probes'].append(current);save_atomic(out,d)
        print('diagnostic',a,'holding',len(current['meshes']['actual holding F/B B5 fronts']),
             'case',len(current['meshes']['real G24 stock around R (no joint)']),
             'cube',[(o['part'],o['material']) for o in current['cube_strict'][:4]],flush=True)
    return d

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=PUBLISHED)
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-r2-b5-envelope.json')
    a=p.parse_args();audit(a.output,a.base,a.published_b5)

