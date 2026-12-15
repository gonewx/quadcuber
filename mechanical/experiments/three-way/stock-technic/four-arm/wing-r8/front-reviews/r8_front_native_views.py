"""Explicit real front geometry MPs, equally usable for collisions and nominal fit."""
from pathlib import Path
import argparse,hashlib,json
import r8_front_41677 as F
import twin_8184_two_real_base_axes_r5 as R5
D=Path(__file__).resolve().parent

def generate(o):
    f=F.Fit(o.baseline,o.stock_sources)
    beta=F.normal_calibration(f)
    cases=[('extended-nominal-touches-without-force',16.,0.,'full'),
           ('retracted-known-6536-hard-collision',0.,0.,'full'),
           ('extended-known-41677-guide-hard-collision',16.,35.,'plate'),
           ('mid-stage-signed-angle-known-41677-collision',8.,-155.,'plate')]
    rec=dict(positions=[],for_reference_only=True,production_ready=False,known_installed_grip=False)
    o.out.mkdir(exist_ok=True,parents=True)
    for id,s,phi,kind in cases:
        core,feet,head=f.body(s,phi,beta,kind)
        native=R5.read_assembly(f.H,f.F,core+head,feet,48.8)
        p=o.out/(id+'.mpd')
        f.H.mpd(native,p)
        n=p.read_text().splitlines()
        n[0]='0 FILE '+p.stem+'.ldr'
        n[1]='0 '+('KNOWN OEM INTERFERENCE - no build or motor' if 'collision' in id else 'NOMINAL DIAGNOSTIC, PAD FREE TO PIVOT, no force')
        p.write_text('\n'.join(n)+'\n')
        rec['positions'].append(dict(id=id,s=s,phi=phi,beta=beta,part_count_excluding_no_cube=len(native),
                                      checked_case=f.collision(s,phi,beta,kind),file=p.name,
                                      sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    F.guardar(o.out/'views.json',rec)
    print([(x['id'],x['part_count_excluding_no_cube']) for x in rec['positions']],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D.parent/F.S.STOCK)
    p.add_argument('--out',type=Path,default=D/'native-front-views')
    generate(p.parse_args())
