"""Isolation witness: 3749 indexed upper link and handled 32054 on OEM S1.

No axes, clips or joints are silently uninstalled. The attempted upper
link has the tested two 32523 / 3749 / thin 11478 parts and the physically
published mounting and port geometry. The original 32316 transverse
moving yoke is substituted only in this attempted design, not globally.
All four foot/neighbor/platform meshes come from published architecture.
An interference on assembly blocks the sequence; off-path probes show
whether "removing the lock" can fix the collision (it cannot fix a shared bore).
"""
from pathlib import Path
import argparse,json, hashlib,subprocess
from collections import Counter
import numpy as np
from bare_s1_full import BASE,REF,MODEL,upcoming_c,load_scene,low_tray,worldmap,native_x_motion,classify,save_atomic
from r3_pin_local import part,strict,vendor,YOKE,WEB,section,radial

H=Path(__file__).resolve().parent
EPS=1e-7
def p32054(C,sg,q=0.):
    r=np.array([[0.,0.,sg],[0.,1.,0.],[-sg,0.,0.]])
    return part(C,'32054',(24.,-24.,sg*(24.+q)),r)

def local(C,views,arm):
    o,T=worldmap(C,arm)
    rows=[]
    for id,n,t in views:
        rows.append((id,n,(t-o)@T))
    return rows

def statics(C,full,platform,arm,s,phi):
    # Triple transform: registered native source → exact fixture motion as on
    # published s16 CAD → local U/V/W for comparable signed hole section.
    original=f'{arm}-moving-round-through-hole-crossbar'
    k=f'{arm}-LOAD-DUAL-MANUAL-DOCK-PIN-'
    out=[]
    for id,n,t in full+platform:
        if id==original or id.startswith(k):continue
        style=classify(id,arm)
        P=t if style=='fixed' else native_x_motion(C,arm,(s,phi),t,style)
        out.append((id,n,P))
    return local(C,out,arm)

def upper(C,arm,s,offV=0.):
    a=16.+s
    nodes=[(f'{arm}-trial-11478-keyed-yoke','11478.dat',part(C,'11478',(a-2.,offV,0.),YOKE))]
    for sg in (-1,1):
       w=sg*16.
       nodes.append((f'{arm}-trial-upper-32523-{sg:+}', '32523.dat',part(C,'32523',(a-8.,offV,w),WEB)))
       nodes.append((f'{arm}-trial-3749-{sg:+}', '3749.dat',part(C,'3749',(a-4.,offV,w))))
    return nodes

def cross(a,b):
    i,n,x=a;j,k,y=b
    z=strict(x,y)
    return dict(parts=[i,j],ldraw=[n,k],**z) if z else None

def nearby(upper,v):
    l=np.array([t.min((0,1)) for _,_,t in v])
    h=np.array([t.max((0,1)) for _,_,t in v])
    r=[]
    for q in upper:
       z=q[2]
       m= z.min((0,1));n=z.max((0,1))
       ids=np.flatnonzero(np.all(np.minimum(h,n)-np.maximum(l,m)>EPS,axis=1))
       for j in ids:
           a=cross(q,v[j])
           if a:r.append(a)
    return r

def range_axis(mesh,k):
    return (float(mesh[...,k].min()),float(mesh[...,k].max()))
def overlap(a,b):
    return max(0., min(a[1],b[1])-max(a[0],b[0]))
def loc_by_name(row,i):
    return next(t for r,k,t in row if r==i)

def loop_inradius(shape,x,v,w):
    a=section(shape,x,v,w)
    deg=Counter(map(tuple,a.reshape(-1,2).round(7)))
    assert a.size and set(deg.values())=={2},'not closed profile'
    P=a[:,0];e=a[:,1]-P
    r=-np.sum(P*e,axis=1)/np.sum(e*e,axis=1)
    return float(np.min(np.linalg.norm(P+e*np.clip(r,0.,1.)[:,None],axis=1)))

def prove_guide_denial(station,arm):
    arm,s,rows,trying=station
    ans=[]
    for sg in (-1,1):
        label=f'{arm}-trial-3749-{sg:+}'
        js=f'{arm}-fixed-linear-guide-8L-{16.*sg:g}.0'
        chosen=next(q for q in rows if q[0].startswith(f'{arm}-fixed-linear-guide-8L-') and np.sign(q[2][...,2].mean())==sg)
        trial=next(q for q in trying if q[0]==label)
        u=range_axis(trial[2],0);v=range_axis(chosen[2],0)
        # Guaranteed coax because world signs and exact XYZ originate from the
        # CAD axes. Matching outer AABB alone is not collision evidence.
        qmin,qmax=range_axis(chosen[2],2)
        assert abs((qmin+qmax)/2-16.*sg)<1e-8
        hit=cross(trial,chosen)
        # The cross shaft is sufficiently narrow to be fully inside the
        # circular pin lumen at some local U sections. Elsewhere both
        # parts have true closed solid sections. Require a surface witness
        # or the independent profile perimeter evidence below.
        extent=[]
        for x in [u[0]+1.2,u[0]+3.7,u[0]+5.4,u[0]+9.2,u[0]+13.6]:
            S=section(trial[2],x,0.,16.*sg)
            G=section(chosen[2],x,0.,16.*sg)
            a=np.radians(np.arange(.5,360,.5))
            Sinner,Souter=radial(S,a); Gi,Go=radial(G,a)
            # The 3708 original solid axle has no concentric hole in a
            # non-end keyed section. With centered part, material is
            # [0,G_outer]; 3749 circular pin is [S_inner,S_outer] where
            # lumen is present, otherwise its known closed axle material
            # is [0,S_outer] at forward full axle sections.
            interior_cross=bool(x>u[0]+8.9)
            if interior_cross:
               # For 3749 strictly use closed native-section center only
               # when away from the final formed tip.
               Sinner=np.zeros_like(Sinner)
            m=np.where(np.isfinite(Sinner),np.minimum(Souter,Go)-Sinner,0.)
            jj=int(np.argmax(m))
            extent.append(dict(u_probe_mm=x,clock_about_U_deg=float(np.degrees(a[jj])),
                shared_solid_radial_mm=float(max(0.,m[jj])),profile_cross_axle_closed=interior_cross))
        # Exact closed key section U=a−4+1.2 moves from 13.2 to 29.2.
        # The original 3708 uses a straight scaled axle extrusion.
        d=13.2+s
        rp=loop_inradius(trial[2],d,0.,16*sg)
        rg=loop_inradius(chosen[2],d,0.,16*sg)
        assert v[0]<13.2<29.2<v[1]
        ans.append(dict(VW_mm=[0.,16*sg],guide=chosen[0],proposed=label,guide_U=v,proposed_U=u,s=s,
            all_stroke_0_to_16_common_solid_disk_radius_mm=min(rp,rg),
            same_closed_key_cross_section_U_during_full_stroke_mm=[13.2,29.2],
            axial_interval_shared_mm=overlap(u,v),strict_triangle=hit,actual_radial_profiles=extent))
    return ans

def prove_latch(C,assembly,arm,side):
    sg=-1 if side=='N' else 1
    targets=[(f'{arm}-moving-dock-hard-seat-{side}',(12.,20.)),(f'{arm}-dock-W-round-hole-7L-rail-{side}',(20.,28.))]
    # Move actual meshed pin in ±W using the published axes. 8 mm in each
    # host is nominal shank overlap, excluding the exterior molded knob.
    x=[]
    for id,w in targets:
        z=loc_by_name(assembly,id)
        r=np.empty_like(z);r[...,0]=sg*z[...,2];r[...,1]=z[...,0];r[...,2]=z[...,1]
        a=np.radians(np.arange(.5,360,.5))
        probe=[]
        for plane in np.linspace(w[0]+2.,w[1]-2.,3):
            radius,outer=radial(section(r,float(plane),24.,-24.),a)
            assert np.all(np.isfinite(radius))
            probe.append(dict(abs_W_mm=float(plane),closest_bore_radius_mm=float(radius.min()),
                  largest_bore_radius_mm=float(radius.max())))
        x.append(dict(symbolic_target=id,actual_section=probe,nominal_support_W_mm=w,
                      part_axis_center_UV_mm=[24.,-24.]))
    frames=[]
    for q in (0.,.5,4.,8.,12.,15.5,16.,20.):
        shank=(12.+q,28.+q)
        f=[overlap(shank,u) for n,u in targets]
        t=p32054(C,sg,q)
        h=nearby([(f'{arm}-32054-hand-{side}','32054.dat',t)],assembly)
        other=[r for r in h if not any(i in [p[0] for p in targets] for i in r['parts'])]
        known=[r for r in h if r not in other]
        frames.append(dict(outward_mm=q,bore_overlap_moving_mm=f[0],bore_overlap_static_mm=f[1],
              release_by_section_only=q>=16.,mapped_native_bore_contact=known,
              unexpected_same_scene_hard_intersection=other))
    return dict(side=side,physical_entire_two_host_holes=x,withdrawal_frames=frames,approach_frames=list(reversed(frames)),
                no_loaded_withdrawal_no_hand_reach_certification=True)

def run(o,base):
    C=upcoming_c(base);full,sha=load_scene(C,base);vendor(C);platform=low_tray(C,base)
    native_guide=[s for s in C.files[C.resolve('3708.dat')] if s.startswith('1 ')]
    assert len(native_guide)==1 and native_guide[0].endswith(' axle.dat'),native_guide
    ob=dict(actual_stock_3708_plain_axle_ldraw_reference=native_guide,brand_stock_only=True,scope=__doc__,source_commit=REF,source_mpd_sha256=sha,
            release=False,power_authorized=False,permission_to_move_assembled_green=False,tests={})
    for arm in 'RLFB':
      seated=statics(C,full,platform,arm,16.,0.)
      z=dict(two_real_lock_halves={},direct_overlap=[],unsafe_off_path_no_lock=[],offset_shape_probe=None)
      for side in 'NP':z['two_real_lock_halves'][side]=prove_latch(C,seated+upper(C,arm,16.),arm,side)
      locked=seated+[(f'{arm}-trial-manual-32054-{side}','32054.dat',p32054(C,sg,0.)) for side,sg in [('N',-1),('P',1)]]
      genuine=upper(C,arm,16.)
      z['direct_overlap']=prove_guide_denial((arm,16.,seated,genuine),arm)
      z['nominal_installed_lock_along_with_upper_trial_first_hard']=nearby(genuine,locked)[:10]
      for s,phi in [(16.,0.),(8.,0.),(0.,0.),(0.,-90.),(0.,90.)]:
         pp=upper(C,arm,s);rr=statics(C,full,platform,arm,s,phi)
         cand=prove_guide_denial((arm,s,rr,pp),arm)
         z['unsafe_off_path_no_lock'].append(dict(s=s,phi=phi,guide_blocks=cand,first_intersections=nearby(pp,rr)[:6],
                                    no_authorized_slide=True))
      rr=statics(C,full,platform,arm,16.,0.)
      shift=upper(C,arm,16.,8.)
      z['offset_shape_probe']=dict(delta_V_mm=8.,first_intersections=nearby(shift,rr)[:6],
           excluded_as_solution='Only a dimension probe. The proposed V+8 isolated link has no demonstrated hard capture to the original slider; do not make it a driven joint.')
      ob['tests'][arm]=z;save_atomic(o,ob)
      print(arm,'guide coincident spans',[r['axial_interval_shared_mm'] for r in z['direct_overlap']],
            'guide actual triangle',[bool(r['strict_triangle']) for r in z['direct_overlap']],
            'after release',[any(q['strict_triangle'] for q in x['guide_blocks']) for x in z['unsafe_off_path_no_lock']],flush=True)
    return ob

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('-o','--output',type=Path,default=H/'s1-3749-32054-isolation.json');a=p.parse_args();run(a.output,a.base)

