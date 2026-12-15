"""Inspectable original-part Type-1 MPD and BOM for S1-G24 R2 bare fixture."""
import argparse,csv,json,subprocess,sys
from collections import Counter
from pathlib import Path
import numpy as np
import s1_g24_r2 as G
from bare_s1_full import classify, worldmap
VAR='inner-splice'
HERE=Path(__file__).resolve().parent

def rawposes(base):
    t=subprocess.check_output(['git','-C',str(base),'show',f'{G.REF}:{G.MODEL}']).decode('utf-8-sig')
    label='';out={}
    for a in t.split('\n0 FILE ',1)[0].splitlines():
        if a.startswith('0 '):label=a[2:]
        elif a.startswith('1 '):
            x=a.split()
            n=' '.join(x[14:]).lower();p=np.array(x[2:5],float)*.4;r=np.array(x[5:14],float).reshape(3,3)
            if label in out:raise ValueError('duplicate '+label)
            out[label]=(n,p,r,int(x[1]))
    return out

def setup_pose(arm,s,phi,lock,orig):
    path=[]
    original=G.part
    def capture(C,n,p,rr=G.Z):
        path.append((n+'.dat',np.asarray(p),np.asarray(rr)))
        return original(C,n,p,rr)
    G.part=capture
    try:
        body,new=G.local_body(arm,s,phi,VAR,lock)
    finally:G.part=original
    O,T=worldmap(G.C,arm)
    localtest={i:(n,q) for i,n,q in body+new}
    ready=[]
    for i,n,z in body:
        n0,p0,R0,color=orig[i]
        assert n0==n,i
        c=classify(i,arm);phi0=phi if c.startswith('spin') else 0.
        dx=s-16. if c.endswith('slide') else 0.
        V=G.rotate_x(phi0)
        p=V@T.T@(p0-O)+[dx,0.,0.]
        R=V@T.T@R0
        ready.append((i,n,p,R,color))
    for i,n,z in new:
        if 'hand-32054-' in i:
            sg=-1 if i.endswith('-N') else 1
            p=np.array([24.,-24.,sg*24.])
            R=np.array([[0.,0.,sg],[0.,1.,0.],[-sg,0.,0.]])
            c=10
        else:
            n0,p,R=path.pop(0)
            assert n0==n
            c=4 if any(k in i for k in ['3749','front-U36','rear-U12']) else 14 if 'guide-and-rear' in i else 71
        ready.append((i,n,p,R,c))
    assert path==[]
    actual=[]
    for i,n,p,R,c in ready:
        fixture=(G.C.mesh(n)*.4)@R.T+p
        assert np.max(abs(fixture-localtest[i][1]))<1e-6,i
        actual.append((i,n,T@p+O,T@R,c))
    return actual

def tray(base):
    sys.path.insert(0,str(base/'mechanical'/'experiments'/'three-way'/'four-arm'))
    import build as B
    C=G.C
    retired={'R_end112','L_end112','R_endpin72_112','R_endpin88_112','L_endpin72_112','L_endpin88_112'}
    short={'x_locator_middle_spacer','x_locator_left_lower_longpin','x_locator_bar_to_thinLs_pin','x_locator_native32140'}
    out=[]
    core={p.note:p for p in C.core_parts()}
    for id,p in core.items():
        r=B.ROLE[id]
        if id in retired|short or r=='lever':continue
        out.append((id,'32523.dat' if id=='x_locator_upper_bar' else p.name,
                   p.pos*.4+[0,48.8 if r=='moving' else 0,0],p.rot,p.color))
    for p in B.lever(48.8):out.append(('lever:'+p.note,p.name,p.pos*.4,p.rot,p.color))
    for side,H in [('R',np.eye(3)),('L',np.diag([-1.,1.,-1.]))]:
        A=np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
        out.append((side+'_low48_L32140','32140.dat',H@[72.,96.,-8.],H@A,14))
        old=core[side+'_endpin72_112']
        for y in (104.,112.):
            at=old.pos*.4;at[1]=y
            out.append((side+f'_low48_pin72_{y:g}',old.name,at,old.rot,old.color))
    ref={}
    for i,n,t in G.TRAY:ref.setdefault(i,[]).append(t)
    for i,n,x,R,c in out:
        expected=(C.mesh(n)*.4)@R.T+x
        matches=[j for j,q in enumerate(ref[i]) if q.shape==expected.shape and np.max(abs(q-expected))<1.e-6]
        assert matches,i
        ref[i].pop(matches[0])
    assert all(not x for x in ref.values())
    return out

def emit(n,p,R,c):
    t=[*(p/.4),*R.ravel()]
    return '1 '+str(c)+' '+' '.join(f'{v:.9g}' for v in t)+' '+n

def run(out,base):
    G.ready(base)
    orig=rawposes(base)
    feet_frame=[(i,*q) for i,q in orig.items() if '::' in i or i.startswith(('R5 frame ','mount ','post ','bridge pin','split pivot','positive keeper','negative keeper'))]
    low=tray(base)
    doc=[];catalog=[];names=set()
    for label,s,phi,lock in [('docked-all-stations',16.,0.,True),('R-unlocked-retracted-zero',0.,0.,False)]:
        G.local_body.cache_clear()
        modules={a:setup_pose(a,s,phi,lock,orig) if a=='R' else setup_pose(a,16.,0.,True,orig) for a in 'RLFB'}
        rows=feet_frame+low+[p for a in modules.values() for p in a]
        doc += [f'0 FILE s1-g24-r2-{label}.ldr','0 Independent S1-G24 R2 stock bare station with original four-foot mount and 48.8 platform.',
                '0 Not 129/R6, not cube clamping or powered. Nominal CAD; all type-1 genuine OEM part placements.']
        for i,n,p,R,c in rows:
            doc+=['0 '+i,emit(n,p,R,c)]; names.add(n)
        catalog.append((label,Counter((n,c) for i,n,p,R,c in rows)))
    roots={}
    def embed(n):
        n=G.C.resolve(n)
        if n in roots:return
        roots[n]=G.C.files[n]
        for t in roots[n]:
            a=t.split()
            if a and a[0]=='1':embed(' '.join(a[14:]))
    for n in sorted(names):embed(n)
    for n,v in roots.items():doc+=['0 FILE '+n,*v]
    out.write_text('\n'.join(doc)+'\n')
    with out.with_name('s1-g24-r2-bom.csv').open('w',newline='') as fd:
        w=csv.writer(fd);w.writerow(['pose','part','ldraw_color','qty'])
        for label,q in catalog:
            for (n,c),j in sorted(q.items()):w.writerow([label,n,c,j])
    print('Counts per MPD top-level scene:',[(label,sum(q.values())) for label,q in catalog])

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--base',type=Path,default=G.BASE)
    a.add_argument('-o','--output',type=Path,default=HERE/'s1-g24-r2-bare-two-poses.mpd')
    p=a.parse_args();run(p.output,p.base)

