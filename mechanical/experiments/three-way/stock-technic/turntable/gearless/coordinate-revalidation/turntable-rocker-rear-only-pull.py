"""Signed actual 15462 to mounted stock wall: receiver engagement is a geometric overlap, not retention strength."""
import importlib.util,math,json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('h',P/'turntable-rocker-backstop-hanging.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
r=h.r;X,Y,Z=r.X,r.Y,r.Z
def study(o,part,center=0.):
  W=r.native(part)@r.axes(X).T+o-12*Z+center*X
  T=r.native('15462.dat');tip=16.-float(T[:,:,0].min())
  rows=[]
  for deg in np.linspace(r.angle(12),r.angle(0),101):
    a=math.radians(deg);v=math.cos(a)*X+math.sin(a)*Z;u=-math.sin(a)*X+math.cos(a)*Z
    R=np.column_stack((-v,u,Y));VV=T@R.T+o+16*v
    best=None
    for d in np.arange(0.,-20.01,-0.25):
        z=VV+d*v
        if r.gap(z,W)>=-1e-7:continue
        hit=r.crossing(z,W)
        if hit is not None:
            best=[float(d),hit]
            break
    engage=None if best is None else min(max(tip+best[0]-20.,0.),8.)
    rows.append(dict(deg=float(deg),first_sample=best,signed_receiver_gross_overlap_r20_to_r28_including_bevel_mm=engage))
  g=min((a['first_sample'][0] for a in rows if a['first_sample']),default=None)
  print('wall',part,'worst rear-only sample',g,'missed',sum(a['first_sample'] is None for a in rows),flush=True)
  return {'part':part,'center_bias_x_mm':center,'worst_first_signed_witness_mm':g,'missed_rows':sum(a['first_sample'] is None for a in rows),
          'missing_clearance_positive_certification':True,'first_touch_rows':rows}
if __name__=='__main__':
    B,*_=h.k.g.geometry(0.)
    o=next(a['xyz_mm'] for a in B if a['id']=='mounted-full-crank-axle')
    s=[study(o,'32316.dat',-8.),study(o,'32316.dat',0.)]
    (P/'turntable-rocker-rear-only-paired-5L-pull-101.json').write_text(json.dumps({'scope':'Genuine rear wall with 101 actual aperture stations and signed0.25mm steps; first exposed sample upper bound only. Does not prove continuous surfaces, force, standalone bolts or twice mirrored installation.','cases':s},indent=2)+'\n')
