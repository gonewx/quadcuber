#!/usr/bin/env python3
"""Independent OEM moved ring and normal stage; true front-facing OEM roots."""
import argparse,json,itertools
from pathlib import Path
import numpy as np
import geometry as G
import preload as P
import flat as F
import gross as D
X,Y,Z=np.eye(3)
ARMS={'R':np.eye(3),'F':np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]]),
 'L':np.diag([-1.,1.,-1.]),'B':np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])}
def build(m,h=0.,q=0.,phi=0.,arm='R',short=True):
    N={i:p for i,p in enumerate(m.state_parts({'R':(0.,0.)}),1)if p.arm=='R'}
    A,B=D.build(m,h,q);Q={**A,**B}
    if short:
        for z,name in list(Q.items()):
            if 'rigid-32278-U-bridge' not in z:continue
            # Preserves true holes U40/104/112/120, and removes unused front row to U36.4.
            name['origin']=name['origin']+8.*X
            name['tri']=m.mesh('32525.dat')*.4@name['rotation'].T+name['origin']
            name['name']='32525.dat'
    for s in (-1,1):
        tag=f'{s:+d}:'
        for k in list(Q):
            if not k.startswith(tag):continue
            e=Q[k]
            if k.endswith('fixed-role-V40-beam') or (':fixed-stator-tie-' in k and k.endswith('washer-V34')):
                e['tri']-=s*8.*Y;e['origin']-=s*8.*Y
                if k.endswith('fixed-role-V40-beam'):Q[tag+'fixed-role-V32-beam']=Q.pop(k)
    def put(k,n,xyz,M,tag='root'):
        assert np.linalg.det(M)>.99999
        v=np.array(xyz,float)
        Q[k]=dict(name=n+'.dat',tri=m.mesh(n+'.dat')*.4@M.T+v,origin=v,rotation=M,group=tag)
    for i in (34,97,98,106,107,115,116,117,118,119,120):
        # Fixed lower turntable stays stationary; true original upper ring, matching guides, pin and front L rails stay in their original relative coordinates.
        p=N[i];put(f'relocated-original-R{i}',p.name[:-4],p.pos*.4+56.*X,p.rot,'nonrotating'if i==34 else 'root')
    for t in (-1,1):
        put(f'one-full-height-moving-root-beam-W{t:+d}','32525',[120.,0.,t*32.],np.column_stack([X,-Z,Y]))
        for s in (-1,1):
            tag=f'{s:+d}:'
            put(tag+f'front-root-L-to-32525-2780-W{t:+d}','2780',[120.,s*8.,t*28.],np.column_stack([Z,X,Y]))
            put(tag+f'stator-root-6536-W{t:+d}','6536',[120.,s*40.,t*40.],np.column_stack([t*Z,X,t*Y]))
            put(tag+f'stator-root-3705-pin-W{t:+d}','3705',[120.,s*40.,t*36.],np.column_stack([Z,X,Y]))
            for w in (26.,46.):
                put(tag+f'stator-root-32123a-W{t:+d}-{w:g}','32123a',[120.,s*40.,t*w],np.eye(3))
            put(tag+f'fixed-stator-tie-W{t:+d}-spacer-extra8-V40','3713',[128.,s*40.,t*48.],np.column_stack([X,-s*Z,s*Y]))
    for z in Q.values():
        T=ARMS[arm]@(G.rU(phi) if z['group']!='nonrotating' else np.eye(3))
        z['tri']=z['tri']@T.T;z['origin']=T@z['origin'];z['rotation']=T@z['rotation']
    return Q

def exc(a,b):
    a,b=(x[3:] if len(x)>3 and x[0] in '+-' and x[2]==':' else x for x in (a,b))
    for k,z in ((a,b),(b,a)):
        if k.startswith('front-root-L-to-32525')and (z.startswith('one-full-height-')or z in ['relocated-original-R'+str(i)for i in (97,98,106,107)]):return True
        if k.startswith('fixed-stator-tie-')and z.startswith('fixed-role-'):return True
        if k.startswith('stator-root-3705-pin')and(z.startswith('one-full-height-')or z.startswith('stator-root-')):return True
        if k.startswith('fixed-V-guide-')and z.startswith('stator-root-6536'):return True
        if k.startswith('fixed-stator-tie-')and z.startswith('fixed-stator-tie-'):return True
    return False

def all_pair(A,B,same=False,countmax=15):
    hits=[]; data=list(B)
    t=np.asarray([B[k]['tri'].min((0,1))for k in data]);u=np.asarray([B[k]['tri'].max((0,1))for k in data]);
    for q,(k,j) in enumerate(A.items()):
        T=j['tri'];m=T.min((0,1));M=T.max((0,1))
        ix=np.flatnonzero(np.all(np.minimum(M,u)-np.maximum(m,t)>1.e-7,axis=1))
        for i in ix:
            l=data[i];v=B[l]
            if same and (k==l or exc(k,l)):continue
            w=P.strict(T,v['tri'])
            if w:
                hits.append(dict(R_side_id=k,counterparty_id=l,r_side_OEM=j['name'],other_OEM=v['name'],**w))
                if len(hits)>=countmax:return hits
    return hits

def mount(m):
    Q=build(m)
    root={k:v for k,v in Q.items()if 'root-' in k or 'relocated-original' in k or 'full-height' in k}
    rest={i:p for i,p in Q.items()if i not in root}
    return all_pair(root,rest,True), all_pair({k:v for k,v in root.items()if not k.startswith('relocated-original')},root,True)

def delta(id,p,active):
    if p['group']!='carriage':return np.zeros(3)
    j=int(id[:2])
    return j*Y if j in active else np.zeros(3)

def interval_sat(A,B,d,stop,eps=1.e-8):
    # Convex SAT for two rigid native triangles under one relative linear translation,
    # keeping closed-set/coplanar cases conservative. Units of parameter are mm.
    E=np.roll(A,-1,axis=0)-A;Ff=np.roll(B,-1,axis=0)-B
    n=np.cross(E[0],E[1]);m=np.cross(Ff[0],Ff[1])
    ax=np.vstack([n,m,np.cross(E[:,None,:],Ff[None,:,:]).reshape(9,3),np.cross(E,n),np.cross(Ff,m)])
    z=np.linalg.norm(ax,axis=1)
    ax=ax[z>1.e-12]/z[z>1.e-12,None]
    if len(ax)==0:return [0.,stop]
    C=A@ax.T;D=B@ax.T
    v=ax@d;lo=D.min(0)-C.max(0)-eps;hi=D.max(0)-C.min(0)+eps
    zero=abs(v)<1.e-12
    if np.any(zero&((lo>0.)|(hi<0.))):return None
    lo,hi,v=lo[~zero],hi[~zero],v[~zero]
    if len(v)==0:return [0.,stop]
    l=max(0.,float(np.minimum(lo/v,hi/v).max()))
    r=min(stop,float(np.maximum(lo/v,hi/v).min()))
    return [l,r] if r>=l else None

def course(Pair,others,active_first,active_counterparty,stop=13.25,eps=1.e-8,same=False):
    pieces=list(others)
    rows0=np.array([others[k]['tri'].min((0,1))for k in pieces])
    rows1=np.array([others[k]['tri'].max((0,1))for k in pieces])
    motions=np.array([delta(k,others[k],active_counterparty)for k in pieces])
    examined=0;triangles=0;hits={};role={};nparts=0;easy_margin=None; easy_witness=None
    for id,p in Pair.items():
        T=p['tri'];delta_a=delta(id,p,active_first)
        d=delta_a-motions
        low=T.min((0,1))+np.minimum(0.,d*stop); high=T.max((0,1))+np.maximum(0.,d*stop)
        separation=np.maximum(low-rows1, rows0-high).max(1)
        excl=np.array([id>=j or not np.any(d[i]) or D.intended(id,j) for i,j in enumerate(pieces)]) if same else np.zeros(len(pieces),bool)
        nparts+=int(np.sum(~excl))
        sep=np.flatnonzero((~excl)&(separation>eps))
        if len(sep):
            zz=int(sep[np.argmin(separation[sep])]);v=float(separation[zz])
            if easy_margin is None or v<easy_margin:easy_margin=v;easy_witness=[id,pieces[zz]]
        candidates=np.flatnonzero((separation<=eps)&~excl)
        for k in candidates:
            scan=int(k)
            ik=pieces[scan];U=others[ik]['tri'];dd=d[scan]
            name=f'{p["group"]}:{others[ik]["group"]}'
            role[name]=role.get(name,0)+1
            if not np.any(dd):
                hit=P.strict(T,U)
                if hit:hits[id+'|'+ik]=dict(frozen_static_strict_mesh=hit)
                continue
            l,h=U.min(1),U.max(1)
            mi=T.min(1)+np.minimum(0.,dd*stop);ma=T.max(1)+np.maximum(0.,dd*stop)
            ia=np.flatnonzero(np.all((mi<=h.max(0)+eps)&(ma>=l.min(0)-eps),axis=1))
            examined+=1
            for a in ia:
                ib=np.flatnonzero(np.all((mi[a]<=h+eps)&(ma[a]>=l-eps),axis=1))
                for b in ib:
                    triangles+=1
                    x=interval_sat(T[a],U[b],dd,stop)
                    if x:
                        hit=P.strict(T,U-.5*(x[0]+x[1])*dd)
                        hits[id+'|'+ik]=dict(possible_closed_set_triangle_contact_mm=x,native_triangles=[int(a),int(b)],
                          optional_midpoint_strict_mesh_witness=hit,relative_V_direction=dd.tolist())
                        break
                if id+'|'+ik in hits:break
    return dict(gross_travel_mm=[0.,stop],candidate_unmated_mesh_pairs_examined=examined,
                bounded_triangle_pairs_passed_to_exact_projected_intervals=triangles,
                eligible_mesh_pair_count=nparts, candidates_after_bounds_by_role=role,
                non_candidate_swept_bounds_smallest_positive_mm=easy_margin,
                closest_non_candidate_witness=easy_witness,
                possible_contact_or_existing_hard_overlap=hits,
                ideal_nominal_GEOMETRIC_scope_only_coordinates_not_tolerance=True)

def schedules():
    return [
      ('R-lower-only',{'R':{1}}),('R-upper-only',{'R':{-1}}),
      ('R-both-halves',{'R':{-1,1}}),('both-R-and-L',{'R':{-1,1},'L':{-1,1}})
    ]

def first_motion(m):
    arms={k:build(m,arm=k)for k in ('F','B','L','R')}
    out={}
    for id,state in schedules():
        checks={}
        for name in sorted(state):
            checks[name+'-same-wing-fixed-v-moving']=course(arms[name],arms[name],state[name],state[name],same=True)
            for other in ('F','B','L','R'):
                if other==name or (other in state and other<name):continue
                checks[name+'-vs-'+other]=course(arms[name],arms[other],state[name],state.get(other,set()))
        out[id]=dict(commanded_local_halves={k:sorted(v)for k,v in state.items()},
                     no_cube=True,rotor_angle_world_deg=0.,paths=checks,
                     exact_return_reverses_same_nominal_geometric_h_domain=True)
    return out

def line(c,o,R,n):
    return f'1 {c} '+' '.join(f'{z:.8g}'for z in [*(o/.4),*R.ravel()])+' '+n

def mpd(m):
    doc=[]; canonical=build(m)
    part_splits={'stationary':{},'lower':{},'upper':{}}
    for k,v in canonical.items():
        vname=('lower'if k[0]=='+'else 'upper')if v['group']=='carriage' else 'stationary'
        part_splits[vname][k]=v
    for name,h,state in [('zero-all-closed',0.,{}),*((n,13.25,p)for n,p in schedules()),
                         ('both-R-and-L-mid',6.625,{'R':{-1,1},'L':{-1,1}})]:
        doc+= [f'0 FILE new-ring-empty-V-stage-{name}.ldr',
           '0 Isolated local four-arm experiment, no frame floor, controls, drive or loaded cube.',
           '0 Gray fixed guide/coupler, blue nonrotating lower ring, orange moving contact, yellow active stage.']
        for a in ('R','L','F','B'):
            active=state.get(a,set())
            twist=ARMS[a]; assert np.array_equal(twist@Y,Y)
            for label,sgn in [('stationary',0),('lower',1),('upper',-1)]:
                action=sgn in active
                doc.extend([f'0 // {a} {label}',line(14 if action else 71,sgn*h*Y if action else np.zeros(3),
                           twist,f'OEM-ZERO-{label}.ldr')])
        doc+=['0 NOFILE']
    for label,items in part_splits.items():
        doc += [f'0 FILE OEM-ZERO-{label}.ldr',f'0 Native local root with {len(items)} stock instances']
        for k,v in items.items():
            c=25 if ':contact' in k else 1 if v['group']=='nonrotating' else 16
            doc.extend([f'0 // {k}',line(c,v['origin'],v['rotation'],v['name'])])
        doc+=['0 NOFILE']
    return '\n'.join(doc)+'\n'

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--stock',required=True,type=Path);p.add_argument('--mpd',action='store_true');a=p.parse_args()
    m,H=P.load(a.base,a.stock)
    if a.mpd:
        print(mpd(m),end='');return
    plan={}; A0=build(m,0.,0.);B0=build(m,13.25,-.75)
    for short in (False,True):
        plan[str(short)]={}
        done={}
        for phase in (0.,-45.,45.,-90.,90.):
            R=build(m,0. if phase==0 else 13.25,0. if phase==0 else -.75,phase,short=short)
            for arm in ('F','B','L'):
                S=done.setdefault(arm,build(m,0.,0.,0.,arm,short=short))
                plan[str(short)][f'R{phase:+g}_vs_{arm}_closed']=all_pair(R,S)
    install={}
    for t in (-1,1):
        id=f'one-full-height-moving-root-beam-W{t:+d}'; M=A0[id]['tri']; hits={}
        for d in reversed(np.linspace(0.,20.,41)):
            for k,v in A0.items():
                if not k.startswith('relocated-original'):continue
                p=P.strict(M+t*Z*d,v['tri'])
                if p:hits.setdefault(str(float(d)),{})[k]=p
        install[str(t)]=dict(poses=41,external_insertion_approach_mm=20.,actual_model_port='move 32525 alone to true forward 32526 surface before adding pressed 2780',root_only_checked_hits=hits)

    near,root=mount(m)
    first=first_motion(m)
    assert all(not v for v in plan['True'].values()) and any(plan['False'].values())
    assert not near and not root and all(not a['root_only_checked_hits']for a in install.values())
    assert all(not c['possible_contact_or_existing_hard_overlap'] for a in first.values()for c in a['paths'].values())
    out=dict(status='HOLD: relocated ring independent CAD only; no old-frame intervention or drive',
        base_asset_SHA=[G.BASE,P.T0],OEM_asset_SHA=H, original_ring_instance_mapping_preserved=True,
        old_machine_separate_and_untouched=True,new_nominal_ring_axis_world={'position_R_UVW':[160,0,0],'unit_axis_U':[1,0,0]},
        separate_new_fixture_roles={'four_original_6558_live_U_V_W_from_true_pos':[152,[-8,8],[-16,16]],
          'front_facing_true_32526_mount_U_with_2780_at_W28':120,
          'gross_forward_V_tie_plane_relocated_along_V_to_32_adjacent_to_6536_at_V40':True,
          'two_full_height_32525_V_rails_at_W32':True},
        same_new_coupling_scope_closed=SCOPE(A0),same_new_coupling_scope_fully_open=SCOPE(B0),
        proposed_modified_interface_to_carrier_true_hard_screen=near,
        proposed_root_unfitted_noncanonical_pair_true_hard_screen=root,
        closed_true_mount_sequence_quick_test_32525_root_beam_before_press_pins=install,
        long_short_mount_hole_centers_by_native_pitch_same={'true_U_port_stations':[40,104,112,120],
          'retire_native_15L_32278_axis_center_U':72.,'new_native_11L_32525_axis_center_U':80.,
          'baseline_long_front_most_U_mm':12.4,'reduced_short_front_most_U_mm':36.4},
        four_swing_workspace_samples_against_same_OEM_module_other_heads_closed=plan,
        first_empty_nominal_parallel_closed_to_gross_and_back_R_L_only=first,
        missing_gear_mount_live_output_and_stator_base_and_real_pan=True,
        new_motor_inventory_not_assumed_or_calibrated=True)
    print(json.dumps(out,sort_keys=True,indent=2))
def SCOPE(a):
    return F.box_true_bounds(a)
if __name__=='__main__':main()
