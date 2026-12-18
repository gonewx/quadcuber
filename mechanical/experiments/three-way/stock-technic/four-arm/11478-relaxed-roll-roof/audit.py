#!/usr/bin/env python3
"""A gapped original Technic overhead follower replaces a tight second round shaft."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np

PARENT='beba71d3c1fc3297b3d981ffd095fc6fbd0c8f83c29ab2e3094c4e1c8b9440a2'
X,Y,Z=np.eye(3)

def load(root):
    d=root/'qc-four-arm-11478-dual-guide-park-keepers'
    def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    assert sh(d/'SHA256SUMS')==PARENT
    for row in (d/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert h==sh(d/n)
    sp=importlib.util.spec_from_file_location('parent_native_park_and_second_guide',d/'audit.py')
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m

def hood(a,o,m,d,wide=False):
    G={};fit={}
    for sg in(-1,1):
        t=f'{sg:+}:';u=sg*8.
        n=t+'roof-43857'
        G[n]=a.shape(m,'43857',[u,d+28.,48.],np.column_stack([X,Z,-Y]))
        rt=t+'roof-2780'
        G[rt]=a.shape(m,'2780',[u,d+32.,44.],o.PINW);fit[rt]={n,t+'side-guide'}
        ax=t+'roof-axle'
        G[ax]=a.shape(m,'3706'if wide else '32073',[u,d+24.,34. if wide else 36.],o.PINW)
        fit[ax]={n}
        for w in ((16.,32.)if wide else(20.,36.)):
            key=t+f'roof-62462-{w}';G[key]=a.shape(m,'62462',[u,d+24.,w],o.PINW)
            fit[ax].add(key)
        c=t+'roof-external-cap'
        G[c]=a.shape(m,'32123a',[u,d+24.,54.]);fit[ax].add(c)
    return G,fit

def scoped(x,pat):return {n:v for n,v in x.items()if pat in n}

def native_roll(j,o,a,c,Q,ystart,scan,pt,side,d,foot=None,world=None,fit=None):
    z=f'{side:+}:'
    Q0={k:p for k,p in Q.items()if k.startswith(z)}
    returns={}
    for direction in(-1,1):
        for ang in scan:
            A0=c.F.rz(float(ang)*direction)
            w={n:j.rollpart(v,A0,pt)for n,v in Q0.items()}
            if foot and world is None:
                w={k:v for k,v in w.items()if k.endswith('inner-moving-eye')}
            hits=a.observe(c,w,(world or {})|(foot or {})|w,fit or {},limit=8)
            if hits:
                returns[str(direction)]={'angle_deg':round(float(ang)*direction,6),'strict_mesh_pair':hits};break
    return returns

def one(J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,R,W,G,N,fit=J.build(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:v for k,v in G.items()if 'inner-guide' not in k}
    O=S.ang_keep(a,o,c,m,d,60.)
    pk=o.moved(Q,16.4*Z)
    openp=J.guard(a,o,c,m,d,(-90.,-90.))
    closedp=J.guard(a,o,c,m,d,(10.,10.))
    bg=R|G|N|O|pk
    Roof,rf=hood(a,o,m,d)
    Bad,bf=hood(a,o,m,d,True)
    actual=bg|Roof|openp
    nohit=a.observe(c,Roof,actual|W,fit|rf,limit=20);assert not nohit
    bad=a.observe(c,Bad,bg|Bad|W|openp,fit|bf,limit=20);assert bad
    ground={}
    rr={k:p for k,p in Roof.items()if ':roof-62462-' in k}
    for sg in(-1,1):
        tag=f'{sg:+}:'
        eye=W[tag+'inner-moving-eye']
        ground[str(sg)]=dict(upper_round_mesh_bounds_V_mm=list(rr[tag+'roof-62462-20.0']['bb'][:,1]),
          measured_nominal_V_gap_mm=float(eye['bb'][0,1]-rr[tag+'roof-62462-20.0']['bb'][1,1]),
          old_outer_round_guide_unchanged=True)
    assert all(abs(v['measured_nominal_V_gap_mm']-.4)<1e-8 for v in ground.values())
    path={}
    for lift in(0.,.4,.8):
        T1=o.moved(T,-lift*Y)
        zs=[]
        for w in np.arange(0.,8.01,.2):
            p=round(float(w),5)
            C0=L.pose(o,W,p,p)
            events=a.observe(c,C0,actual|C0|T1,fit|rf,limit=6)
            if events:zs.append(dict(W=p,contacts=events))
        path[str(lift)]=zs
    assert not any(path.values())
    geom={};full={}
    for w in(0.,4.,8.):
        P0=L.pose(o,W,w,w)
        for sg in(-1,1):
            z=f'{sg:+}:';pt=np.array([sg*24,d+32.,0.])
            geom[f'{w}:{sg}']=native_roll(J,o,a,c,P0,None,np.arange(0.,4.01,.05),pt,sg,d,
                                   foot={k:v for k,v in rr.items()if k.startswith(z)})
            assert str(sg) in geom[f'{w}:{sg}'] and str(-sg) not in geom[f'{w}:{sg}']
            for lift in(0.,.4,.8):
                q=o.moved(T,-lift*Y)
                other={k:v for k,v in P0.items()if not k.startswith(z)}
                q0=native_roll(J,o,a,c,P0,None,np.arange(0.,3.01,.1),pt,sg,d,
                    world=actual|other|q,fit=fit|rf)
                full[f'{w}:{sg}:{lift}']=q0
    stress={}
    for q in(0.,4.,8.):
        V0=L.pose(o,W,q,q)
        for sg in(-1,1):
            name=f'{sg:+}:inner-moving-eye';G0={k:p for k,p in rr.items()if k.startswith(f'{sg:+}:')}
            T0={name:V0[name]}
            zz={}
            for off in(-.45,-.4,-.2,0.,.2,.4,.45):
                H0=o.moved(T0,off*Y)
                zz[str(off)]=a.observe(c,H0,G0,{},limit=5)
            assert zz['-0.45'] and not zz['-0.4']
            stress[f'{q}:{sg}']=zz
    assembly={}
    for sg in(-1,1):
        e=f'{sg:+}:roof-axle';body=Roof[e]
        for sign in(-1,1):
            out=[]
            for r in np.arange(32.,-.01,-.5):
                pose=o.moved({e:body},float(r)*sign*Z)
                vh=a.observe(c,pose,actual|W,fit|rf,limit=8)
                if vh:out.append(dict(offset_mm=float(r),contacts=vh))
            assembly[f'{sg}:{sign}']=dict(samples=65,first=out[:1],last=out[-1:],fail_count=len(out),
                                          tray_absent_other_frame_retained=True)
    P8=L.pose(o,W,8.,8.)
    lock=a.observe(c,closedp,Roof|bg|closedp|P8,fit|rf,limit=8);assert not lock
    # Check true original fore shoe and old residual pin remain and still permit the fallback
    # only at complete stop. Axial stops are not new loss-of-pressure signals.
    cfd=L.scenario(o,a,c,W,actual,T,dict(stops=(8.,8.),failed_detached_pad_only=None,both_pins_retained=True),fit|rf)
    assert cfd['first_relative_V_sample'][0]['first_V_below_normal_mm']==4.05
    return dict(short_OEM_roof_nominal_unexpected_hard= nohit,rejected_six_L_axle_host_conflicts=bad,
      original_upper_gap_and_unchanged_reference=ground,held_zero_and_positive_lift_discrete_forward_paths=path,
      one_sided_relaxed_roof_actual_first_contact=geom,all_body_both_roll_signs_first_contact=full,
      nominal_relative_vertical_offsets_at_each_side_and_station=stress,
      axle_feed_outside_and_inside_empty_assembly_halves=assembly,
      old_park_10_unchanged_no_unintended_hard=lock,old_both_8_hard_catch_with_residuals_preserved=cfd,
      roof_fixed_end_rail_bending_or_retention_not_measured=True,
      this_is_not_two_direction_dedicated_antirotation=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    x=p.parse_args();J=load(x.root);L=J.parent(x.root);B=L.load(x.root)
    _,A,P,S,o,Sh,a,s,c,m,H,R5=B.setup(x.root,x.base,x.stock)
    out={str(h):one(J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; OEM relaxed upper contact in one signed direction only',
       parent_manifest=PARENT,native_sources=H,original_39790_4_preserved=True,hardware_commands=0,
       independent_fixed_trials=out),sort_keys=True,indent=2))
if __name__=='__main__':main()
