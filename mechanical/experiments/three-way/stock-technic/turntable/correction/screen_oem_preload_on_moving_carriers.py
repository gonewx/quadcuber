#!/usr/bin/env python3
"""Real native 45590 / long moving load path trial; native neutral flex not a real strained spring."""
import json,math,csv
from collections import Counter
import numpy as np
from native_check import crossing,bounds
from build_551_independent_free_pickups import H,layout,b,d
from build_oem_preload_bench import stock
QX=[.5,.5,.5,.5]
QZ=d.rot('y',90)
QY=d.rot('z',90)
XZ=d.rot('x',90)

def model():
    stock()
    S,prev,drop,M=layout()
    N=[]
    def p(k,v,W,r,parent,c=72):
        assert str(v)+'.dat' in b.ac.RAW
        S[k]=dict(id=k,parent=parent,partId=str(v),meshId=str(v)+'.dat',position=list(W),quaternion=r,color=c,includeInBom=True)
        N.append(k);return k
    def m(i,j):M[frozenset((i,j))]='same-axis stock mechanical mate'
    for lo in (True,False):
        F='LOW' if lo else 'HIGH';si=1 if lo else -1
        jaw='jaw-right' if lo else 'jaw-left'
        y,z= (24,-60) if lo else (72,-60)
        u=3 if lo else -11
        boom=p(F+'-co-moving-15L',32278,[u,y,z],QX,jaw)
        # Zero native elastomer shape, true two eye centres zero extension; force
        # is not inferred. Different Y levels bypass the shared rack tooth gap.
        eyeX=-37 if lo else 37
        y0=23.2 if lo else 72.8
        qz=d.rot('z',90 if lo else -90)
        spring=p(F+'-OEM-45590-neutral',45590,[eyeX,y0,-44],qz,jaw,0)
        nose=p(F+'-free-eye-cross',32062,[eyeX,31.2 if lo else 64.8,-48],QZ,jaw,0)
        m(nose,spring);m(nose,'PICK-low-open-force-eye' if lo else 'PICK-high-open-force-eye')
        eps=math.degrees(math.asin(.8/8.))
        # Upper pivot moves to the genuinely vacant outboard end (X45) and
        # arm points inward. It no longer shares X29's 43093/cross sleeve.
        phi=-eps if lo else 180.-eps
        vi=eyeX-8 if lo else eyeX+8
        offx=4*math.cos(math.radians(phi));offy=4*math.sin(math.radians(phi))
        adj=p(F+'-OEM-2L-adjuster',43857,[vi+offx,y+offy,-52],b.b.qmul(d.rot('z',phi),QX),jaw)
        pivot=p(F+'-adjuster-pivot',2780,[vi,y,-56],QZ,jaw,0)
        dead=p(F+'-spring-anchor-cross',32062,[vi+2*offx,y+2*offy,-48],QZ,jaw,0)
        for k in (boom,adj):m(pivot,k)
        for k in (adj,spring):m(dead,k)
        # Bridge rotating spring into the actual moving stand rather than frame.
        x=51 if lo else -67
        q=d.rot('z',90 if lo else 90)
        c=p(F+'-OEM-right-angle-carrier',6536,[x,y,-52],q,jaw)
        vv=x+8
        p0=p(F+'-carrier-tie',2780,[vv,y,-56],QZ,jaw,0)
        m(p0,boom);m(p0,c)
        pivot_y=36 if lo else 60
        a=p(F+'-carrier-cross-axle',32073,[x,pivot_y,-52],QY,jaw,0)
        m(a,c)
        if lo:
            old='rack-yoke-return--52';del S[old]
            M={k:v for k,v in M.items() if old not in k}
            for k in ('rack-yoke--52','rack-yoke-spacing','vertical-1-interface'):m(a,k)
        else:
            m(a,'left:rack-yoke--52')
            for zz in (56,64):
                h=p(F+f'-true-bridge-sleeve-{zz}',3713,[x,zz,-52],XZ,jaw,0);m(h,a)
    return S,N,M
def main():
    S,N,M=model()
    A={k:b.mv(n,S) for k,n in S.items() if n.get('meshId') and n['parent'] in ('coupler','jaw-left','jaw-right','jaw-pinion')}
    p={k:bounds(U) for k,U in A.items()}
    def motion(k):return 1 if S[k]['parent']=='jaw-right' else -1 if S[k]['parent']=='jaw-left' else 0
    hits={};valid={};used=set()
    for i in N:
        for j in A:
            K=frozenset((i,j))
            if i==j or K in used:continue
            used.add(K);a,h=p[i];l,r=p[j];dv=motion(i)-motion(j)
            if np.maximum(a+[min(0,dv*12),0,0]-r,l-h-[max(0,dv*12),0,0]).max()>=-1.e-7:continue
            for q in np.linspace(0,12,49) if dv else [0.]:
                w=crossing(A[i]+[q*dv,0,0],A[j])
                if w:
                    (valid if K in M else hits)[i+' + '+j]=dict(q=q,witness=w)
                    break
    out=dict(strict_nonmating_native=hits,explicit_mates=valid,allocated_native_parts=len(N),force_preload_measured=False,physicalAcceptance=False,
      scope='Conditional free-end return path only, not independent driven-end or dynamic rubber force. Rejected branches may not be adopted as build clearance.')
    (H/'551-actual-moving-carrier-preload-proof.json').write_text(json.dumps(out,indent=2)+'\n')
    O=[];V=set(S)
    def take(k):
        if k not in V:return
        if S[k]['parent']:take(S[k]['parent'])
        O.append(S[k]);V.remove(k)
    for k in sorted(V):take(k)
    b.b.write_mpd(O,b.b.joints(),b.ac.RAW,H/'551-moving-carrier-preload-study.mpd',{})
    print('moving-strain candidate strict failures',hits,'fits',len(valid),flush=True)
if __name__=='__main__':main()
