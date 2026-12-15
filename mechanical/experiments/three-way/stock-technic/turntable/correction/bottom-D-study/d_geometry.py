"""Rigid CAD separation helpers: no material, friction or actuator model."""
import math
import numpy as np

def turn_y(deg):
    r=math.radians(deg);s,c=math.sin(r),math.cos(r)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])

def clip(P,i,v,sign):
    if not P:return []
    out=[];p=P[-1];s=(p[i]-v)*sign>=0
    for q in P:
        t=(q[i]-v)*sign>=0
        if s!=t:out.append(p+(q-p)*((v-p[i])/(q[i]-p[i])))
        if t:out.append(q)
        p,s=q,t
    return out

def strict_box_point(mesh,lo,hi,yaw=0,eps=1e-7):
    """Actual triangle point inside the open interior of a (yawed) world cube slab."""
    Q=turn_y(yaw);lo,hi=np.asarray(lo),np.asarray(hi)
    T=mesh@Q if yaw else mesh
    box=((T.min(1)<hi-eps)&(T.max(1)>lo+eps)).all(1)
    for m in T[np.where(box)[0]]:
        p=list(m)
        for i in range(3):
            p=clip(p,i,lo[i],+1);p=clip(p,i,hi[i],-1)
            if not p:break
        if not p:continue
        x=np.mean(p,0)
        if ((x>lo+eps)&(x<hi-eps)).all():return (x@Q.T).round(8).tolist()
    return None

def closed_x_depth(T,side,lo_y=-28,hi_y=28):
    """Nominal surface intrusion along X. No elastic deformation or measured force."""
    R=[]
    for m in T:
        p=clip(clip(list(m),1,lo_y,+1),1,hi_y,-1)
        p=clip(clip(p,2,-28,+1),2,28,-1)
        if p:R+=p
    a=min(R,key=lambda v:v[0]*side)
    return {'innermost_signed_X_mm':float(side*a[0]),'nominal_required_compression_along_X_mm':float(28-side*a[0]),'native_point_mm':a.round(8).tolist()}
