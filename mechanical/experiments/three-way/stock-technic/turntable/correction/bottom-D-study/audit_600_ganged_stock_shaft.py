#!/usr/bin/env python3
"""Independent actual-stock 3706 shaft involvement in the 600 D profile. No parameter modifies a machine."""
import argparse,copy,hashlib,json,sys
from pathlib import Path
import numpy as np
from d_geometry import turn_y
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);A=p.parse_args()
 sys.path.insert(0,str(A.source.resolve()))
 from native_check import crossing,bounds
 from build_572_four_point_preload_trial import lay,b,d
 S,*_=lay();assert sum(bool(n.get('meshId')) for n in S.values())==600
 N='motor-drive-axle';Z=np.array([40.,-64.,0.]); V=b.mv(S[N],S)
 PINS=['ring-bearer--8--40','ring-bearer-8--40','bottom-lip-anchor--24--32','bottom-lip-anchor-24--32','bottom-lip-anchor--24-32','bottom-lip-anchor-24-32']
 alpha=[-179.5,-135.,-96.,-90.,-61.5,-45.,-15.,-8.5,-3.,0.,2.5,3.,8.5,15.,30.,45.,61.5,90.,118.5,135.,179.5]
 configs={'as_drawn_stationary':None,'co_rotating_nominal_0':0.,'co_rotating_CAD_phase_plus8p5':8.5,'co_rotating_CAD_phase_minus8p5':-8.5}
 def qp(t):return {'table':t,'drive':-3*t,'crank':0.,'jaw_left':0.,'jaw_right':0.,'jaw_gear':0.}
 axes={}
 for name,delta in configs.items():
  out={}
  for a in alpha:
   W=V if delta is None else (V-Z)@turn_y(-3*a+delta).T+Z
   row={k:w for k in PINS if (w:=crossing(b.mv(S[k],S,qp(a)),W)) is not None}
   out[str(a)]=row
  axes[name]=out
  print(name,'number poses with strike',sum(bool(x) for x in out.values()),'signed examples',[(a,h) for a,h in out.items() if a in ('-45.0','-15.0','15.0','45.0')],flush=True)
 def set3d(table,delta,key):
  D=copy.deepcopy(S);p=qp(table);rot=-3*table+delta;p['drive']=rot
  # Physical coaxial shaft pose differs from the archived 600 static frame leaf:
  # rotate true 3706 geometry at its unchanged centre, same nominal shaft axis as pinion.
  D[N]['quaternion']=b.b.qmul(d.rot('y',rot),D[N]['quaternion'])
  A0=b.mv(D[N],D,p);B0=(V-Z)@turn_y(rot).T+Z
  assert np.max(abs(A0-B0))<1e-7
  assert crossing(A0,b.mv(D[key],D,p)) is not None
  D[key]['color']=25;D[N]['color']=4
  ordered=[];todo=set(D)
  def add(k):
   if k not in todo:return
   if D[k]['parent']:add(D[k]['parent'])
   ordered.append(D[k]);todo.remove(k)
  for k in sorted(D):add(k)
  file=A.output.parent / ('bottom-D-'+('minus' if table<0 else 'plus')+str(abs(table)).replace('.','p')+'-shaft-collision.mpd')
  b.b.write_mpd(ordered,b.b.joints(),b.ac.RAW,file,p)
  return {'file':file.name,'SHA256':hashlib.sha256(file.read_bytes()).hexdigest(),
     'table_deg':table,'bearing_or_lip':key,'joint_shaft_and_20T_deg':rot,
     'phase_origin_offset_deg':delta,'strict_witness_xyz_mm':crossing(A0,b.mv(D[key],D,p))}
 pp=axes['co_rotating_CAD_phase_plus8p5']
 chosen=[]
 for sign in (-1,1):
  c=[(a,key) for a in alpha if sign*a>0 for key in pp[str(a)]]
  if not c:continue
  a,key=min(c,key=lambda x:abs(x[0]));chosen.append(set3d(a,8.5,key))
 assert len(chosen)==2
 bore=[l for l in b.ac.RAW['32269.dat'] if 'axlehol' in l.lower()]
 assert bore
 keys={}
 for u in (0.,90.,180.,270.):
  keys[str(u)]={a:w for a in (0.,1.5,3.,6.,90.) if (w:=crossing(b.mv(S['pinion-20'],S,{'drive':u-3*a}),b.mv(S['rotating-ring'],S,{'table':a})))}
 assert all(len(vals)==5 for vals in keys.values())
 A.output.write_text(json.dumps({'physicalAcceptance':False,'stickerCommit':0,'actuatorCommand':False,
   'scope':'Compare S motor-drive-axle as actual 600 CAD frame leaf with a separate genuine 3706 co-rotation counterexample. Same centre, sub-node geometry checked; no assertion about as-built end location, force, physical phase retention, or true assembly.',
   'source_motion_asset':'unchanged 9b1bc611 stock 600: motor-drive-axle part 3706,parent frame',
   'shaft_center_xyz_mm':Z.tolist(),'actual_stock_shaft_neutral_bounds':np.asarray(bounds(V)).tolist(),'geometry_phase_law_if_jointly_spinning':'rot_y(-3*cup_degrees+initial phase)',
   'stock_native_cross_keys_32269':bore,'stock_cross_index_resolution_degrees':90,'stock_20T_tooth_pitch_degrees':18.0,
   'quarter_index_grounded_witnesses':keys,'branch_cases_and_first_strict_pair_points':axes,'signed_display_MPDs':chosen},indent=2)+'\n')
if __name__=='__main__':main()
