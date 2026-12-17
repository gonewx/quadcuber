#!/usr/bin/env python3
"""No added part: outboard stop band and actual pre-existing root search."""
import contextlib, io, json, os, pathlib, runpy, sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
 t=runpy.run_path(str(D/'audit-oem-pad.py'))
M=t['M'];R=t['R'];B=t['B'];E=np.eye(3);CENTER=np.array([56.,-80.])
# Fit planes only; present moving cage included in original source stations.
def model(label):
 q={}
 labels={}
 for k,p in t['P'].items():
  if k in t['rem']:continue
  if k not in t['reg']:
   q[k]=p['mesh'];labels[k]='locals_currently_unproven_fixed'
   continue
  r=t['reg'][k]
  v=p['mesh']-(p['center_mm']-r['worldRestOriginMm'])
  for j in r['jointsInnerFirst']:
   g=t['J'][j]; a=t['st'][label]['pose'][j]
   if g['type']=='prismatic':v=v+a*np.array(g['worldZeroAxis'])
   else:assert not a
  q[k]=v;labels[k]='original_fixed' if not r['jointsInnerFirst'] else 'original_moving'
 for k,p in (t['installed']|{'new_39793':t['pad'],'front_6558':t['p1'],'front_2780':t['p2']}).items():
  q[k]=p;labels[k]='local_contact_stack_not_independent_root'
 assert set(t['m']['caps'])<=set(q) and all(B(q[k])[1,1]==-28. for k in t['m']['caps'])
 return q,labels
def edge(q,w):
 d=w-q;s=d[:2]@d[:2]
 r=0. if s<1.e-18 else np.clip((CENTER-q[:2])@d[:2]/s,0.,1.)
 return q+r*d
def cross(q,w):
 return q[0]*w[1]-q[1]*w[0]
def closest3d(p):
 # Convex clipped triangle projections: use in-triangle axial point or exact nearest edge.
 v=p[0]
 for i in range(1,len(p)-1):
  a,c=p[i]-v,p[i+1]-v;h=CENTER-v[:2];d=cross(a,c)
  if abs(d)<1.e-12:continue
  x=cross(h,c)/d;y=cross(a,h)/d
  if min(x,y,1-x-y)>=-1.e-10:return 0.,v+x*a+y*c
 vs=np.array([edge(p[i-1],p[i]) for i in range(len(p))])
 l=np.linalg.norm(vs[:,:2]-CENTER,axis=1);a=int(np.argmin(l))
 return float(l[a]),vs[a]
def cut(v,l,h):
 # Keep exact support points for planar slabs, not just closest vertices
 # or 2D AABBs. Neither result simulates material tolerances.
 tri=v[(v[:,:,2].max(axis=1)>=l)&(v[:,:,2].min(axis=1)<=h)]
 if not len(tri):return None
 kBest=float('inf');pBest=None
 for g in tri:
  p=M.section(list(g),2,l,+1)
  if not p: continue
  p=M.section(p,2,h,-1)
  if not p:continue
  g,pt=closest3d(p)
  if g<kBest:kBest,pBest=g,pt
 assert pBest is not None
 return kBest,pBest
def probe_bore(q, k, loc):
 p=np.asarray(loc,float)
 hit=R({k:{'mesh':q[k]}})
 center=hit.hit(p-12*E[1],p+12*E[1])
 assert not center
 side=hit.hit(p-12*E[1]+3.4*E[0],p+12*E[1]+3.4*E[0])
 assert side
 return {'id':k,'axis':'Y','model_port_origin_mm':loc,'empty_part_centerline':center,'native_rim_witness':side}
st={}
for k in ('U_work','X_handoff'):
 q,labels=model(k)
 windows={}
 for z0,z1 in [(60.,60.),(60.0001,62.),(62.,64.),(64.,68.),(68.,92.)]:
  out=[]
  for n,p in q.items():
   if n=='existing_upper_4519':continue
   g=cut(p,z0,z1)
   if g is not None:
    d,w=g
    out.append({'radial_distance_to_4519_axis_mm':round(d,8),'feature_id':n,
      'native_point_mm':w.round(8).tolist(),'source_class':labels[n]})
  out.sort(key=lambda x:(x['radial_distance_to_4519_axis_mm'],x['feature_id']))
  assert out
  assert any(o['source_class']=='original_fixed' for o in out),(k,z0,z1)
  windows[f'{z0:g}:{z1:g}']={'nearest_native':out[:3],
    'nearest_preexisting_fixed':next(o for o in out if o['source_class']=='original_fixed'),
    'native_features_within_half_pitch_4mm': [o for o in out if o['radial_distance_to_4519_axis_mm']<=4.]}
 root1=probe_bore(q,'wrist-z-beam1',[48,-88,56])
 root1['already_occupied_by']='existing_first_2780'
 root2=probe_bore(q,'wrist-x-beam1',[56,-96,48])
 root2['already_occupied_by']='existing_second_15100'
 assert set(q.keys())>=set([root1['already_occupied_by'],root2['already_occupied_by']])
 guide='z-guide-1-1'
 assert t['P'][guide]['part']=='32278.dat' and labels[guide]=='original_fixed'
 ports=[]
 for z in (64,72):
  p=[48,-48,z];port=probe_bore(q,guide,p)
  locator=R({i:{'mesh':g} for i,g in q.items() if i!=guide})
  port['from_below_vertical_approach_ray_endpoint_mm']=[48,-52,z]
  port['from_below_32mm_axis_obstruction']=locator.hit([48,-84,z],[48,-52,z])
  port['from_above_32mm_axis_obstruction']=locator.hit([48,-12,z],[48,-44,z])
  port['axis_to_old_4519_center_radial_mm']=round(float(np.linalg.norm(CENTER-np.array(p[:2]))),8)
  ports.append(port)
 assert [x['feature_id'] for x in windows['60:60']['native_features_within_half_pitch_4mm']]==['existing_6536']
 for band,o in windows.items():
  assert o['nearest_preexisting_fixed']['feature_id']==guide
  assert o['nearest_preexisting_fixed']['radial_distance_to_4519_axis_mm']==28.34360598
  if band!='60:60':assert not o['native_features_within_half_pitch_4mm']
 assert round(float(B(q['wrist-z-beam1'])[1,2]),8)==59.6
 st[k]={'slabs':windows,
   'different_original_fixed_32278_candidate_holes_measure_only_same_beam_not_two_independent_ground_roots':ports,'two_real_nearby_existing_ground_roots':[root1,root2],
   'authored_end_of_z_frame_mesh_mm':round(float(B(q['wrist-z-beam1'])[1,2]),8),
   'whole_4519_and_39793_remain_unchanged_in_design':True}
print(json.dumps({'status':'MEASURED_CAD_SPACE_ONLY_NO_ADDED_PART',
'axis_XY_mm':CENTER.tolist(),'ideal_4519_end_Z_mm':60.,
'ideal_keepout_ends_toe_overlap_at_positive_Z_travel_mm':8.,
'strict_local_4mm_radial_test_is_not_full_stopper_volume_or_tool_access':True,
'original_station_windows':st,'loaded_support_power_loss_and_holding_unverified':True,'layer_commits':0},
ensure_ascii=False,indent=2,sort_keys=True))
