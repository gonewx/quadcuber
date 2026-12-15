"""R4: real vertical R2 mounts plus reattached wall AND cleared U0 tie."""
from pathlib import Path
from itertools import combinations
import argparse,hashlib,json
import numpy as np
import twin_8184_two_real_base_axes_r2 as R
import twin_8184_dual_pilot as P
import twin_stock_8184_install as S

D=Path(__file__).resolve().parent
REPLACED_ONLY={'R_wall55615','pivot-9:mount post N-96','R_outer9L',
               'R_end48','R_endpin72_48','R_endpin88_48','R_inner9L'}

def design(F):
    rows=R.design()
    rows=[q for q in rows if not q['id'].startswith('shifted-wall-')]
    ref={p.note:p for p in F.C.core_parts(0.)}
    a=lambda *z:rows.append(P.native_part(*z))
    # The top link moves down exactly one genuine pitch; its two original
    # pin axes relocate with it. Inner 40490 and bottom 55615 stay unchanged.
    a('R-new-7L-outer-upright','32524',[88.,80.,0.],ref['R_outer9L'].rot,71,4)
    a('R-inner-9L-moved-down-8','40490',[72.,88.,0.],ref['R_inner9L'].rot,71,4)
    a('R-original-top-crossbrace-relocated-Y56','32523',[80.,56.,8.],ref['R_end48'].rot,71,5)
    for x in (72.,88.):
        a(f'R-original-top-crossbrace-pin-{x:g}-Y56','2780',[x,56.,4.],ref[f'R_endpin{x:g}_48'].rot,0,5)
    a('shifted-wall-receiver-3L','32523',[88.,72.,8.],P.BZW,71,5)
    for y in (72.,80.):
        a(f'shifted-wall-true-pin-axis-{y:g}','2780',[88.,y,4.],P.AXW,0,5)
    w=ref['R_wall55615']
    a('shifted-wall-integral-55615-on-new-receiver','55615',w.pos*.4+[0.,0.,8.],w.rot,71,6)
    return rows

def type_pair(x):
    why=R.classify(x)
    if why:return why
    ids=x['parts']
    for a,b in (ids,ids[::-1]):
        if a.startswith('R-original-top-crossbrace-pin-'):
            choices=('R-original-top-crossbrace-relocated-Y56','R-inner-9L-moved-down-8' if 'pin-72-' in a else 'R-new-7L-outer-upright')
            if b in choices:return 'existing top crossbrace moved by one pitch, two real round bores'
        if a.startswith('shifted-wall-true-pin-axis-') and b=='R-new-7L-outer-upright':
            return 'restored wall attachment via original pitch new outer upright'
        if a=='R-inner-9L-moved-down-8' and b in ('R_low48_pin72_104','R_low48_pin72_112'):
            return 'same established low-stop pins through actual same old x72/y104,112 holes'
        if a=='R-new-7L-outer-upright' and b=='R_foot55615':
            return 'unchanged OEM integral foot connector in existing R outer Y104 round bore'
    return None

def scan(H,F,L,donor,delta,drop):
    fixed=[x[:3] for x in F.fixture(drop) if x[0] not in REPLACED_ONLY]
    mm=[P.pack(x,H) for x in delta]
    groups={}
    for k,aa,bb in [('new_to_donor',mm,donor),('new_to_original_platform',mm,fixed),('donor_to_original_platform',donor,fixed)]:
        if k=='donor_to_original_platform':
            val=H.first(aa,bb)
            groups[k]=dict(no_pair_if_none=val)
        else:
            val=P.cross_all(aa,bb,H)
            groups[k]=dict(known_round_or_key_mate=[dict(**q,reason=type_pair(q)) for q in val if type_pair(q)],
                           strict_nonmating=[q for q in val if not type_pair(q)])
    raw=[r for a,b in combinations(mm,2) for r in [H.first([a],[b])] if r]
    groups['new_internal']=dict(known_round_or_key_mate=[dict(**q,reason=type_pair(q)) for q in raw if type_pair(q)],
                                strict_nonmating=[q for q in raw if not type_pair(q)])
    return groups

def hard_join_map(rows,F,L):
    a={q['id']:q for q in rows}
    ref={p.note:p for p in F.C.core_parts(0.)}
    def as_dict(n):
        if n in a:return a[n]
        p=ref[n]
        return dict(part=p.name,rot=p.rot,xyz_mm=p.pos*.4)
    req={
       'top_crossbar_axis_R72_Y56':(72.,56.,['R-inner-9L-moved-down-8','R-original-top-crossbrace-relocated-Y56']),
       'top_crossbar_axis_R88_Y56':(88.,56.,['R-new-7L-outer-upright','R-original-top-crossbrace-relocated-Y56']),
       'wall_axial_connection_at_Y72':(88.,72.,['R-new-7L-outer-upright','shifted-wall-receiver-3L']),
       'wall_axial_connection_at_Y80':(88.,80.,['R-new-7L-outer-upright','shifted-wall-receiver-3L']),
       'integral_wall_pin_Y64':(88.,64.,['shifted-wall-receiver-3L']),
       'old_foot_pin_Y104':(88.,104.,['R-new-7L-outer-upright'])}
    bore={}
    for k,(x,y,names) in req.items():
        q=[]
        for n in names:
            p=as_dict(n)
            h=P.true_holes(L,p['part'],np.asarray(p['rot']),np.asarray(p['xyz_mm']),2,np.array([x,y,0.]))
            q.append(dict(body=n,actual_native_stock_bore_centres=h))
        assert all(x['actual_native_stock_bore_centres'] for x in q),(k,q)
        bore[k]=q
    return bore

def run(repo,project,out):
    H,F,L,_=S.source(repo,project)
    asset=P.asset(H)
    raw=(project/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==P.BLOB
    orig=S.pose(raw,H)
    axes=[a[:3] for a in S.direct(orig,H,104.,90.)]
    model=design(F)
    result=dict(status='HOLD_R_ONLY_UNPOWERED_NO_CUBE_CLAMP',immutable_donor=S.COMMIT,one_native_hole_map=hard_join_map(model,F,L),
         reused_base_anchor_1='X96 W-32 all three old Y layers with original 3707 replaced, collars and cross blocks retained',
         reused_base_anchor_2='X104 W-32 all three old Y layers remained open and are now occupied by second post',
         removed_or_relocated_native_ids=sorted(REPLACED_ONLY),no_modified_or_custom_parts=True,
         new_stock_materials=asset,R_pose_rows=[],parts=model)
    for drop in (48.8,24.4,0.):
        state=scan(H,F,L,axes,model,drop)
        result['R_pose_rows'].append(dict(tray_mm=drop,result=state))
        t=out.with_suffix('.tmp');t.write_text(json.dumps(result,indent=2)+'\n');t.replace(out)
        print(drop,{k:v.get('no_pair_if_none',[q['parts'] for q in v.get('strict_nonmating',[])]) for k,v in state.items()},flush=True)
    H.mpd(model,out.with_suffix('.mpd'))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    p.add_argument('--out',type=Path,default=D/'twin-8184-dual-real-base-axes-r4.json')
    z=p.parse_args();run(z.baseline,z.stock_sources,z.out)
