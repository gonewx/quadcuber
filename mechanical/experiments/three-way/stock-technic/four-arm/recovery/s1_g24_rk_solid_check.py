"""Independent solid/axis/overshoot audit of combined S1-G24-RK stock CAD.

This imports RK combined poses. No copying of the R2 zero-end claim or
RS1 / FR1 screening results into RK. The isolated overtravel test does
NOT move the other parts/stop faces and never authorizes overtravel.
"""
import argparse,itertools,hashlib,json
from pathlib import Path
import numpy as np
import s1_g24_r2 as G
import s1_g24_r2_frontsplit as F
import s1_g24_rk_model as RK
import s1_g24_r2_motion as M
from s1_g24_r2_contact import face
from s1_g24_r2_solid_axes import NativeSolid,solid_witness,axis_probes,index_frames,frame_candidates,key_type,AXLE_FILES
from s1_g24_r2_axis_occupancy import axis,minimum
from r3_pin_local import section,radial,strict
from bare_s1_full import save_atomic
H=G.H

def closepair(A,B,edge,sg,dy):
    a,i,n=A;b,j,k=B
    Z=b+[sg*dy,0.,0.]
    h=strict(a,Z)
    lo=max(float(a[...,0].min()),float(Z[...,0].min()))
    hi=min(float(a[...,0].max()),float(Z[...,0].max()))
    z=[]
    q=None
    if hi>lo+1.e-6:
        # True moving pin's circle/cross outside and housing aperture inside.
        V=-16. if edge=='front' else 0.
        W=float(np.round((Z[...,2].min()+Z[...,2].max())*.5))
        alpha=np.radians(np.arange(.5,360,.5))
        for X in np.linspace(lo+(hi-lo)*.06,hi-(hi-lo)*.06,4):
            aa=section(a,X,V,W);bb=section(Z,X,V,W)
            fi,fo=radial(aa,alpha);ti,to=radial(bb,alpha)
            z.append(dict(U_native_mm=float(X),tested_polar_rays=len(alpha),
                          minimum_sampled_radial_aperture_mm=float(np.min(fi-to)) if np.isfinite(fi).all() else None))
        q,nprobe=solid_witness(NativeSolid(i,n,a),NativeSolid(j,k,Z),dense=True) if hi-lo>=.09 else (None,0)
    else:nprobe=0
    return dict(artificial_overshoot_mm=dy,strict_triangle=h,
         material_ball_witness=q,sample_bore_polar_radial_margin=z,material_probes=nprobe,
         this_probe_does_not_relocate_the_actual_hard_stop=True)

def ends(arm):
    result=[]
    for e,s in [('rear',0.),('front',16.)]:
       b,a=RK.model(arm,s,0.,'inner-splice',False)
       q={i:(n,t) for i,n,t in b+a}
       for side,sg in [('N',-1),('P',1)]:
          if e=='rear':
             i=arm+'-G24-RS1-monolithic-32278-rear';j=arm+'-G24-3749-inner-key-'+side
             u0=4.;direc=-1.
          else:
             i=arm+'-G24-FR1-inner-keyed-U36-stop-'+side;j=arm+'-moving-dock-seat-guiding-axle-'+side
             u0=36.;direc=1.
          x=q[i];y=q[j]
          z=face(x[1],y[1],u0)
          z0=[]
          for d in [0.,.10,.80]:z0.append(closepair((x[1],i,x[0]),(y[1],j,y[0]),e,direc,d))
          result.append(dict(side=side,location=e,ids=[i,j],ldraw=[x[0],y[0]],
                            legacy_r2_two_pin_contact_is_replaced_by_native_open_bore=True,
                            end_plane_coplanar_common_material=z,isolated_axial_overshoot_probe_only=z0))
    return result

def limits(W,arm):
    A=[]
    for i,n,t,x,p,q in W:
        if n not in AXLE_FILES and n!='99008.dat':continue
        z=axis(i,t)
        if z:A.append(z)
    near=[]
    for a,b in itertools.combinations(A,2):
        if 'G24' not in a['id'] and 'G24' not in b['id']:continue
        if a['K']==b['K']:
           d=float(np.linalg.norm(np.cross(a['C']-b['C'],a['U'])))
           if d>1.e-7:continue
           rel='coaxial'
        else:rel='orthogonal'
        zz,box,vi=minimum(a,b)
        near.append(dict(relation=rel,ids=[a['id'],b['id']],
            physical_capsule_lower_mm=zz,material_AABB_lower_mm=box,common_safe_separation_bound_mm=max(zz,box),
            finite_axis_best_points=[vi[1].tolist(),vi[2].tolist()]))
    result={}
    for c in ['coaxial','orthogonal']:
        k=[u for u in near if u['relation']==c]
        result[c]=dict(pairs=len(k),tightest_bound=min(k,key=lambda x:x['common_safe_separation_bound_mm']) if k else None,
                        not_separated_by_bound=[x for x in k if x['common_safe_separation_bound_mm']<=0.])
    return result

def samples(arm):
    b,c=RK.model(arm,16.,0.,'inner-splice',False)
    G0=b+c;modes=[M.kind(i,arm) for i,n,t in G0]
    results={};native={};rows=[]
    for stage,s,phi,ls in index_frames(arm):
        W=M.pose(G0,modes,arm,s,phi,tuple(ls))
        pairs=frame_candidates(W,arm)
        # Include actual sleeve-bearing square interfaces and 99008 path as
        # well as original high-priority axes chosen by the R2 test.
        nt=set(pairs)
        A=[(q[0],q[2].min((0,1)),q[2].max((0,1))) for q in W]
        for i,(n,m,h) in enumerate(A):
            if not ('FR1-positive-99008' in n or 'FR1-side-second-hole-2780' in n):continue
            for j,(k,g,t) in enumerate(A):
                if i!=j and np.all(np.minimum(h,t)-np.maximum(m,g)>.09):nt.add(tuple(sorted([i,j])))
        # De-duplicate reverse duplicates from the two broad phase sources.
        nt=sorted(set(tuple(sorted(x)) for x in nt))
        hard=[];fits=[];uncertain=0
        for a,b in nt:
            i,n,g,x,p,w=W[a];j,m,k,y,q,z=W[b]
            key=(i,j,x-y,p-q,w-z)
            mate=RK.fit(i,j)
            if key not in results:
                def get(row):
                    id,part,T,s,phi,z=row;key=(id,s,phi,z)
                    if key not in native:native[key]=NativeSolid(id,part,T)
                    return native[key]
                X,Y=get(W[a]),get(W[b]);rel,pp=axis_probes(X,Y)
                hit,vol=solid_witness(X,Y,extra=pp)
                if hit:
                    k=np.array(hit['point_native_UVW_mm'])-[y,0.,z]
                    hit['inside_RK_right_reference_native_mm']=(G.rotate_x(q).T@k).tolist()
                results[key]=dict(ids=[i,j],ldraw=[n,m],mathematical_candidate_point=hit,probes=vol,fit=mate,
                              mesh_topology_closed=[X.watertight(),Y.watertight()],axis=rel)
            result=results[key].copy()
            hit=result['mathematical_candidate_point']
            if hit:
               Xp=np.asarray(hit['inside_RK_right_reference_native_mm'])
               result['mathematical_candidate_point']=dict(hit,point_native_UVW_mm=(G.rotate_x(q)@Xp+[y,0.,z]).tolist())
            if mate:fits.append(result)
            elif hit:hard.append(result)
            if not all(result['mesh_topology_closed']):uncertain+=1
        rows.append(dict(stage=stage,s_mm=s,phi_deg=phi,manual_latch_mm=ls,pin_pairs_before_rays=len(nt),
                         open_or_nonmanifold_pairs=uncertain,positive_stock_fit= [z for z in fits if z['mathematical_candidate_point']],
                         unrelated_positive_probe=hard,finite_axis_screen=limits(W,arm)))
        print(arm,stage,'solid pairs',len(nt),'unplanned',[q['ids'] for q in hard],flush=True)
    return rows

def run(out,base,arms):
    F.setup(base);RK.model.cache_clear()
    val=dict(scope=__doc__,no_release=True,inputs=dict(frozen_old_g24='R2 inner-splice',
             original_published_s1_cdd=G.REF,reference_native_bare_scene_sha=G.HASH,
             stock_additional_Front_99008_source=F.P.CFILE),arms={})
    for a in arms:
        r=ends(a);p=samples(a)
        val['arms'][a]=dict(rear_front_independent_physical_end_probes=r,challenged_interface_postures=p);save_atomic(out,val)
    return val

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE);p.add_argument('--arms',default='RLFB')
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-rk-solids-and-end-clearance.json')
    a=p.parse_args();run(a.output,a.base,a.arms)

