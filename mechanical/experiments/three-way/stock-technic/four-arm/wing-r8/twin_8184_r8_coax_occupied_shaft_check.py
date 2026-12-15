"""A separate volume guard: two solid native axles must not claim one space."""
from pathlib import Path
from itertools import combinations
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_two_real_base_axes_r4 as R4
import twin_8184_two_real_base_axes_r5 as R5
import twin_8184_two_real_base_axes_r6 as R6
import twin_8184_r8_single_through_axis as R8

D=Path(__file__).resolve().parent
SOLID={'50451.dat','3704.dat','3705.dat','3706.dat','3707.dat','3708.dat',
'4519.dat','60485.dat','32073.dat','32062.dat','55013.dat','24316.dat',
'15462.dat','6587.dat','3709.dat','3737.dat'}

def check(H,body):
    # Core axle axis is native X on these parts; 24316 same convention.
    cages=[]
    for p in body:
        if p['part'] not in SOLID:continue
        o=np.asarray(p['xyz_mm'])
        a=np.asarray(p['rot'])[:,0]
        f=H.N.mesh(p)
        v=f@a
        cages.append((p['id'],p['part'],o,a,float(v.min()),float(v.max()),f))
    hits=[]
    for x,y in combinations(cages,2):
        ia,na,oa,ax,l,h,axm=x
        ib,nb,ob,bx,l1,h1,bxm=y
        if abs(ax@bx)<.999999 or np.linalg.norm(np.cross(ob-oa,ax))>1.e-5:continue
        if ax@bx<0:l1,h1=-h1,-l1
        lo,hi=max(l,l1),min(h,h1)
        if hi-lo<.3:continue
        # Avoid reporting arbitrary BFC seam tangencies: actual common
        # material is checked by parity along a generic test ray.
        ofs=oa-(oa@ax)*ax
        u=np.cross(ax,[.1846,.28319,.93561]);u/=np.linalg.norm(u)
        p=ofs+ax*((hi+lo)/2.)+u*.07
        if R8.inside_solid(axm,p) and R8.inside_solid(bxm,p):
            hits.append(dict(parts=[ia,ib],native=[na,nb],axial_overlap_mm=hi-lo,
                             point_inside_both_mesh_volumes_mm=p.tolist()))
    return dict(scan_recognized_stock_axles=len(cages),actual_same_axis_common_material=hits)

def run(base,stock,output):
    H,F,L,_=S.source(base,stock);P.asset(H)
    m=(stock/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(m)}\0'.encode()+m).hexdigest()==P.BLOB
    orig,_=R5.shortened(H,S.pose(m,H))
    hold=R6.lower_brace(F,8.)
    r8,join=R8.adapt(orig,hold)
    q0=R5.read_assembly(H,F,orig,hold,48.8)
    q1=R5.read_assembly(H,F,r8,join,48.8)
    p=dict(status='CAD_SAME_AXIS_SOLID_GUARD_ONLY',R6_seed_volume_mistake=check(H,q0),R8_revised_through_shaft=check(H,q1),
           caution='Only listed native solid axle shapes and same axes. No global body inclusion certificate, friction evaluation or assembly certification. No same-volume claim from contact sign alone.')
    print('Same-volume pairs R6:',[(x['parts'],x['axial_overlap_mm']) for x in p['R6_seed_volume_mistake']['actual_same_axis_common_material']],flush=True)
    print('Same-volume pairs R8:',[(x['parts'],x['axial_overlap_mm']) for x in p['R8_revised_through_shaft']['actual_same_axis_common_material']],flush=True)
    output.write_text(json.dumps(p,indent=2)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    a.add_argument('--out',type=Path,default=D/'twin-8184-r8-coax-volume-check.json')
    aa=a.parse_args();run(aa.baseline,aa.stock_sources,aa.out)
