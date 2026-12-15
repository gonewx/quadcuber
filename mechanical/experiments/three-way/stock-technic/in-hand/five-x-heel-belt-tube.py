#!/usr/bin/env python3
"""Bound the ideal circular 85543 tube against retained native hard bodies."""
import argparse,importlib.util,json,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('heel',H/'five-x-heel-audit.py')
a=importlib.util.module_from_spec(S);S.loader.exec_module(a)
R1,R=4.6,.8
STEP=.05

def route(A,B,R0):
    p=A[1:];q=B[1:];d=float(np.linalg.norm(q-p));u=(q-p)/d;v=np.asarray([-u[1],u[0]])
    k=(R0-R1)/d
    if not abs(k)<1:raise ValueError('no exterior tangents')
    n=[k*u+j*math.sqrt(1-k*k)*v for j in [-1,1]]
    out=[]; max_segment=0.0;total=0.0
    def line(s,t):
        nonlocal total,max_segment
        L=np.linalg.norm(t-s);N=max(1,math.ceil(L/STEP))
        out.extend(np.linspace(s,t,N+1));total+=L;max_segment=max(max_segment,float(L/N))
    for w in n:line(p+R0*w,q+R1*w)
    for C,r,target in ((p,R0,-u),(q,R1,u)):
        start,end,targ=[math.atan2(x[1],x[0]) for x in (*n,target)]
        sweep=(end-start)%(2*math.pi)
        if (targ-start)%(2*math.pi)>sweep:sweep-=2*math.pi
        L=abs(sweep)*r;N=max(1,math.ceil(L/STEP))
        angles=start+np.linspace(0,sweep,N+1)
        out.extend(C+r*np.column_stack((np.cos(angles),np.sin(angles))))
        total+=L;max_segment=max(max_segment,L/N)
    yz=np.asarray(out); xyz=np.column_stack((np.full(len(yz),A[0]),yz))
    return xyz,float(total),max_segment/2

def distance(points,tri):
    # Geometry points [K, 3], triangles [M,3,3]. Closest is projected inward face
    # or one of 3 closed edges; compares samples exactly to triangles.
    P=points[:,None,:]
    U,V,W=[tri[None,:,i,:] for i in range(3)]
    def ei(A,B):return np.einsum('...i,...i->...',A,B)
    def line(A,B):
        d=B-A;t=(ei(P-A,d)/np.maximum(ei(d,d),1e-30)).clip(0,1)
        return ei(P-A-t[:,:,None]*d,P-A-t[:,:,None]*d)
    ds=np.minimum.reduce([line(U,V),line(V,W),line(W,U)])
    u,v=V-U,W-U;cross=np.cross(u,v)
    c2=ei(cross,cross);den=np.maximum(c2,1e-30)
    normal=ei(P-U,cross);Q=P-normal[:,:,None]*cross/den[:,:,None]
    wx=Q-U
    v00=ei(u,u);v01=ei(u,v);v11=ei(v,v)
    w0=ei(wx,u);w1=ei(wx,v)
    ss=(v11*w0-v01*w1)/den;tt=(v00*w1-v01*w0)/den
    seen=(ss>=-1e-8)&(tt>=-1e-8)&(ss+tt<=1+1e-8)&(c2>1e-14)
    ds=np.where(seen,np.minimum(ds,normal**2/den),ds)
    i,j=np.unravel_index(np.argmin(ds),ds.shape)
    return float(max(0,ds[i,j])**.5),int(i),int(j)

def read_json(path):
    objects=json.loads(path.read_text())['parts']
    for o in objects:
        o['mesh']=np.array(o.pop('positions')).reshape(-1,3,3);o['bbox']=a.g.native.bb(o['mesh'])
    return objects

def run(data):
    study={}
    active=['-fixed-groove-holder','-moving-groove-holder']
    angles=(-24,-12,-3.037349634,-2,0,1.249004304,3.8,3.9)
    for heel in sorted({p['turnBy'] for p in data if p.get('turnBy')}):
        fixed=next(p for p in data if p['id']==heel+active[0])
        move=next(p for p in data if p['id']==heel+active[1])
        A=np.array(fixed['center']); A0=np.array(move['center']); ctr=np.array(move['pivot'])
        R0={'3713.dat':3.4,'42610.dat':4.6}[fixed['part']]
        def B(angle):return a.ev.xrot(A0,angle*move['localZ']*move['side'],ctr)
        rows=[]
        for angle in angles:
            pts,L,eps=route(A,B(angle),R0); delta=pts.min(0),pts.max(0)
            Lminus=route(A,B(angle-.01),R0)[1];Lplus=route(A,B(angle+.01),R0)[1]
            accept=np.asarray([delta[0]-R-eps,delta[1]+R+eps]); closest=[]
            for o0 in data:
                if o0['id'] in (fixed['id'],move['id']):continue
                o=a.moved(o0,angle) if o0.get('turnBy')==heel else o0
                if a.g.native.pairgap(o['bbox'],accept)>0:continue
                mesh=o['mesh']; keep=np.all((mesh.max(1)>accept[0])&(mesh.min(1)<accept[1]),axis=1)
                M=mesh[keep]
                if not len(M):continue
                values=[]
                for i in range(0,len(pts),96):
                    ds,k,j=distance(pts[i:i+96],M);values.append((ds,k+i,j))
                ds,k,j=min(values)
                if ds-R>eps:continue
                closest.append({'id':o['id'],'part':o['part'],'stricts_ideal_tube':ds<R-1e-7,
                    'sample_clearance_mm':round(ds-R,6),'guarded_clearance_mm':round(ds-R-eps,6),
                    'path_center_witness_mm':pts[k].round(7).tolist(),
                    'triangle_vertices_mm':M[j].round(7).tolist()})
            rows.append({'angle_deg':angle,'fixed_pulley_part':fixed['part'],'assumed_effective_radii_mm':[R0,R1],'belt_plane_x_mm':float(A[0]),'belt_diameter_mm':2*R,'ideal_centerline_mm':round(L,6),
                'nominal_free_15mm_center_diameter_mm':round(math.pi*15,6),'geometry_extra_length_mm':round(L-math.pi*15,6),
                'virtual_upstroke_moment_per_1N_ideal_tension_Nmm':round((Lminus-Lplus)/math.radians(.02),6),
                'sample_guard_mm':round(eps,6),'unexpected_belt_hits_or_unresolved':closest})
        study[heel]=rows
    return {'status':'IDEAL_PROFILE_ONLY_HOLD','parts':study,'modelled_belt_material':False,'elastic_compression_law':None,
        'stand_displacement_mm':0,'no_loaded_transition':True,'layer_commits':0,
        'method':'LDraw formed reference radii 3.4 / 4.6, or double-rim 4.6 / 4.6 hypothesis; exact point-triangle, guarded by half arc length at individual angles only; intended two groove bodies excluded',
        'not_proved':['full swept-angle interval','manual access','any actual forces or elastic strain','belt stays in plane or groove under shock','actuation or no-drop load transfer']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-heel-belt-tube.json');A=p.parse_args()
    r=run(read_json(A.input));T=A.output.with_suffix('.tmp');T.write_text(json.dumps(r,indent=2)+'\n');T.replace(A.output)
