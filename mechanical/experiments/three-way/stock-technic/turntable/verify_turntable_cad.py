#!/usr/bin/env python3
"""Independent read-only assembly audit against frozen turntable + native LDraw. No writes to source."""
import argparse,json,math,subprocess,sys
from pathlib import Path
import numpy as np
ap=argparse.ArgumentParser()
ap.add_argument('checkout',type=Path)
a0=ap.parse_args()
root=a0.checkout.resolve()
td=root/'mechanical/experiments/three-way/turntable'
sys.path.insert(0,str(td))
import audit_contact_pairs as x
import audit_complete as c
expected='dd9887f89cb694b91a218a5c93368be3f4a5aa34'
rev=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
assert rev==expected,rev
js="""const m=require('./mechanism.js'),s=m.initial();console.log(JSON.stringify({atHome:m.geom({...s,jaw:0}),atFlip90:Array.from({length:901},(_,i)=>m.geom({...s,crank:i/10,deckDeg:90,jaw:0}))}));"""
poses=json.loads(subprocess.check_output(['node','-e',js],cwd=td,text=True))
home,flip=poses['atHome'],poses['atFlip90']
nodes=x.N
verts={n:x.tris(r['meshId'])@c.a.CV for n,r in nodes.items() if 'meshId' in r}
sabb=lambda v:(v.min(axis=(0,1)),v.max(axis=(0,1)))
def gap(A,B):
                  lo,hi=A;ll,hh=B
                  return np.maximum(lo-hh,ll-hi)
def cross(A,B):
                  if gap(sabb(A),sabb(B)).max()>1e-7:return None
                  return x.crossing(A,B) or x.crossing(B,A)
def Mesh(n,pose,f,nv=None):
                  return x.mesh(nodes[n] if nv is None else nv,verts[n],f,pose)
def records(items):
                  return dict((k,np.asarray(t).round(5).tolist()) for k,t in items)
frames={}
old={}
for n,part,xyz,q,parent,ob in x.OLD:
 V=x.mesh({'id':n,'position':xyz,'quaternion':q,'parent':parent},x.tris(part+'.dat')@c.a.CV,frames,flip[-1])
 old[n+'/'+ob]=cross(V,Mesh(ob,flip[-1],frames))
data={}
pad={}
raised={}
n0={}
for side,sgn in [('left',-1),('right',1)]:
 st='jaw-stop-'+side
 targets=['jaw-finger-{0}-{1}', 'jaw-pad-axle-{0}-{1}', 'jaw-wheel-{0}-{1}', 'jaw-tire-{0}-{1}']
 d2={k:None for k in [(t.format(side,k)) for k in (-8,8) for t in targets]}
 raisedNode={**nodes[st],'id':st+'-y24-screen-only','position':[32*sgn,24,0]}
 lifted=Mesh(st,home,n0,raisedNode)
 pad[side]=sabb(Mesh(st,home,n0))
 for z in (-8,8):
  fi,ax,wh,ti=(t.format(side,z) for t in targets)
  triples=[(ax,st),(wh,st),(ti,st),(ax,fi),(wh,fi),(ti,fi)]
  for m,n in triples:
   A,B=Mesh(m,home,n0),Mesh(n,home,n0)
   w=cross(A,B)
   data[m+'/'+n]={'stock_ids':[nodes[m]['partId'],nodes[n]['partId']],
                   'strict_cross_mm': w,
                   'axis_AABB_gap_mm':gap(sabb(A),sabb(B)).round(5).tolist()}
  for k in d2:
   if k.endswith('-'+str(z)):
    d2[k]=cross(lifted,Mesh(k,home,n0))
 raised[side]={'temporary_y_shift_mm':16, 'home_intersection_screen':d2,
               'mounted_and_supported':False, 'unchanged_rim_finger_crossings':
               [k for k,v in data.items() if 'jaw-wheel-'+side in k and 'jaw-finger-' in k and v['strict_cross_mm'] is not None]}
all_pairs={}
new=x.NEW+[(f'jaw-stop-{s}',f'bottom-lip-{i}-raised-stop-only') for s,i in [('left','-32'),('right','32')]]
pairs=x.NEW
small=tuple({k for xy in pairs for k in xy})
for m,n in pairs:
 all_pairs[m+'/'+n]={'min_mm':float('inf'),'min_crank_deg':None,'axis_at_min':None,'overlap_samples':0}
for i,f in enumerate(flip):
 p0={}
 bnd={n:sabb(Mesh(n,f,p0)) for n in small}
 for m,n in pairs:
  dif=gap(bnd[m],bnd[n]); k=(m+'/'+n); r=all_pairs[k]
  j=int(dif.argmax()); g=float(dif[j])
  if g<r['min_mm']-1e-9:r.update(min_mm=g,min_crank_deg=i/10,axis_at_min='xyz'[j])
  r['overlap_samples']+=g< -1e-8
for k,v in all_pairs.items():v['min_mm']=round(v['min_mm'],5)
bench={}
for motor in ('motor-table','motor-rocker'):
 v=Mesh(motor,home,n0);bounds=sabb(v)
 fixed_candidates=[n for n in verts if nodes[n]['parent']=='frame' and n not in ('motor-table','motor-rocker','motor-drive-axle','touch-cup-home') and not nodes[n].get('optional',False)]
 h=[]
 for n in fixed_candidates:
  pt=Mesh(n,home,n0)
  dg=gap(bounds,sabb(pt))
  if dg.max()>1e-7:continue
  witness=cross(v,pt)
  if witness:h.append({'pair':motor+'/'+n,'stock_id':nodes[n]['partId'],'strict_cross_mm':witness})
 bench[motor]=h
assert len(old)==5 and all(old.values()),old
assert all(v['overlap_samples']==0 for v in all_pairs.values()),all_pairs
assert all(any(v['strict_cross_mm'] is not None for k,v in data.items() if ('jaw-wheel-'+side) in k and 'jaw-finger' in k) for side in ('left','right'))
print(json.dumps({'base':rev,'published_part_instances':sum('meshId' in n for n in nodes.values()),
  'scope':'RHS native LDraw strict crossing witnesses exclude triangle edges and coplanar contacts. Known swept pairs sampled at 0.1 degree. Internal-statik and EV3 fixed checks are selective, not exhaustive; neither assembly nor physical acceptance.',
  'old_five_again_at_input_90_cup_90':old,'repaired_selected_pairs_over_flip':all_pairs,
  'same_jaw_internal_home_nominal_closed':data,'raised_stop_y24_screen_only':raised,
  'ev3_fixed_pairs_home_strict_native':bench,
  'physical_acceptance':False,'assembly_acceptance':False},ensure_ascii=False,indent=2))
