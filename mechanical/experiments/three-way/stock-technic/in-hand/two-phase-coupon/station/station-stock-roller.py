#!/usr/bin/env python3
"""Unpowered input-only OEM 42610 contact under true 32140; distinct from the 6538a audit."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import itertools
import sys
sys.dont_write_bytecode=True
S=importlib.util.spec_from_file_location('dock',Path(__file__).resolve().parent.parent/'dock/stock-endpoint-audit.py')
A=importlib.util.module_from_spec(S);S.loader.exec_module(A)
import numpy as np

def load(p):
 d=A.read(p)
 assert d['standMotionMm']==d['layerCommits']==0
 for o in d['parts']:
  o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=A.bb(o['mesh'])
 return d

def qmatrix(q):
 x,y,z,w=map(float,q)
 return np.asarray([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
 [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
 [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def tri_xz_in(v,t):
 t=t[:,[0,2]];u=t[1]-t[0];w=t[2]-t[0];v=v-t[0]
 de=u[0]*w[1]-u[1]*w[0]
 if abs(de)<1e-6:return False
 s=(v[0]*w[1]-v[1]*w[0])/de;h=(u[0]*v[1]-u[1]*v[0])/de
 return s>=-1e-7 and h>=-1e-7 and s+h<=1+1e-7

def run(cfg):
 H=cfg.root/'mechanical/experiments/three-way/stock-technic/in-hand'
 S=importlib.util.spec_from_file_location('old',H/'five-x-level-shoe-band-install-path.py')
 B=importlib.util.module_from_spec(S);S.loader.exec_module(B)
 cross=B.B.a.g.collides
 data=[load(cfg.low),load(cfg.zero),load(cfg.plus)]
 assert sorted(v['dy_mm'] for v in data)==[-.4,0.,.25]
 work={}
 for arm,s in [('x-p',1),('x-n',-1)]:
  prefix=arm+'-level-'
  def named(D,k):return next(o for o in D['parts'] if o['id']==prefix+k)
  # Duplicate a true stock part for a test probe; retain both original 42610s.
  proto=named(data[0],'moving-stock-groove-wheel');proto_xyz=np.asarray(proto['center'])
  spindle=named(data[0],'fixed-band-pulley-axle');spindle_xyz=np.asarray(spindle['center'])
  assert spindle['part']=='4519.dat' and proto['part']=='42610.dat'
  assert np.allclose(proto['bbox'][1]-proto['bbox'][0],[8,11.2,11.2])
  assert np.allclose(spindle['bbox'][1]-spindle['bbox'][0],[24,4.8,4.8])
  def pair(x,y,z):
   a=np.array([x*s,y,z]);return [
    {**A.translated(proto,a-proto_xyz),'id':arm+'-unmounted-station-42610'},
    {**A.translated(spindle,a-spindle_xyz),'id':arm+'-unmounted-station-4519'}]
  unrefined_stator=('coax','motor','axial-shaft-retainer','actual-ev3-medium-housing',arm+'-turntable-housing')
  # Source-backed: five-x-module-v2.cjs attaches these parts to the
  # fixed half of the ring and the carriage rails, not the rotor.
  # All unknown inherited parts remain conservative rotating candidates.
  confirmed_local=[arm+'-'+n for n in ('turntable-base','real-ring-bearer-','real-ring-native-pin-',
    'moving-drop-rail-','moving-drop-pin-','moving-eye-','moving-lock-tongue')]
  fixed_stator=unrefined_stator+tuple(confirmed_local)
  def envelope(park_x,park_y,park_z,classes=fixed_stator,fixed_probes=None):
   rotors=[[o for o in D['parts'] if o['side']==s and o['group']=='sliding' and not o['id'].startswith(classes)] for D in data]
   out={}
   for D,rot in zip(data,rotors):
    report=[]
    for probe in (pair(park_x,park_y,park_z) if fixed_probes is None else fixed_probes):
     lo,hi=A.signed(probe['bbox'],s)
     # Test full 0..40mm relative skid: broaden the root projection, leaving r invariant at each vertex.
     rsl, rsh=lo-40.,hi
     c, d=probe['bbox'][:,1:]
     nearest=np.maximum(c,np.minimum(0,d))
     rmin=float(np.linalg.norm(nearest));limiting=[]
     for o in rot:
      m=o['mesh'];xx=s*m[:,:,0];match=(xx.min(1)<=rsh+1e-9)&(xx.max(1)>=rsl-1e-9)
      if not match.any():continue
      mt=m[match];rr=np.linalg.norm(mt[:,:,1:],axis=-1);ix=np.unravel_index(np.argmax(rr),rr.shape)
      limiting.append({'id':o['id'],'part':o['part'],'upper_r_mm':round(float(rr[ix]),7),'point_mm':A.coords(mt[ix])})
     limiting.sort(key=lambda r:(-r['upper_r_mm'],r['id']))
     top=limiting[0] if limiting else None
     low_gap=round(rmin-top['upper_r_mm'],7) if top else None
     fixed=[o for o in D['parts'] if o['group']!='sliding']
     stator=[o for o in D['parts'] if o['side']==s and o['group']=='sliding' and o['id'].startswith(classes)]
     translate_box=[]
     for q in stator:
      end=A.translated(q,[40*s,0,0])['bbox']
      t=np.array([np.minimum(q['bbox'][0],end[0]),np.maximum(q['bbox'][1],end[1])])
      translate_box.append({**q,'bbox':t})
     broad=A.stationary(probe,translate_box)
     opposite=[(A.signed(o['bbox'],s)[1],o['id']) for o in D['parts']
          if o['side']==-s and o['group']=='sliding']
     opp,opp_lim=max(opposite)
     # Opposite X slide is outward, so cannot increase its same-signed x.
     assert opp<lo
     static=A.collect(cross,probe,fixed+stator)
     report.append({'probe':probe['id'],'radial_lower_bound_mm':round(rmin,7),'limiting_rotor':top,
       'lower_clearance_mm':low_gap,
       'separated_on_X_for_all_rotor_triangles_withdrawal_0_to_40':not bool(limiting),
       'strict_contacts_against_fixed_and_stator_index0_x0':static,
       'full_static_translation_over_0_to_40_mm_stator_AABB_proven':not bool(broad),
       'any_static_translation_AABB_candidates':[z['id'] for z in broad],
       'opposite_sliding_x_separation_lower_bound_mm':round(lo-opp,7),
       'opposite_limiting_member':opp_lim,
       'all_ambiguous_sliding_treated_as_rotors':True})
    out[str(D['dy_mm'])]=report
   return out
  rows=[]
  for D in data:
   P=D['parts'];f=named(D,'moving-keyed-upright-80')
   yf=f['bbox'][0,1];dz=D['dz_mm']*s
   face=f['mesh'][np.all(np.abs(f['mesh'][:,:,1]-yf)<1e-9,axis=1)]
   assert len(face)>0 and A.signed(f['bbox'],s)==[76.,84.]
   for xmode,zmode in itertools.product([-.5,0.,.5],repeat=2):
    z=4.*s+zmode
    y=yf-5.6
    wheel,axle=pair(80+xmode,y,z)
    assert np.isclose(wheel['bbox'][1,1],yf)
    high=wheel['mesh'].reshape(-1,3)
    high=np.unique(np.round(high[np.isclose(high[:,1],yf,atol=1e-8)],7),axis=0)
    witnesses=[A.coords(v) for v in high if any(tri_xz_in(v[[0,2]],t) for t in face)]
    cases=[]
    for eps in [-.01,0.,.01]:
     wheel,axle=pair(80+xmode,y+eps,z)
     cases.append({'vertical_offset_from_persistent_tangency_mm':eps,
      'on_true_wheel_at_current_shoe_loaded_poses':A.collect(cross,wheel,P),
      'on_4519_unmounted_station_axle':A.collect(cross,axle,P)})
    rows.append({'shoe_platform_mm':D['dy_mm'],'foreaft_signed_X_stub_test_offset_mm':xmode,'lateral_world_Z_stub_test_offset_mm':zmode,
      'original_32140_contact_face_mm':A.coords(face),
      'coincident_top_witness_mm':witnesses,'contact_normal_world':[0,1,0],
      'roller_center_mm':[float((80+xmode)*s),float(y),z],
      'nominal_tangency_distinct_from_shoe_grip_or_force':True,'signed_collision_samples':cases})
  # Wrong-angle illustrative branch: changing sleeve/applicator flag cannot identify contact.
  D=data[0]
  f=named(D,'moving-keyed-upright-80')
  wi=pair(80,-73.6,4*s)[0]
  wrong=[]
  for a in [-180.,-90.,-45.,0.,45.,90.,180.]:
   t=f['mesh']@A.R_x(a).T;p={**f,'mesh':t,'bbox':A.bb(t)}
   wrong.append({'cup_world_roll_deg':a,'box_gap_to_the_specific_target_positive_means_no_seat_mm':A.separation(wi,p),
    'native_crossings_against_intended_32140_only':A.collect(cross,wi,[p])})
  # Stationary attachment attempt uses original 15100 meshes:
  # same inward-facing pins as the measured slide eyes, reoriented into
  # existing matching through-holes of the stock sole rails. This is not
  # a system-mounted roller, nor two-lug structural validation.
  P=data[0]['parts'];tang=[];selected_eyes=[];selected_rail_ids=[]
  for world_zsign in [-1,1]:
   e=next(o for o in P if o['id'].startswith(arm+'-moving-eye-') and o['center'][2]*world_zsign>0.)
   assert e['part']=='15100.dat'
   nt=(e['mesh']-np.array(e['center']))@A.R_x(180.).T
   for target_x in [72.,80.,88.]:
    for yy in [-96.,-104.]:
     new={'id':arm+'-sole-seat-15100-pending-transom','part':e['part'],'side':s,
        'mesh':nt+np.array([target_x*s,yy,32.*world_zsign])}
     new['bbox']=A.bb(new['mesh'])
     aim=next(o for o in P if o['id'].startswith(arm+'-sole-rail-') and o['center'][1]==yy and o['center'][2]*world_zsign>0.)
     end=[]
     for step in [-16.,-8.,-4.,-.1,0.]:
      trial=A.translated(new,[0.,0.,step*world_zsign])
      g=A.collect(cross,trial,P)
      end.append({'outboard_motion_toward_existing_rail_mm':step,
       'named_rail_interface_crossing_not_material_or_pin_fit_acceptance':[w for w in g if w['b']==aim['id']],
       'other_unexpected_crossings_unmounted_insertion': [w for w in g if w['b']!=aim['id']]})
     if target_x==80. and world_zsign==s:
      selected_eyes.append({**new,'id':arm+'-station-fixed-15100-'+str(yy)})
      selected_rail_ids.append(aim['id'])
     tang.append({'base_rail_id':aim['id'],'stock_15100_bore_center_mm':[target_x*s,yy,32.*world_zsign],
       'axis_X_bore_is_not_mechanically_connected_to_the_station_roller':True,'samples':end})
  assert len(selected_eyes)==2
  # Rigid attachment small element only: couple two actual stock 15100 to
  # one stock 43857 using two actual standard 2780 at distinct axes.
  # Eyes and 43857 make a known force input location, not a roller carrier.
  stock=next(o for o in P if o['part']=='43857.dat' and o['quat']==[0,0,0,1])
  T=np.array([[0,1,0],[0,0,1],[1,0,0]])
  tt=(stock['mesh']-np.array(stock['center'])) @ T.T
  pp=A.make_native(tt+np.array([88.*s,-100.,32.*s]),'43857',arm+'-station-fixed-43857-paired-eye-base',s)
  assert np.allclose(pp['bbox'][1]-pp['bbox'][0],[8.,15.2,7.2])
  pin0=next(o for o in P if o['id']=='coax-shaft-crossrail-pin-104-1')
  mid=pin0['bbox'].mean(0);assert np.allclose(pin0['bbox'][1]-pin0['bbox'][0],[16.,6.24,6.4])
  pins=[]
  for yy in [-96.,-104.]:
   pull=np.array([84.*s,yy,32.*s])
   q=A.translated(pin0,pull-mid)
   pins.append({**q,'id':arm+'-station-fixed-2780-'+str(yy),'side':s})
  base=selected_eyes+[pp]+pins
  fixture_hits=[]
  design_pairs=set()
  for e,pin,r in zip(selected_eyes,pins,selected_rail_ids):
   design_pairs|={frozenset([e['id'],pin['id']]),frozenset([e['id'],r]),frozenset([pp['id'],pin['id']])}
  for i,new in enumerate(base):
   fixture_hits.extend(A.collect(cross,new,P+base[:i]))
  other=[w for w in fixture_hits if frozenset([w['a'],w['b']]) not in design_pairs]
  named=[w for w in fixture_hits if frozenset([w['a'],w['b']]) in design_pairs]
  # Check a physically separated part-by-part snap-fit approach; non-axial
  # installation, collision of fingers/tools and elastic pin insertion are not claimed.
  order=[];cur=P.copy()
  for e in selected_eyes:
   for d in [-16.,-8.,-4.,-.1,0.]:
    c=A.translated(e,[0,0,d*s]);w=[wi for wi in A.collect(cross,c,cur) if frozenset([wi['a'],wi['b']]) not in design_pairs]
    order.append({'inserting':e['id'],'preinsertion_offset_mm':d,'unexpected_pairs_only':w})
   cur.append(e)
  for d in [16.,8.,4.,.1,0.]:
   c=A.translated(pp,[d*s,0,0]);w=[wi for wi in A.collect(cross,c,cur) if frozenset([wi['a'],wi['b']]) not in design_pairs]
   order.append({'inserting':pp['id'],'preinsertion_offset_mm':d,'unexpected_pairs_only':w})
  cur.append(pp)
  for v in pins:
   for d in [24.,16.,8.,4.,.1,0.]:
    c=A.translated(v,[d*s,0,0]);w=[wi for wi in A.collect(cross,c,cur) if frozenset([wi['a'],wi['b']]) not in design_pairs]
    order.append({'inserting':v['id'],'preinsertion_offset_mm':d,'unexpected_pairs_only':w})
   cur.append(v)
  # Actual 32316 stock transom/ladder plus inner 43857 keeper. A replaced
  # 3L pin spans three thick bodies; never stack axles in the same hole.
  J=np.array([[0,1,0],[-1,0,0],[0,0,1]])
  W=np.array([[0,0,1],[0,1,0],[-1,0,0]])
  beam_orig=next(o for o in P if o['part']=='32316.dat')
  beam_geom=(beam_orig['mesh']-np.array(beam_orig['center']))@qmatrix(beam_orig['quat'])@J.T
  pin_l=next(o for o in P if o['id']==arm+'-fixed-lock-anchor--96')
  pin_geom=(pin_l['mesh']-pin_l['bbox'].mean(0))@W.T
  assert np.allclose(A.bb(pin_geom)[1]-A.bb(pin_geom)[0],[24.,6.24,6.4],atol=.1),A.bb(pin_geom)
  transoms=[]
  for bx,kept_x,lp_x,short_x in [(72.,64.,80.,68.),(96.,104.,88.,100.)]:
   ladd=[];pack=selected_eyes+[pp]
   footprint=[]
   for y,e in zip([-96.,-104.],selected_eyes):
    beam=A.make_native(beam_geom+np.array([bx*s,y,16.*s]),'32316',arm+'-ladder-arm-'+str(y),s)
    assert abs(beam['bbox'][1,2]-beam['bbox'][0,2]-39.2)<1e-6
    long=A.make_native(pin_geom+np.array([lp_x*s,y,32.*s]),'6558',arm+'-sole-ladder-6558-'+str(y),s)
    short=A.make_native(pin0['mesh']-mid+np.array([short_x*s,y,0.]),'2780',arm+'-inner-ladder-2780-'+str(y),s)
    ladd.append((e,beam,long,short))
   tie=A.make_native(tt+np.array([kept_x*s,-100.,0.]),'43857',arm+'-inner-ladder-tie-43857',s)
   allow=set(frozenset([e['id'],r]) for e,r in zip(selected_eyes,selected_rail_ids))
   for e,b,lp,sp in ladd:
    allow|={frozenset([j['id'],lp['id']]) for j in (e,pp,b)}
    allow|={frozenset([j['id'],sp['id']]) for j in (b,tie)}
    pack.append(b)
   pack.append(tie)
   for e,b,lp,sp in ladd:pack.extend([lp,sp])
   strict=[]
   for i,new in enumerate(pack):
    strict.extend(A.collect(cross,new,P+pack[:i]))
   positives=[wi for wi in strict if frozenset([wi['a'],wi['b']]) in allow]
   crashes=[wi for wi in strict if frozenset([wi['a'],wi['b']]) not in allow]
   # Add candidate assembly-only axial pathways from real exterior directions.
   # The probes do not assume unknown bracket removal or elastic snap limits.
   cur=P+selected_eyes+[pp];paths=[]
   tsgn=-s if bx<80 else s
   for o,sweep in ([(b,[16.,8.,4.,0.]) for e,b,lp,sp in ladd]+[(tie,[16.,8.,4.,0.])]+
      [(v,[24.,16.,8.,4.,0.]) for e,b,lp,sp in ladd for v in (lp,sp)]):
    for d in sweep:
     c=A.translated(o,[d*tsgn,0,0])
     w=[wi for wi in A.collect(cross,c,cur) if frozenset([wi['a'],wi['b']]) not in allow]
     paths.append({'part':o['id'],'unmounted_past_outside_reference_mm':d,'unknown_intersections':w})
    cur.append(o)
   ss=envelope(0,0,0,fixed_probes=pack)
   ng=[v['lower_clearance_mm'] for r in ss.values() for v in r if v['lower_clearance_mm'] is not None]
   transoms.append({'transom_signed_x_mm':bx,
    'stationary_crossbeam_itself_old_drive_and_rotors_full_signed_travel':{
      'lowest_radial_clearance_bound_mm_where_any_axial_overlap':min(ng) if ng else None,
      'all_stationary_fixture_vs_stator_0_to_40_clear_by_AABB':all(v['full_static_translation_over_0_to_40_mm_stator_AABB_proven'] for r in ss.values() for v in r),
      'scope':'Includes all 10 new fixed crossbeam pieces; existing ring and stand are not being claimed to have mutual clearance. No roller mount or guide present.',
      'samples_by_shoe_height':ss},
    'replaces_earlier_2L_pins_in_the_same_two_holes':True,
    'two_end_pin_coverage_assembly_is_not_proven_under_actual_material':True,
    'fixed_inventory_geometry':[{'id':o['id'],'part':o['part'],'bbox_mm':A.coords(o['bbox'])} for o in pack],
    'named_stock_fits':positives,'unexpected_static_strict_intersections':crashes,
    'unpowered_candidate_insertion_direction_only':paths,
    'still_no_roller_motion_guide_no_positive_shoe_latch':True})
  work[arm]={
   'stationary_stock_transom_geometry_or_rejections_not_a_roller_guide':transoms,
   'fixed_anchor_fixture_without_transom_or_roller_attached':{'inventory':[{q:o[q] for q in ['id','part']} for o in base],
     'named_stock_snap_interfaces':named,'unknown_stationary_strict_intersections':other,
     'sampled_parts_installation_unexpected_hits':order,
     'separate_fixture_not_connected_to_roller_shuttle_and_no_rocker_frame':True},
   'separate_missing_roller_carrier_original_sole_probe_interfaces':tang,
   'unclassified_upper_bound_before_reading_real_parts_translating_carriage_parents':envelope(80,-84.,4*s,unrefined_stator),
   'source_confirmed_non_rotating_sliding_carriage_roles':confirmed_local,
   'retract_positions_considered':{str(y):envelope(80,y,4*s) for y in [-74.0,-76.,-78.,-80.,-84.,-94.]},

   'index0_stock_shoe_bearing_normal_geometry':rows,'wrong_roll_illustration_not_a_motion_schedule':wrong}
 return {'status':'HOLD_UNMOUNTED_STATION_ROLLER','stand_motion_mm':0,'layer_commits':0,
  'allow_stand_release':False,'allow_power':False,'allow_inferred_load':False,
  'geometry_scope':'OEM 42610 + 4519 physically detached from any fixture; alternate samples correspond to real 464 meshes at platform -0.4,0,+0.25. Fixed base center untouched. Do not energize, no whole-cup certification.',
  'source_sha256':{**{str(r['dy_mm']):A.sha(p) for r,p in zip(data,[cfg.low,cfg.zero,cfg.plus])},
     'fixed_vs_rotor_group_source':A.sha(H/'five-x-module-v2.cjs')},'sides':work}

if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['root','low','zero','plus','output']:p.add_argument(n,type=Path)
 a=p.parse_args();R=run(a)
 a.output.write_text(json.dumps(R,indent=2)+'\n')
 for k,r in R['sides'].items():
  print(k,'park-envelope',[ (y,min(z['lower_clearance_mm'] for v in c.values() for z in v)) for y,c in r['retract_positions_considered'].items()])
  print(k,'sole mount candidates no unnamed sampled crossings',[(c['stock_15100_bore_center_mm'],len(c['samples'][-1]['named_rail_interface_crossing_not_material_or_pin_fit_acceptance'])) for c in r['separate_missing_roller_carrier_original_sole_probe_interfaces'] if all(not x['other_unexpected_crossings_unmounted_insertion'] for x in c['samples'])])
  print(k,'transom CAD candidates',[(t['transom_signed_x_mm'],len(t['named_stock_fits']),len(t['unexpected_static_strict_intersections']),sum(bool(q['unknown_intersections']) for q in t['unpowered_candidate_insertion_direction_only'])) for t in r['stationary_stock_transom_geometry_or_rejections_not_a_roller_guide']])
  print(k,'actual five-piece stationary anchor',len(r['fixed_anchor_fixture_without_transom_or_roller_attached']['named_stock_snap_interfaces']), 'unexplained assembled', len(r['fixed_anchor_fixture_without_transom_or_roller_attached']['unknown_stationary_strict_intersections']), 'in assembly order samples',sum(bool(q['unexpected_pairs_only']) for q in r['fixed_anchor_fixture_without_transom_or_roller_attached']['sampled_parts_installation_unexpected_hits']))
  print(k,'native tangency exact points',[len(c['coincident_top_witness_mm']) for c in r['index0_stock_shoe_bearing_normal_geometry']])
  print(k,'intended +.01 hits',sum(any(w['b']==k+'-level-moving-keyed-upright-80' for w in c['signed_collision_samples'][2]['on_true_wheel_at_current_shoe_loaded_poses']) for c in r['index0_stock_shoe_bearing_normal_geometry']))
