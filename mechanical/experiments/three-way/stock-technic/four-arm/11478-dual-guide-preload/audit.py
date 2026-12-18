#!/usr/bin/env python3
"""Original-part V guided pressure subassembly; no whole-rotor axial carrier or machine release."""
import argparse,hashlib,io,itertools,json,subprocess,zipfile
from pathlib import Path
import numpy as np
import geometry as G
import flat as F

X,Y,Z=np.eye(3)
T0='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
ST='mechanical/experiments/three-way/stock-technic/four-arm/'
ZIPF=(ST+'preload/ldraw/74741-f1.zip',ST+'preload/ldraw/74741-f2.zip',ST+'axial/ldraw/55013.zip')
def sha(b):return hashlib.sha256(b).hexdigest()

def load(base,stock):
    m=G.load(base); hashes={}
    for p in ZIPF:
        raw=subprocess.check_output(['git','-C',str(stock),'show',f'{T0}:{p}']);hashes[p]=sha(raw)
        with zipfile.ZipFile(io.BytesIO(raw))as ar:
            for n in ar.namelist():
                if n.endswith('.dat'):m.files.setdefault(n.split('/',1)[1],ar.read(n).decode('utf-8-sig').splitlines())
    return m,hashes

def spring_limits(m):
    v={}
    for a in ('74741-f1.dat','74741-f2.dat'):
        rows=[l.split()for l in m.files[a]if l.startswith('1 ')]
        cy=next(float(l[3])-40 for l in rows if l[-1]=='2909.dat')
        py=next(float(l[3])for l in rows if l[-1]=='2910.dat')
        v[a]=(py-cy)*.4
    assert list(v.values())==[64.,48.]
    return v

def parts(m,q=0.,axial=0.,shuttle_only=0.,rear=108.,window=True):
    P=F.build(m,q,axial)
    for k in tuple(P):
        P[k]['group']='sliding'
        if not k.endswith(':root'):
            shift=shuttle_only-(8. if window and k.endswith(':back-liner') else 0.)
            P[k]['origin']+=shift*X
            P[k]['tri']+=shift*X
        else:
            del P[k]
    for s in (-1,1):
        T=np.column_stack([-s*Z,s*Y,X])
        shaft=np.column_stack([s*Y,-s*X,Z])
        jacket=np.column_stack([s*Y,X,-s*Z]) if window else np.column_stack([-s*Y,X,s*Z])
        # Split guide shaft plain end goes toward the contact; the genuine head remains aft.
        spring=np.column_stack([s*Z,-s*Y,X])
        eye=np.column_stack([s*Y,s*Z,X])
        def mk(id,n,xyz,t,tag):
            assert np.linalg.det(t)==1.,(id,t)
            xyz=np.asarray(xyz,float)+(axial+(shuttle_only if tag=='sliding' else 0.))*X
            P[f'{s:+d}:{id}']=dict(name=n+'.dat',tri=m.mesh(n+'.dat')*.4@t.T+xyz,
                      rotation=t,origin=xyz,group=tag)
        mk('root','40490',(72.,s*(40.+q),0.),T,'sliding')
        for u in (56.,88.):
            mk(f'guide-V-55013-U{u:g}','55013',(u,s*64.,0.),jacket,'stator')
        if window:
            for v in (68.,84.):
                for x in (52.,92.):
                    mk(f'fixed-guide-beam-V{v:g}-U{x:g}','43857',(x,s*v,0.),T,'stator')
            for x in (56.,88.):
                mk(f'fixed-guide-beam-V{rear-8.:g}-U{x:g}','32523',(x,s*(rear-8.),0.),T,'stator')
            for x in (48.,96.):
                mk(f'fixed-wall-V-short-tie-U{x:g}','3706',(x,s*(rear-24.),0.),shaft,'stator')
                for v in (76.,(84.+rear-8.)/2.):
                    mk(f'fixed-wall-tie-spacing-U{x:g}-V{v:g}','3713',(x,s*v,0.),T@np.array([[1,0,0],[0,0,1],[0,-1,0.]]),'stator')
                for v in (62.,rear-2.):
                    mk(f'fixed-wall-tie-collar-U{x:g}-V{v:g}','32123a',(x,s*v,0.),T@np.array([[1,0,0],[0,0,1],[0,-1,0.]]),'stator')
        else:
            for v in (68.,84.,rear-8.):
                mk(f'fixed-guide-beam-V{v:g}','40490',(72.,s*v,0.),T,'stator')
        for u in (64.,80.):
            for e, v, tag in [('moving',48.+q,'sliding'),('fixed',rear,'stator')]:
                mk(f'{e}-6536-U{u:g}','6536',(u,s*v,0.),eye,tag)
                mk(f'{e}-3705-V-pin-U{u:g}','3705',(u,s*(v-4.),0.),shaft,tag)
                for j,b in enumerate((v-14.,v+6.)):
                    mk(f'{e}-32123a-V-collar-U{u:g}-{j}','32123a',(u,s*b,0.),T@np.array([[1,0,0],[0,0,1],[0,-1,0.]]),tag)
        mk('spring-cylinder','2909',(72.,s*(rear-16.),s*8.),spring,'stator')
        mk('spring-piston','2910',(72.,s*(48.+q),s*8.),spring,'sliding')
        for e,v,tag in [('moving',48.+q,'sliding'),('fixed',rear,'stator')]:
            mk(f'{e}-spring-U-axle','3705',(72.,s*v,s*8.),np.eye(3),tag)
            for j,u in enumerate((58.,86.)):
                mk(f'{e}-spring-U-axle-collar-{j}','32123a',(u,s*v,s*8.),T,tag)
    return P

def strict(A,B):
    # Keep original indices while dropping triangles whose AABB misses even the whole other body.
    f=lambda P,Q:np.flatnonzero(np.all((P.min(1)<=Q.max((0,1))+G.EPS)&(P.max(1)>=Q.min((0,1))-G.EPS),axis=1))
    i,j=f(A,B),f(B,A)
    if not len(i)or not len(j):return None
    w=G.strict(A[i],B[j])
    if w:
        w['new_triangle']=int(i[w['new_triangle']])
        w['old_triangle']=int(j[w['old_triangle']])
    return w
def cut(P,t,side='+1:'):
    return P[side+t]['tri']
def pairs(P,filterall=False):
    # Same-side subassemblies and all plain assembly interfaces not using a nominal fitted seat.
    def fit(a,b):
        if a==b:return True
        if (a=='spring-cylinder' and b=='spring-piston')or(b=='spring-cylinder' and a=='spring-piston'):return True
        if a.startswith('guide-V-55013') and (b=='root' or b.startswith('fixed-guide-beam')):return True
        if b.startswith('guide-V-55013') and (a=='root' or a.startswith('fixed-guide-beam')):return True
        if a.startswith('pin') and b in ('root','contact','back-liner'):return True
        if b.startswith('pin') and a in ('root','contact','back-liner'):return True
        for f,g in ((a,b),(b,a)):
            if f.startswith('fixed-wall-V-short-tie')and (g.startswith('fixed-guide-beam')or g.startswith('fixed-wall-tie-')):return True
        for prefix in ('moving-','fixed-'):
            if a.startswith(prefix) or b.startswith(prefix):
                if a.startswith(prefix) and b.startswith(prefix): 
                    if ('pin' in a or 'collar' in a or 'axle' in a or 'pin' in b or 'collar' in b or 'axle' in b):return True
                for f,g in ((a,b),(b,a)):
                    if f.startswith(prefix+'3705-V-pin-') and (g=='root' or g.startswith('fixed-guide-beam')):return True
                    if f.startswith(prefix+'spring-U-axle') and g.startswith('spring-'):return True
        return False
    R={}
    for (a,p),(b,q) in itertools.combinations(P.items(),2):
        if a[:2]!=b[:2] or a[:2]!='+1' or fit(a[3:],b[3:]):continue
        if not filterall and p['group']==q['group']:continue
        w=strict(p['tri'],q['tri'])
        if w:R[f'{a}|{b}']=w
    return R

def guides(P):
    q={}
    for u in (56.,88.):
        key=f'guide-V-55013-U{u:g}'
        T=cut(P,key)
        base=cut(P,'root')
        row={}
        for a in (-.4,-.1,0.,.1,.4):
            w=strict(T,base+a*Z)
            row[str(a)]=w
        q[str(u)]=dict(guide_true_world_bounds_mm=F.tri_range(T),moving_beam_V_range_mm=F.tri_range(base),
                      static_transverse_contact_by_imposed_signed_dW_not_elastic_force=row)
    return q

def guide_reaction_and_feed(P):
    out={}
    for u,x0 in [(56,52),(88,92)]:
        g=f'guide-V-55013-U{u}';S=cut(P,g)
        walls=[cut(P,f'fixed-guide-beam-V{v}-U{x0}')for v in (68,84)]
        wall_names=[f'stator_V{v}'for v in (68,84)]
        order={}
        # Launch shaft from rear (+V), straight axis only, before or after last rear locating beam.
        # Interiors tracked per mesh at each test, no interpolation proof. Transfer/retention not assumed.
        for has_rear in (False,True):
            checks={'jaw_V40':cut(P,'root'),'back-liner':cut(P,'back-liner'),
                    **dict(zip(wall_names,walls))}
            if has_rear:checks['rear_V100']=cut(P,f'fixed-guide-beam-V100-U{u}')
            hits=[]
            for shift in reversed(np.arange(0.,36.01,.5)):
                for name,T in checks.items():
                    w=strict(S+float(shift)*Y,T)
                    if w:hits.append([float(shift),name,w])
            order[str(has_rear)]=dict(path_fixed_pose_axis='+V outside towards -V',max_spacing_mm=.5,total_feed_mm=36.,
               strict_poses_first_surface_witness=hits[0]if hits else None,
               strict_poses_count=len(hits),
               does_not_resolve_complete_shelf_insertion=True)
        rear=cut(P,f'fixed-guide-beam-V100-U{u}')
        brake={str(q):strict(S+q*Y,rear)for q in (0.,.25,.5,.8,1.,1.2,1.6,2.)}
        lever={}
        for d in (-.1,.0,.1):
            lever[str(d)]={k:strict(S+d*Z,T)for k,T in zip(wall_names,walls)}
        out[str(u)]=dict(guide_to_fixed_root_two_transverse_stations_signed_W=lever,
          shaft_axial_feed_to_endpoint_samples_by_rear_installed=order,
          guide_plusV_shoulder_check_against_rear_wall=brake,
          fixed_V_midstations_mm=[68,84], fixed_tie_U_wing_locations_mm=[48,96],
          hard_minusV_retention_not_shown=True)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path)
    a=p.parse_args();m,H=load(a.base,a.stock);L=spring_limits(m)
    P=parts(m); p8=parts(m,8.); p12=parts(m,12.5);pp=parts(m,8.,10.)
    out=dict(status='HOLD: test the exact native transverse guides and one 9L pressure/retreat route; not a machine or strength release',
         pin_shas=H, source_commit_pair=[G.BASE,T0],
         local_stock_geometry=True, mirrored_plus_minus_V_rotations_are_proper=True,
         assembled_inventory_only_no_user_inventory_or_motor_assumed={n:sum(x['name']==n for x in P.values())for n in {x['name']for x in P.values()}},
         frame_base_connections_and_end_retention_not_proven=True,
         term_spring_source_eye_spacing_mm=L, tested_geometry_no_coil_deformation_or_force_inferred=True,
         spring_true_eye_interval_mm_given_nominal_4mm_lattice_design={
          str(h):{str(q):dict(eye_spacing=h-48.-q,within_closed_source_eye_bounds=48.<=h-48.-q<=64.,
                       shortening_from_free=64.-(h-48.-q))for q in (-.75,0.,8.,12.,12.5)}
          for h in (108.,112.)},
         closed_same_case_independent_normal_correction_mm=[-.39874386780542537,.4265973880320111],
         all_signed_input_fixed_cube_only_static_adjacent_hard_interval_by_pose={
          k:F.box_true_bounds(x) for k,x in [('q0',P),('normal8',p8),
           ('unsupported_normal12p5',p12),('normal8_full_geometry_axial10',pp)]},
         first_unsplit_guide_geometry_rejection={'closed_initial_complete':pairs(parts(m,window=False),True),
           'open8_moving_against_stationary':pairs(parts(m,8.,window=False))},
         strict_unfitted_surface_crossings_HOLD={'closed_initial_complete':pairs(P,True),
             'open8_moving_against_stationary':pairs(p8),
             'unsupported_open12p5_moving_against_stationary':pairs(p12)},
         transverse_guides_at_nominal_closed=guides(P),
         transverse_guides_at_normal_open8=guides(p8),
         real_support_and_mounting_order_via_parts=guide_reaction_and_feed(P),
         compensation_only_not_main_open_drive_candidate_local_sample_runs={
           str(float(d)):pairs(parts(m,float(d))) for d in np.arange(-.75,1.01,.25)},
         guide_pair_moves_radial_forces_without_using_shock_shear_in_idealized_force_path_only=True)
    # A W-stiff guide cannot provide the unrelated U retreat without a second carrier.
    moved=parts(m,8.,shuttle_only=.25)
    u={}
    for s in ('+1:','-1:'):
        for x in (56,88):
             k=s+'guide-V-55013-U'+str(x)
             u[k]=strict(P[k]['tri'],moved[s+'root']['tri'])
    out['only_jaw_plus_U_point25_after_normal_open8_against_fixed_guide_not_usable_retreat']=u
    out['nominal_models_allow_full_module_outward_shift_only_as_separate_axis_not_actuator_proof']=True
    out['all_part_actual_close_transforms']={k:dict(name=x['name'],parent=x['group'],o=x['origin'].tolist(),
                      rotation=x['rotation'].tolist())for k,x in P.items()}
    assert not any(out['strict_unfitted_surface_crossings_HOLD'].values())
    assert any(out['first_unsplit_guide_geometry_rejection'].values())
    assert not any(out['compensation_only_not_main_open_drive_candidate_local_sample_runs'].values())
    for r in out['real_support_and_mounting_order_via_parts'].values():
        f=r['shaft_axial_feed_to_endpoint_samples_by_rear_installed']
        assert f['False']['strict_poses_count']==0
        assert f['True']['strict_poses_first_surface_witness'][0:2]==[7.5,'rear_V100']
        assert not any(r['guide_to_fixed_root_two_transverse_stations_signed_W']['0.0'].values())
        assert all(all(r['guide_to_fixed_root_two_transverse_stations_signed_W'][n].values())for n in ('-0.1','0.1'))
    assert all(out['only_jaw_plus_U_point25_after_normal_open8_against_fixed_guide_not_usable_retreat'].values())
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
