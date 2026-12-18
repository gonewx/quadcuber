#!/usr/bin/env python3
"""Nominal front load bypass over the unchanged tray/catches and one native short elastic test."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path
import numpy as np

SHA='9bf8751d8c75449c07f9bf52bc24069ea92839b6aeab5aeb8f2a6b8b0f6cd989'
ASSET='mechanical/experiments/three-way/stock-technic/four-arm/ldraw/'
X,Y,Z=np.eye(3)

def load(root):
    d=root/'qc-four-arm-11478-front-reaction'
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(d/'SHA256SUMS')==SHA
    for row in (d/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert h==sha(d/n)
    spec=importlib.util.spec_from_file_location('front_loaded_parent',d/'audit.py')
    a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);return a

def original_elastomer(m,stock,ref):
    rows=subprocess.check_output(['git','-C',str(stock),'ls-tree','-r',ref,'--name-only',ASSET]).decode().splitlines()
    files={p.removeprefix(ASSET):p for p in rows};added={}
    def add(n,force=False):
        if not force and n in m.files:return
        p=files[n]
        q=subprocess.check_output(['git','-C',str(stock),'show',f'{ref}:{p}'])
        added[p]=hashlib.sha256(q).hexdigest()
        m.files[n]=q.decode('utf-8-sig').splitlines()
        for row in m.files[n]:
            s=row.split()
            if s and s[0]=='1':
                f=s[-1].replace('\\','/').lower()
                if f in files:add(f)
    add('45590.dat',True)
    return added

def clip(T,lo,hi):
    result=[]
    def part(poly,cut,sign):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            sa,sb=(a[2]-cut)*sign,(b[2]-cut)*sign
            if sa>=0.:out.append(a)
            if sa*sb<0.:out.append(a+sa/(sa-sb)*(b-a))
        return out
    for t in T:
        if t[:,2].max()<lo or t[:,2].min()>hi:continue
        p=part(part(list(t),lo,1.),hi,-1.)
        for i in range(1,len(p)-1):result.append([p[0],p[i],p[i+1]])
    assert result
    return np.array(result)

def ray(a0,b,world):
    v=b-a0;length=np.linalg.norm(v);v=v/length
    def tris(t):
        p=t[:,0];e=t[:,1]-p;f=t[:,2]-p
        w=np.cross(v,f);d=np.einsum('ij,ij->i',e,w);ok=np.abs(d)>1e-9
        t,d,p,e,f,w=t[ok],d[ok],p[ok],e[ok],f[ok],w[ok];q=a0-p
        u=np.einsum('ij,ij->i',q,w)/d
        vv=np.cross(q,e);r=np.einsum('j,ij->i',v,vv)/d
        s=np.einsum('ij,ij->i',f,vv)/d
        ids=np.flatnonzero((u>=-1e-7)&(r>=-1e-7)&(u+r<=1.+1e-7)&(s>1e-5)&(s<length-1e-5))
        return float(s[ids].min()) if len(ids)else None
    out=[]
    lo=np.minimum(a0,b);hi=np.maximum(a0,b)
    for k,x in world.items():
        if np.any(x['bb'][0]>hi+1e-8)or np.any(x['bb'][1]<lo-1e-8):continue
        q=tris(x['tri'])
        if q is not None:out.append(dict(instance=k,part=x['stock'],mm_from_eye=q,point_mm=(a0+q*v).tolist()))
    return sorted(out,key=lambda p:p['mm_from_eye'])

def front_stock(o,a,c,m,d,F,K,T):
    R={}
    for w in (8.,12.,16.):
        # R-only local hypothesis, shown before any perverse hard edit. No anchor pretend.
        B={}
        for q in (0.,.4,1.2,1.6):
            A0={'rubber':a.shape(m,'45590',[16,d+40.,w+8.],np.column_stack([Y,-X,Z])),
                'rigid-42610-rim':a.shape(m,'42610',[16,d+40+q,w]),
                'undisplaced-low-axle':a.shape(m,'3706',[16,d+48.,w+12.],o.PINW),
                'high-axle':a.shape(m,'3705',[16,d+40+q,w+4.],o.PINW)}
            n={'undisplaced-low-axle':{'rubber'},'high-axle':{'rubber','rigid-42610-rim'}}
            # The undeformed rubber is included as context; upper rigid parts are constrained in V only
            # for a falsification, not internally deformed or assumed to remain attached.
            ks=a.observe(c,A0,F|K|A0,n,limit=12)
            aimed=a.observe(c,{'rigid-42610-rim':A0['rigid-42610-rim']},T,{},limit=12)
            B[str(q)]=dict(native_nonmating_without_tray=ks,with_original_tray_separate=aimed,
                           rim_to_candidate_tray_outer_W_separation_mm=float(A0['rigid-42610-rim']['bb'][0,2]-T['d8']['bb'][1,2]))
        R[str(w)]=B
    assert R['8.0']['0.0']['native_nonmating_without_tray'] and R['12.0']['0.0']['native_nonmating_without_tray']
    assert R['16.0']['0.0']['rim_to_candidate_tray_outer_W_separation_mm']>.39
    assert any(z['b']=='undisplaced-low-axle' for z in R['16.0']['0.4']['native_nonmating_without_tray'])
    return R

def cases(A,P,S,o,Sh,a,s,c,m,R5,h,d):
    F,K,Q,T,f=P.scene(o,Sh,a,s,c,m,R5,h,d)
    O,r=S.mounts(a,o,s,d);J=S.shoes(a,d,{-1:0.,1:0.})
    E,g=A.front(a,s,m,d,'long');B,b=A.column(a,o,s,m,d)
    R=F|O|J|E|B
    x={}
    for side in(-1,1):
        u=8*side;z=f'{side:+}:'
        x[z]={}
        x[z]['front-new']=A.patch(E[z+'short-front-pad'],T['d8'],d+36.)
        x[z]['rear-shoe']=A.patch(J[z+'shoe'],T['d-8'],d+36.)
        for nm,lo,hi in (('old-backup-fore-inner',5.5,6.5),('old-backup-fore-outer',9.5,10.5)):
            p=F[f'land{u}']
            x[z][nm]=A.patch(dict(p,tri=clip(p['tri'],lo,hi)),T[f'b{u}'],d+44.)
    w=lambda line,key:x[line][key]['pressure_centroid_U_W_mm'][1]
    wR=(w('-1:','rear-shoe')+w('+1:','rear-shoe'))/2.
    wF=(w('-1:','front-new')+w('+1:','front-new'))/2.
    inner=(w('-1:','old-backup-fore-inner')+w('+1:','old-backup-fore-inner'))/2.
    outer=(w('-1:','old-backup-fore-outer')+w('+1:','old-backup-fore-outer'))/2.
    assert inner<wF<outer
    ff=-wR/(wF-wR); rr=1.-ff
    mx=(wF-inner)/(outer-inner)
    make=lambda name,end,share:dict(line=name,contact=end,fraction_of_normalized_weight=share,
        U_W=x[name][end]['pressure_centroid_U_W_mm'])
    v1=[make(z,n,p)for z in ('-1:','+1:') for n,p in(('front-new',ff/2),('rear-shoe',rr/2))]
    v2=[make(z,n,p)for z in ('-1:','+1:') for n,p in(('front-new',0.),('rear-shoe',rr/2),
                ('old-backup-fore-inner',ff*(1.-mx)/2),('old-backup-fore-outer',ff*mx/2))]
    def total(v):
        F=np.array([k['fraction_of_normalized_weight']for k in v]);m=F@np.array([k['U_W']for k in v])
        assert abs(1.-F.sum())<1e-7 and np.linalg.norm(m)<1e-6
        return dict(total_normal_weight=float(F.sum()),total_reaction_moment_about_U=float(m[1]),
                total_reaction_moment_about_W=float(-m[0]),all_subject_support_routes=v)
    u0=total(v1);u1=total(v2)
    # Force and compression are different datums. Positive lift is away from the old catches.
    trial={}
    fixed_front={k:p for k,p in E.items()if k.endswith(':short-front-pad')}
    for lift in (0.,.02,.05,.10,.20,.40,1.20,3.60,3.70):
        Qs=o.moved(T,-lift*Y)
        faces={k:A.patch(p,Qs['d8'],d+36.)['area_mm2']for k,p in fixed_front.items()}
        w0=36.+d
        trial[str(lift)]=dict(lift_up_from_nominal_mm=lift,
          nominal_gap_between_both_rigid_front_pads_and_tray_mm=float(w0-Qs['d8']['bb'][1,1]),
          front_tray_planar_patches_mm2=faces,
          rear_spring_geometric_remaining_shortening_mm=max(0.,3.6-lift),not_force_units=True)
    assert all(v==0. for v in trial['0.4']['front_tray_planar_patches_mm2'].values())
    # One genuinely small sightline test: centre of the 0.4 air slit viewed from +W
    # world side at each existing foot. This says nothing about pixel resolution or available cameras.
    clearance={}
    W=R|K|Q|o.moved(T,-.4*Y)
    for z in(-1,1):
        a0=np.array([16*z,d+36.-.2,150.])
        zz=np.array([16*z,d+36.-.2,11.25])
        close=np.array([16*z,d+36.-.2,24.])
        clearance[str(z)]=dict(target_mid_gap_mm=zz.tolist(),full_side_first_block=ray(a0,zz,W)[:1],
                              local_side_from_W24_first_block=ray(close,zz,W)[:1])
    U=R.copy()
    for k in ('+1:short-front-pad','+1:front-cantilever','+1:front-V-2780','top-pin16,16'):U.pop(k)
    U['top-pin16,16']=F['top-pin16,16']
    thin=front_stock(o,a,c,m,d,U,K,T)
    return dict(station_grounded_native_patches=x,
         centered_weight_case_A_new_fore_both_positive_old_catches_unloaded=u0,
         centered_weight_case_B_same_tray_pose_and_rear_shortening_new_fore_both_zero_old_catches_supply_reaction=u1,
         two_hypothetical_feasible_normal_force_splits_only_not_measured_or_guaranteed_by_material_stiffness=True,
         old_catch_inner_outer_fore_side_contributing_total_fraction_to_old_outer=mx,
         fixed_foot_reverse_unloading_and_rear_independent_ledger=trial,
         one_side_sightline_example_approx_mechanical_read_access_only=clearance,
         single_native_short_45590_and_disc_mockup_not_anchored_and_rejected=thin)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path)
    ar=p.parse_args();A=load(ar.root)
    P,S,o,Sh,a,s,c,m,H,R5=A.setup(ar.root,ar.base,ar.stock)
    HA=original_elastomer(m,ar.stock or ar.root/'five-cad-next/baseline-c5835d',c.P.T0)
    candidate=cases(A,P,S,o,Sh,a,s,c,m,R5,0.,20.)
    other=cases(A,P,S,o,Sh,a,s,c,m,R5,13.25,32.)
    out=dict(status='Same seated geometry admits the full positive and zero-front-load alternatives; HOLD',
       source_parent=SHA,native_elastomer_assets=HA,existing_assets=H,hardware_commands=0,
       no_numeric_spring_loaded_force_or_actual_sensor=True,new_42610_geometry_reused_from_old_source_unchanged=True,
       separately_held_stations={'0.0':candidate,'13.25':other})
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
