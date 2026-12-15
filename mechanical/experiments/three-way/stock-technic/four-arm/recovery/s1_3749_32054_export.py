"""Three inspectable true-part snapshots of the rejected direct assembly."""
import argparse
from pathlib import Path
import subprocess
import numpy as np
from s1_3749_32054_isolation import BASE,REF,MODEL,upcoming_c,load_scene,vendor,worldmap,WEB,YOKE

HERE=Path(__file__).resolve().parent
SELECT=['fixed-linear-guide-8L-','fixed-guide-48.0-','fixed-guide-0.0-',
    'gear-positive-front-retaining-bearing','stock-preload-vertical-compression-rib','lower-moving-round-crossbar',
    'moving-dock-hard-seat','moving-dock-seat-guiding-axle','dock-W-round-hole-7L-rail',
    'front-real-compression-spacer','front-output-key-bearing','moving-8L-stop-spindle',
    '8mm-stop-insert-','16mm-rear-hard-stop-','fixed-back-bridge-',
    'rear-yoke-follow-collar']

def line(part,xyz,rot,color):
    z=[*(np.asarray(xyz)/.4),*np.asarray(rot).ravel()]
    return f'1 {color} '+' '.join(f'{a:.9g}' for a in z)+' '+part

def export(base,o):
    C=upcoming_c(base);load_scene(C,base);vendor(C)
    data=subprocess.check_output(['git','-C',str(base),'show',f'{REF}:{MODEL}']).decode('utf-8-sig')
    top=data.split('\n0 FILE ',1)[0]
    keep=[];b=''; names=set()
    for t in top.splitlines():
        if t.startswith('0 '):b=t[2:]
        if not t.startswith('1 ') or not b.startswith('R-') or not any(b[2:].startswith(x) for x in SELECT):continue
        a=t.split();n=' '.join(a[14:]).lower();names.add(n)
        color='14' if b.startswith('R-fixed-linear-guide-8L-') else a[1]
        keep += ['0 '+b, ' '.join([a[0],color,*a[2:]])]
    parts=[]
    o0,T=worldmap(C,'R')
    def node(ident,n,p,rot,c):
        names.add(n)
        parts.extend(['0 '+ident,line(n,T@p+o0,T@rot,c)])
    text=[
        '0 FILE rejected-3749-32054-locked.ldr',
        '0 RED counterexample; identical original S1 guide axes in yellow. The red keys cannot be assembled.',
        '0 The green 32054 manual latches are present solely to show that lock state is independent.',
        '0 This is a selected part snapshot for interference review, not a machine or assembly instruction.']
    text+=keep
    a=32.
    node('proposed thin moving 11478 at same yoke datum','11478.dat',[a-2.,0.,0.],YOKE,4)
    for sg in (-1,1):
        node('proposed genuine structural web','32523.dat',[a-8.,0.,16.*sg],WEB,4)
        node('RED 3749 sharing occupied W16 guide lane','3749.dat',[a-4.,0.,16.*sg],np.eye(3),4)
    text+=parts
    core_parts=parts[:]
    for q,tag in [(0.,'locked'),(20.,'fully-withdrawn')]:
        if q>0.:
            text+=['0 FILE rejected-3749-32054-withdrawn.ldr',
                   '0 Green 32054 out by 20 mm, but blocked red 3749 cannot advance or retract.']
            text+=keep+core_parts
        parts.clear()
        for sg in (-1,1):
            Z=np.array([[0.,0.,sg],[0.,1.,0.],[-sg,0.,0.]])
            node(tag+' original handled 32054','32054.dat',[24.,-24.,sg*(24.+q)],Z,10)
        text+=parts
    blocks={}
    def mesh(n):
        n=C.resolve(n)
        if n in blocks:return
        blocks[n]=C.files[n]
        for t in blocks[n]:
            a=t.split()
            if a and a[0]=='1':mesh(' '.join(a[14:]))
    for n in sorted(names):mesh(n)
    for n,ls in blocks.items():text+=['0 FILE '+n,*ls]
    o.write_text('\n'.join(text)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('-o','--output',type=Path,default=HERE/'s1-3749-32054-rejected-two-poses.mpd')
    a=p.parse_args();export(a.base,a.output)

