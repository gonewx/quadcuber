"""Genuine OEM native-geometry replay of the isolated indexed lock/fork."""
import argparse,csv
from collections import Counter
from pathlib import Path
import numpy as np
import stock_split_indexed_input_lock_r as D
import s1_g24_r2_export as S
from s1_g24_rk_p2_negative_export import ghost
G=D.G;Q=D.Q;J=D.J;H=G.H
def run(out,base,b5):
    Q.setup(base,b5);D.statrot.cache_clear()
    fixed,_=D.static();rotor,_=D.statrot()
    active,_=D.mkfork()
    park,_=D.mkfork(stroke=-1.,park=-64.)
    between,_=D.mkfork(stroke=-1.)
    input_pin=D.inpin();lock=D.lock();tongue=D.tongue()
    cap=[x for x in rotor if x['id']in('formal-endstop-18654-+1','removable-endstop-pin-+1')]
    n={x['id']for x in cap}
    clean=[x for x in rotor if x['id']not in n]
    closed=[*rotor,lock,tongue]
    views=[
      ('01-true-crossbolt-and-separate-indexed-input-key',fixed+closed+active+[input_pin],
       'Index geometry at phi0. Red 44294 at U56 is the lock. Separate yellow 3705 at U64 is the removable station input key.'),
      ('02-false-only-one-support-bore-slide-not-locked',fixed+clean+[D.lock(40.),D.tongue(-.5)]+active,
       'False control only. End cap open; lock not through center moving tongue.'),
      ('03a-input-key-out-1mm-minus-U-path-rejected',fixed+closed+between,
       'REJECTED: input key absent, but the attempted 1mm axial move makes U72 sleeve enter the locked tongue. This is not a reachable rest state.'),
      ('03-input-key-out-fork-parked-rotor-right-angle',fixed+[D.rotate(r,90.)for r in closed]+park,
       'Hypothetically parked fork for radial-separation check ONLY. Proposed real exit histories both rejected. No permitted transition implied.'),
      ('04-opposed-travel-attempt-cannot-pass-true-lock',fixed+rotor+[lock,D.tongue(.5)]+park,
       'Interference visualization: attempted U+0.5mm of a locked center tongue. NOT an allowed pose.'),
      ('05-remove-own-cap-no-disassembly-of-side-frame',fixed+clean+[D.pose(r,[24.,0.,0.])for r in cap]+[D.lock(24.),tongue]+park,
       'Unpowered positive-W assembly sequence only: same-side 18654+2780 removed outboard; 44294 now free along W.'),
      ('06-independent-center-gauge-no-grip-force',fixed+closed+park+[D.add('unconnected-gauge-3708','3708',[76.,0.,0.],color=15)],
       'Independent thin gauge through 39793. NO connected holder or driving force.')]
    raw=[];bom={};native={};names=set()
    for name,data,caption in views:
        raw+=['0 FILE indexed-r-'+name+'.ldr','0 Genuine original stock in an unpowered indexed port fixture.', '0 '+caption]
        assert len({x['id']for x in data})==len(data),name
        for p in data:
            no=p['part_id'];R=p['rotation'];v=p['origin_mm']
            assert np.max(abs(G.C.mesh(no)*.4@R.T+v-p['triangles_mm']))<1.e-7,(name,p['id'])
            raw+=['0 '+p['id'],S.emit(no,v,R,p['color'])];names.add(no)
        if name.startswith('06'):raw+=['0 Ideal 56mm probe ONLY, no grip or coupling.',*ghost((-28.,28.),0.)]
        bom[name]=Counter((x['part_id'],x['color'])for x in data)
    def copy(f):
        f=G.C.resolve(f)
        if f in native:return
        ss=G.C.files[f];native[f]=ss
        for l in ss:
            p=l.split()
            if p and p[0]=='1':copy(' '.join(p[14:]))
    for n in sorted(names):copy(n)
    for n,lines in native.items():raw+=['0 FILE '+n,*lines]
    out.write_text('\n'.join(raw)+'\n')
    with out.with_name('stock-split-indexed-input-lock-r-bom.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow(['scene','native_LDraw_part','view_color','qty'])
        for a,r in bom.items():
            for (n,c),q in sorted(r.items()):w.writerow([a,n,c,q])
    print([(k,sum(v.values()))for k,v in bom.items()],len(native),'embedded stock native definitions')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE);p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-indexed-input-lock-r.mpd')
    a=p.parse_args();run(a.output,a.base,a.published_b5)

