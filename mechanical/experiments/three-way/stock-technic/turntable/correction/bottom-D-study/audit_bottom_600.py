#!/usr/bin/env python3
"""Current stock 600 D turn: actual meshes, ideal 56mm square layers, no load/actuation."""
import argparse, hashlib,json,sys
from pathlib import Path
import numpy as np
from d_geometry import turn_y,strict_box_point,closed_x_depth
STOCK='9b1bc6115f4940d5227bad8dd282f9b5c32c9e27'
def main():
 a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('output',type=Path);a.add_argument('--scope',choices=('geom','gear'),required=True);A=a.parse_args()
 sys.path.insert(0,str(A.source.resolve()))
 import build_572_four_point_preload_trial as o
 from native_check import crossing,bounds
 S,*_=o.lay();b=o.b;ids=[k for k,n in S.items() if n.get('meshId')];assert len(ids)==600
 home={'table':0,'drive':0,'crank':0,'jaw_left':0,'jaw_right':0,'jaw_gear':0}
 def mesh(k,p=home):
  return b.mv(S[k],S,p,k='99550c01.dat' if k in ('motor-table','motor-rocker') else None)
 def sha(k):
  return hashlib.sha256(('\n'.join(b.ac.RAW[k])+'\n').encode()).hexdigest()
 V={k:mesh(k) for k in ids};L={k:bounds(m) for k,m in V.items()}
 moving=[k for k in ids if S[k]['parent']=='table'];static=[k for k in ids if k not in moving and k!='pinion-20'];assert len(moving)==24 and len(static)==575
 checks=[]
 for angle in (-91.5,-45.,0.,37.5,98.,180.):
  M=turn_y(angle)
  for n in ('seat-8','rotating-ring','bottom-lip-32'):
   Q=mesh(n,{**home,'table':angle});e=float(np.max(abs(Q-(V[n]@M.T))));assert e<1e-7,(n,angle,e)
   checks.append([n,angle,e])
  P=mesh('pinion-20',{**home,'drive':-3*angle})
  U=(V['pinion-20']-[40.,-48.,0.])@turn_y(-3*angle).T+[40.,-48.,0.]
  e=float(np.max(abs(P-U)));assert e<1e-7,('pinion-20',angle,e);checks.append(['pinion-20',angle,e])
 meta={'stock_source_revision':STOCK,'base_part_instances':len(ids),'phase_and_basis_pointwise_array_comparisons':checks,
  'theoretic_bottom_seam_y_mm':-28/3,'cube_side_mm':56.,'bottom_layer_y_mm':[-28.,-28/3],
  'fixed_upper_two_y_mm':[-28/3,28.],
  'signed_view':'From below, viewed screen right+X, up+Z: clockwise +Y maps +X to −Z; direct cup θ and nominal external pinion −3θ.',
  'point_at_90deg_cw_mm':(np.array([28.,-28.,0.])@turn_y(90).T).round(8).tolist(),
  'point_at_90deg_ccw_mm':(np.array([28.,-28.,0.])@turn_y(-90).T).round(8).tolist(),
  'physicalAcceptance':False,'actuatorCommand':False,'stickerCommit':0}
 if A.scope=='gear':
  def g(phi,off):
   Z=np.array([40.,-48.,0.]);P=(V['pinion-20']-Z)@turn_y(off-3*phi).T+Z
   return crossing(P,V['rotating-ring']@turn_y(phi).T)
  witness=g(0.,0.);assert witness is not None
  home_false=[]
  base_home_errors=[]
  pitch=[float(i)/4 for i in range(25)]
  for off in np.linspace(-9,9,145):
   off=float(off)
   w=g(0.,off)
   if w is not None:
    base_home_errors.append([off,w]);continue
   f={str(phi):w for phi in pitch if (w:=g(phi,off)) is not None}
   home_false.append({'initial_pin_offset_deg':off,'strict_by_angle':f,'count':len(f)})
  sign=[]
  for off in (0.,8.25,8.5,-8.5):
   arr=[float(i)/4 for i in range(-720,721)]
   hit={}
   for phi in arr:
    if (w:=g(phi,off)) is not None:hit[str(phi)]=w
   h=sorted(float(t) for t in hit)
   sign.append({'initial_pin_offset_deg':off,'checked':len(arr),'angles_deg':[-180.,180.],'step_deg':.25,
      'strict_count':len(hit),'strict_count_nonnegative':sum(t>=0 for t in h),'strict_count_negative':sum(t<0 for t in h),
      'nearest_positive_fail_deg':min((t for t in h if t>0),default=None),'nearest_negative_fail_deg':max((t for t in h if t<0),default=None),
      'minimum_failure_angle_deg':min(h,default=None),'maximum_failure_angle_deg':max(h,default=None),'strict':hit})
   print(off,len(hit),flush=True)
   A.output.with_suffix('.progress.json').write_text(json.dumps({'INCOMPLETE_NOT_FOR_REPORT':True,'signed_cases_finished':sign},indent=2)+'\n')
  meta.update(scope='20T/60T rigid original stock geometry only; discrete signed samples, not backlash / manufacture / torque / fitting or safe phase prescription.',
    native_pair={'pinion':{'name':'pinion-20','part':'32269.dat','mesh_asset_content_hash':sha('32269.dat'),'center':[40.,-48.,0.],'native_bounds_at_zero':np.asarray(L['pinion-20']).tolist()},
     'cup_ring':{'name':'rotating-ring','part':'18938.dat','mesh_asset_content_hash':sha('18938.dat'),'center':[0.,-48.,0.],'native_bounds_at_zero':np.asarray(L['rotating-ring']).tolist()},
     'center_distance_mm':40.},phase_relation='pinion = initial offset−3*table angle',
    native_assembly_zero_phase_intrusion_xyz_mm=witness,phase_screen_pitch_angles_deg=pitch,
    phase_screen_initial_offsets_deg=[-9,9,.125],phase_screen_strict_at_home=base_home_errors,
    phase_screen_clear_at_home_including_false_positives=home_false,full_signed_sampling=sign)
 else:
  upper_lo,upper_hi=[-28.,-28/3,-28.],[28.,28.,28.]
  lower_lo,lower_hi=[-28.,-28.,-28.],[28.,-28/3,28.]
  cube_lo,cube_hi=[-28.,-28.,-28.],[28.,28.,28.]
  cl={}
  for q in (0.,.1,.2,.25,12.):
   p={**home,'jaw_left':q,'jaw_right':q,'jaw_gear':q*30/3.2}
   row={}
   for k in ids:
    if S[k]['parent'] not in ('jaw-left','jaw-right','coupler','crank-root','follower-root','jaw-pinion'):continue
    T=mesh(k,p);W=strict_box_point(T,cube_lo,cube_hi)
    if W is not None or 'tyre' in k:
     r={'part':S[k]['meshId'],'strict_cube_interior_point_world_mm':W,'bounds_mm':np.asarray(bounds(T)).tolist()}
     if 'tyre' in k:r.update(closed_x_depth(T,1 if S[k]['parent']=='jaw-right' else -1))
     row[k]=r
   cl[str(q)]=row
  assert len(cl['0.0'])==4 and all(abs(x['nominal_required_compression_along_X_mm']-.2)<1e-8 for x in cl['0.0'].values())
  nn=np.array([L[k][0] for k in static]);xx=np.array([L[k][1] for k in static])
  stats={n:{} for n in ('cup_vs_stationary_native_no_gear_pair','cup_vs_frozen_upper_stickers_body','cup_vs_same_yaw_bottom_cube_body','lower_cube_vs_stationary_native_no_gear_pair','explicit_turntable_ring_bearing_fit')}
  stats_lower={}
  for i,angle in enumerate(np.linspace(-180,180,721)):
   a=float(angle);Q=turn_y(a)
   for k in moving:
    T=V[k]@Q.T;lo,hi=bounds(T)
    for j in np.flatnonzero(np.maximum(lo-xx,nn-hi).max(1)<-1e-7):
     name=static[j]
     cat='explicit_turntable_ring_bearing_fit' if (k,name)==('rotating-ring','fixed-ring') else 'cup_vs_stationary_native_no_gear_pair'
     p=k+' + '+name
     if p in stats[cat]:continue
     if (w:=crossing(T,V[name])) is not None: stats[cat][p]={'angle_deg':a,'native_witness_mm':w}
    for cat,w in (('cup_vs_frozen_upper_stickers_body',strict_box_point(T,upper_lo,upper_hi)),
                  ('cup_vs_same_yaw_bottom_cube_body',strict_box_point(T,lower_lo,lower_hi,a))):
     if w is not None and k not in stats[cat]:stats[cat][k]={'angle_deg':a,'native_witness_mm':w}
   R=28*(abs(Q[0,0])+abs(Q[0,2]));f=np.array([-R,-28.,-R]);g=np.array([R,-28/3,R])
   for j in np.flatnonzero(np.maximum(f-xx,nn-g).max(1)<-1e-7):
    name=static[j];cat='lower_cube_vs_stationary_native_no_gear_pair'
    if name in stats[cat]:continue
    if (w:=strict_box_point(V[name],lower_lo,lower_hi,a)) is not None:stats[cat][name]={'angle_deg':a,'native_witness_mm':w}
   if i%120==0:print(a, {k:len(v) for k,v in stats.items()},flush=True)
  meta.update(scope='Signed D nominal rigid bodies only, with bottom turning coherently with cup, upper two ideal 56mm layers fixed by hypothesis. No contacts imply neither slip nor mechanical acceptance. Excludes only pinion from structural scan; gear gets separate phase audit and designated bearing interface is published apart.',
    cup_instances=len(moving),stationary_instances_no_pinion=len(static),angle_step_deg=.5,
    angles_deg=[-180.,180.],sample_count=721, first_strict_point_by_pair=stats,
    jaw_q0_stationary_nominal_clamp_geometry=cl,
    y_plane_joint_statement='With zero gap at the shared Y=−28/3 plane, ideal top/bottom layer slab interiors are disjoint at all Y-axis rotations. Actual seam play, closeforce, friction, cube elasticity and slip unmeasured.',
    native_cube_part_sources={k:{'mesh':S[k]['meshId'],'hash':sha(S[k]['meshId'])} for k in ('seat-8','vertical-1-tyre-12','bottom-lip-32')})
 A.output.write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':main()
