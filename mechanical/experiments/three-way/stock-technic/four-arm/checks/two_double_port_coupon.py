"""Two real W pin holes / two stock cheek torque-port coupon on nose16.

Replace the rear follow sleeve by a half sleeve and second axle-keyed
6536, at -12 vs the front +12 mm from yoke a. Two 32449 cheeks bridge
the actual W-hole separation 24 mm. This is not a claw, and no
contact, strength, safe retention or installed motor is inferred.
"""
import argparse,hashlib,json
from itertools import product
from pathlib import Path
import numpy as np
import two_dock_machine_screen as D
import two_short_locator as S
import two_angle_window as Q

N=D.N
BEAM_U=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
W_AX=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
I=np.eye(3)
YAX=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])

def parts(s,phi,docked,collared):
    a=16.+s
    p=[q for q in N.one(s,phi,docked) if q['id']!='rear-yoke-follow-collar']
    rx=N.rX(phi); new=[]
    def append(id,n,o,r=I,category='two-W-port-coupon'):
        new.append(dict(id=id,part=n+'.dat',xyz_mm=(rx@np.asarray(o,float)).tolist(),rot=(rx@r).tolist(),group=category,
                   step=12,color=4 if 'cheek' in id else 71,note='CAD coupon only; does not supply built pad arms.'))
    append('two-port-rear-key-block','6536',(a-12.,0.,0.))
    append('two-port-rear-spacer','32123a',(a-6.,0.,0.),N.GEAR_X)
    for z,ss in [(-6.,'N'),(6.,'P')]:
        append('two-port-cheek-'+ss,'32449',(a,8.,z),BEAM_U)
    for name,u in [('rear',a-12.),('front',a+12.)]:
        append('two-port-cross-'+name,'4519' if collared else '32062',(u,8.,0.),W_AX)
        if collared:
            for z,ss in [(-10.,'N'),(10.,'P')]:
                append(f'two-port-cross-bush-{name}-{ss}','32123a',(u,8.,z),I)
    return p,new

def event(s,phi,docked,collared):
    orig,new=parts(s,phi,docked,collared)
    arms=lambda ps:[(p['id'],p['part'],N.mesh(p)) for p in ps]
    body=arms(orig);test=arms(new)
    keep={z['id']:z for z in orig+new}
    matched={
        ('two-port-rear-key-block','moving-8L-stop-spindle'),('two-port-rear-spacer','moving-8L-stop-spindle'),
        ('two-port-cross-rear','two-port-rear-key-block'),('two-port-cross-front','front-output-key-bearing'),
    }
    for name in ('rear','front'):
      for ss in ('N','P'):
        matched.update({('two-port-cross-'+name,'two-port-cheek-'+ss),
                        ('two-port-cross-'+name,'two-port-cross-bush-'+name+'-'+ss)})
    wh={tuple(sorted(x)) for x in matched}
    rejected=[]
    owned=[]
    for i,a in enumerate(test):
        for b in body+test[i+1:]:
            if Q.first([a],[b]) is None:continue
            v=Q.first([a],[b])
            if tuple(sorted(v['parts'])) in wh:owned.append(v)
            else:rejected.append(v)
    points={}
    for id in ('two-port-rear-key-block','front-output-key-bearing','two-port-cheek-N','two-port-cheek-P'):
        a=keep[id]; r=np.array(a['rot']);t=np.array(a['xyz_mm'])
        h=[]
        for p,d in S.holes(a['part']):
          h.append({'centre_fixture_mm':(r@p+t).tolist(),'axis_fixture':(r@d).tolist()})
        if a['part']=='32449.dat':
            # Exact native end axle holes come from the axlehol4 primitive.
            for u in (-12.,12.):
                h.append({'centre_fixture_mm':(r@[0.,0.,u]+t).tolist(),
                          'axis_fixture':(r@[0.,1.,0.]).tolist(),'native_type':'end axlehol4'})
        points[id]=h
    return dict(slide_mm=s,phi_deg=phi,docked=docked,collared_W_axes=collared,
       native_holes=points,strict_unexpected=rejected,designated_native_key_pin_related_crossings=owned)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('-o','--output',type=Path,required=True)
    ap.add_argument('--collared',action='store_true')
    ap.add_argument('--snapshots',type=Path)
    ar=ap.parse_args()
    out=dict(scope=__doc__,nose_source_sha256=hashlib.sha256(Path(N.__file__).read_bytes()).hexdigest(),
          acceptance='NONE. Negative CAD evidence only, or no strict hit at sampled pose.',
          retention='Flush W 32062 stops U shear while engaged but has no positive retention along W. 4519 + 32123a geometry offers stock end bushes but their physical anti-walk force not known. Reverse U preload not proved. Mechanically test before any use.',
          rows=[])
    for s,phi in [(16.,0.),(16.,15.),(16.,30.),(16.,45.),(16.,60.),(16.,75.),(16.,90.),
                  (8.,0.),(8.,45.),(0.,0.),(0.,45.),(0.,90.)]:
        row=event(s,phi,s==16.,ar.collared)
        out['rows'].append(row);ar.output.write_text(json.dumps(out,indent=2)+'\n')
        print(s,phi,len(row['strict_unexpected']),[v['parts'] for v in row['strict_unexpected'][:3]],flush=True)
    if ar.snapshots:
        ar.snapshots.mkdir(parents=True,exist_ok=True)
        for s,q in ((16.,0.),(16.,45.),(16.,90.),(0.,0.)):
            body,mod=parts(s,q,s==16.,ar.collared)
            N.CORE.mpd(body+mod,ar.snapshots/f'two-W-s{s:g}-phi{q:g}.mpd')
if __name__=='__main__':main()
