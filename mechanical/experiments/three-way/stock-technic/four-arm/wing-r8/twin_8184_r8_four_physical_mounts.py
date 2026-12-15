"""R8 geometry extension with one continuous OEM 3706: actual OEM mounted structures on all four wings."""
from pathlib import Path
from collections import Counter
from itertools import combinations
import argparse, hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_r2_install_trace as Stack
import twin_8184_two_real_base_axes_r4 as R4
import twin_8184_two_real_base_axes_r5 as R5
import twin_8184_two_real_base_axes_r6 as R6
import twin_8184_r8_single_through_axis as R8

D=Path(__file__).resolve().parent

def installs(H,F,arm):
    raw=[q for q in R6.lower_brace(F,8.) if q['id'] not in (R8.ADD_OLD,R8.SLEEVE_A)]
    if arm in 'FB':
        raw=[p for p in raw if not (p['id'].startswith(('shifted-wall-','R-original-top-')) or p['id'] in ('R-inner-9L-moved-down-8','R-new-7L-outer-upright'))]
    if arm!='R':
        # Platform has no old coaxial mount post in the other wings. Add
        # real half collars at the two actual outer bore faces, retaining
        # the Y span of the independent posts.
        for y in (106.,134.):
            raw.append(P.native_part(f'actual-original-96-half-bush-{y:g}','32123a',[96.,y,-32.],P.BWY,72,4))
    transform=H.M.ARM_ROT[arm]@H.M.ARM_ROT['R'].T
    return [dict(q,id=arm+'::'+q['id'],xyz_mm=(transform@q['xyz_mm']).tolist(),
                 rot=(transform@np.asarray(q['rot'])).tolist(),group='new actual '+arm+' original stock support') for q in raw]

def index_original(H,F,drop):
    old=Stack.ABSENT
    ll={k.replace('R_','L_',1) for k in R4.REPLACED_ONLY if k.startswith('R_')}
    try:
       Stack.ABSENT=tuple(R4.REPLACED_ONLY|ll)
       floor=Stack.floor_rows(F,H,drop)
    finally:Stack.ABSENT=old
    return floor

def updated_mate(z,arm):
    aa,bb=z['parts']
    def strip(q):
        if q.startswith(arm+'::'): q=q[len(arm)+2:]
        elif q.startswith(arm+':'): q=q[len(arm)+1:]
        if q.startswith('L_') and arm=='L':q='R_'+q[2:]
        return q
    small=[strip(aa),strip(bb)]
    if R8.OEM_NEW in small and (set(small)-{R8.OEM_NEW}).pop() in ('paired-OEM-32056-folded-link-50', 'paired-OEM-32056-folded-link-54','actual-original-eye-half-bush-58'):
        return 'true OEM single-shaft fork contour fit verified on R and yaw location only'
    res=R4.type_pair(dict(z,parts=small))
    for p,q in ((aa,bb),(bb,aa)):
        if not p.startswith(arm+'::'):continue
        if (('R96-original-' in p or 'R104-second-' in p) and 'R5 frame' in q):
            h={'R':('B4','B51','B63'),'L':('B15','B53','B69'),'F':('B27','B55','B75'),'B':('B39','B57','B81')}[arm]
            if q.split(' ')[-1] in h:return 'actual named verified frame through-bore Y'
    return res

def model(H,T,arm,step=12):
    r=H.M.ARM_ROT[arm]@H.M.ARM_ROT['R'].T
    u=Stack.original_donor_rows(16.,T,H)
    return [dict(p,id=arm+':'+p['id'][2:],xyz_mm=(r@p['xyz_mm']).tolist(),
                 rot=(r@np.asarray(p['rot'])).tolist(),group='genuinely existing OEM twin donor '+arm,step=step+p['step']) for p in u]

def scan_pair(A,B,H,mode,arm,report):
    xb=np.array([[b[2].min((0,1)),b[2].max((0,1))] for b in B])
    N=dict(known_mates=0,unmatched=[])
    for a in A:
        l,h=a[2].min((0,1)),a[2].max((0,1))
        ids=np.flatnonzero(np.all(xb[:,0]<h,axis=1)&np.all(xb[:,1]>l,axis=1))
        for j in ids:
            b=B[j]
            if a[0]==b[0]:continue
            foo=H.TREE.mesh_cross(a[2],b[2])
            if foo is None:continue
            x=dict(parts=[a[0],b[0]],stock=[a[1],b[1]],native_point=foo[0].tolist(),triangles=[int(foo[1]),int(foo[2])])
            mk=None if mode=='both_diff' else updated_mate(x,arm)
            if mk:N['known_mates']+=1
            elif len(N['unmatched'])<12:N['unmatched'].append(x)
            if mode=='both_diff' and N['unmatched']:return N
    return N

def run(repo,project,out):
    H,F,L,_=S.source(repo,project);P.asset(H)
    raw=(project/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==P.BLOB
    base,_=R5.shortened(H,S.pose(raw,H))
    t,_=R8.adapt(base,R6.lower_brace(F,8.))
    mc={a:model(H,t,a) for a in 'RLFB'}
    feet={a:installs(H,F,a) for a in 'RLFB'}
    mh={a:[P.pack(q,H) for q in x] for a,x in mc.items()}
    mp={a:[P.pack(q,H) for q in x] for a,x in feet.items()}
    data=dict(status='HOLD_FOUR_WING_STOCK_CAD_NO_CLAMP',source_frozen_parent=S.COMMIT,
       note='Native exact geometries, distinct single 6L axle for all four. For L the wall, cross tie and both genuine uprights are properly yawed; for F/B there is no fictional tray wall or strain structure. Preserve all old body except R/L named wall/crossbrace rails and R occupied 8L axle.',
       details=[],inter_arm_donor={},pair_foot={},cross_foot_donor={},native_assembly_files=[])
    for a,b in combinations('RLFB',2):
        data['inter_arm_donor'][a+b]=scan_pair(mh[a],mh[b],H,'both_diff',a,None)
        data['pair_foot'][a+b]=scan_pair(mp[a],mp[b],H,'both_diff',a,None)
    for a in 'RLFB':
        for b in 'RLFB':
            data['cross_foot_donor'][a+b]=scan_pair(mp[a],mh[b],H,'own' if a==b else 'both_diff',a,None)
    print('inter',[(k,v['unmatched'][:1]) for k,v in data['inter_arm_donor'].items() if v['unmatched']],
          'cross',[(k,v['unmatched'][:1]) for k,v in data['cross_foot_donor'].items() if v['unmatched']],flush=True)
    for x in (0.,24.4,48.8):
        z=index_original(H,F,x)
        floor=[P.pack(q,H) for q in z]
        f={a:scan_pair(mh[a],floor,H,'both_diff',a,None) for a in 'RLFB'}
        g={a:scan_pair(mp[a],floor,H,'own',a,None) for a in 'RLFB'}
        data['details'].append(dict(tray_mm=x,old_platform_new_donor=f,old_platform_new_feet=g))
        pp=z+sum(feet.values(),[])+sum(mc.values(),[])
        assert len({x['id'] for x in pp})==len(pp)
        file=out.with_name(out.stem+f'-four-{x:g}.mpd')
        H.mpd(pp,file)
        data['native_assembly_files'].append(dict(path=file.name,original_part_instances=len(pp),sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
        t=out.with_suffix('.tmp');t.write_text(json.dumps(data,indent=2)+'\n');t.replace(out)
        print('tray',x,'original platform vs body',[(a,ff['unmatched'][:1]) for a,ff in f.items() if ff['unmatched']],
           'vs new actual feet',[(a,ff['unmatched'][:1]) for a,ff in g.items() if ff['unmatched']],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    p.add_argument('--out',type=Path,default=D/'twin-8184-r8-four-physical-mounts.json')
    d=p.parse_args();run(d.baseline,d.stock_sources,d.out)
