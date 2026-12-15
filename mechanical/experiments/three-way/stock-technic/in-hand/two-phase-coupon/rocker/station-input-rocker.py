#!/usr/bin/env python3
"""Uninstalled four-piece fixed-station rocker drives only the existing 32140 face."""
import argparse, importlib.util, itertools, json, math, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
old=Path(__file__).resolve().parent.parent/'station/station-stock-roller.py'
s=importlib.util.spec_from_file_location('local_station',old);V=importlib.util.module_from_spec(s);s.loader.exec_module(V)
A=V.A

def run(args):
 H=args.root/'mechanical/experiments/three-way/stock-technic/in-hand'
 i=importlib.util.spec_from_file_location('old',H/'five-x-level-shoe-band-install-path.py')
 Y=importlib.util.module_from_spec(i);i.loader.exec_module(Y);cross=Y.B.a.g.collides
 allD=[V.load(p) for p in [args.low,args.zero,args.plus]]
 n=A.read(args.native); assert n['requestCount']==0
 OEM_L=np.asarray(n['parts']['32526']).reshape(-1,3,3)
 OEM_SHOULDER=np.asarray(n['parts']['15462']).reshape(-1,3,3)
 spacer=np.asarray(n['parts']['18654']).reshape(-1,3,3)
 bumper=np.asarray(n['parts']['32002']).reshape(-1,3,3)
 assert [D['dy_mm'] for D in allD]==[-.4,0,.25]
 out={}
 def true_body(o,R,center,id):
  M=(o['mesh']-np.array(o['center']))@V.qmatrix(o['quat'])@R.T+np.array(center)
  return A.make_native(M,o['part'].split('.')[0],id,o['side'])
 def translate_only(o,p,c,id):
  return {**A.translated(o,np.array(p)-np.array(c)),'id':id}
 for arm, sign in [('x-p',1),('x-n',-1)]:
  P=allD[0]['parts'];get=lambda suffix:next(o for o in P if o['id']==arm+'-level-'+suffix)
  wheel_orig=get('moving-stock-groove-wheel')
  rod=get('fixed-band-pulley-axle')
  shaft=get('fixed-eye-pin--48')
  assert shaft['part']=='32073.dat' and A.signed(shaft['bbox'],sign)==[40.,80.]
  b=get('rod-3L--48')
  assert b['part']=='32523.dat'
  R=np.array([[0,1,0],[-1,0,0],[0,0,1]])
  lever0=true_body(b,R,[88.*sign,-80.,0.],arm+'-unmounted-32523-rocker')
  assert np.allclose(lever0['bbox'][1]-lever0['bbox'][0],[8,7.2,23.2])
  fixed_bore=[96.*sign,-80.,-8.*sign]
  p=translate_only(shaft,fixed_bore,shaft['center'],arm+'-unmounted-32073-rocker-pivot')
  pin_point=np.array([0.,-80.,-8.*sign])
  def pose(deg):
   M=A.R_x(-deg*sign)
   def rot(t):return (t-pin_point) @ M.T +pin_point
   pc=rot(np.array([80.*sign,-80.,8.*sign]));assert pc[0]==80.*sign
   mc=rot(lever0['mesh']);lev={**lever0,'mesh':mc,'bbox':A.bb(mc)}
   wh=translate_only(wheel_orig,pc,wheel_orig['center'],arm+'-unmounted-42610-rocker-wheel')
   axle=translate_only(rod,[84.*sign,pc[1],pc[2]],rod['center'],arm+'-unmounted-4519-wheel-spindle')
   return [p,lev,wh,axle],pc
  typ=[(0,1),(1,3),(2,3)]
  base=[];fit=set();Q=np.array([[0,sign,0],[0,0,-1],[-sign,0,0]])
  RB=np.array([[0,1,0],[-1,0,0],[0,0,1]])
  pin_rot=np.array([[0,0,1],[0,1,0],[-1,0,0]])
  real_l=next(o for o in P if o['id']==arm+'-fixed-lock-anchor--96')
  pin_l=(real_l['mesh']-real_l['bbox'].mean(0))@pin_rot.T
  stock_beam=next(o for o in P if o['part']=='32316.dat')
  f=next(o for o in P if o['part']=='43857.dat' and o['quat']==[0,0,0,1])
  use_eyes=next(o for o in P if o['id'].startswith(arm+'-moving-eye-') and o['center'][2]*sign>0.)
  eye_rotation=A.R_x(180)
  tie=true_body(f,np.array([[0,1,0],[0,0,1],[1,0,0]]),[88.*sign,-100.,32.*sign],arm+'-retained-station-43857')
  upright=[A.make_native(OEM_L@Q.T+np.array([x*sign,-112.,0.]),
    '32526',arm+'-station-32526-fixed-pivot-bearing-'+str(x),sign) for x in [104.,112.]]
  base.extend([tie,*upright])
  for y in [-96.,-104.]:
   e=A.make_native((use_eyes['mesh']-np.asarray(use_eyes['center']))@eye_rotation.T+np.array([80.*sign,y,32.*sign]),
    '15100',arm+'-station-15100-sole-supported-'+str(y),sign)
   bar=true_body(stock_beam,RB,[96.*sign,y,16.*sign],arm+'-station-32316-bar-'+str(y))
   outer=A.make_native(pin_l+np.array([88.*sign,y,32.*sign]),'6558',arm+'-station-6558-outer-'+str(y),sign)
   inner=A.make_native(pin_l+np.array([104.*sign,y,0.]),'6558',arm+'-station-6558-inner-'+str(y),sign)
   parent=next(o for o in P if o['id'].startswith(arm+'-sole-rail-') and o['center'][1]==y and o['center'][2]*sign>0.)
   fit.add(frozenset([e['id'],parent['id']]))
   fit.update(frozenset([outer['id'],z['id']]) for z in (e,tie,bar))
   fit.update(frozenset([inner['id'],z['id']]) for z in (bar,*upright))
   base.extend([e,bar,outer,inner])
  all_fix= [wi for j,o in enumerate(base) for wi in A.collect(cross,o,P+base[:j])]
  def tags(L):return [(w,frozenset([w['a'],w['b']])) for w in L]
  axle_bounds=A.signed(p['bbox'],sign)
  assert axle_bounds==[76.,116.]
  # Nominal straight shaft can still be pulled through circular eyes if
  # friction is lost. Axial walls must be shown mechanically; nothing
  # here labels detachment of the shaft as safe.
  drift=[]
  for d in [-24.,-16.,-8.,0.,8.,16.,24.,32.]:
   q=A.translated(p,[d*sign,0.,0.]);xs=A.signed(q['bbox'],sign)
   spans=[]
   for j in upright:
    lim=A.signed(j['bbox'],sign);spans.append(round(max(0.,min(lim[1],xs[1])-max(lim[0],xs[0])),7))
   drift.append({'assumed_turning_axle_unrestrained_shift_signed_mm':d,'bearing_full_axial_overlap_each_mm':spans,
     'not_including_friction':True,'new_unknown_crossing':[w for w in A.collect(cross,q,P+base) if w['b'] not in [j['id'] for j in upright]]})
  fit_ax={j['id'] for j in upright}
  # Real original 15462 retains only one direction when the shoulder is
  # outside the bearing. Stock opposite cap remains missing, no friction settings.
  shoulderM=np.diag([sign,1,sign])
  anti=A.make_native(OEM_SHOULDER@shoulderM.T+np.array([96.8*sign,-80.,-8.*sign]),
        '15462',arm+'-outward-OEM-15462-one-shoulder-shaft-test',sign)
  assert np.allclose(A.signed(anti['bbox'],sign),[77.,116.8])
  shp=[]
  for d in [-1.,-.4,-.1,-.01,0.,.1,1.,4.,8.,16.,24.]:
   sh=A.translated(anti,[d*sign,0.,0.])
   rec=[]
   for j in upright:
    lim=A.signed(j['bbox'],sign);sx=A.signed(sh['bbox'],sign)
    rec.append(round(max(0.,min(lim[1],sx[1])-max(lim[0],sx[0])),7))
   H=A.collect(cross,sh,P+base)
   shp.append({'single_shoulder_axial_trial_signed_mm':d,'axial_overlap_2_bearings_mm':rec,
     'against_fixed_32526_rounded_bores_and_possible_shoulder_walls_all_crossings':[w for w in H if w['b'] in fit_ax],
     'against_unrelated_fixed_neighbors': [w for w in H if w['b'] not in fit_ax]})
  # One removable axial cap. Span only the OUTBOARD 32526. Two single
  # 3L 6558 pins secure the cap through two genuine 1L 18654 spacers.
  # Locking one end not strong enough: lose both cap pins and the old slide
  # failure returns. Round 32002 is a separate removable bumper.
  cap=true_body(b,R,[128.*sign,-80.,-8.*sign],arm+'-station-axial-cap-32523')
  stub=A.make_native(bumper@np.diag([-sign,1.,-sign]).T+np.array([124.*sign,-80.,-8.*sign]),
       '32002',arm+'-station-axial-cap-short-32002-bumper',sign)
  sx=A.signed(stub['bbox'],sign)
  assert np.allclose(sx,[120.,132.])
  ext=[];keepers=[];allow_cap={frozenset([cap['id'],stub['id']])}
  for zz in [0.,-16.*sign]:
   a0=A.make_native(spacer@R.T+np.array([120.*sign,-80.,zz]),'18654',arm+'-outboard-18654-'+str(zz),sign)
   a1=A.make_native(pin_l+np.array([120.*sign,-80.,zz]),'6558',arm+'-station-tailcap-pin-6558-'+str(zz),sign)
   ext.append(a0);keepers.append(a1)
   allow_cap.update(frozenset([a1['id'],q['id']]) for q in [cap,upright[1],a0])
  Cmount=[*ext,cap,stub,*keepers]
  cap_build=[]
  # Shape-only offset trials. Place bumper in the cap before offering the
  # cap to the fixture; install the two supporting long pins from outside.
  Ctmp=[P+base+[anti],P+base+[anti]+ext,P+base+[anti]+ext+[cap,stub],P+base+[anti]+ext+[cap,stub,keepers[0]]]
  for k,ob,allobs,steps in [
    (stub,cap,[cap],[-12.,-8.,-4.,-.1,0.]),
    (ext[0],None,Ctmp[0],[16.,8.,4.,.1,0.]),
    (ext[1],None,Ctmp[0]+[ext[0]],[16.,8.,4.,.1,0.]),
    (cap,stub,Ctmp[1],[24.,16.,8.,4.,.1,0.]),
    (keepers[0],None,Ctmp[2],[24.,16.,8.,4.,.1,0.]),
    (keepers[1],None,Ctmp[3],[24.,16.,8.,4.,.1,0.])]:
   extra=[k,stub] if k is cap else [k]
   for d in steps:
    poses=[A.translated(q,[d*sign,0,0]) for q in extra]
    test=[wi for q in poses for wi in A.collect(cross,q,allobs)]
    cap_build.append({'insertion_member':k['id'],'start_from_outward_offset_mm':d,
     'unexpected':[wi for wi in test if frozenset([wi['a'],wi['b']]) not in allow_cap]})
  # Test the ring of the actual short pin, not friction along its shaft:
  # retain original mesh triangles only on the molded larger central collar.
  bm=stub['mesh'];X=bm[:,:,0]*sign-124.
  rv=np.linalg.norm(bm[:,:,1:]-np.array([-80.,-8.*sign]),axis=2)
  m=(X.min(1)>=-.8001)&(X.max(1)<=.8001)&(rv.max(1)>3.05)
  assert int(m.sum())>30
  shoulderOnly=A.make_native(bm[m],'32002',arm+'-exact-short-pin-molded-stop-ring-submesh-only',sign)
  bm_ret=[]
  for ds in [-1.,-.81,-.8,-.79,-.6,-.4,-.1,0.,.1,.4,.8,.81,1.,2.,4.,8.]:
   q=A.translated(shoulderOnly,[ds*sign,0.,0.])
   bm_ret.append({'short_32002_forced_plus_X_mm':ds,'ring_against_true_32523_only':A.collect(cross,q,[cap])})
  # Removable cap, before fitting, allows the genuine axle to slide through
  # both bearing bores and the unpowered rocker; those are the named interfaces.
  shaft_entry=[]
  stand_pose=pose(0.)[0]
  for d in [48.,32.,24.,16.,8.,4.,2.,.1,0.]:
   q=A.translated(anti,[sign*d,0.,0.]);w=A.collect(cross,q,P+base+stand_pose[1:])
   ok={o['id'] for o in upright}|{lever0['id']}
   shaft_entry.append({'before_cap_removed_insert_15462_from_outboard_mm':d,
     'named_stock_sliding_fit':[v for v in w if v['b'] in ok],
     'other_obstructions':[v for v in w if v['b'] not in ok]})
  # One pin absent, and its now-loose spacer removed: the cover can pivot
  # about the remaining snap-pin axis. This is a failure model, not promised
  # passive self geometry or a proposed extraction procedure.
  elect=[]
  for k in range(len(keepers)):
   pivot=np.asarray(keepers[k]['bbox']).mean(0)
   for ang in [-90.,-45.,0.,45.,90.]:
    M=A.R_x(ang)
    ts=[]
    for p0 in [cap,stub]:
     a0=(p0['mesh']-pivot)@M.T+pivot
     ts.append({**p0,'mesh':a0,'bbox':A.bb(a0)})
    move_ax=A.translated(anti,[sign*12.,0.,0.])
    h=[w1 for e in ts for w1 in A.collect(cross,e,P+base+[ext[k],keepers[k]])]
    elect.append({'surviving_cap_6558':keepers[k]['id'],'unloaded_cap_roll_degrees_about_survivor':ang,
      'cap_jams_elsewhere':[w for w in h if frozenset([w['a'],w['b']]) not in allow_cap],
      'against_axle_free_witness_plus12mm_postulated_after_pivot':[w for e in ts for w in A.collect(cross,move_ax,[e])]})
  Cfit=[]
  for i,k in enumerate(Cmount):
   Cfit.extend(A.collect(cross,k,P+base+Cmount[:i]+[anti]))
  Cfail=[]
  for dz in [-2.,-1.,-.81,-.8,-.65,-.6,-.5,0.,2.,3.,3.2,3.21,3.4,4.,6.,7.2,8.,8.8,12.,24.]:
   moving=A.translated(anti,[dz*sign,0.,0.]);overlap=A.signed(moving['bbox'],sign)
   coverage=round(max(0.,min(92.,overlap[1]-1.)-max(84.,overlap[0]+1.)),7)
   Cfail.append({'shaft_signed_free_drift_trial_mm':dz,
    'rocker_hole_conservative_axial_overlap_discarding_1_mm_both_bevels':coverage,
    'intact_tailcap_contacts':A.collect(cross,moving,base+Cmount),
    'with_32002_bumper_removed_contacts':A.collect(cross,moving,base+[o for o in Cmount if o['id']!=stub['id']]),
    'tailcap_not_tied_to_bearings_assumed_removed_not_deformed_geometry': A.collect(cross,moving,base)})
  # Reuse source-certified rotation association (fail closed for names we
  # cannot identify). For all X travel, broaden the rotor triangle slab
  # by exactly 40 mm; conservative continuous radial separation at park.
  old_prefix=('coax','motor','axial-shaft-retainer','actual-ev3-medium-housing',
   arm+'-turntable-housing')
  stator_prefix=old_prefix+tuple(arm+'-'+j for j in
    ('turntable-base','real-ring-bearer-','real-ring-native-pin-','moving-drop-rail-','moving-drop-pin-','moving-eye-','moving-lock-tongue'))
  def park_window(deg,F=base,shaft_override=None):
   rows=[]
   for D in allD:
    oldA=D['parts'];same=[o for o in oldA if o['side']==sign and o['group']=='sliding']
    rot=[o for o in same if not o['id'].startswith(stator_prefix)]
    stat=[o for o in same if o['id'].startswith(stator_prefix)]
    stat_sweep=[]
    for q in stat:
     end=A.translated(q,[sign*40.,0.,0.])['bbox']
     box=np.array([np.minimum(q['bbox'][0],end[0]),np.maximum(q['bbox'][1],end[1])])
     stat_sweep.append({**q,'bbox':box})
    active=pose(deg)[0]
    pack=F+(active if shaft_override is None else [shaft_override,*active[1:]])
    for e in pack:
     lo,hi=A.signed(e['bbox'],sign)
     rb=e['bbox'][:,1:];rmin=float(np.linalg.norm(np.maximum(rb[0],np.minimum(0,rb[1]))))
     bounds=[]
     for o in rot:
      M=o['mesh'];X=sign*M[:,:,0]
      inc=(X.min(1)<=hi+1e-9)&(X.max(1)>=lo-40.-1e-9)
      if inc.any():
       mt=M[inc];rr=np.linalg.norm(mt[:,:,1:],axis=-1);ix=np.unravel_index(rr.argmax(),rr.shape)
       bounds.append((float(rr[ix]),o['id'],A.coords(mt[ix])))
     if bounds:
      high,which,witness=max(bounds)
     else:
      high,which,witness=None,None,None
     rows.append({'shoe_platform_mm':D['dy_mm'],'new_fixed_side_part':e['id'],
       'lower_radial_clearance_bound_mm':round(rmin-high,7) if high is not None else None,
       'limiting_existing_cup_member':which,'world_origin_witness_mm':witness,
       'old_stator_could_overlap_AABB_candidates':[j['id'] for j in A.stationary(e,stat_sweep)],
       'all_old_rotor_unknowns_treated_as_rotors':True})
   return rows
  parkevidence={str(deg):park_window(deg) for deg in [0.,3.,6.,10.,20.]}
  motion=[]
  for D in allD:
   hold=D['parts'];f=next(o for o in hold if o['id']==arm+'-level-moving-keyed-upright-80')
   target=f['bbox'][0,1]
   y0=-80.;r=16.
   reach=math.degrees(math.asin((target-5.6-y0)/r))
   max_deg=math.degrees(math.asin((target+.01-5.6-y0)/r))
   for ang in sorted(set([0.,*range(1,int(reach)+1),reach,max_deg])):
    reachstop=math.isclose(ang,reach,abs_tol=1e-10);S,c=pose(ang)
    wh=S[2];assert math.isclose(wh['bbox'][1,1],c[1]+5.6,abs_tol=1e-8)
    ext=[z for v in S for z in A.collect(cross,v,hold)]
    fixt=[z for v in S for z in A.collect(cross,v,base)]
    cap_active=[z for v in [anti,*S[1:]] for z in A.collect(cross,v,Cmount)]
    intr=[];wrong=[]
    for j,k in itertools.combinations(range(len(S)),2):
     h=A.collect(cross,S[j],[S[k]])
     (intr if (j,k) in typ else wrong).extend(h)
    tang=0
    if reachstop:
     face=f['mesh'][np.all(np.abs(f['mesh'][:,:,1]-target)<1e-9,axis=1)]
     raw=wh['mesh'].reshape(-1,3);xz=np.unique(np.round(raw[np.isclose(raw[:,1],target,atol=1e-8)],7),axis=0)
     tang=sum(any(V.tri_xz_in(v[[0,2]],t) for t in face) for v in xz)
    motion.append({'pretend_platform_y_mm':D['dy_mm'],'rocker_radians_theoretical':math.radians(ang),
     'rocker_deg':ang,'roll_cup_index0_stationary':True,'isolated_roller_at_geometric_touch':reachstop,
     'wheel_center_mm':A.coords(c),'true_tangency_vertices':tang,'against_all_old_parts':ext,
     'unexpected_between_moving_rocker_and_intact_axle_cap':cap_active,
     'named_real_rolling_pivot_crossings': [w for w in fixt if w['a']==p['id'] and w['b'] in fit_ax],
     'other_rigid_contact_new_station_members':[w for w in fixt if not (w['a']==p['id'] and w['b'] in fit_ax)],
     'named_working_connections_unmeasured_nominal':intr,'unexplained_rigid_my_parts':wrong})
  out[arm]={'station_face_on_true_32140_relation':motion,'native_32526_double_fixed_bearing_branch':{
     'pivot_true_32073_box_not_positively_axially_captured':[A.coords(p['bbox'][0]),A.coords(p['bbox'][1])],
     'changed_only_prior_candidate_station_mount_design_not_old_machine':True,
     'known_station_mount_intersections': [w for w,T in tags(all_fix) if T in fit],
     'other_station_mount_intersections': [w for w,T in tags(all_fix) if T not in fit],
     'fixed_station_members':[{v:j[v] for v in ['id','part']} for j in base],
     'frictionless_axial_retention_refusal':drift,
     'separate_OEM_15462_outward_shoulder_only_no_outer_cap_attempt':shp,
     'removable_outward_axial_cap_cad_not_loaded_fit':{
      'cap_parts':[{v:o[v] for v in ['id','part']} for o in Cmount],
      'named_fixed_pin_interfaces':[w for w,T in tags(Cfit) if T in allow_cap],
      'other_strict_fixed_tailcap_intersections':[w for w,T in tags(Cfit) if T not in allow_cap],
      'service_installation_signed_samples':[w for w in cap_build],
      'actual_pre_cap_axial_installation_shift_sweep':shaft_entry,
      'outer_stop_short_pin_molded_flange_material_not_friction_scan':bm_ret,
      'one_cap_fastener_loss_swing_unpowered_counterexample':elect,
      'signed_axial_keeper_pressure_and_missing_bumper_tests':Cfail,
      'retention_assumes_both_actual_6558_snap_pins_intact':True,
      'park_with_cap_and_bumper_only_probe_full_X_and_roll':park_window(0.,base+Cmount,anti)},
     'return_manually_in_simulation_only':True},
     'true_park_existing_X_slide_and_roll_against_station_pack_bounds':parkevidence}
 return {'status':'HOLD_MOUNTED_CAD_INPUT_ONLY_NO_AXIAL_RETENTION_NO_PARK_LOCK','side_by_side_geometry':out,
         'stand_motion_mm':0,'layer_commits':0,'allow_power':False,
         'reason':'Stock station bracket tested as nominal digital rocker only; real snap joints, axial 32073 retention, operating force, hard park, index interlock and on-cup lock are unverified.',
         'source_mesh_sha256':{**{str(D['dy_mm']):A.sha(p) for D,p in zip(allD,[args.low,args.zero,args.plus])},
        'native_bracket_and_shoulder':A.sha(args.native)}}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for v in ['root','low','zero','plus','native','output']:p.add_argument(v,type=Path)
 a=p.parse_args();D=run(a);a.output.write_text(json.dumps(D,indent=2)+'\n')
 for side,x in D['side_by_side_geometry'].items():
  M=x['station_face_on_true_32140_relation']
  print(side,'contacts:',[(r['pretend_platform_y_mm'],round(r['rocker_deg'],4),r['wheel_center_mm'],r['true_tangency_vertices']) for r in M if r['isolated_roller_at_geometric_touch']])
  F=x['native_32526_double_fixed_bearing_branch']; print(side,'mount',len(F['known_station_mount_intersections']),len(F['other_station_mount_intersections']),'fixed collisions through rocker travel',sum(bool(r['other_rigid_contact_new_station_members']) for r in M))
  print(side,'unexplained internal',sum(bool(r['unexplained_rigid_my_parts']) for r in M),'any against old',sum(bool(r['against_all_old_parts']) for r in M),'rows',len(M))
