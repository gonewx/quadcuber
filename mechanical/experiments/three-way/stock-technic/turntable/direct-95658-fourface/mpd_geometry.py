"""Read only the genuine stock parts embedded in the pinned project MPD."""
from pathlib import Path
from functools import lru_cache
import hashlib,json,math,re,sys
import numpy as np
from scipy.spatial.transform import Rotation
from native_fast import fast_test

ALLOWED={
 '4b33aedabad790a9c929600d30ef1b74761721d0c1d8d6568db6ca5c8f94b8c1':'c5835d:generated/mechanical/models/support-raised.mpd',
 '5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56':'dd9887:mechanical/inputs/baseline-machine-899.mpd',
}
PARTS={}
I=np.eye(3)
def key(n):return n.lower().replace('\\','/')

def load_pinned_mpd(name):
    data=sys.stdin.buffer.read() if name=='-' else Path(name).read_bytes()
    h=hashlib.sha256(data).hexdigest()
    if h not in ALLOWED:raise ValueError('Wrong or missing pinned Git-native MPD: '+h)
    PARTS.clear()
    native.cache_clear()
    current=None
    for ln in data.decode('utf-8-sig').splitlines():
        l=ln.strip()
        m=re.match(r'0 FILE\s+(.*)',l,re.I)
        if m:
            current=key(m.group(1))
            if current in PARTS:raise ValueError('ambiguous embedded name: '+current)
            PARTS[current]=[]
        elif l.upper()=='0 NOFILE':current=None
        elif current is not None:PARTS[current].append(l)
    return ALLOWED[h]

@lru_cache(None)
def native(name):
    out=[]
    for ln in PARTS[key(name)]:
        a=ln.split()
        if not a:continue
        if a[0]=='1':
            mp=np.array(a[2:5],float)
            mr=np.array(a[5:14],float).reshape(3,3)
            out.extend(native(' '.join(a[14:]))@mr.T+mp)
        elif a[0] in ('3','4'):
            t=np.array(a[2:],float).reshape(-1,3)
            out.append(t[:3])
            if len(t)==4:out.append(t[[0,2,3]])
    return np.asarray(out).reshape(-1,3,3)

def o(name):return .4*native(name+'.dat')
def rot(axis,a):return Rotation.from_euler(axis,a,degrees=True).as_matrix()
def bounds(m):return [m.min((0,1)).round(8).tolist(),m.max((0,1)).round(8).tolist()]
def apply(m,Q,p):return m@Q.T+np.asarray(p)

def ray_x(mesh,y,z):
    d=mesh[:,:,1:]-[y,z]
    n0=d[:,1]-d[:,0];n1=d[:,2]-d[:,0]
    det=n0[:,0]*n1[:,1]-n0[:,1]*n1[:,0]
    denom=np.where(np.abs(det)>1e-10,det,1.)
    u=(-d[:,0,0]*n1[:,1]+d[:,0,1]*n1[:,0])/denom
    v=(d[:,0,0]*n0[:,1]-d[:,0,1]*n0[:,0])/denom
    select=(np.abs(det)>1e-10)&(u>1e-6)&(v>1e-6)&(u+v<1-1e-6)
    return np.unique(np.round((mesh[:,0,0]+u*(mesh[:,1,0]-mesh[:,0,0])+v*(mesh[:,2,0]-mesh[:,0,0]))[select],6))
