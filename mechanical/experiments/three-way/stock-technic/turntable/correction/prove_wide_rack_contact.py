#!/usr/bin/env python3
"""Projected native continuous clearance and separate true 3D advancing/reversing contact."""
import ctypes as C
from ctypes.util import find_library
from functools import lru_cache
from pathlib import Path
import json,math
import numpy as np
from build_stock_rack_datum import b,d,fixture
from native_check import crossing
H=Path(__file__).resolve().parent
DOMAIN=[(0.,12.),(-.75,.75),(0.,.20)]
PITCH=30/3.2
R_MAX=6.806
LIP=[1+R_MAX*math.radians(PITCH),math.radians(R_MAX),1.]
EPS=.0001
lib=C.CDLL(find_library('geos_c') or 'libgeos_c.so.1')
Ptr=C.c_void_p
def api(k,r,*args):
    f=getattr(lib,k);f.restype=r;f.argtypes=args;return f
api('initGEOS',None,Ptr,Ptr)(None,None)
rd=api('GEOSGeomFromWKT',Ptr,C.c_char_p)
union=api('GEOSUnaryUnionPrec',Ptr,Ptr,C.c_double)
enum=api('GEOSDistance',C.c_int,Ptr,Ptr,C.POINTER(C.c_double))
delg=api('GEOSGeom_destroy',None,Ptr)
Call=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_double),C.POINTER(C.c_double),Ptr)
transform=api('GEOSGeom_transformXY',Ptr,Ptr,Call,Ptr)
def project(V):
    ts=np.unique(V[:,:,:2].round(8),axis=0)
    a=ts[:,1]-ts[:,0];f=ts[:,2]-ts[:,0]
    ts=ts[np.abs(a[:,0]*f[:,1]-a[:,1]*f[:,0])>1e-10]
    w=rd(('GEOMETRYCOLLECTION('+','.join('POLYGON(('+','.join(f'{x:.8f} {y:.8f}' for x,y in (*t,t[0]))+'))' for t in ts)+')').encode())
    assert w
    u=union(w,1e-6);delg(w);assert u;return u
def move(W,angle,x,y):
    c,s=math.cos(angle),math.sin(angle)
    @Call
    def cb(xx,yy,data):
        a,b=xx[0],yy[0];xx[0]=c*a-s*b+x;yy[0]=s*a+c*b+y;return 1
    z=transform(W,cb,None);assert z;return z

def geo():
    fixture()
    G=b.ac.tris('32270.dat')@b.ac.c.a.CV
    R=b.ac.tris('87761.dat')@b.ac.c.a.CV
    assert np.linalg.norm(G[:,:,:2],axis=2).max()<R_MAX
    return G,R

def clear(G,R):
    g,r=project(G),project(R)
    @lru_cache(None)
    def delta(q,phase,u,si):
        a=move(g,math.radians(13+q*PITCH+phase),0,48)
        z=move(r,0 if si==1 else math.pi,si*(-5+q),48-si*(8.8-u))
        v=C.c_double()
        assert enum(a,z,C.byref(v))==1
        delg(a);delg(z)
        return v.value
    results={}
    for si in (1,-1):
        todo=[DOMAIN];n=0;lcnt=0;least=100.;minc=100.;lim={};unresolved=[]
        while todo:
            box=todo.pop();n+=1
            tt=[(j+k)/2 for j,k in box]
            rad=[(k-j)*s*.5 for (j,k),s in zip(box,LIP)]
            now=delta(*tt,si);minc=min(minc,now)
            bound=now-sum(rad)-EPS
            if bound>.001:
                lcnt+=1
                if bound<least:least=bound;lim=dict(center=tt,clearance=now,error_budget=rad)
                continue
            if max(rad)<.0005 or n>500000:
                unresolved.append(dict(center=tt,bound=bound))
                if len(unresolved)>50:break
                continue
            j=int(np.argmax(rad));a=box.copy();f=box.copy()
            a[j]=(box[j][0],tt[j]);f[j]=(tt[j],box[j][1]);todo.extend([f,a])
        results[si]=dict(boxes=n,accepted_boxes=lcnt,unresolved=unresolved,
                         guaranteed_min_mm=round(least,6) if not unresolved else None,
                         nearest_projected_center_mm=round(minc,6),limiting_box=lim)
        print('continuous projection',si,results[si],flush=True)
    delg(g);delg(r)
    return results

def contact(G,R):
    use={1:R,-1:R@np.array(d.mat(d.rot('z',180))).T}
    rows=[];miss=[]
    for si in (1,-1):
        for u in (0.,.1,.2):
            for x in np.linspace(0,12,49):
                r=use[si]+[si*(-5+x),48-si*(8.8-u),-52]
                for sign in (-1,1):
                    def hit(a):
                        g=G@np.array(d.mat(d.rot('z',13+PITCH*x+sign*a))).T+[0,48,-52]
                        return crossing(g,r)
                    if hit(0) is not None:raise RuntimeError('nominal overlap')
                    hi=next((float(z) for z in np.arange(.25,9.01,.25) if hit(z)),None)
                    if hi is None:miss.append((si,u,float(x),sign));continue
                    lo=hi-.25
                    for _ in range(5):
                        a=(lo+hi)/2
                        if hit(a):hi=a
                        else:lo=a
                    q=hit(hi)
                    native=[si*q[0]+5-x,si*(q[1]-(48-si*(8.8-u)))]
                    rad=math.hypot(q[0],q[1]-48)
                    rows.append(dict(rack_side=si,inward_mm=u,q_mm=float(x),turn_sign=sign,last_not_strict_deg=lo,first_strict_deg=hi,xyz_mm=q,
                     rack_local_xy_mm=native,pinion_radius_at_witness_mm=rad,
                     in_stock_tooth_profile=abs(native[0])<11.6 and 1.<native[1]<3.01 and 5.2<rad<6.8))
            print('contact sweep',si,u,len(rows),len(miss),flush=True)
    assert not miss and len(rows)==588
    return dict(rows=rows,missing=miss,all_in_native_tooth_profile=all(r['in_stock_tooth_profile'] for r in rows),
                min_witness_world_z=min(a['xyz_mm'][2] for a in rows),max_witness_world_z=max(a['xyz_mm'][2] for a in rows),
                max_reversal_angle_deg=max(sum(x['first_strict_deg'] for x in rows[i:i+2]) for i in range(0,len(rows),2)))

def main():
    G,R=geo();res=clear(G,R)
    p=dict(physicalAcceptance=False,domain_q_mm_phase_deg_inward_mm=DOMAIN,
       projected_lipschitz=LIP,snap_numerical_motion_allowance_mm=EPS,max_gear_vertex_radius_mm=R_MAX,
       clearance_scope='Every native triangle projected to XY; their silhouette union covers the modeled geometry, and encloses any closed model material along each ray. The distance loss over a box is bounded by gear rotation/translation plus rack translation; no hypothesis of actual part tolerances.',
       continuous_exclusion=res,
       contact_scope='Separate bilateral strict native 3D triangle onset at fixed traveled rack position. No torque, effective material width, true backlash or device release inferred.',contacts=contact(G,R))
    (H/'wide-rack-contact-proof.json').write_text(json.dumps(p,indent=2)+'\n')
    print({k:v for k,v in p['contacts'].items() if k!='rows'},flush=True)
if __name__=='__main__':main()
