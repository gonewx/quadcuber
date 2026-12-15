"""Original flush 2780 locks versus OEM 32054 handled pins of bare S1-4F.

A separate manual-withdrawal witness, not an automated/loaded latch. All
neighbors nominal extended and fixed, both seats present at s16, tray at
48.8. The 32054 test preserves two native W-bore axes, not the old collar
at the joint: its real single molded pull bush is on the outside.
"""
import argparse,json
from pathlib import Path
import numpy as np
from bare_s1_full import load_scene,low_tray,worldmap,upcoming_c,BASE,strict

H=Path(__file__).resolve().parent

def once(C,allparts,platform,arm,side):
    sg=1 if side=='P' else -1
    o,T=worldmap(C,arm)
    end=f'{arm}-LOAD-DUAL-MANUAL-DOCK-PIN-{side}'
    lids={f'{arm}-dock-W-round-hole-7L-rail-{side}',f'{arm}-moving-dock-hard-seat-{side}'}
    p=next(r for r in allparts if r[0]==end)
    partners={q[0]:q[2] for q in allparts if q[0] in lids}
    assert len(partners)==2
    assert p[1]=='2780.dat'
    orig=(p[2]-o)@T
    assert np.allclose([orig[...,0].mean(),orig[...,1].mean()],[24.,-24.],atol=.1)
    generic=C.mesh('32054.dat')*.4
    tr=np.array([[0.,0.,sg],[0.,1.,0.],[-sg,0.,0.]])
    proposed=generic@tr.T+[24.,-24.,24.*sg]
    test=[(i,n,t) for i,n,t in allparts if i!=end and
        (i not in lids) and (i.startswith(('R5 frame ','mount ','post ','bridge pin')) or i[:2] in ('R-','L-','F-','B-') or '::' in i)]
    test+=platform
    lo=np.array([t.min((0,1)) for _,_,t in test]);hi=np.array([t.max((0,1)) for _,_,t in test])
    data={}
    for n,local in [('2780.dat',orig),('32054.dat',proposed)]:
        lay=np.sort([sg*local[...,2].min(),sg*local[...,2].max()]).tolist()
        rows=[]
        for q in np.linspace(0.,20.,41):
            t=(local+[0.,0.,sg*q])@T.T+o
            u,v=t.min((0,1)),t.max((0,1))
            jj=np.flatnonzero(np.all(np.minimum(hi,v)-np.maximum(lo,u)>1.e-7,axis=1))
            bad=[]
            named=[]
            for j in jj:
                i,k,b=test[j]
                r=strict(t,b)
                if r:bad.append(dict(target=i,part=k,witness_world_ldraw_mm=r.pop('witness_UVW_mm'),**r))
            for i,b in partners.items():
                hit=strict(t,b)
                if hit:named.append(dict(target=i,classification='exact own designed round hole, snap/elastic press fit',witness_world_ldraw_mm=hit.pop('witness_UVW_mm'),**hit))
            raw_guard=np.max(np.maximum(lo-v,u-hi),axis=1)
            near=int(np.argmin(raw_guard))
            rows.append(dict(withdrawal_mm=float(q),inboard_tip_absolute_W_mm=lay[0]+float(q),unexpected=bad,own_round_bore_mates=named,
                nearest_other_piece_when_ignoring_own_exact_holes=test[near][0],sample_AABB_lower_mm=float(raw_guard[near])))
        data[n]=dict(original_stock=True,axial_bounds_abs_W_mm=lay,upper_host_foot_unchanged=True,
            hand_exposure_past_rail_datum_abs_W28_mm=lay[1]-28.,
            aperture_swept_for_no_load_not_human_finger_reach=True,rows=rows)
        print(arm,side,n,lay,'strict frames',sum(bool(z['unexpected']) for z in rows),flush=True)
    return data

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-manual-dock-pins.json');a=p.parse_args()
    C=upcoming_c(a.base);s,sha=load_scene(C,a.base);t=low_tray(C,a.base)
    o=dict(scope=__doc__,published_source_sha256=sha,release=False,site_results={})
    for arm in 'RLFB':
       o['site_results'][arm]={side:once(C,s,t,arm,side) for side in 'NP'}
       o['axis_guard_half_step_mm']=.25
       measured=min(row['sample_AABB_lower_mm'] for site in o['site_results'].values()
                    for side in site.values() for unit in side.values() for row in unit['rows'])
       o['conservative_lower_bound_after_sample_guard_mm']=round(measured-.25,9)
       h=a.output.with_suffix('.writing');h.write_text(json.dumps(o,indent=2)+'\n');h.replace(a.output)

if __name__=='__main__':main()

