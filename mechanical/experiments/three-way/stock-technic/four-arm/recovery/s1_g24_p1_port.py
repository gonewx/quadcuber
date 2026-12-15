"""G24 R2 derivative P1: real OEM dual-key load port, no attached gripper.

Replace the original two 4mm stack bushes and one 6536 bare output with
the equal-span 11272. Keep the actual control shaft, shoulder, stock
11478 yoke, two guide lanes, rack, feet, and lower manual lock. 24316
molded shoulders and native 6632 cheeks give two keyed support stations
but reverse-direction half-bush clutch is not proved.
"""
import argparse, hashlib, subprocess
from pathlib import Path
import numpy as np
import s1_g24_r2 as G
from bare_s1_full import save_atomic,worldmap
from s1_3749_32054_isolation import local
from r3_pin_local import strict

H=Path(__file__).resolve().parent
URL='https://library.ldraw.org/library/official/'
RYZ=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
XV=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
BV=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
S=np.diag([-1.,-1.,1.])
CFILE={}
REQ={'11272.dat','6632.dat','24316.dat'}
def vendor(base):
    C=G.C
    seen=set()
    def enter(n):
        if n in seen:return
        seen.add(n)
        if n not in REQ:
            try:
                k=C.resolve(n)
                return
            except KeyError:pass
        root='parts/' if n in REQ or n.startswith('s/') else 'p/'
        p=H/'native'/'p1'/root/n
        if not p.exists():
            q=URL+root+n
            exc=None
            for i in range(3):
                try:
                    b=subprocess.check_output(['curl','-fsSL','--max-time','15',q])
                    if not b.startswith(b'0 ') or b'LDRAW_ORG' not in b:raise RuntimeError('not LDraw '+n)
                    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);break
                except (subprocess.CalledProcessError,RuntimeError) as e:exc=e
            else:raise RuntimeError(f'cannot retrieve {q}: {exc}')
        b=p.read_bytes()
        CFILE[n]=dict(url=URL+root+n,sha256=hashlib.sha256(b).hexdigest())
        C.files[n]=b.decode('utf-8-sig').splitlines()
        for z in C.files[n]:
            w=z.split()
            if w and w[0]=='1':enter(' '.join(w[14:]).lower().replace('\\','/'))
    for n in sorted(REQ):enter(n)
    C.mesh.cache_clear()

def port(s,phi):
    a=16.+s;R=G.rotate_x(phi);g=[]
    def add(id,n,p,M=np.eye(3)):
        pos=R@p; rot=R@M
        g.append((id,n+'.dat',G.part(G.C,n,pos,rot)))
    add('P1-11272-CENTER-KEY','11272',[a+8.,0.,0.],RYZ)
    for w in [-8.,8.]:
       sy=1. if w>0 else -1.
       add(f'P1-POSITIVE-24316-{w:+g}','24316',[a+8.,-3.2*sy,w],XV if sy>0 else S@XV)
       add(f'P1-OPPOSING-PARTIAL-BUSH-{w:+g}','32123a',[a+8.,-10.*sy,w],BV)
    for v in [-6.,6.]:
       add(f'P1-6632-REAL-KEYED-CHEEK-{v:+g}','6632',[a+8.,v,-8.])
    return g

def accepted(a,b):
    for x,y in [(a,b),(b,a)]:
       if x=='P1-11272-CENTER-KEY' and y.endswith('moving-8L-stop-spindle'):
           return 'same actual keyed central 55013 through bore'
       if x.startswith('P1-POSITIVE-24316-') and (y=='P1-11272-CENTER-KEY' or y.startswith(('P1-6632-REAL-KEYED-CHEEK-','P1-OPPOSING-PARTIAL-BUSH-'))):
           return 'matching actual transverse keyed bore; half sleeve clutch not proven'
    return None

def box(a):
    return [a.min((0,1)),a.max((0,1))]
def cross_pairs(P,Q):
    b=np.array([box(p[2]) for p in Q]);hits=[]
    for i,n,t in P:
        lo,hi=box(t)
        for j in np.flatnonzero(np.all(np.minimum(b[:,1],hi)-np.maximum(b[:,0],lo)>1.e-7,axis=1)):
            g,k,x=Q[j]
            if i==g:continue
            h=strict(t,x)
            if h:hits.append(dict(parts=[i,g],ldraw=[n,k],known_fit=accepted(i,g),**h))
    return hits

def scope(C,w,arm):
    foot=[q for q in G.RAW if not q[0].startswith(tuple(b+'-' for b in 'RLFB'))]+G.TRAY
    ext=local(C,foot,arm)
    Oo,Tt=worldmap(C,arm)
    for q in 'RLFB':
       if q==arm:continue
       o,T=worldmap(C,q)
       a,b=G.local_body(q,16.,0.,'inner-splice',True)
       reused=[(i,n,f) for i,n,f in a+b if not any(i.endswith(t) for t in ('front-output-key-bearing','front-real-compression-spacer','new-lower-thrust-face-half-ring'))]
       ext.extend((q+':'+i,n,(t@T.T+o-Oo)@Tt) for i,n,t in reused+port(16.,0.))
    return ext

def trial(s,phi,ext):
    C=G.C
    a,b=G.local_body('R',s,phi,'inner-splice',s==16.)
    a=[v for v in a+b if not any(v[0].endswith(i) for i in ('front-output-key-bearing','front-real-compression-spacer','new-lower-thrust-face-half-ring'))]
    q=port(s,phi)
    rows=cross_pairs(q,a+q)
    others=cross_pairs(q,ext)
    keyera=[v for v in a if '3749-inner-key' in v[0]]
    cheek=[v for v in q if v[0].startswith('P1-6632')]
    gap=min(float(z[...,0].min())-float(t[...,0].max()) for i,n,t in keyera for j,k,z in cheek)
    return dict(s=s,phi=phi,port_actual_native_radial_bound_mm=max(float(np.linalg.norm(n[...,1:],axis=2).max()) for a,b,n in q),
        U_axis_gap_3749_tip_to_new_ear_outer_U_mm=gap,strict_unmatched=[p for p in rows if p['known_fit'] is None],
        same_frame_external=others,recognized_hole_pairs=[p for p in rows if p['known_fit'] is not None])

def main(out,base):
    G.ready(base);vendor(base);C=G.C
    f=scope(C,0,'R')
    o=dict(scope=__doc__,release=False,reference=G.REF,asset_provenance=CFILE,phase_sweep_sample_only=True,posts=[])
    for s,phi in [(0.,-45.),(0.,45.),(0.,-90.),(0.,90.),(0.,0.),(0.,180.),(8.,90.),(8.,-90.),
                (16.,0.),(16.,-15.),(16.,15.),(16.,-45.),(16.,45.),(16.,-90.),(16.,90.),(16.,180.)]:
       k=trial(s,phi,f);o['posts'].append(k);save_atomic(out,o)
       print(s,phi,[d['parts'] for d in k['strict_unmatched']][:8],[d['parts'] for d in k['same_frame_external']][:8],flush=True)
    return o

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-p1-load-port.json')
    a=p.parse_args(); main(a.output,a.base)

