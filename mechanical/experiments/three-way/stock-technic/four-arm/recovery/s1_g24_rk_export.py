"""Typed MPD of G24-RK: exact native stock parts, verified against CAD meshes."""
from pathlib import Path
import argparse,csv
from collections import Counter
import numpy as np
import s1_g24_r2 as G
import s1_g24_r2_export as S
import s1_g24_rk_model as RK
import s1_g24_r2_frontsplit as F
from bare_s1_full import worldmap
H=G.H
def sto(arm,s,phi,lock,p):
    G.local_body.cache_clear()
    old=S.setup_pose(arm,s,phi,lock,p)
    a,b=RK.model(arm,s,phi,'inner-splice',lock)
    z={i:(n,t) for i,n,t in a+b};n0={i for i,*etc in old}
    output=[q for q in old if q[0] in z]
    o,T=worldmap(G.C,arm)
    x=(arm+'-G24-RS1-monolithic-32278-rear','32278.dat',o,T@G.YOKE,4)
    output.append(x)
    traced=[]
    orig=G.part
    def trace(C,n,pos,R=np.eye(3)):
        traced.append((n+'.dat',np.asarray(pos),np.asarray(R)))
        return orig(C,n,pos,R)
    G.part=trace
    try:
        old_f,new_f=F.geom(arm,s,phi,'offset-6536')
    finally:G.part=orig
    assert len(traced)==len(new_f)
    for row,auth in zip(new_f,traced):
        i,n,tri=row;name,p,R=auth
        assert n==name
        c=14 if n=='99008.dat' else 4 if 'inner-keyed-U36' in i else 71
        output.append((i,n,o+T@p,T@R,c))
    assert len(z)==len(output)
    for i,n,p,R,c in output:
        ground=z[i][1]
        check=G.C.mesh(n)*.4@R.T+p
        target=ground@T.T+o
        assert np.max(np.abs(target-check))<1.e-6,i
    return output

def run(out,base):
    F.setup(base);p=S.rawposes(base)
    feet=[(i,*q) for i,q in p.items() if '::' in i or i.startswith(('R5 frame ','mount ','post ','bridge pin','split pivot','positive keeper','negative keeper'))]
    tray=S.tray(base)
    root=[];bom=[];assets=set()
    for case,s,lock in (('all-docked',16.,True),('R-unlocked-retracted-zero',0.,False)):
       data=feet+tray
       for a in 'RLFB':data+=sto(a,s if a=='R' else 16.,0.,lock if a=='R' else True,p)
       root += [f'0 FILE s1-g24-rk-{case}.ldr',
          '0 G24-RK bare stock fixture, revised independently from R2. Feet, tray, manual latch. No motor, no cube.']
       for i,n,x,q,c in data:
           root += ['0 '+i,S.emit(n,x,q,c)]
           assets.add(n)
       bom.append((case,Counter((n,c) for i,n,p,R,c in data)))
    sub={}
    def load(n):
        n=G.C.resolve(n)
        if n in sub:return
        sub[n]=G.C.files[n]
        for x in sub[n]:
            t=x.split()
            if t and t[0]=='1':load(' '.join(t[14:]))
    for n in sorted(assets):load(n)
    for n,v in sub.items():root+=['0 FILE '+n,*v]
    out.write_text('\n'.join(root)+'\n')
    with out.with_name('s1-g24-rk-bom.csv').open('w',newline='') as f:
        c=csv.writer(f);c.writerow(['case','part','ldraw_color','qty'])
        for box,B in bom:
            for (n,z),k in sorted(B.items()):c.writerow([box,n,z,k])
    print([(case,sum(B.values())) for case,B in bom],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-rk-bare-two-poses.mpd')
    a=p.parse_args();run(a.output,a.base)

