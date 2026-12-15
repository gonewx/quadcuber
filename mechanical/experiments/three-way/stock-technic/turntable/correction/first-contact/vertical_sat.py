"""Closed convex triangle against a cube along linear translation. Independent static-contact diagnostic, not physics."""
import numpy as np

def first_translation(T,velocity,halfwidth,depth):
    T=np.asarray(T,dtype=float).reshape(-1,3,3);v=np.asarray(velocity,dtype=float)
    if not len(T):return None
    A=(T.min(axis=1)<=halfwidth+np.maximum(0,depth*v)+1e-8).all(1)
    A&=(T.max(axis=1)>=-halfwidth+np.minimum(0,depth*v)-1e-8).all(1)
    T=T[A]
    if not len(T):return None
    E=np.roll(T,-1,axis=1)-T;O=np.eye(3);H=np.cross(E[:,0],E[:,1])[:,None,:]
    X=np.cross(E[:,:,None,:],O[None,None,:,:]).reshape(len(T),9,3)
    S=np.concatenate((np.repeat(O[None,...],len(T),axis=0),H,X),axis=1)
    P=np.einsum('nki,nai->nak',T,S)
    h=np.sum(np.abs(S),axis=-1)*halfwidth
    w=np.einsum('nai,i->na',S,v)
    lo=P.min(axis=2)-h;hi=P.max(axis=2)+h
    stationary=np.abs(w)<1e-9
    blocked=(stationary & ((lo>1e-8)|(hi< -1e-8))).any(axis=1)
    z=np.where(stationary,1.,w)
    A=np.where(stationary,-np.inf,np.minimum(lo/z,hi/z)).max(1).clip(0.)
    B=np.where(stationary,np.inf,np.maximum(lo/z,hi/z)).min(1).clip(None,depth)
    valid=(~blocked)&(A<=B+1e-9)
    return float(A[valid].min()) if valid.any() else None
