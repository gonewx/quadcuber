"""R5 derived stock donor: gate wide upper tray corridor without frail cuts."""
from pathlib import Path
from collections import Counter
from itertools import combinations
from zipfile import ZipFile
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_two_real_base_axes_r4 as R
import twin_8184_r2_install_trace as Trace

D=Path(__file__).resolve().parent

def adapted_floor(F):
    out=[]
    for p0 in R.design(F):
        p=p0.copy()
        if p['id']=='R-original-top-crossbrace-relocated-Y56' or p['id'].startswith('R-original-top-crossbrace-pin-'):
            p['xyz_mm']=(np.asarray(p['xyz_mm'])+[0.,0.,-16. if 'relocated' in p['id'] else -8.]).tolist()
        out.append(p)
    return out

def shortened(H,orig):
    a=D/'oem'/'60485.zip'
    with ZipFile(a) as z:
        for f in z.namelist():
            n=f.split('/',1)[1]
            H.N.C.files.setdefault(n,z.read(f).decode('utf-8-sig').splitlines())
    H.N.C.mesh('60485.dat');H.N.C.mesh('32525.dat')
    m=[]
    for r in orig:
        if r['id'].startswith('fixed-structural-tie-12L-'):
            m.append(dict(r,part='60485.dat'))
        elif r['id'] in ('fixed-top-tie-48.0','dock-lower-fixed-bridge-48'):
            m.append(dict(r,part='32525.dat'))
        else:m.append(r)
    return m,dict(source='https://library.ldraw.org/library/official/parts/60485.zip',sha256=hashlib.sha256(a.read_bytes()).hexdigest())

def read_assembly(H,F,orig,delta,d):
    olds=Trace.ABSENT
    try:
       Trace.ABSENT=tuple(R.REPLACED_ONLY)
       floor=Trace.floor_rows(F,H,d)
    finally:Trace.ABSENT=olds
    arm=Trace.original_donor_rows(16.,orig,H)
    model=floor+delta+arm
    return model

def shoulders(H,L,orig,short):
    src={p[0]:p for p in S.direct(orig,H,104.,90.)}
    m={p[0]:p for p in S.direct(short,H,104.,90.)}
    d=[]
    for id in src.keys():
      if src[id][1]!=m[id][1]:
        p=m[id]
        xyz=p[3];Tf=p[4]; before=src[id][2];after=p[2]
        d.append(dict(id=id,original=src[id][1],replacement=m[id][1],native_before_extent_mm=[before.min((0,1)).tolist(),before.max((0,1)).tolist()],
                        native_after_extent_mm=[after.min((0,1)).tolist(),after.max((0,1)).tolist()],
                        round_hole_coordinates_retained=[(Tf@r+xyz).tolist() for r,axis in L.holes(p[1])]))
    # 9L true end collar lies inside the shorter shaft at both full rim planes.
    for dd in (0,1):
        k=d[dd]
        if k['replacement']=='60485':assert k['native_after_extent_mm'][0][0]<48. and k['native_after_extent_mm'][1][0]>112.
    return d

def main():
    pa=argparse.ArgumentParser()
    pa.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    pa.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    pa.add_argument('--out',type=Path,default=D/'twin-8184-r5-tray-interface.json')
    p=pa.parse_args()
    H,F,L,_=S.source(p.baseline,p.stock_sources); asset=P.asset(H)
    raw=(p.stock_sources/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==P.BLOB
    base=S.pose(raw,H); new,a=shortened(H,base); group=adapted_floor(F)
    du=[q[:3] for q in S.direct(new,H,104.,90.)]
    expected=shoulders(H,L,base,new)
    arch=R.hard_join_map(group,F,L)
    report=dict(status='HOLD_R_WING_ONLY',separation_from_frozen_8184='4 donor parts changed; original 0.8mm internal bound not assigned to this version',
      source_donor=S.COMMIT,actual_replacements=expected,originally_reread_matching_round_hole_centres=arch,
      provenance_9L=a,provenance_16L=asset,frames=[],joint_retention_unsolved=True,jaw_and_actuator_absent=True)
    for drop in (48.8,24.4,0.):
        v=R.scan(H,F,L,du,group,drop)
        model=read_assembly(H,F,new,group,drop)
        report['frames'].append(dict(drop_mm=drop,result=v,native_instances=len(model)))
        temp=p.out.with_suffix('.tmp'); temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(p.out)
        print(drop,{k:v0.get('no_pair_if_none',[q['parts'] for q in v0.get('strict_nonmating',[])]) for k,v0 in v.items()},flush=True)
        mp=p.out.with_name(p.out.stem+f'-R-d{drop:g}.mpd')
        H.mpd(model,mp)
        tx=mp.read_text().splitlines();tx[0]='0 FILE '+mp.stem+'.ldr';tx[1]='0 R wing test; no cube or motors. Inspect matched support and named crossings. Not an operable machine.'
        mp.write_text('\n'.join(tx)+'\n')
if __name__=='__main__':main()
