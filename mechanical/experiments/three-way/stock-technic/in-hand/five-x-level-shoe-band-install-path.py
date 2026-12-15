#!/usr/bin/env python3
"""Manual removable 3713 stock geometry at locked low pose; never a revolute handoff."""
import argparse,importlib.util,json,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('clearance',H/'five-x-heel-belt-tube.py')
B=importlib.util.module_from_spec(S);S.loader.exec_module(B)
def path3(a,b,r0,r1):
    # Two circular contact arcs in parallel planes joined by true straight 3D tangents
    # in projected direction; a mathematical edge-transfer witness, not rubber mechanics.
    p=a[1:];q=b[1:];d=float(np.linalg.norm(q-p));u=(q-p)/d;v=np.asarray([-u[1],u[0]])
    k=(r0-r1)/d;ns=[k*u+j*math.sqrt(1-k*k)*v for j in [-1,1]]
    seg=[];L=0.;h=0.
    def add_curve(xs,xlen):
        nonlocal L,h
        h=max(h,xlen/(len(xs)-1)/2);L+=xlen;seg.extend(xs)
    for n in ns:
        A=np.r_[a[0],p+r0*n];C=np.r_[b[0],q+r1*n]
        size=float(np.linalg.norm(C-A));add_curve(np.linspace(A,C,max(2,math.ceil(size/.08)+1)),size)
    for C,r,target,X in ((p,r0,-u,a[0]),(q,r1,u,b[0])):
        start,end,side=[math.atan2(x[1],x[0]) for x in (*ns,target)];phi=(end-start)%(2*math.pi)
        if (side-start)%(2*math.pi)>phi:phi-=2*math.pi
        length=abs(phi)*r;angles=np.linspace(start,start+phi,max(2,math.ceil(length/.08)+1))
        ar=C+np.column_stack([np.cos(angles),np.sin(angles)])*r
        add_curve(np.column_stack([np.full(len(ar),X),ar]),length)
    return np.asarray(seg),L,h

def tube_hits(D,pts,guard):
    r=.8;box=np.vstack([pts.min(0)-r-guard,pts.max(0)+r+guard]);h=[]
    for o in D:
        if B.a.g.native.pairgap(o['bbox'],box)>0:continue
        M=o['mesh'];A=np.all((M.max(1)>box[0])&(M.min(1)<box[1]),axis=1);m=M[A]
        if len(m):
            ds,i,j=min((d,k+ix,j) for k in range(0,len(pts),96)
                        for d,ix,j in [B.distance(pts[k:k+96],m)])
            if ds-r<=guard:
                h.append({'id':o['id'],'surface_distance_minus_radius_mm':round(ds-r,7),
                          'strict':ds<r-1e-7,'tube_centre_mm':pts[i].round(7).tolist(),
                          'triangle_mm':m[j].round(7).tolist()})
    return h

def moved(o,delta):
    d=o.copy();d['mesh']=o['mesh']+delta;d['bbox']=o['bbox']+delta;return d

def rim_and_alternate(a,b,unit,dist,hardware,fix,mov,sign):
    oldp,_,go=path3(a,b,3.4,4.6)
    old_nominal=tube_hits([fix,mov],oldp,go)
    offset=np.asarray([4*sign,0,0]);oldwheel=np.r_[a[0],b[1:]+9.23*unit]+offset
    po,_,g=path3(oldwheel,b,4.4,4.6)
    old_transfer=tube_hits([moved(fix,oldwheel-a),mov],po,g)

    # Keep the loop in the installed belt plane; hand holds the contour outboard
    # of the detachable 3713 flange. Radii selected for rigid clearance, not the
    # LDraw formed radii, and not a material/strain or actual seating model.
    Rfit,Rmove,Rheld,d0=3.68,5.12,4.49,10.0
    free=math.pi*15
    fitted,limit,eps=path3(a,b,Rfit,Rmove)
    phases=[]
    steps=[('hold_literal_contour_and_slide_3713_in_axially',[(d0,float(x),Rheld) for x in np.linspace(8,0,17)]),
           ('lower_held_radius_at_coincident_wheel_plane',[(d0,0,float(r)) for r in np.linspace(Rheld,Rfit,10)]),
           ('return_3713_to_fixed_original_bore',[(float(d),0,Rfit) for d in np.linspace(d0,dist,13)])]
    for label,samples in steps:
        for d,x,rad in samples:
            held=np.r_[a[0],b[1:]+d*unit];wheel=held+np.asarray([x*sign,0,0]);f=moved(fix,wheel-a)
            P,L,h=path3(held,b,rad,Rmove)
            hs=tube_hits([*hardware,f],P,h)
            rigid=[e for o in hardware if (e:=B.a.g.collides(f,o))]
            phases.append({'phase':label,'wheel_mm':wheel.round(7).tolist(),'band_plane_mm':round(float(a[0]),7),
              'sample_length_mm':round(L,7),'curve_guard_mm':round(h,7),
              'tube_including_both_pulleys_guard_candidates':hs,'strict_native_rigid_intersections':rigid})
    loss=[]
    for x in [0,.4,.8,1.2,1.6,1.8,1.9,2,2.2,2.4,2.8,4,8]:
        trial=moved(fix,np.asarray([x*sign,0,0]));hs=tube_hits([trial],fitted,eps)
        loss.append({'only_fixed_3713_outward_offset_mm':x,'against_stationary_belt_outline':hs})
    return {'LDraw_reference_path_two_pulley_negatives':{'nominal_installed_parallel_planes':old_nominal,
             'detached_quickpath_9p23_mm_of_d_and_4_mm_axial_offset':old_transfer},
           'alternative_hand_held_geometric_envelope':{'d_mm':d0,'assumed_seated_outline_radii_mm':[Rfit,Rmove],
              'assumed_hold_off_3713_flange_radius_mm':Rheld,
              'same_assumption_fitted_but_not_preload_length_mm':round(limit,7),
              'min_sampled_length_mm':min(p['sample_length_mm'] for p in phases),
              'max_sampled_length_mm':max(p['sample_length_mm'] for p in phases),
              'within_nominal_free_to_own_fitted_length_at_samples':all(free<=p['sample_length_mm']<=limit+1e-6 for p in phases),
              'all_pulley_surfaces_and_neighbors_included':True,
              'clear_sampled_rigid_and_guarded_tube_only':not any(p['tube_including_both_pulleys_guard_candidates'] or p['strict_native_rigid_intersections'] for p in phases),
              'pose_interval_checked':False,'manual_hand_reach_checked':False,'physical_prestrain_known':False,'samples':phases},
           'retention_loss_side_probe_not_a_prediction_of_migration':loss}

def run(D):
    out={}
    for o in D:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=B.a.g.native.bb(o['mesh'])
    for arm,sign in [('x-p',1),('x-n',-1)]:
        prefix=arm+'-level-'
        take=lambda suf:next(p for p in D if p['id']==prefix+suf)
        names=['fixed-band-pulley-axle','fixed-band-pulley-keeper-82','fixed-band-pulley-keeper-90','fixed-band-pulley-keeper-102']
        axle=take(names[0]);keepers=[take(k) for k in names[1:]]
        fix=take('fixed-stock-groove-wheel');mov=take('moving-stock-groove-wheel')
        a=np.asarray(fix['center']);b=np.asarray(mov['center']);unit=(a[1:]-b[1:])/np.linalg.norm(a[1:]-b[1:]);dist=float(np.linalg.norm(a[1:]-b[1:]))
        absent={p['id'] for p in [fix,axle]+keepers}
        hardware=[o for o in D if o['id'] not in absent]
        _,fitted,_=path3(a,b,3.4,4.6)
        attempts=[]
        for d0 in [9.23,9.30,9.42,9.6]:
            case={'temporary_yz_center_spacing_mm':d0,'diagnostic_excludes_both_pulleys_from_tube_collisions':True,'working_center_spacing_mm':round(dist,7),'records':[]}
            for label,step in [
                ('single_fixed_wheel_flange',[ (d0,float(x),4.4) for x in [4,3,2,1,0] ]),
                ('locate_both_existing_grooves',[ (float(s),0,3.4) for s in np.linspace(d0,dist,7) ]),
            ]:
                for d,x,r0 in step:
                    point=np.r_[a[0]+sign*x,b[1:]+d*unit]
                    new=moved(fix,point-a)
                    rigid=[w for p in hardware if (w:=B.a.g.collides(new,p))]
                    pts,L,guard=path3(point,b,r0,4.6)
                    other=tube_hits([o for o in hardware if o['id']!=mov['id']],pts,guard)
                    case['records'].append({'phase':label,'detached_wheel_center_mm':point.round(7).tolist(),
                        'nominal_required_length_mm':round(L,7),'delta_over_installed_low_mm':round(L-fitted,7),
                        'path_guard_mm':round(guard,7),'rigid_wheel_inters':rigid,'tube_non_groove_guarded':other})
            case['no_added_nominal_stretch_vs_installed']=all(x['delta_over_installed_low_mm']<=1e-6 for x in case['records'])
            case['sampled_clearance_excluding_both_pulleys_from_tube']=not any(x['rigid_wheel_inters'] or x['tube_non_groove_guarded'] for x in case['records'])
            attempts.append(case)
        pin_allowed={fix['id'],take('fixed-band-second-half-key')['id']}
        pin_runs=[]
        for x0 in [20,12,8,4,2,1,0]:
            trial=moved(axle,np.array([sign*x0,0,0]));all_o=[*hardware,fix]
            possible=[w for p in all_o if (w:=B.a.g.collides(trial,p))]
            pin_runs.append({'outboard_insertion_offset_mm':x0,
                 'named_stock_passages':[w for w in possible if w['b'] in pin_allowed],
                 'unexpected_native_rigid_intersections':[w for w in possible if w['b'] not in pin_allowed]})
        # Original straight 4519 has no positive shoulder. If bush-to-axle friction
        # ceases, the axle can traverse its own coaxial stock sockets. Show both
        # the conditional inward keeper abutment and the explicit sliding case.
        existing=[*hardware,fix,*keepers]; slips=[]
        for s in [0,.2,.8,1.6,4,8,16,20,24,32]:
            trial=moved(axle,np.array([s*sign,0,0]));known=pin_allowed|{k['id'] for k in keepers}
            hit=[w for p in existing if p['id'] not in known if (w:=B.a.g.collides(trial,p))]
            slips.append({'assume_axial_friction_absent_and_keepers_fixed_pull_mm':s,'strict_against_other_hardware':hit,
              'axle_axial_span_mm':trial['bbox'][:,0].round(7).tolist(),
              'shaft_span_has_no_axial_overlap_with_wheel':bool(trial['bbox'][0,0]>=fix['bbox'][1,0] or trial['bbox'][1,0]<=fix['bbox'][0,0])})
        inner=keepers[0];wall=take('fixed-band-second-half-key')
        conditional=[{'pulled_mm':s,'contact':B.a.g.collides(moved(inner,np.array([s*sign,0,0])),wall)} for s in [0,.1,.4]]
        out[arm]={'platform_at_low_park_mm':-.4,'whole_rotating_cup_anchors_unchanged':True,
          'removed_for_service_only':sorted(absent),'nominal_installed_low_belt_length_mm':round(fitted,7),
          'nominal_free_85543_mm':round(math.pi*15,7),'detached_install_attempts':attempts,
          'axle_insertions_with_keepers_removed':pin_runs,
          'positive_axle_retention_not_proven':True,'axle_slip_failure_model':slips,
          'conditional_rod_collar_abutment_if_collar_cannot_slide':conditional,
          'out_of_groove_failure_not_cleared':True,
          **rim_and_alternate(a,b,unit,dist,hardware,fix,mov,sign)}
    return {'status':'MANUAL_SERVICE_ONLY_HOLD','stand_motion_mm':0,'layer_commits':0,'unpowered':True,
      'automatic_park_or_release_installed':False,
      'model_scope':'Three distinct models: factory-formed-reference effective radii (interference witness with undistorted tube), an oversized assumed geometric contour for a hand-held planar envelope, and an axle-loss sensitivity. No real rubber, grip forces, continuous pose clearance, manual reach, powered use, or layer commits.',
      'sides':out}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-stock-band-x96-install-path.json');A=p.parse_args()
 raw=json.loads(A.input.read_text());assert raw['standMotionMm']==0 and raw['dy_mm']==-.4
 report=run(raw['parts']);t=A.output.with_suffix('.tmp');t.write_text(json.dumps(report,indent=2)+'\n');t.replace(A.output)
 for k,r in report['sides'].items():print(k,[(v['temporary_yz_center_spacing_mm'],v['no_added_nominal_stretch_vs_installed'],v['sampled_clearance_excluding_both_pulleys_from_tube']) for v in r['detached_install_attempts']],sum(len(x['unexpected_native_rigid_intersections']) for x in r['axle_insertions_with_keepers_removed']))
