"""Which exact stationary pieces prevent a simple W16 to W24 rail move?

Only translates the existing original 3708 guides as a diagnostic; no
claim of a new carrier or a newly connected 3749/32054 architecture.
"""
from pathlib import Path
import argparse
import numpy as np
from s1_3749_32054_isolation import cross,range_axis,overlap
from s1_3749_32054_isolation import H,BASE,REF,upcoming_c,load_scene,low_tray,statics,local,nearby,radial,section,save_atomic

def run(o,base):
    C=upcoming_c(base);full,sha=load_scene(C,base);platform=low_tray(C,base)
    E=dict(scope=__doc__,commit=REF,mpd_sha256=sha,no_motion_certificate=True,results={})
    for arm in 'RLFB':
        rows=statics(C,full,platform,arm,16.,0.)
        original_yoke=next(q for q in local(C,full,arm) if q[0]==f'{arm}-moving-round-through-hole-crossbar')
        names={}
        for w in (-16.,-8.,0.,8.,16.):
            def fits(row):
                id,n,q=row
                if not id.startswith(arm+'-'):return False
                if not any(s in id for s in ('fixed-linear-guide','preload-rib-2780-through','moving-8L-stop-spindle')):return False
                m,h=q.min((0,1)),q.max((0,1))
                return m[0]<31.<h[0] and m[1]<0<h[1] and m[2]<w<h[2]
            possible=[s[0] for s in rows if fits(s)]
            ang=np.radians(np.arange(.5,360,.5))
            tr=section(original_yoke[2],31.,0.,w)
            inside,outside=radial(tr,ang)
            assert np.all(np.isfinite(inside))
            names[f'{w:g}']=dict(occupant_candidates=possible,actual_32316_round_section_min_mm=float(inside.min()),axis_UVW_mm=[31.,0.,w])
        diag=[]
        for side,sign in [('N',-1),('P',1)]:
            old=next(q for q in rows if 'fixed-linear-guide-8L' in q[0] and q[0].startswith(arm+'-') and np.sign(q[2][...,2].mean())==sign)
            new=(arm+'-proposed-shifted-W24-'+side,old[1],old[2]+[0.,0.,8.*sign])
            d=[q for q in rows if q[0]!=old[0]]
            m=nearby([new],d)
            holes=[]
            for prefix,U in [('fixed-guide-0.0',0.),('fixed-guide-48.0',48.)]:
                q=next(q for q in rows if q[0].startswith(arm+'-'+prefix) and np.sign(q[2][...,2].mean())==sign)
                poly=section(q[2],U+.1,0.,24.*sign)
                inside,outside=radial(poly,ang)
                holes.append(dict(label=q[0],U=U,V=0.,W=24.*sign,true_bore_min_mm=float(inside.min()),true_bore_max_mm=float(inside.max())))

            tie=next(q for q in rows if q[0].startswith(arm+'-fixed-back-bridge-tie-lower-') and np.sign(q[2][...,2].mean())==sign)
            sh=next(q for q in rows if q[0].startswith(arm+'-fixed-back-bridge-spacing-lower-') and np.sign(q[2][...,2].mean())==sign)
            u=range_axis(new[2],0);v=range_axis(tie[2],0)
            a=np.radians(np.arange(.5,360,.5))
            rays=[]
            for ux in (-18.,-9.,4.,10.):
                A=radial(section(new[2],ux,0.,24*sign),a)[1]
                B=radial(section(tie[2],ux,0.,24*sign),a)[1]
                rays.append(dict(U_mm=ux,concentric_solid_common_radial_min_mm=float(np.minimum(A,B).min())))
            hard=[q for q in m if sh[0] not in q['parts']]
            diag.append(dict(side=side,proposed_inboard_VW_mm=[0.,24*sign],hard_witnesses=hard,new_guide_bores=holes,
                 sleeve_matches_not_new_hard=dict(original_tie_vs_sleeve=cross(tie,sh),relocated_tie_vs_same_sleeve=cross(new,sh)),
                 redundant_solid_axles=dict(ids=[new[0],tie[0]],native=[new[1],tie[1]],axial_shared_mm=overlap(u,v),
                    strict_surface_may_miss_coincident_faces=cross(new,tie) is None,profile_radial_overlap=rays)))
        E['results'][arm]=dict(original_32316_all_five_positions=names,shift_only=diag)
        print(arm,{w:q['occupant_candidates'] for w,q in names.items()},[[z['parts'] for z in q['hard_witnesses']][:6] for q in diag],flush=True)
        save_atomic(o,E)
    return E

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-3749-guide-relocation-negative.json')
    a=p.parse_args();run(a.output,a.base)

