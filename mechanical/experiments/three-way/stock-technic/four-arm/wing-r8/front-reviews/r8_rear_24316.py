"""Original 24316 molded shoulder as real -U rail stop; +U remains HOLD."""
from pathlib import Path
from itertools import product
import argparse,json
import numpy as np
import r8_front_41677 as V
import twin_8184_r8_single_through_axis as R8
D=Path(__file__).resolve().parent

def c(a,b):return float(a[0]*b[1]-a[1]*b[0])
def intersection(T,L):
    if c(L[1]-L[0],L[2]-L[0])<0:L=L[[0,2,1]]
    poly=T
    for k in range(3):
        a,b=L[k],L[(k+1)%3]
        q=[]
        for i,p in enumerate(poly):
            x=poly[(i+1)%len(poly)]
            a0,b0=c(b-a,p-a),c(b-a,x-a)
            if a0>=-1.e-9:q.append(p)
            if (a0>=-1.e-9)!=(b0>=-1.e-9):q.append(p+(x-p)*a0/(a0-b0))
        poly=q
        if not len(poly):return 0.
    return abs(sum(c(poly[i],poly[(i+1)%len(poly)]) for i in range(len(poly)))/2.)

def section(F,G,u):
    k=np.flatnonzero(np.all(abs(F[:,:,0]-u)<1.e-8,axis=1))
    l=np.flatnonzero(np.all(abs(G[:,:,0]-u)<1.e-8,axis=1))
    A=F[k][:,:,1:];B=G[l][:,:,1:]
    vs=[]
    for i,a in enumerate(A):
        for j,b in enumerate(B):
            if np.any(a.min(0)>b.max(0)) or np.any(b.min(0)>a.max(0)):continue
            z=intersection(a,b)
            if z>1e-7:vs.append([z,int(k[i]),int(l[j])])
    return dict(U_mm=u,total_face_projected_overlap_mm2=sum(z[0] for z in vs),
                largest_native_pair=max(vs) if vs else None,coplanar_faces_counts=[len(k),len(l)])

def replacement(stock,phi,change=True,shift=0.):
    if not stock['id'].startswith('twin-rail-'):return stock
    if not change:return stock
    r=V.wing_rotation(phi)
    return dict(stock,part='24316.dat',
       xyz_mm=(np.asarray(stock['xyz_mm'])+r@[.8+shift,0.,0.]).tolist(),
       note='Actual integral front shoulder. Rear -U only mechanical; forward +U is not positively retained.')

def ax_ext(t):return [float(t[...,0].min()),float(t[...,0].max())]

def scan(F,s,phi,variant):
    b,k,n=F.body(s,phi,54.,variant)
    q=[replacement(x,phi) for x in b]
    a=[F.points(x) for x in q if x['id'].startswith('twin-rail-')]
    stat=[F.points(x) for x in q+n if not x['id'].startswith('twin-rail-')]
    hits=[]
    for r in a:
        side=r[0][-1]
        mates={'twin-root-41677-'+side,'twin-rigid-spacer-'+side,'twin-output-32523','41677-front-'+side}
        for c in stat:
            j=F.H.first([r],[c])
            if j and c[0] not in mates:hits.append(j)
    return dict(s=s,phi=phi,variant=variant,unsupported_collision_hits=hits)

def stage_fit(F,s):
    b,k,x=F.body(s,0.,54.,'plate')
    objects=V.by_id(b+x)
    w=16.+s
    out=[]
    for k in 'PN':
        p=objects['twin-rail-'+k]; a0=F.points(p)[2]
        b=replacement(p,0.)
        plate=F.points(objects['41677-front-'+k])[2]
        shoulder=F.points(b)[2]
        old_locked=F.points(objects['twin-root-41677-'+k])[2]
        span=ax_ext(shoulder); Uface=w+32.
        axial_face=section(shoulder,plate,Uface)
        positive_negative=[]
        for sh in (-1.,-.5,-.1,0.,.25,.5,1.,2.,4.,8.):
            n=F.points(replacement(p,0.,shift=sh))[2]
            pair=F.H.first([(p['id'],'24316.dat',n)],[('new 41677 cross face','41677.dat',plate)])
            analytic_start_face=axial_face['total_face_projected_overlap_mm2']>0. and sh<0.
            positive_negative.append(dict(axle_shift_U_mm=sh,fore_shoulder_analysis_two_solids_overlap=analytic_start_face and sh>=-.5,
                  surface_candidate=None if not pair else pair['point_native_mm'],
                  first_original_root_overlap_mm=max(0.,min(ax_ext(n)[1],ax_ext(old_locked)[1])-max(ax_ext(n)[0],ax_ext(old_locked)[0])),
                  note='Any existing cross-hole flank result is a fit, not positive stop; only the annular face carries defined -U thrust.'))
        out.append(dict(rail=k,old_4519_U_mm=ax_ext(a0),true_24316_U_mm=span,
              true_41677_U_mm=ax_ext(plate),direction='rearwards -U, toward motors',
              rear_tip_immersion_in_root_mm=max(0.,min(span[1],ax_ext(old_locked)[1])-max(span[0],ax_ext(old_locked)[0])),
              actual_plane_stop=axial_face,plusU_escape_not_positively_stopped=True,perturbed_shift=positive_negative))
    return dict(s=s,rails=out)

def rear_insertion(F,s):
    b,k,n=F.body(s,0.,54.,'plate')
    stat=[F.points(x) for x in b+n]
    rs=[]
    for p in b:
        if not p['id'].startswith('twin-rail-'):continue
        side=p['id'][-1]
        mates={'twin-root-41677-'+side,'twin-rigid-spacer-'+side,'twin-output-32523','41677-front-'+side}
        bad=[]
        for shift in np.linspace(20.,0.,41):
            c=F.points(replacement(p,0.,shift=shift))
            for x in stat:
                if x[0] in mates or x[0]==p['id']:continue
                z=F.H.first([c],[x])
                if z:bad.append(dict(offset_U_mm=float(shift),**z));break
        rs.append(dict(rail=side,feeding_from_positive_U_fore_side=True,sampled_steps=41,
                       hard_unmated_samples=len(bad),first_failure=bad[0] if bad else None))
    return rs

def run(p):
    F=V.Fit(p.baseline,p.stock_sources)
    cfg=dict(status='HOLD_REAR_ONE_DIRECTION_STOCK_ONLY',variant='24316 elongated fore-molded shoulder replaces each 4519; both -U stops bear on OEM 41677 face; no new wall or retention on remaining +U axial sense.',
             no_verified_pull_force=True,no_assembly_with_real_pad_approved=True,
             fixture_source_commit=V.S.COMMIT,three_native_end_stages=[stage_fit(F,s) for s in (0.,8.,16.)],
             intervention_scope='Does not change R8 central 55013 spindle or old 3706 base axes. Does not represent S1/W24.',
             nominal_feed=[dict(s=s,steps=rear_insertion(F,s)) for s in (0.,8.,16.)],rotor_tests=[])
    V.guardar(p.out,cfg)
    print('tip shoulder annulus patches',[[round(q['actual_plane_stop']['total_face_projected_overlap_mm2'],5) for q in r['rails']] for r in cfg['three_native_end_stages']],flush=True)
    print('feed',[[a['hard_unmated_samples'] for a in d['steps']] for d in cfg['nominal_feed']],flush=True)
    for s,phi in product((0.,8.,16.),range(-180,181,15)):
        row=scan(F,s,phi,'plate')
        cfg['rotor_tests'].append(row)
    V.guardar(p.out,cfg)
    for s in (0.,8.,16.):
        o,k,n=F.body(s,0.,54.,'plate')
        m=[replacement(x,0.) for x in o]+n
        F.H.mpd(m,p.out.with_name(f'R8-solid-rear-stop-24316-s{s:g}.mpd'))
    print('new shape -U stop bracket internal hits',sum(bool(q['unsupported_collision_hits']) for q in cfg['rotor_tests']), '/', len(cfg['rotor_tests']),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    a.add_argument('--out',type=Path,default=D/'R8-rear-stock-24316-stop.json')
    run(a.parse_args())
