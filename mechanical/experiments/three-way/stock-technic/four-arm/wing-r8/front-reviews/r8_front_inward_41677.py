"""Alternate front: true 41677 toes angle inward to put both bore cen. r=8."""
from pathlib import Path
from itertools import product
import argparse,json
import numpy as np
import r8_front_41677 as V
D=Path(__file__).resolve().parent

def inward(s,phi,beta=54.,kind='full',cone=30.):
    a=16.+float(s);r=V.wing_rotation(phi);theta=np.deg2rad(cone)
    add=[]
    def m(i,n,world,local=V.I,co=4):
        add.append(V.leaf(i,n,r@world,r@local,co))
    for sn,sg in [('P',1.),('N',-1.)]:
        d=sg*np.array([0.,-np.sin(theta),np.cos(theta)])
        b=sg*np.array([0.,8.,0.]);t=b+8*d
        Q=np.column_stack((np.cross(V.U,d),V.U,d))
        m('41677-front-'+sn,'41677',np.array([a+30.,0.,0.])+b,Q,14)
        if kind=='plate':continue
        m('front-6536-'+sn,'6536',np.array([a+36.,0.,0.])+t,V.I if sg>0 else V.RX180,71)
        m('front-axial-2L-32062-'+sn,'32062',np.array([a+32.,0.,0.])+t,V.I,0)
        if kind=='socket':continue
        y0=t[1]+8*sg; zw=t[2]-8*sg
        m('rubber-eye-cross-2L-32062-'+sn,'32062',[a+36.,y0,(t[2]+zw)/2.],V.W_AX,0)
        m('actual-45590-contact-'+sn,'45590',[a+36.,y0,zw],V.rz(beta*sg),0)
    return add

def run(p):
    F=V.Fit(p.baseline,p.stock_sources)
    V.additions=inward
    beta=V.normal_calibration(F)
    ans=dict(status='HOLD_INWARD_PLATE_GEOMETRIC_TRIAL',
         different_from_splayed_plate='Second key bores reflected toward U axis by 30 degrees; default radius fell from 11.3137 to 8.0mm. Genuine unmodified 41677, still no load/actuation.',
         centred_nominal_beta_deg=beta,real_full_contact=F.pad_evaluation(16.,0.,beta),
         simultaneous_cube_offset_rotation=V.real_double_static(F,beta),pose_samples=[])
    V.guardar(p.out,ans)
    for k,s in product(('plate','full'),(0.,8.,16.)):
        rr=[]
        stride=5 if k=='plate' else 10
        for a in range(-180,181,stride):
            rr.append(F.collision(s,a,beta,k))
        ans['pose_samples'].extend(rr)
        V.guardar(p.out,ans)
        bad=[r for r in rr if r['internal_hard_count'] or r['external_first']]
        print(k,s,len(bad),'/',len(rr),bad[0] if bad else None,flush=True)
    for s in (0.,8.,16.):
        c,n,k=F.body(s,0.,beta,'full')
        F.H.mpd(c+k,p.out.with_name(f'R8-inward-30-41677-s{s:g}.mpd'))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    a.add_argument('--out',type=Path,default=D/'R8-inward-30-41677-front.json')
    run(a.parse_args())
