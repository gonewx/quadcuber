"""Reach pinned committed parts through git show; no mesh downloads or fallback."""
import hashlib,subprocess
from functools import lru_cache
import numpy as np
from scipy.spatial.transform import Rotation
from native_fast import fast_test

COMMIT='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
# Load the second MPD first; support-raised definitions take deliberate priority for the overlapping primitives.
SOURCES=[
 ('mechanical/experiments/three-way/stock-technic/four-arm/compact/models/S1-4F-foundation-bare-review.mpd','a0c0853d13b5787b9e970ba62ab22cdac508f050','c78871ae77b758b19118ebc41e3e7884ef6d3cdfd19dea3cca7df534fc8be73a'),
 ('generated/mechanical/models/support-raised.mpd','2df8a60383ab355d5f1e6cfbd3e36cb1dc670424','4b33aedabad790a9c929600d30ef1b74761721d0c1d8d6568db6ca5c8f94b8c1'),
]
PARTS={}
def key(n):return n.lower().replace(chr(92),'/')
def load_repo(repo):
    PARTS.clear();native.cache_clear()
    for path,blob,digest in SOURCES:
        ref=f'{COMMIT}:{path}'
        v=subprocess.run(['git','-C',str(repo),'show',ref],check=True,capture_output=True).stdout
        assert hashlib.sha256(v).hexdigest()==digest
        assert hashlib.sha1(('blob '+str(len(v))+chr(0)).encode()+v).hexdigest()==blob
        part=None;D={}
        for raw in v.decode('utf-8-sig').splitlines():
            ln=raw.strip()
            if ln.upper().startswith('0 FILE '):
                part=key(ln[7:]); assert part not in D,part
                D[part]=[]
            elif ln.upper()=='0 NOFILE':part=None
            elif part is not None:D[part].append(ln)
        PARTS.update(D)

@lru_cache(None)
def native(n):
    out=[]
    for ln in PARTS[key(n)]:
        a=ln.split()
        if not a:continue
        if a[0]=='1':
            p=np.asarray(a[2:5],float);Q=np.asarray(a[5:14],float).reshape(3,3)
            out.extend(native(' '.join(a[14:]))@Q.T+p)
        elif a[0] in ('3','4'):
            t=np.asarray(a[2:],float).reshape(-1,3)
            out.append(t[:3])
            if len(t)==4:out.append(t[[0,2,3]])
    return np.asarray(out).reshape(-1,3,3)

def o(n):return .4*native(n+'.dat')
def rot(a,t):return Rotation.from_euler(a,t,degrees=True).as_matrix()
def apply(M,Q,C):return M@Q.T+np.asarray(C)
def bounds(m):return [m.min((0,1)).round(8).tolist(),m.max((0,1)).round(8).tolist()]
def local_stop_only(A):
    r=np.linalg.norm(A[:,:,1:],axis=2).max(1)
    return A[(r>2.91)&(A[:,:,0].min(1)>=31.19)]
