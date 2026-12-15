"""OEM R3 local contrast: round snap-lock axle pin instead of a drifting 2L key.

Fixture U faces the cube. Per side: 32523 actual 8 mm web at U4..12,
11478 actual thin keyed plate at U12..16, proposed keyed end U12..20.
The authentic 32316 fixed stator is at U-4..4. This is NOT a whole R3
rebuild, robot clearance certificate or material / release test.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import subprocess
import urllib.error
import urllib.request

import numpy as np

HERE=Path(__file__).resolve().parent
REF='cdd8e07bb484081a500c3e7e0cf0a2cf76a1c676'
BASE=Path('/tmp/qc-stock-base')
URL='https://library.ldraw.org/library/official/'
SOURCES={}
# Rows are world U,V,W; columns are original LDraw x,y,z.
WEB=np.array([[0.,1.,0.],[0.,0.,1.],[1.,0.,0.]])
YOKE=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
AXX=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
TOL=1e-7

def upcoming_c(base=BASE):
    sys.path.insert(0,str(base/'mechanical'))
    import candidate as C
    return C

def vendor(C,force_online=False):
    folder=HERE/'native'
    folder.mkdir(parents=True,exist_ok=True)
    explicit={'43093.dat','3749.dat','confric4.dat','connect8.dat','axleend20.dat'}
    top={'43093.dat','3749.dat'}
    def file(n):
        if n in SOURCES:return
        n=n.casefold().replace('\\','/')
        old=None
        try:old=C.files[C.resolve(n)]
        except KeyError:pass
        if n not in explicit and old is not None:return
        root='parts/' if n in top or n.startswith('s/') else 'p/'
        p=folder/root/n
        url=URL+root+n
        if not p.exists() or force_online:
            exc=None
            for retry in range(3):
                try:
                    data=subprocess.check_output(['curl','-fsSL','--max-time','16',url])
                    if not data.startswith(b'0 ') or b'!LDRAW_ORG' not in data:
                        raise ValueError('No real LDraw data: '+url)
                    p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data);break
                except (OSError,ValueError,subprocess.CalledProcessError) as e:exc=e
            else:raise RuntimeError(str(url)+' '+str(exc))
        b=p.read_bytes();SOURCES[n]={'source':url,'sha256':hashlib.sha256(b).hexdigest()}
        C.files[n]=b.decode('utf-8-sig').splitlines()
        for q in C.files[n]:
            row=q.split()
            if row and row[0]=='1':file(' '.join(row[14:]))
    for x in sorted(top):file(x)
    C.mesh.cache_clear()

def part(C,n,xyz=(0,0,0),r=np.eye(3)):
    return C.mesh(n+'.dat')*.4@r.T+np.array(xyz)

def prep(P):
    return (P,P.min(1),P.max(1),P[:,1]-P[:,0],P[:,2]-P[:,0])

def one_dir(T,Q):
    p,lo,hi,e1,e2=Q
    for i,f in enumerate(T):
        ids=np.flatnonzero(np.all((lo<=f.max(0)+TOL)&(hi>=f.min(0)-TOL),axis=1))
        if len(ids)==0:continue
        for j in range(3):
            a=f[j]; d=f[(j+1)%3]-a
            k=np.cross(d,e2[ids]); det=np.einsum('ij,ij->i',e1[ids],k)
            div=np.where(abs(det)>TOL,det,1.)
            s=a-p[ids,0]; u=np.einsum('ij,ij->i',s,k)/div
            idx=np.flatnonzero((abs(det)>TOL)&(u>TOL)&(u<1-TOL))
            if len(idx)==0:continue
            c=np.cross(s[idx],e1[ids[idx]])
            v=(c@d)/div[idx]
            t=np.einsum('ij,ij->i',e2[ids[idx]],c)/div[idx]
            jj=np.flatnonzero((v>TOL)&(u[idx]+v<1-TOL)&(t>TOL)&(t<1-TOL))
            if len(jj):
                k=jj[0];return dict(witness_UVW_mm=(a+t[k]*d).tolist(),moving_triangle=i,fixed_triangle=int(ids[idx[k]]))
    return None

def strict(a,b):
    if np.any(np.minimum(a.max((0,1)),b.max((0,1)))-np.maximum(a.min((0,1)),b.min((0,1)))<=TOL):
        return None
    q=one_dir(a,prep(b))
    if q:return q
    q=one_dir(b,prep(a))
    if q:return dict(witness_UVW_mm=q['witness_UVW_mm'],moving_triangle=q['fixed_triangle'],fixed_triangle=q['moving_triangle'])
    return None

def section(Q,u,y=0.,w=0.):
    """Returns polygon boundary segments intersecting U plane, no axis AABB substitutions."""
    seg=[]
    for t in Q:
        x=t[:,0]-u
        if x.min()>0 or x.max()<0:continue
        pts=[]
        for i,j in ((0,1),(1,2),(2,0)):
            if x[i]*x[j]<0:
                pts.append((t[i]+(t[j]-t[i])*(-x[i]/(x[j]-x[i])))[1:]-[y,w])
        if len(pts)==2:seg.append(pts)
    return np.array(seg).reshape(-1,2,2)

def radial(S,angles):
    if len(S)==0:return np.zeros(len(angles)), np.zeros(len(angles))
    A=S[:,0];B=S[:,1]
    Q=np.c_[np.cos(angles),np.sin(angles)]
    cross=lambda u,v:u[...,0]*v[...,1]-u[...,1]*v[...,0]
    d=B-A; den=cross(d[None],Q[:,None])
    r=np.divide(cross(d,A)[None],den,out=np.full_like(den,np.inf),where=np.abs(den)>TOL)
    f=np.divide(cross(A[None],Q[:,None]),-den,out=np.full_like(den,np.inf),where=np.abs(den)>TOL)
    o=(f>=-TOL)&(f<=1+TOL)&(r>=0)&np.isfinite(r)
    mx=np.max(np.where(o,r,0.),axis=1);mn=np.min(np.where(o,r,np.inf),axis=1)
    return mn,mx

def info(C,n):
    f=part(C,'32316',r=YOKE)
    web=part(C,'32523',(8.,0.,16.),WEB)
    yoke=part(C,'11478',(14.,0.,0.),YOKE)
    member=part(C,n,(12.,0.,16.))
    collar=part(C,'32123a',(18.,0.,16.),AXX)
    ref=part(C,'32062',(12.,0.,16.))
    old=part(C,'32062',(8.,0.,16.))
    z={}
    for id,shape in [('fixed_32316',f),('moving_32523',web),('keyed_11478',yoke),('2L_R2',old),('2L_R3',ref),
        ('candidate',member),('R3_clutch_collar',collar)]:
        z[id]=[shape.min((0,1)).tolist(),shape.max((0,1)).tolist()]
    ang=np.radians(np.arange(.5,360,.5))
    get=lambda m,x:radial(section(m,x,0.,16.),ang)
    def roundstats(x,p=member,k=web):
        ri,ro=get(p,x);hi,_=get(k,x)
        assert np.all(np.isfinite(hi)) and np.any(ro>0)
        d=ro-hi
        return dict(u_sample_mm=x,stock_hole_inner_radial_min_mm=float(hi.min()),stock_hole_inner_radial_max_mm=float(hi.max()),
            pin_outer_radial_max_mm=float(ro.max()),pin_outer_minus_throat_max_mm=float(d.max()),
            angles_with_radial_overlap=sum(int(a>1e-6) for a in d))
    # r>0 is a true radial part section, rather than a point of a cross arm.
    # Test web shoulder using spatial sections 0.001 mm into the inner throat
    # and give the nearby actual pin tip and collar radials separately.
    near_rear=roundstats(4.2);near_front=roundstats(11.8);mid=roundstats(8.1)
    def metal_guard(left_pin,right_hole):
        _,ro=get(member,left_pin)
        hi,_=get(web,right_hole)
        return float(np.max(ro-hi))
    cover=[]
    for du in (-.6,-.4,-.2,-.1,-.01,0.,.01,.1,.2,.4,.6):
        for dv,dw in ((0.,0.),(0.,.1),(.1,0.)):
            pin=member+[du,dv,dw]
            cover.append(dict(translation_UVW_mm=[du,dv,dw],old_32316=strict(pin,f),
                moving_web_interface=strict(pin,web),thin_cross_interface=strict(pin,yoke)))
    staged=[dict(label='R2-original-2L-key-4mm-deeper-than-R3',stator_overlap=strict(old,f)),
            dict(label='flush known nominal unsafe anti-walk R3',stator_overlap=strict(ref,f)),
            dict(label='nominal snap-pin staged alone',stator_overlap=strict(member,f))]
    bounds=dict(rear_prior_to_web_inner_recess_overlap_mm=metal_guard(4.25,4.81),
                front_collar_prior_to_web_inner_recess_overlap_mm=metal_guard(11.75,11.19))
    return dict(part=n+'.dat',box_UVW_mm=z,reference=staged,tip_shank_collar_sections_mm=[near_rear,mid,near_front],
                rigid_counterbore_form_barriers=bounds,probe=cover,
                note='Rigid cross sections describe a physical shoulder in the round 32523 hole when concentric; insertion/extraction deflects split snap legs. Pullout and shaft clutch not measured. Upper web retention is not whole thin-yoke axial retention.')

def main():
    p=argparse.ArgumentParser();p.add_argument('-o','--output',type=Path,default=HERE/'r3-pin-local.json');p.add_argument('--base',type=Path,default=BASE);p.add_argument('--output-mpd',type=Path,default=HERE/'r3-pin-3749-representative.mpd')
    a=p.parse_args();C=upcoming_c(a.base);vendor(C)
    data=dict(no_release=True,branch_evidence_ref=REF,old_frame_base='dd9887f',
        scope=__doc__,meshes=SOURCES,results=[])
    for n in ('43093','3749'):
        q=info(C,n);data['results'].append(q)
        a.output.write_text(json.dumps(data,indent=2)+'\n')
        print(n,q['rigid_counterbore_form_barriers'],q['reference'],flush=True)
    def snap(n,p,r=np.eye(3),color=71):
        x=[*(np.array(p)/.4),*np.asarray(r).ravel()]
        return f'1 {color} '+ ' '.join(map(lambda q:f'{q:g}',x))+' '+n+'.dat\n'
    v='0 FILE r3-pin-3749-representative.ldr\n0 R3 local fixture, no machine clearance test\n0 Two 3749 captive pins; bare CAD, not a powered fixture.\n'
    v+=snap('32316',(0.,0.,0.),YOKE,72)+snap('11478',(14.,0.,0.),YOKE,4)
    for w,n in [(-16.,'3749'),(16.,'3749')]:
        v+=snap('32523',(8.,0.,w),WEB)+snap(n,(12.,0.,w),color=1 if w>0 else 72)
    blocks={}
    def use(name):
        name=C.resolve(name)
        if name in blocks:return
        blocks[name]=C.files[name]
        for row in blocks[name]:
            q=row.split()
            if q and q[0]=='1':use(' '.join(q[14:]))
    for x in ('32316.dat','11478.dat','32523.dat','3749.dat'):use(x)
    for n,lines in blocks.items():
        v+=f'0 FILE {n}\n'+'\n'.join(lines)+'\n'
    a.output_mpd.write_text(v)
if __name__=='__main__':main()

