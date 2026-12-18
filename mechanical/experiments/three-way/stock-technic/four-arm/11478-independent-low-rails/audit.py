#!/usr/bin/env python3
"""A separate original low return bearing plus explicit stationary pin relief comparison."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import numpy as np

PARENT='17fb1fe475e6b934456e849712d245ff27ed34223c9231504dcdd588161953b7'
S6632='mechanical/experiments/three-way/stock-technic/four-arm/recovery/native/p1/parts/6632.dat'
X,Y,Z=np.eye(3)

def load(root):
    d=root/'qc-four-arm-11478-relaxed-roll-roof'
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(d/'SHA256SUMS')==PARENT
    for row in (d/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert h==sha(d/n)
    sp=importlib.util.spec_from_file_location('prior_relaxed_upper_rail',d/'audit.py')
    U=importlib.util.module_from_spec(sp);sp.loader.exec_module(U);return U

def source(m,stock,ref):
    b=subprocess.check_output(['git','-C',str(stock),'show',f'{ref}:{S6632}'])
    m.files['6632.dat']=b.decode('utf-8-sig').splitlines()
    return hashlib.sha256(b).hexdigest()

def add(a,o,s,m,d,wide=False):
    G={};fit={}
    z=40. if wide else 32.
    if wide:
        tail=116.
    else:
        G['direct-floor-32523']=a.shape(m,'32523',[0.,136.,32.],s.BM)
        tail=124.
    for sg in(-1,1):
        t=f'{sg:+}:';u=sg*8
        if not wide:
            B=t+'foot-43857';G[B]=a.shape(m,'43857',[u,128.,36.])
            n=t+'side-root-2780';G[n]=a.shape(m,'2780',[u,124.,40.],s.AX);fit[n]={B,'keeper-cap-base-W40'}
            n=t+'ground-root-2780';G[n]=a.shape(m,'2780',[u,132.,32.],s.AX);fit[n]={B,'direct-floor-32523'}
        k=t+'low-rail';G[k]=a.shape(m,'32449'if wide else '6632',[u,d+46.,28. if wide else 16.])
        q=f'landpin{u},16';fit[q]={k,f'land{u}','cross16'}
        n=t+'rail-end-43093';G[n]=a.shape(m,'43093',[u,d+48.,z],s.AX)
        cap=t+'rail-end-32123a';G[cap]=a.shape(m,'32123a',[u,d+42.,z],o.SP)
        fit[n]={k,cap,t+'stack-0'}
        P=d+48.;i=0
        ends=set()
        while tail-P>1e-9:
            dif=tail-P;ll=16. if dif>=16 else (8. if dif>=8. else 4.)
            pid='62462' if ll==16. else ('3713'if ll==8. else '32123a')
            K=t+f'stack-{i}';G[K]=a.shape(m,pid,[u,P+ll/2.,z],s.AX if ll==16 else o.SP)
            ends.add(K);P+=ll;i+=1
        assert abs(P-tail)<1e-9
        idx=t+'column-key'
        if wide:
            G[idx]=a.shape(m,'3707' if d==20. else '32073',[u,108.,z],s.AX)
            fit[idx]=ends|{'keeper-cap-base-W40'}
        else:
            G[idx]=a.shape(m,'3706' if d==20. else '3705',[u,100. if d==20. else 108.,z],s.AX)
            fit[idx]=ends
    return G,fit

def shift_stationary(a,s,m,C,d,allworld,h):
    X0=dict(allworld)
    for sg in(-1,1):
        u=sg*16;t=f'{sg:+}:'
        old=t+'full-V-key';X0[old]=a.shape(m,C[old]['stock'][:-4],C[old]['xyz']+4.*Y,s.AX)
        z=f'top-pin{u},16'
        # True one-and-a-half pin: put short -V segment in original crossbeam,
        # long +V segment in its retained 15100 below. Not interchangeable pull strength.
        X0[z]=a.shape(m,'32002',[u,d+60.,16.],np.column_stack([-Y,X,Z]))
    return X0

def arr(L,U,J,a,o,c,T,W,G,Fits,d,base):
    result={}
    for travel in (0.,4.,8.):
        C0=L.pose(o,W,travel,travel)
        for sg in(-1,1):
            t=f'{sg:+}:'
            for dd in (0.,.05,.1,.25,.5,1.):
                tr=c.F.rz(-sg*np.deg2rad(dd))
                pt=np.array([sg*24,d+32.,0.])
                p={k:J.rollpart(v,tr,pt)for k,v in C0.items()if k.startswith(t)}
                obs=a.observe(c,p,base|p|o.moved(T,-.4*Y),Fits,limit=24)
                if obs:
                    result[f'{travel}:{sg}']=dict(first_down_angle_deg=dd,contacts=obs)
                    break
    return result

def one(U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,R,W,G,N,ft=J.build(L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:p for k,p in G.items()if 'inner-guide' not in k}
    Roof,ro=U.hood(a,o,m,d);ft|=ro
    for u in(-8,8):del R[f'backup-outer-32123a{u},16']
    rg=R|G|N|Roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q,16.4*Z)|J.guard(a,o,c,m,d,(-90.,-90.))
    M,g=add(a,o,s,m,d);Mr,gr=add(a,o,s,m,d,True)
    x=rg|M
    no=a.observe(c,M,x|W,ft|g,limit=20)
    assert not no
    bad=a.observe(c,Mr,rg|Mr|W,ft|gr,limit=24);assert bad
    cref=A.column(a,o,s,m,d)[0]
    relief=shift_stationary(a,s,m,cref,d,x,h)
    feet={}
    path={}
    for v in np.arange(0.,8.001,.2):
        u=round(float(v),5);p=L.pose(o,W,u,u)
        for tag,station in (('base',x),('relieved_stationary',relief)):
            q=a.observe(c,p,station|p|o.moved(T,-.4*Y),ft|g,limit=10)
            if q:path[f'{tag}:{u}']=q
        if u in(0.,4.,8.):
            for sg in(-1,1):
                n=f'{sg:+}:'
                feet[str(u)+':'+str(sg)]=dict(
                    actual_lower_6632_contact=A.patch(M[n+'low-rail'],p[n+'carrier-U-43857'],d+44.),
                    true_lower_tip_of_unmodified_moving_2780_V_mm=p[n+'front-V-2780']['bb'][1,1],
                    minimum_U_separation_motion_pin_to_new_rail_mm=
                    (p[n+'front-V-2780']['bb'][0,0]-M[n+'low-rail']['bb'][1,0] if sg>0
                     else M[n+'low-rail']['bb'][0,0]-p[n+'front-V-2780']['bb'][1,0]))
    assert not path
    chain={}
    for sg in(-1,1):
        t=f'{sg:+}:'
        chain[t]=dict(thin_rail_to_roof_of_its_independent_OEM_column=A.patch(M[t+'low-rail'],M[t+'stack-0'],d+48.),
           column_to_real_ground_return_pad=A.patch(M[t+('stack-3'if d==20. else 'stack-3')],M[t+'foot-43857'],124.),
           bridge_to_real_ground_seat=A.patch(M[t+'foot-43857'],M['direct-floor-32523'],132.),
           bottom_floor_mesh_V=float(M['direct-floor-32523']['bb'][1,1]))
    assert all(p['bottom_floor_mesh_V']==140. for p in chain.values())
    orig=arr(L,U,J,a,o,c,T,W,G,ft|g,d,x)
    less=arr(L,U,J,a,o,c,T,W,G,ft|g,d,relief)
    ft2={k:p for k,p in relief.items()if k.endswith(':full-V-key')or k in ('top-pin16,16','top-pin-16,16')}
    reliefstat=a.observe(c,ft2,relief|W,ft|g,limit=20)
    return dict(same_frozen_old_R5_and_native_path=True,original_moving_V2780_both_kept=True,
      independent_low_plane_geometry_and_full_same_stroke=feet,real_compression_routes=chain,
      approved_motion_or_tool_force_unknown=True,fit_static_OEM_short_lower_frame=no,without_any_motion_pressure_measured=False,
      source_wide_32449_at_station_W40_negative=bad,clear_direct_nominal_translation_relaxed_upper_and_lower=path,
      held_residual_move_with_down_sign_and_original_stationary_pins=orig,
      separate_test_relieved_stationary_pins_do_not_modify_moving_original_2780=less,
      stationary_recessed_key_assemblability_scope_strict_geometry_only=reliefstat,
      potentially_open_half_pin_retention_and_axial_shaft_mount_not_proven=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    x=p.parse_args();U=load(x.root);J=U.load(x.root);L=J.parent(x.root);B=L.load(x.root)
    _,A,P,S,o,Sh,a,s,c,m,H,R5=B.setup(x.root,x.base,x.stock)
    H[S6632]=source(m,x.stock or x.root/'five-cad-next/baseline-c5835d',c.P.T0)
    st={str(h):one(U,J,L,B,A,P,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; independent lower contact rail and separately recessed fixed fasteners are not proven physical restraints',
        frozen_parent_manifest=PARENT,original_39790_count=4,source_assets=H,hardware_commands=0,
        independent_held_cases=st),sort_keys=True,indent=2))
if __name__=='__main__':main()
