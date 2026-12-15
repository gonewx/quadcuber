"""Small geometric routines for world-Y axial check."""
import math
import numpy as np
def rz(T,deg,axis):
 t=math.radians(deg); c,s=math.cos(t),math.sin(t)
 M=np.array([[c,0,s],[0,1,0],[-s,0,c]])
 return (T-axis)@M.T+axis
def overlap(a,b):return max(0., min(a[1],b[1])-max(a[0],b[0]))
def candidates(T,M):
 q=T.reshape(-1,3);lo=q.min(0);hi=q.max(0)
 return (k for k,(a,b) in M.items() if np.maximum(lo-b,a-hi).max() < -1.0e-7)
