#!/usr/bin/env python3
"""Native gear/rack section interactions across width; no presumed uniform width loading."""
import json,math
import numpy as np
from prove_wide_rack_contact import geo,PITCH,H
Z=(-2.5,-1.6,-.8,.03125,.8,1.6,2.5) # local mm
EXTRA=.05 # Virtual test only. Never push machine beyond contact.
def cut(A,z):
    rows=[]
    for k in A:
        pts=[]
        for a,b in zip(k,np.roll(k,1,axis=0)):
            if (a[2]-z)*(b[2]-z)<0:pts.append((a+(z-a[2])/(b[2]-a[2])*(b-a))[:2])
        if len(pts)==2 and np.linalg.norm(pts[0]-pts[1])>1e-8:rows.append(pts)
    return np.array(rows)
def tr(V,a,x,y):
    u,v=math.cos(math.radians(a)),math.sin(math.radians(a))
    return V@np.array([[u,v],[-v,u]])+[x,y]
def cr(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def intersects(g,r,dx,dy,si,turn):
    go,ro=g[:,0],r[:,0];gv,rv=g[:,1]-go,r[:,1]-ro
    D=cr(gv[:,None],rv[None,:]);V=ro[None,:]-go[:,None]
    a=np.divide(cr(V,rv[None,:]),D,out=np.zeros_like(D),where=abs(D)>1e-10)
    b=np.divide(cr(V,gv[:,None]),D,out=np.zeros_like(D),where=abs(D)>1e-10)
    J,K=np.where((a>1.e-6)&(a<1-1.e-6)&(b>1.e-6)&(b<1-1.e-6))
    records=[]
    for i,j in zip(J,K):
        p=go[i]+a[i,j]*gv[i];x,y=(p-[dx,dy])*si
        rad=np.linalg.norm(p-[0,48])
        n=np.array([-rv[j,1],rv[j,0]])/np.linalg.norm(rv[j]);n*=1 if si*n[1]>0 else -1
        ell=cr(p-[0,48],n)
        if abs(x)<11.6 and 1<y<3.01 and 5.2<rad<6.8 and abs(n[0])>.1 and turn*ell<-1:
            records.append((p.tolist(),n.tolist(),float(ell)))
    return max(records,key=lambda r:abs(r[1][0])) if records else None
def main():
    P=json.loads((H/'wide-rack-contact-proof.json').read_text())
    G,R=geo();sections=[(z,cut(G,z),cut(R,z)) for z in Z]
    rows=[];counts={str(z):0 for z in Z}
    for w in P['contacts']['rows']:
        si,t,q,u=(w[k] for k in ('rack_side','turn_sign','q_mm','inward_mm'))
        y=48-si*(8.8-u);x=si*(-5+q);a=13+PITCH*q+t*(w['first_strict_deg']+EXTRA)
        f={}
        for z,g,r in sections:
            hits=intersects(tr(g,a,0,48),tr(r,0 if si==1 else 180,x,y),x,y,si,t)
            if hits is not None:
                pts,n,ell=hits;counts[str(z)]+=1
                f[str(z)]=dict(world_xyz_mm=[*pts,z-52],rack_normal_xy=n,axle_normal_moment_arm_mm=ell)
        rows.append(dict(side=si,sign=t,travel_mm=q,inward_mm=u,flanks=f))
    W=[p for r in rows for p in r['flanks'].values()]
    out=dict(physicalAcceptance=False,positive_and_negative_rack_pose_count=len(rows),
      planar_cross_sections_local_z_mm=Z,total_probes=len(rows)*len(Z),virtual_advance_beyond_first_strict_deg=EXTRA,
      contacts_per_section=counts,min_abs_rackX_normal_component=min(abs(p['rack_normal_xy'][0]) for p in W),
      min_abs_pin_axis_moment_arm_mm=min(abs(p['axle_normal_moment_arm_mm']) for p in W),
      caveat='Only observed local tooth flanks; no equal load, continuous gear contact ratio, deformation or material effective width inferred.',cases=rows)
    (H/'wide-rack-flank-width-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:v for k,v in out.items() if k!='cases'})
if __name__=='__main__':main()
