"""CAD-only bidirectional travel witness; independent of material stiffness or frame seating."""
import importlib.util
import json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('r',P/'turntable-rocker.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)

def ray_y(T,xz):
    yz=T[:,:,[0,2]];u=yz[:,1]-yz[:,0];v=yz[:,2]-yz[:,0];o=xz-yz[:,0]
    d=u[:,0]*v[:,1]-u[:,1]*v[:,0];hit=abs(d)>1e-10
    ii=np.flatnonzero(hit); d=d[ii];u=u[ii];v=v[ii];o=o[ii]
    b=(o[:,0]*v[:,1]-o[:,1]*v[:,0])/d
    c=(u[:,0]*o[:,1]-u[:,1]*o[:,0])/d
    m=(b>=-1e-9)&(c>=-1e-9)&(b+c<=1+1e-9)
    w=T[ii[m],:,1];b=b[m];c=c[m]
    return np.unique((w[:,0]+b*(w[:,1]-w[:,0])+c*(w[:,2]-w[:,0])).round(8))

def rays(q):
    ids=('mounted-full-crank-axle','mounted-7L-real-bearing-beam','crosshead-cap-over-station')
    F={a['id']:r.mesh(a) for a in r.model(q,'mount-crosshead') if a['id'] in ids}
    contacts=[]
    for R in (2.8,3.0,3.2,3.4,3.5):
        for t in np.linspace(0.,2*np.pi,81,endpoint=False):
            p=np.array([R*np.cos(t),-44.+R*np.sin(t)])
            ys=[ray_y(F[i],p) for i in ids]
            head=np.asarray([y for y in ys[0] if 83.99<y<92.01])
            if not len(head) or not len(ys[1]) or not len(ys[2]):continue
            ylo=ys[1].max();yhi=ys[2].min()
            contacts.append([*p.tolist(),float(head.min()-ylo),float(yhi-head.max())])
    assert contacts
    lo=min(contacts,key=lambda a:a[2]);hi=min(contacts,key=lambda a:a[3])
    return {'jaw_mm':q,'sampled_rays_with_overlap':len(contacts),
            'downside_first_stop_at_most_mm':round(lo[2],6),'upside_first_stop_at_most_mm':round(hi[3],6),
            'downside_witness_xz_mm':[round(x,6) for x in lo[:2]], 'upside_witness_xz_mm':[round(x,6) for x in hi[:2]]}
def main():
    out={'scope':'Axial ray projection of true 5713 geometry against two established nominal cap surfaces with stock pin fit; misses e.g. tolerances/loaded deformation, cage is not grounded or powered. For each sign, the earliest witnessed face is an upper bound on travel (no guarantee of the whole sweep).','gate':'HOLD_GEOMETRIC_SETUP_LOAD_SERVO_AND_GROUND', 'samples':[]}
    for q in (0,0.5,1,2,4,6,8,10,11,11.5,12):
        a=rays(q);print(a,flush=True);out['samples'].append(a)
    (P/'turntable-rocker-crosshead-axial.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
